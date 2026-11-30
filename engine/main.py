"""
AmanLink Engine - Main FastAPI Application

Entry point for the Python scanning engine.
Flask calls the scanner over a private HTTP connection using JSON or multipart forms.

Architecture:
  - Local scanning runs immediately (privacy-first, no external calls)
  - External API calls ONLY execute when user_consent=True in the request body
  - Every response follows the standardized ScanResponse format
"""
import sys
import os
import base64
import hmac
import json
import asyncio

# Add engine root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi import APIRouter, FastAPI, UploadFile, File, Form, Header, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from fastapi.responses import Response as BinaryResponse
from pydantic import BaseModel, Field
from typing import Optional, Annotated
from typing import Literal
from starlette.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from core.request_security import RequestSecurity, valid_secret, private_peer
from core.upload_privacy import MemoryUploadRoute
from core.job_runtime import job_lifespan, job_routes, legacy_job, scan_progress
from core.scan_jobs import JobUnavailable
from core.public_http import protect_transport_logs

from config import get_settings, provider_overrides, provider_settings
from core.models import ThreatLevel, Indicator, build_response, aggregate_threat
from core.link_scanner import scan_link as _scan_link
from core.link_identity import entity_context, validate_entities
from core.file_scanner import scan_file as _scan_file
from core.sms_scanner import scan_sms as _scan_sms
from core.qr_scanner import scan_qr as _scan_qr
from core.domain_scanner import scan_domain as _scan_domain
from core.email_scanner import scan_email as _scan_email
from core.message_analyzer import analyze_message
from core.screenshot_reader import extract_screenshot
from core.image_privacy import ImagePrivacyError, inspect_image, scrub_image
from core.resource_limits import ResourceUnavailable, execute as execute_bounded
from core.local_model import apply_optional_model
from external.apis import (
    check_safe_browsing, check_virustotal_url, check_virustotal_file_hash,
    check_gemini_sms, check_hibp,
)
from external.cloudflare_messages import check_cloudflare_message

settings = get_settings()

app = FastAPI(
    docs_url=None, redoc_url=None, openapi_url=None,
    lifespan=job_lifespan,
    title="AmanLink Scanning Engine",
    version="1.0.0",
    description="Privacy-first threat intelligence engine for the AmanLink platform.",
)
uploads = APIRouter(route_class=MemoryUploadRoute)


@app.exception_handler(ResourceUnavailable)
async def resource_failure(request, error):
    status = 422 if error.code == 'invalid_input' else 503
    return JSONResponse({'detail': error.detail}, status_code=status,
                        headers={'Cache-Control': 'no-store', 'Retry-After': '5'})


@app.exception_handler(JobUnavailable)
async def job_store_failure(request, error):
    return JSONResponse({'detail': 'Job storage unavailable / تخزين مهام الفحص غير متاح'}, status_code=503,
                        headers={'Cache-Control': 'no-store', 'Retry-After': '5'})


class ModelRow(BaseModel):
    model_config = {'extra': 'forbid'}
    url: str = Field(min_length=1, max_length=2000)
    label: Literal[0, 1]


class ModelTrainRequest(BaseModel):
    model_config = {'extra': 'forbid'}
    rows: list[ModelRow] = Field(min_length=20, max_length=10000)
    provenance: dict


class ModelCompareRequest(BaseModel):
    model_config = {'extra': 'forbid'}
    candidate: dict
    previous: Optional[dict] = None
    rows: list[ModelRow] = Field(min_length=2, max_length=10000)
    minimum_class_count: int = Field(default=2, ge=2, le=5000)
    max_false_positive_rate: float = Field(default=.05, ge=0, le=1)
    min_recall: float = Field(default=.8, ge=0, le=1)
    max_benign_regression_warnings: int = Field(default=0, ge=0, le=5)


@app.post('/internal/models/train')
async def train_model_endpoint(req: ModelTrainRequest):
    outcome = await run_in_threadpool(execute_bounded, 'train_model', req.model_dump())
    return {**outcome.data, 'resource_metrics': outcome.metrics}


