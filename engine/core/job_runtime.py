"""Shared execution adapter for asynchronous job clients and legacy scan responses."""
import asyncio
import json
from collections import OrderedDict
from contextlib import asynccontextmanager, suppress
from dataclasses import dataclass
from functools import lru_cache
from typing import Literal
from urllib.parse import urlsplit

from fastapi import APIRouter, HTTPException, Path, Query, Request, Response
from pydantic import BaseModel, Field

from core.job_risk import assessment_for_job
from core.scan_progress import progress_sink, scan_progress
from core.scan_jobs import JobCancelled, JobUnavailable, ScanJobs, default_job_database, owner_fingerprint
from core.target_analyzer import browser_destination


OWNER_HEADER = 'X-AmanLink-Owner'
JOB_HEADER = 'X-AmanLink-Job-Id'
PREVIEW_RETRY_REASONS = {'busy', 'timeout', 'network_error'}
BODY_OBSERVATION_LIMITS = {'page_body_unavailable', 'unsupported_page_encoding', 'html_head_limit',
                           'ambiguous_refresh_header', 'ambiguous_meta_refresh'}


@lru_cache(maxsize=2)
def job_store(path):
    return ScanJobs(path)


def runtime():
    try:
        return JobRuntime(job_store(default_job_database()))
    except (JobUnavailable, OSError):
        raise HTTPException(503, 'Job storage unavailable / تخزين مهام الفحص غير متاح') from None


background = set()


def background_task(operation):
    task = asyncio.create_task(operation)
    background.add(task)

    def finished(item):
        background.discard(item)
        if not item.cancelled():
            item.exception()

    task.add_done_callback(finished)
    return task


@asynccontextmanager
async def job_lifespan(_app):
    def prune_existing_store():
        path = default_job_database()
        if path.is_file():
            job_store(path).prune()

    async def prune():
        while True:
            with suppress(JobUnavailable, OSError):
                await asyncio.to_thread(prune_existing_store)
            await asyncio.sleep(30)

    janitor = asyncio.create_task(prune())
    try:
        yield
    finally:
        janitor.cancel()
        with suppress(asyncio.CancelledError):
            await janitor


class JobRuntime:
    def __init__(self, store, timeout=45):
        self.store = store
        self.timeout = timeout

    def reserve(self, owner, kind):
        job_id = self.store.create(owner, kind, self.timeout + 5)
        if job_id is None:
            raise HTTPException(429, 'Scan capacity is busy / سعة الفحص مشغولة')
        return job_id

    def _finish(self, job_id, *args, **kwargs):
        with suppress(JobUnavailable):
            self.store.finish(job_id, *args, **kwargs)

    async def execute(self, job_id, analyze, consent, *, legacy_result=False, publish_report=None):
        response = None

        async def run():
            nonlocal response
            token = progress_sink.set(lambda phase: self.store.progress(job_id, phase))
            try:
                scan_progress('analysis_started')
                result, result_kind = await analyze()
                decision = assessment_for_job(result_kind, result, consent)
                scan_progress('risk_assessed')
                if self.store.finish(job_id, 'completed', result=decision) != 'completed':
                    raise JobCancelled()
                if publish_report is not None:
                    publish_report(result_kind, result)
                if legacy_result:
                    response = result
            except asyncio.CancelledError:
                self._finish(job_id, 'failed', reason='interrupted', release=False)
                raise
            except JobCancelled:
                self._finish(job_id, 'cancelled', reason='cancelled')
                raise HTTPException(409, 'Scan cancelled / أُلغي الفحص') from None
            except HTTPException as error:
                self._finish(job_id, 'failed', reason='invalid_input' if error.status_code == 422 else 'analysis_unavailable')
                raise
            except Exception:
                self._finish(job_id, 'failed', reason='analysis_unavailable')
                raise HTTPException(503, 'Analysis unavailable / التحليل غير متاح') from None
            finally:
                progress_sink.reset(token)

        async def drain(task):
            with suppress(Exception):
                await task
            self._finish(job_id, 'failed', reason='timeout')

        running = background_task(run())
        done, _ = await asyncio.wait({running}, timeout=self.timeout)
        if done:
            running.result()
            return response
        self._finish(job_id, 'failed', reason='timeout', release=False)
        background_task(drain(running))
        raise HTTPException(504, 'Scan timed out / انتهت مهلة الفحص')


