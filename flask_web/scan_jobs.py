"""Same-origin Flask bridge for private engine jobs."""
import hmac
import re
from urllib.parse import urlsplit

import httpx
from flask import Response, current_app, jsonify, redirect, request, session, url_for


JOB_ID = re.compile(r'^[a-f0-9]{32}$')
MESSAGES = {
    'csrf': ('Reload the form and try again.', 'أعد تحميل النموذج وحاول مجدداً.'),
    'invalid': ('Enter a supported link or message.', 'أدخل رابطاً أو رسالة مدعومة.'),
    'missing': ('This scan has expired or is unavailable to this session.', 'انتهت صلاحية الفحص أو أنه غير متاح لهذه الجلسة.'),
    'busy': ('Scan capacity is busy. Try again shortly.', 'سعة الفحص مشغولة. حاول بعد قليل.'),
    'unavailable': ('The live scan service is unavailable.', 'خدمة الفحص المباشر غير متاحة.'),
}


def scan_owner():
    # The signed session already has a random CSRF token from the form GET.
    # Deriving from it keeps two simultaneous first submissions in one scope.
    nonce = session['csrf']
    key = current_app.secret_key
    if isinstance(key, str):
        key = key.encode('utf-8')
    return hmac.digest(key, f'flask-scan-job:v1:{nonce}'.encode('ascii'), 'sha256').hex()


def register_scan_jobs(app, csrf_valid, headers, render_report):
    def error(code, status):
        index = 1 if session.get('locale', 'ar') == 'ar' else 0
        return jsonify(error=code, message=MESSAGES[code][index]), status

    def send(method, suffix='', payload=None, after=None, report_job=None, preview_job=None, open_link=False,
             inspect_frame=False):
        def failure(code, status):
            if open_link and request.is_json:
                return error(code, status)
            if report_job is not None or preview_job is not None:
                return render_report(None, None, status)
            return error(code, status)

        secret = app.config['ENGINE_API_SECRET']
        if not secret or secret == 'changeme-amanlink-secret':
            return failure('unavailable', 503)
        endpoint = app.config['ENGINE_URL'].rstrip('/') + '/internal/jobs/v1' + suffix
        try:
            with httpx.Client(timeout=8, trust_env=False) as client:
                request_headers = headers(secret) if not suffix else {
                    'X-Engine-Secret': secret, 'X-AmanLink-Owner': scan_owner(),
                }
                reply = client.request(method, endpoint, headers=request_headers, json=payload,
                                       params={'after': after} if after is not None else None)
                if reply.status_code in (404, 409, 422, 429):
                    code = {404: 'missing', 409: 'busy', 422: 'invalid', 429: 'busy'}[reply.status_code]
                    return failure(code, reply.status_code)
                reply.raise_for_status()
                if preview_job is not None:
                    if reply.status_code != 204:
                        return failure('unavailable', 503)
                    return redirect(url_for('live_scan_report', job_id=preview_job), code=303)
                job = reply.json()
                if open_link:
                    destination = job.get('url') if isinstance(job, dict) else None
                    if not isinstance(destination, str) or '\\' in destination or any(
                        char.isspace() or not char.isprintable() for char in destination
                    ):
                        return failure('unavailable', 503)
                    parts = urlsplit(destination)
                    if parts.scheme not in ('https', 'http') or not parts.hostname or parts.username is not None:
                        return failure('unavailable', 503)
                    if inspect_frame:
                        frame = job.get('frame')
                        if not isinstance(frame, dict):
                            return failure('unavailable', 503)
                        return jsonify(url=destination, frame=frame, excerpt=job.get('excerpt'))
                    if request.is_json:
                        return jsonify(url=destination)
                    return Response(status=303, headers={'Location': destination})
                if report_job is not None:
                    if not isinstance(job, dict) or job.get('kind') not in ('target', 'link', 'message') or not isinstance(job.get('result'), dict):
                        return failure('unavailable', 503)
                    preview_action = (url_for('start_online_preview', job_id=report_job)
                                      if job.get('online_preview_available') is True else None)
                    return render_report(job['kind'], job['result'], 200, source=job.get('source'),
                                         preview_action=preview_action, online_preview=job.get('online_preview'),
                                         job_id=report_job)
                if not isinstance(job, dict) or not JOB_ID.fullmatch(job.get('id', '')):
                    return failure('unavailable', 503)
                return jsonify(job), reply.status_code
        except (httpx.HTTPError, ValueError, TypeError):
            return failure('unavailable', 503)

    @app.post('/scan/jobs')
    def begin_live_scan():
        if not request.is_json or not csrf_valid():
            return error('csrf', 403)
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return error('invalid', 422)
        return send('POST', payload=data)

    @app.get('/scan/jobs/<job_id>')
    def live_scan_events(job_id):
        if not JOB_ID.fullmatch(job_id) or not session.get('csrf'):
            return error('missing', 404)
        after = request.args.get('after', '0')
        if not re.fullmatch(r'[0-9]{1,3}', after) or int(after) > 128:
            return error('invalid', 422)
        return send('GET', '/' + job_id, after=int(after))

    @app.get('/scan/jobs/<job_id>/report')
    def live_scan_report(job_id):
        if not JOB_ID.fullmatch(job_id) or not session.get('csrf'):
            return render_report(None, None, 404)
        return send('GET', '/' + job_id + '/report', report_job=job_id)

    @app.post('/scan/jobs/<job_id>/online-preview')
    def start_online_preview(job_id):
        if not JOB_ID.fullmatch(job_id) or not session.get('csrf'):
            return render_report(None, None, 404)
        if not csrf_valid():
            return render_report(None, None, 403)
        return send('POST', '/' + job_id + '/online-preview', preview_job=job_id)

    @app.post('/scan/jobs/<job_id>/open-link')
    def open_report_link(job_id):
        if not JOB_ID.fullmatch(job_id) or not session.get('csrf'):
            if request.is_json:
                return error('missing', 404)
            return render_report(None, None, 404)
        if not csrf_valid():
            if request.is_json:
                return error('csrf', 403)
            return render_report(None, None, 403)
        data = request.get_json(silent=True) if request.is_json else None
        inspect_frame = isinstance(data, dict) and data.get('inspect_frame') is True
        action = '/browser-view' if inspect_frame else '/open-link'
        return send('POST', '/' + job_id + action, report_job=job_id, open_link=True, inspect_frame=inspect_frame)

    @app.post('/scan/jobs/<job_id>/cancel')
    def cancel_live_scan(job_id):
        if not request.is_json or not csrf_valid():
            return error('csrf', 403)
        if not JOB_ID.fullmatch(job_id):
            return error('missing', 404)
        return send('POST', '/' + job_id + '/cancel')