@app.post('/internal/models/compare')
async def compare_model_endpoint(req: ModelCompareRequest):
    outcome = await run_in_threadpool(execute_bounded, 'compare_model', req.model_dump())
    return {**outcome.data, 'resource_metrics': outcome.metrics}


@app.middleware('http')
async def protect_engine_and_apply_credentials(request, call_next):
    protected = request.url.path.startswith(('/scan/', '/extract/', '/internal/'))
    if not protected:
        return await call_next(request)
    if not valid_secret(request.headers.get('X-Engine-Secret', ''), settings.engine_api_secret):
        return JSONResponse({'detail': 'Unauthorized engine request'}, status_code=403)
    overrides = {}
    encoded = request.headers.get('X-Provider-Config', '')
    if encoded:
        try:
            if len(encoded) > 8192: raise ValueError('Oversized config')
            overrides = json.loads(base64.b64decode(encoded, validate=True))
            allowed = {'virustotal_api_key', 'safe_browsing_api_key', 'gemini_api_key', 'hibp_api_key',
                       'cloudflare_workers_ai_credential'}
            if not isinstance(overrides, dict) or any(key not in allowed or not isinstance(value, str) or len(value) > 1024 for key, value in overrides.items()):
                raise ValueError('Invalid config')
        except (ValueError, TypeError):
            return JSONResponse({'detail': 'Invalid provider configuration'}, status_code=400)
    official_context = None
    encoded_entities = request.headers.get('X-Official-Entities', '')
    if encoded_entities:
        try:
            if len(encoded_entities) > 16000: raise ValueError('Oversized registry')
            official_context = json.loads(base64.b64decode(encoded_entities, validate=True))
            if not isinstance(official_context, dict) or official_context.get('status') not in ('available', 'absent', 'unsupported_schema'):
                raise ValueError('Invalid registry')
            official_context['entities'] = validate_entities(official_context['entities'])
        except (ValueError, TypeError, KeyError):
            return JSONResponse({'detail': 'Invalid official entity configuration'}, status_code=400)
    entity_token = entity_context.set(official_context)
    token = provider_overrides.set(overrides)
    try:
        return await call_next(request)
    finally:
        provider_overrides.reset(token)
        entity_context.reset(entity_token)


@app.get('/internal/status')
async def internal_status():
    names = ('virustotal_api_key', 'safe_browsing_api_key', 'gemini_api_key', 'hibp_api_key',
             'cloudflare_workers_ai_credential')
    return {'status': 'ok', 'providers': {name: bool(getattr(provider_settings, name)) for name in names}}


class DirectoryMatchRequest(BaseModel):
    domain: str = Field(min_length=1,max_length=253)


class CallRequest(BaseModel):
    sector: Literal['bank','government','telecom','delivery','payment','other','unknown']
    asks: list[Literal['otp','cvv','password','card_data','remote_access','transfer','fee','none','unknown']] = Field(min_length=1,max_length=9)
    pressure: Literal['urgent','threat','secrecy','none','unknown']
    money_lost: bool = False


@app.post('/scan/vishing')
async def call_scan(req: CallRequest):
    from core.vishing import analyze_call
    return await run_in_threadpool(analyze_call,req.sector,req.asks,req.pressure,req.money_lost)


class DirectoryHealthRequest(DirectoryMatchRequest):
    allowed_domains: list[Annotated[str,Field(min_length=1,max_length=253)]] = Field(max_length=20)


@app.post('/internal/directory/match')
async def directory_match(req: DirectoryMatchRequest):
    from core.directory_matcher import match_domain
    return await run_in_threadpool(match_domain,req.domain)


@app.post('/internal/directory/check-domain')
async def directory_health(req: DirectoryHealthRequest):
    from core.directory_health import run_health_check
    return await run_in_threadpool(run_health_check,req.domain,req.allowed_domains)


# ──────────────────────────────────────────────
# Security middleware: verify shared secret
# ──────────────────────────────────────────────
def verify_secret(x_engine_secret: Optional[str] = Header(None)):
    if not valid_secret(x_engine_secret or '',settings.engine_api_secret):
        raise HTTPException(status_code=403,detail='Unauthorized engine request / طلب غير مصرح للمحرك')