async def legacy_job(kind, payload, analyze, request, response):
    owner = owner_fingerprint(request.headers.get(OWNER_HEADER)) if request is not None else None
    if not owner:
        return await analyze(payload)

    try:
        worker = await asyncio.to_thread(runtime)
        job_id = await asyncio.to_thread(worker.reserve, owner, kind)
    except (HTTPException, JobUnavailable):
        # Legacy scan availability and API shapes survive a job-store outage or
        # admission refusal. This response does not advertise a recorded job.
        if response is not None:
            response.headers['X-AmanLink-Job-Status'] = 'unavailable'
        return await analyze(payload)

    async def evaluate():
        return await analyze(payload), kind

    if response is not None:
        response.headers[JOB_HEADER] = job_id
    return await worker.execute(job_id, evaluate, payload.model_dump(include={
        'user_consent', 'cloudflare_consent', 'dns_consent', 'http_consent', 'reputation_consent'}), legacy_result=True)


class StartJob(BaseModel):
    model_config = {'extra': 'forbid'}
    kind: Literal['target', 'text', 'message']
    value: str = Field(min_length=1, max_length=10000)
    source: Literal['other', 'sms', 'whatsapp', 'messenger'] = 'other'
    dns_consent: bool = False
    http_consent: bool = False
    reputation_consent: bool = False
    user_consent: bool = False


@dataclass
class ReportEntry:
    body: bytes
    timer: asyncio.TimerHandle
    online_target: str | None
    open_url: str | None
    online_preview: dict | None = None
    preview_pending: bool = False


def frame_from_html_response(hop, response_url):
    policy = hop.get('framing_policy')
    if policy in ('denied', 'restricted'):
        return {'policy': policy}
    headers = hop.get('headers', {})
    content_type = headers.get('content-type', '').split(';', 1)[0].strip().lower()
    status = hop.get('http_status')
    if (policy in ('same_origin', 'unrestricted') and isinstance(status, int)
            and 200 <= status < 300 and status not in (204, 205, 206)
            and content_type in ('text/html', 'application/xhtml+xml') and response_url):
        parts = urlsplit(response_url)
        return {'policy': policy, 'origin': f'{parts.scheme}://{parts.netloc}'}
    return None


def browser_view_observation(trace):
    reason = trace.get('reason')
    hops = trace.get('hops', [])
    frame = {'policy': 'unavailable', 'reason': reason}
    if reason in PREVIEW_RETRY_REASONS:
        frame['retry'] = True
    if hops and (trace['status'] == 'complete' or reason in BODY_OBSERVATION_LIMITS):
        last = hops[-1]
        terminal_frame = frame_from_html_response(last, trace.get('final_url') or last.get('url'))
        if terminal_frame is not None:
            frame = terminal_frame
        elif isinstance(status := last.get('http_status'), int) and status >= 400:
            frame.update(reason='http_response', status=status)
        elif reason == 'observed':
            frame['reason'] = 'no_renderable_html'
        if len(hops) > 1 and frame['policy'] in ('denied', 'restricted'):
            frame['redirected'] = True
            first = hops[0]
            if first.get('redirect_type') in ('meta_refresh', 'http_refresh'):
                initial = frame_from_html_response(first, first.get('url'))
                if initial and initial['policy'] == 'unrestricted':
                    frame['can_try_original'] = True
    return {'frame': frame, 'excerpt': trace.get('page_text')}