# ──────────────────────────────────────────────
# Request Models
# ──────────────────────────────────────────────
class LinkRequest(BaseModel):
    url: str = Field(min_length=1, max_length=2000)
    user_consent: bool = False
    model_artifact: Optional[dict] = None


class RedirectRequest(BaseModel):
    url: str = Field(min_length=1, max_length=2000)
    user_consent: bool = False


class TargetRequest(BaseModel):
    model_config = {'extra': 'forbid'}

    target: str = Field(min_length=1, max_length=2000)
    dns_consent: bool = False
    http_consent: bool = False
    reputation_consent: bool = False


@app.post('/scan/target')
async def target_endpoint(req: TargetRequest, request: Request = None, response: Response = None):
    return await legacy_job('target', req, analyze_target_request, request, response)


async def analyze_target_request(req, *, url_reputation_consent=False):
    from core.target_analyzer import analyze_target

    try:
        result = await analyze_target(req.target, dns_consent=req.dns_consent, http_consent=req.http_consent,
                                      reputation_consent=req.reputation_consent,
                                      url_reputation_consent=url_reputation_consent, progress=scan_progress)
    except ValueError:
        raise HTTPException(422, detail='Invalid target / هدف غير صالح') from None
    return result


@app.post('/extract/redirects')
async def redirect_endpoint(req: RedirectRequest):
    from core.redirect_analysis import isolated_redirects
    return await run_in_threadpool(isolated_redirects, req.url, req.user_consent)


class SMSRequest(BaseModel):
    message: str = Field(min_length=1, max_length=5000)
    user_consent: bool = False
    model_artifact: Optional[dict] = None


class AutoTextRequest(BaseModel):
    text: str = Field(min_length=1, max_length=10000)


class AutoScanRequest(AutoTextRequest):
    user_consent: bool = False


@app.post('/scan/auto-text')
async def scan_auto_text_endpoint(req: AutoScanRequest):
    result, kind = await analyze_auto_text(req.text, req.user_consent)
    return {'kind': kind, 'result': result}


@app.post('/extract/auto-text')
async def auto_text_endpoint(req: AutoTextRequest):
    from core.universal_probe import text_facts
    try:
        return await run_in_threadpool(text_facts, req.text)
    except ValueError:
        raise HTTPException(status_code=422, detail='Invalid input / مدخل غير صالح') from None


@uploads.post('/extract/auto-probe')
async def auto_probe_endpoint(file: UploadFile = File(...)):
    from core.universal_probe import probe_stream
    try:
        if file.size is not None and file.size > 16*1024*1024:
            raise HTTPException(status_code=413, detail='File too large / الملف كبير')
        return await run_in_threadpool(probe_stream, file.file)
    except ValueError:
        raise HTTPException(status_code=422, detail='Invalid input or image limit / مدخل غير صالح أو تجاوز حد الصورة') from None
    finally:
        await file.close()


class QRPayloadRequest(BaseModel):
    payload: str = Field(min_length=1, max_length=8192)


class PhoneRequest(BaseModel):
    phone: str = Field(min_length=1, max_length=30)


@app.post('/scan/phone')
async def phone_endpoint(req: PhoneRequest):
    import re
    value = re.sub(r'[\s().-]', '', req.phone)
    if not re.fullmatch(r'\+[1-9][0-9]{7,14}', value):
        raise HTTPException(status_code=422, detail='Use international format beginning with +, followed by 8–15 digits.')
    return {'normalized': value, 'format_valid': True, 'demo_fixture': False,
            'status': 'unknown',
            'summary': 'No external reputation service was queried. Lack of reports does not establish safety.',
            'external_apis_used': []}


@app.post('/scan/qr-payload')
async def scan_qr_payload(req: QRPayloadRequest):
    from core.qr_payload import analyze_qr_payload
    return await run_in_threadpool(analyze_qr_payload, req.payload)


@uploads.post('/extract/image-inspect')
async def inspect_image_endpoint(image: UploadFile = File(...)):
    try:
        return await run_in_threadpool(inspect_image, image.file)
    except ImagePrivacyError as error:
        raise HTTPException(status_code=413 if error.detail['code'] == 'size' else 422, detail=error.detail) from None
    finally:
        await image.close()


@uploads.post('/extract/image-scrub')
async def scrub_image_endpoint(image: UploadFile = File(...)):
    try:
        clean = await run_in_threadpool(scrub_image, image.file)
        return BinaryResponse(content=clean, media_type='image/png', headers={'Cache-Control': 'no-store', 'Content-Disposition': 'attachment; filename="amanlink-clean.png"'})
    except ImagePrivacyError as error:
        raise HTTPException(status_code=413 if error.detail['code'] == 'size' else 422, detail=error.detail) from None
    finally:
        await image.close()


class EvaluationSample(BaseModel):
    id: str = Field(pattern=r'^[A-Za-z0-9_-]{1,64}$')
    text: str = Field(min_length=1, max_length=5000)
    label: Literal['phishing', 'benign']
    origin: Literal['synthetic', 'real']


class EvaluationRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    source: str = Field(min_length=5, max_length=1000)
    samples: list[EvaluationSample] = Field(min_length=2, max_length=500)


@app.post('/internal/evaluate')
async def evaluate_endpoint(req: EvaluationRequest):
    execution = await run_in_threadpool(execute_bounded, 'evaluate',
        {'samples': [row.model_dump() for row in req.samples], 'name': req.name, 'source': req.source})
    return execution.data


class DomainRequest(BaseModel):
    domain: str = Field(min_length=1, max_length=255)

class EvaluationSampleV2(BaseModel):
    text:str=Field(default='',max_length=10000)
    url:str=Field(default='',max_length=2000)
    label:Literal['potential_threat','use_caution','no_warning']
    source:str=Field(min_length=1,max_length=200)
    kind:Literal['synthetic','real']

class EvaluationRequestV2(BaseModel):
    samples:list[EvaluationSampleV2]=Field(min_length=2,max_length=500)

@app.post('/internal/evaluate-v2')
async def evaluate_endpoint_v2(req:EvaluationRequestV2):
    execution = await run_in_threadpool(execute_bounded, 'evaluate_v2',
                                       {'samples': [row.model_dump() for row in req.samples]})
    return execution.data


@app.post('/internal/evaluate/messages-benchmark')
async def evaluate_messages_benchmark():
    execution = await run_in_threadpool(execute_bounded, 'benchmark', {})
    return execution.data


class BreachRequest(BaseModel):
    email: str = Field(min_length=1, max_length=255)
    user_consent: bool = False


class MessageRequest(BaseModel):
    user_consent: bool = False
    model_artifact: Optional[dict] = None
    cloudflare_consent: Annotated[bool, Field(strict=True)] = False
    qr_coverage_limited: bool = False
    text: str = Field(default='', max_length=10000)
    source: str = 'other'
    qr_urls: list[Annotated[str,Field(max_length=2000)]] = Field(default_factory=list, max_length=5)


@app.post('/scan/message')
async def scan_message_endpoint(req: MessageRequest, request: Request = None, response: Response = None):
    return await legacy_job('message', req, analyze_message_request, request, response)


async def analyze_message_request(req):
    if not req.text.strip() and not req.qr_urls:
        raise HTTPException(status_code=422, detail='Message text is empty')
    if any(len(url) > 2000 for url in req.qr_urls):
        raise HTTPException(status_code=422, detail='QR URL is too long')
    result = await run_in_threadpool(analyze_message, req.text, req.source, req.qr_urls,
                                     qr_coverage_limited=req.qr_coverage_limited)
    scan_progress('local_completed')
    if req.user_consent or req.cloudflare_consent:
        scan_progress('external_started')
    if req.user_consent:
        from core.message_ai import merge_gemini
        result = merge_gemini(result, req.text, await check_gemini_sms(req.text, True))
    if req.cloudflare_consent:
        opinion = await check_cloudflare_message(req.text, req.cloudflare_consent)
        result['details']['cloudflare_workers_ai'] = opinion
        if opinion['attempted']:
            result['details'].setdefault('external_apis_used', []).append('cloudflare_workers_ai')
    if req.user_consent or req.cloudflare_consent:
        scan_progress('external_finished')
    from core.message_analyzer import URLS
    urls = list(dict.fromkeys(match.group().rstrip('.,،؛;!?؟)]}') for match in URLS.finditer(req.text)))[:5]
    return await run_in_threadpool(apply_optional_model, result, req.model_artifact, urls)