def job_routes(resolve):
    router = APIRouter(prefix='/internal/jobs')
    # The full report can contain submitted text and provider details. Keep
    # bounded bytes in this engine process, separate from the SQLite timeline.
    reports = OrderedDict()
    report_lifetime = 180
    report_capacity = 24
    report_size = 512 * 1024

    def publish(job_id, kind, result, payload):
        online_target = None
        if kind == 'target':
            trace = result['redirect_chain']
            if trace['status'] == 'not_requested' or trace.get('reason') in PREVIEW_RETRY_REASONS:
                online_target = payload.value
        open_url = browser_destination(payload.value) if kind == payload.kind == 'target' else None
        report = {'kind': kind, 'result': result, 'source': payload.kind}
        if online_target is not None:
            report['online_preview_available'] = True
        if open_url is not None:
            report['can_open_link'] = True
        try:
            body = json.dumps(report, ensure_ascii=False, allow_nan=False).encode('utf-8')
        except (TypeError, ValueError):
            return
        if len(body) > report_size:
            return
        loop = asyncio.get_running_loop()
        expiry = loop.call_later(report_lifetime, reports.pop, job_id, None)
        reports[job_id] = ReportEntry(body, expiry, online_target, open_url)
        if len(reports) > report_capacity:
            _, entry = reports.popitem(last=False)
            entry.timer.cancel()

    def scope(request):
        owner = owner_fingerprint(request.headers.get(OWNER_HEADER))
        if owner is None:
            raise HTTPException(403, 'Job scope required / يلزم نطاق مهمة الفحص')
        return owner

    def not_found():
        return HTTPException(404, 'Scan job not found / مهمة الفحص غير موجودة')

    @router.post('/v1', status_code=202)
    async def create_job(payload: StartJob, request: Request):
        owner = scope(request)
        if not payload.value.strip() or (payload.kind == 'target' and len(payload.value) > 2000):
            raise HTTPException(422, 'Invalid scan input / مدخل فحص غير صالح')
        worker = await asyncio.to_thread(runtime)
        job_id = await asyncio.to_thread(worker.reserve, owner, payload.kind)
        background_task(worker.execute(job_id, lambda: resolve(payload), payload.model_dump(include={
            'dns_consent', 'http_consent', 'reputation_consent', 'user_consent'}),
            publish_report=lambda kind, result: publish(job_id, kind, result, payload)))
        return {'id': job_id, 'status': 'accepted'}

    @router.get('/v1/{job_id}')
    async def read_job(request: Request, job_id: str = Path(pattern=r'^[a-f0-9]{32}$'),
                       after: int = Query(default=0, ge=0, le=128)):
        owner = scope(request)
        job = await asyncio.to_thread(lambda: runtime().store.snapshot(owner, job_id, after))
        if job is None:
            raise not_found()
        job['report_available'] = job['status'] == 'completed' and job_id in reports
        return job

    async def owned_report(request, job_id):
        owner = scope(request)
        job = await asyncio.to_thread(lambda: runtime().store.snapshot(owner, job_id, 128))
        entry = reports.get(job_id)
        if job is None or job['status'] != 'completed' or entry is None:
            raise not_found()
        return entry

    @router.get('/v1/{job_id}/report')
    async def read_report(request: Request, job_id: str = Path(pattern=r'^[a-f0-9]{32}$')):
        entry = await owned_report(request, job_id)
        body = entry.body
        if entry.online_preview is not None:
            report = json.loads(body)
            report['online_preview'] = entry.online_preview
            body = json.dumps(report, ensure_ascii=False, allow_nan=False).encode('utf-8')
        return Response(body, media_type='application/json')

    @router.post('/v1/{job_id}/open-link')
    async def read_browser_destination(request: Request, job_id: str = Path(pattern=r'^[a-f0-9]{32}$')):
        entry = await owned_report(request, job_id)
        if entry.open_url is None:
            raise not_found()
        return {'url': entry.open_url}

    async def observe_online_page(entry, job_id):
        if entry.preview_pending:
            raise HTTPException(409, 'Preview in progress / المعاينة قيد التشغيل')
        entry.preview_pending = True
        try:
            result, _kind = await resolve(StartJob(kind='target', value=entry.online_target, http_consent=True))
            if reports.get(job_id) is not entry:
                raise not_found()
            entry.online_preview = result['redirect_chain']
        finally:
            entry.preview_pending = False

    @router.post('/v1/{job_id}/browser-view')
    async def request_browser_view(request: Request, job_id: str = Path(pattern=r'^[a-f0-9]{32}$')):
        entry = await owned_report(request, job_id)
        if entry.open_url is None:
            raise not_found()
        if entry.online_target is not None and (
            entry.online_preview is None or entry.online_preview.get('reason') in PREVIEW_RETRY_REASONS
        ):
            await observe_online_page(entry, job_id)
        trace = entry.online_preview or json.loads(entry.body)['result']['redirect_chain']
        return {'url': entry.open_url, **browser_view_observation(trace)}

    @router.post('/v1/{job_id}/online-preview', status_code=204)
    async def request_preview(request: Request, job_id: str = Path(pattern=r'^[a-f0-9]{32}$')):
        entry = await owned_report(request, job_id)
        if entry.online_target is None:
            raise not_found()
        if not entry.online_preview or entry.online_preview['status'] != 'complete':
            await observe_online_page(entry, job_id)
        return Response(status_code=204)

    @router.post('/v1/{job_id}/cancel')
    async def cancel_job(request: Request, job_id: str = Path(pattern=r'^[a-f0-9]{32}$')):
        owner = scope(request)
        state = await asyncio.to_thread(lambda: runtime().store.request_cancel(owner, job_id))
        if state is None:
            raise not_found()
        return {'id': job_id, 'status': state}

    return router