@uploads.post('/extract/message')
async def extract_message_endpoint(image: UploadFile = File(...)):
    try:
        content = await image.read(5 * 1024 * 1024 + 1)
        return await run_in_threadpool(extract_screenshot, content)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from None
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error)) from None
    finally:
        await image.close()


# ──────────────────────────────────────────────
# Health check
# ──────────────────────────────────────────────
@app.get("/health")
async def health():
    return {"status": "ok", "engine": "AmanLink v1.0.0", "endpoints": [
        "/scan/link", "/scan/target", "/scan/file", "/scan/sms", "/scan/qr",
        "/scan/domain", "/scan/email", "/scan/breach",
    ]}


# ──────────────────────────────────────────────
# 1. Link / Website Scan
# ──────────────────────────────────────────────
@app.post("/scan/link")
async def scan_link_endpoint(req: LinkRequest, request: Request = None, response: Response = None):
    return await legacy_job('link', req, analyze_link_request, request, response)


async def analyze_link_request(req):
    # Step 1: Local analysis (always)
    result = await run_in_threadpool(_scan_link, req.url)
    scan_progress('local_completed')
    if not result.get("details", {}).get("input_valid", True):
        result["details"].update(user_consent=req.user_consent, external_apis_used=[])
        return result
    indicators = [Indicator.model_validate(item) for item in result["indicators"]]

    # Step 2: External APIs (only with consent)
    provider_checks = []
    if req.user_consent:
        scan_progress('external_started')
        url = result.get("details", {}).get("url", req.url)
        sb_indicators, vt_indicators = await asyncio.gather(check_safe_browsing(url), check_virustotal_url(url))
        for source, findings in [('safe_browsing', sb_indicators), ('virustotal', vt_indicators)]:
            coverage = getattr(findings, 'coverage', {'source': source, 'status': 'unavailable',
                'attempted': False, 'completed': False, 'requested': True})
            provider_checks.append(coverage)
            for item in findings:
                result.setdefault('evidence', []).append({'signal': source + '_reputation', 'source': source,
                    'severity': item.severity.value,
                    'explanation': {'en': item.detail, 'ar': 'نتيجة من مزود السمعة؛ راجع حالة اكتمال الفحص. النتيجة إرشادية ولا تضمن الأمان.'}})
        indicators.extend(sb_indicators)

        indicators.extend(vt_indicators)
        scan_progress('external_finished')

    # Re-aggregate threat level
    threat = aggregate_threat(indicators)
    # Keep local ids/weights/explanations; only appended provider items are serialized.
    local_count = len(result['indicators'])
    result["indicators"] = result['indicators'] + [item.model_dump(mode="json") for item in indicators[local_count:]]
    result["threat_level"] = threat.value
    result["details"]["user_consent"] = req.user_consent
    result['details']['reputation_checks'] = provider_checks
    result['details']['providers_requested'] = ['safe_browsing', 'virustotal'] if req.user_consent else []
    result['details']['external_apis_used'] = [check['source'] for check in provider_checks if check['completed']]

    summaries = {
        ThreatLevel.POTENTIAL_THREAT: "Completed checks returned potential-threat signals. Review the evidence and verify independently.",
        ThreatLevel.USE_CAUTION: "This link has suspicious characteristics — proceed with caution.",
        ThreatLevel.NO_WARNING: "No immediate red flags detected.",
    }
    if req.user_consent:
        result["summary"] = summaries[threat]
        result['summary_ar'] = {
            ThreatLevel.POTENTIAL_THREAT: 'أظهرت الفحوص مؤشرات تهديد محتمل؛ النتيجة إرشادية وليست إثباتًا للتصيّد.',
            ThreatLevel.USE_CAUTION: 'تستدعي بعض الفحوص الحذر أو تعذّر إكمالها؛ راجع الأدلة قبل التصرف.',
            ThreatLevel.NO_WARNING: 'لم تظهر تحذيرات في الفحوص المنفّذة؛ لا يضمن ذلك الأمان.',
        }[threat]
    result['details']['final_verdict_source'] = 'local_rules_and_consented_providers' if req.user_consent else 'local_rules'
    return await run_in_threadpool(apply_optional_model, result, req.model_artifact, [req.url])


# ──────────────────────────────────────────────
# 2. File Scan
# ──────────────────────────────────────────────
@uploads.post("/scan/file")
async def scan_file_endpoint(
    file: UploadFile = File(...),
    user_consent: bool = Form(False),
):
    from core.file_scanner import MAX_FILE_SIZE, scan_stream, apply_reputation
    try:
        size = file.file.seek(0, 2)
        file.file.seek(0)
        if size > MAX_FILE_SIZE:
            raise HTTPException(status_code=413, detail='File exceeds 16 MiB. / يتجاوز الملف 16 ميبيبايت.')
        result = await run_in_threadpool(scan_stream, file.file, file.filename or '', file.content_type)
    finally:
        await file.close()
    if user_consent is True and result['details'].get('sha256'):
        lookup = await check_virustotal_file_hash(result['details']['sha256'], True)
        result = apply_reputation(result, lookup)
    result['details']['user_consent'] = user_consent is True
    return result


@uploads.post('/scan/auto-file')
async def scan_auto_file_endpoint(file: UploadFile = File(...), user_consent: bool = Form(False)):
    from core.universal_probe import probe_stream
    from core.qr_scanner import report_decoded_qr
    try:
        try:
            facts = await run_in_threadpool(probe_stream, file.file, qr_only=True)
        except ValueError:
            raise HTTPException(422, 'Invalid file size / حجم الملف غير صالح') from None
        if facts.get('payloads'):
            result = await run_in_threadpool(report_decoded_qr, facts['decoded_qr'])
            result = await enrich_qr_report(result, user_consent)
        else:
            result = await scan_file_endpoint(file, user_consent)
        result['details']['auto_probe_coverage_limited'] = any(facts.get(key) for key in
            ('coverage_limited', 'structure_mismatch', 'archive_limited'))
        return result
    finally:
        await file.close()


# ──────────────────────────────────────────────
# 3. SMS / Message Scan
# ──────────────────────────────────────────────
@app.post("/scan/sms")
async def scan_sms_endpoint(req: SMSRequest, request: Request = None, response: Response = None):
    return await legacy_job('sms', req, analyze_sms_request, request, response)


async def analyze_sms_request(req):
    result = await run_in_threadpool(_scan_sms, req.message)
    scan_progress('local_completed')
    if req.user_consent:
        scan_progress('external_started')
        from core.message_ai import merge_gemini
        result = merge_gemini(result, req.message, await check_gemini_sms(req.message, True))
        scan_progress('external_finished')
    from core.message_analyzer import URLS
    urls = list(dict.fromkeys(match.group().rstrip('.,،؛;!?؟)]}') for match in URLS.finditer(req.message)))[:5]
    return await run_in_threadpool(apply_optional_model, result, req.model_artifact, urls)


# ──────────────────────────────────────────────
# 4. QR Code Scan
# ──────────────────────────────────────────────
@uploads.post("/scan/qr")
async def scan_qr_endpoint(
    image: UploadFile = File(...),
    user_consent: bool = Form(False),
):
    try:
        image_bytes = await image.read(5 * 1024 * 1024 + 1)
        if len(image_bytes) > 5 * 1024 * 1024:
            raise HTTPException(status_code=413, detail='Image exceeds 5 MiB / تتجاوز الصورة 5 ميبيبايت')
        result = await run_in_threadpool(_scan_qr, image_bytes)
    finally:
        await image.close()
    return await enrich_qr_report(result, user_consent)


async def enrich_qr_report(result, user_consent):
    # Only consented ordinary URL payloads, at most five, reach reputation services.
    if user_consent:
        from core.qr_scanner import check_qr_reputation
        from external.apis import check_safe_browsing as qr_safe_browsing, check_virustotal_url as qr_virustotal
        result = await check_qr_reputation(result, {'safe_browsing': qr_safe_browsing, 'virustotal': qr_virustotal})
    result['details']['user_consent'] = user_consent is True
    return result


# ──────────────────────────────────────────────
# 5. Domain registration scan
# ──────────────────────────────────────────────
@app.post("/scan/domain")
async def scan_domain_endpoint(req: DomainRequest):
    # Submitting the domain form requests the disclosed public registry lookup.
    return await run_in_threadpool(_scan_domain, req.domain)


# ──────────────────────────────────────────────
# 6. Email Header Analysis
# ──────────────────────────────────────────────
@uploads.post("/scan/email")
async def scan_email_endpoint(
    file: UploadFile = File(...),
    dns_consent: bool = Form(False),
):
    try:
        eml_bytes = await file.read(5 * 1024 * 1024 + 1)
    finally:
        await file.close()
    if len(eml_bytes) > 5 * 1024 * 1024: raise HTTPException(status_code=413, detail='Email file exceeds 5 MB.')
    result = await run_in_threadpool(_scan_email, eml_bytes, dns_consent is True)
    return JSONResponse(result, headers={'Cache-Control': 'no-store, private'})


# ──────────────────────────────────────────────
# 7. Data Breach / Leak Check
# ──────────────────────────────────────────────
@app.post("/scan/breach")
async def scan_breach_endpoint(req: BreachRequest):
    from core.breach_scanner import scan_breach
    result = await scan_breach(req.email, req.user_consent)
    return JSONResponse(result, headers={'Cache-Control': 'no-store, private'})


# ──────────────────────────────────────────────
# Run
# ──────────────────────────────────────────────
@app.exception_handler(RequestValidationError)
async def safe_validation(request, error):
    return JSONResponse({'detail':'Invalid input or length / مدخلات أو طول غير صالح'},status_code=422,headers={'Cache-Control':'no-store'})


async def resolve_local_job(payload):
    if payload.kind == 'target':
        return await analyze_target_request(TargetRequest(target=payload.value, dns_consent=payload.dns_consent,
            http_consent=payload.http_consent, reputation_consent=payload.reputation_consent)), 'target'
    if payload.kind == 'text':
        return await analyze_auto_text(payload.value, payload.user_consent)
    return await analyze_message_request(MessageRequest(text=payload.value, source=payload.source,
        user_consent=payload.user_consent)), 'message'


async def analyze_auto_text(value, consent):
    from core.universal_probe import text_facts
    value = value.strip()
    try:
        route = (await run_in_threadpool(text_facts, value))['route']
    except ValueError:
        raise HTTPException(422, 'Invalid input / مدخل غير صالح') from None
    scan_progress('type_detected')
    if route == 'ambiguous' or (route == 'link' and len(value) > 2000):
        raise HTTPException(422, 'Choose a specific scan tool / اختر أداة فحص محددة')
    if route == 'target':
        return await analyze_target_request(TargetRequest(target=value), url_reputation_consent=consent), 'target'
    if route == 'link':
        return await analyze_link_request(LinkRequest(url=value)), 'link'
    return await analyze_message_request(MessageRequest(text=value, user_consent=consent)), 'message'


protect_transport_logs()
app.include_router(uploads)
app.include_router(job_routes(resolve_local_job))
app.add_middleware(RequestSecurity,secret=lambda:settings.engine_api_secret)

if __name__ == "__main__":
    import uvicorn
    if not private_peer(settings.engine_host):
        raise SystemExit('Engine must bind to a loopback or explicitly private interface.')
    uvicorn.run(
        "main:app",
        host=settings.engine_host,
        port=settings.engine_port,
        reload=False, access_log=False, proxy_headers=False,
    )
