"""Small Flask web entry point for the incremental AmanLink migration."""
import hmac
import io
import json
import os
import secrets
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx
from flask import Flask, abort, jsonify, redirect, render_template, request, send_file, session, url_for
from flask.sessions import SecureCookieSessionInterface
from engine.config import get_settings
from engine.core.resource_limits import ERRORS as RESOURCE_ERRORS
from .public_pages import PUBLIC, TOOL_DETAILS, document
from .google_login import auth
from .engine_reference import official_entities_header
from .account_store import AccountStore
from .account_routes import accounts, current_user, engine_headers, scan_receipt
from .scan_form_copy import SCAN_FORM_COPY
from .target_copy import TARGET_COPY
from .target_report import report_view
from .scan_report import build_scan_report, report_labels
from .simple_report import build_simple_report, simple_api_payload
from .scan_jobs import register_scan_jobs, scan_owner
from .browser_demo import direct_loopback
from .browser_presentation import register_browser_preview
from werkzeug.utils import secure_filename
from werkzeug.exceptions import RequestEntityTooLarge


COPY = {
    "en": {"title": "AmanLink",
           "unavailable": "The scanning service is unavailable. No verdict was produced.",
           "csrf": "The form expired. Reload and try again.",
           "guidance": "Guidance from completed checks, not a guarantee of safety.",
           "incomplete": "Evidence details are incomplete and cannot be displayed as verified bilingual evidence."},
    "ar": {"title": "أمان لينك",
           "unavailable": "خدمة الفحص غير متاحة. لم تصدر نتيجة.",
           "csrf": "انتهت صلاحية النموذج. أعد تحميل الصفحة وحاول مجددًا.",
           "guidance": "إرشاد مبني على الفحوص المكتملة، وليس ضمانًا للأمان.",
           "incomplete": "تفاصيل الأدلة غير مكتملة ولا يمكن عرضها كأدلة موثقة باللغتين."},
}
VERDICTS = {
    "potential_threat": {"en": "Potential threat", "ar": "تهديد محتمل"},
    "use_caution": {"en": "Needs verification", "ar": "بحاجة للتحقّق"},
    "no_warning": {"en": "No warning from completed checks", "ar": "لا تحذير من الفحوص المكتملة"},
}
CHECK_STATES = {
    "available": {"en": "available", "ar": "متاح"},
    "completed": {"en": "completed", "ar": "مكتمل"},
    "unavailable": {"en": "unavailable", "ar": "غير متاح"},
    "inconclusive": {"en": "inconclusive", "ar": "غير حاسم"},
    "not_requested": {"en": "not requested", "ar": "لم يُطلب"},
    "error": {"en": "error", "ar": "خطأ"},
    "reported": {"en": "result received", "ar": "تم استلام نتيجة"},
    "pending": {"en": "pending, no result yet", "ar": "قيد المعالجة، لا نتيجة بعد"},
    "not_configured": {"en": "unavailable in this setup", "ar": "غير متاح في إعدادات الموقع"},
    "not_run": {"en": "did not run", "ar": "لم يُنفّذ"},
    "not_found": {"en": "no matching record returned", "ar": "لم يُرجع المزود سجلًا مطابقًا"},
    "found": {"en": "a matching record was returned", "ar": "أُعيد سجل مطابق"},
    "present": {"en": "record found", "ar": "وُجد سجل"},
    "absent": {"en": "no record observed", "ar": "لم يُرصد سجل"},
    "invalid": {"en": "invalid or unusable response", "ar": "استجابة غير صالحة أو غير قابلة للاستخدام"},
    "not_applicable": {"en": "not applicable", "ar": "لا ينطبق"},
    "not_supported": {"en": "not supported", "ar": "غير مدعوم"},
    "partial": {"en": "partial coverage", "ar": "تغطية جزئية"},
    "complete": {"en": "chain observed", "ar": "تم رصد المسار"},
}
STUDIO = {locale: json.loads((Path(__file__).parent / f"studio.{locale}.json").read_text(encoding="utf-8"))
          for locale in ("ar", "en")}
LEGAL_TITLES = {locale: json.loads((Path(__file__).parent / f"legal_titles.{locale}.json").read_text(encoding="utf-8"))
                for locale in ("ar", "en")}
ICONS = {"auto": "spark", "link": "link", "message": "message", "file": "file", "qr": "qr",
         "email": "mail", "image": "image"}
SCAN_TOOLS = {"message": ("/scan/message", "text"), "file": ("/scan/file", "file"),
              "qr": ("/scan/qr", "image"), "email": ("/scan/email", "file"),
              "auto": ("/scan/auto-text", "text"),
              "image": ("/extract/image-inspect", "image")}
FILE_TOOLS = {"file", "qr", "email", "image"}
TOOL_COPY = {
    "en": {"value": "Content to check", "submit": "Run check", "external": "I allow this check to send the content to an external provider.",
           "one_input": "Enter a link or message, or choose a file. Use one input per scan.",
           "invalid": "Provide valid content within the supported size.", "consent_required": "This check needs your explicit external lookup permission.",
           "ambiguous": "The input type is ambiguous. Choose a specific tool to check it."},
    "ar": {"value": "المحتوى المراد فحصه", "submit": "ابدأ الفحص", "external": "أسمح لهذا الفحص بإرسال المحتوى إلى مزوّد خارجي.",
           "one_input": "أدخل رابطًا أو رسالة، أو اختر ملفًا. استخدم مدخلًا واحدًا لكل فحص.",
           "invalid": "أدخل محتوى صالحًا ضمن الحجم المسموح.", "consent_required": "يتطلب هذا الفحص موافقتك الصريحة على البحث الخارجي.",
           "ambiguous": "نوع المحتوى غير واضح. اختر أداة فحص محددة."},
}

class LocalOrSecureSession(SecureCookieSessionInterface):
    def get_cookie_secure(self, app):
        return request.host.split(":", 1)[0] not in {"127.0.0.1", "localhost"}


def react_context(locale, csrf):
    """Public, presentation-only React contract; no account or scan data."""
    copy = STUDIO[locale]
    tools = [dict(id=key, url="/scan/link" if key == "link" else f"/tools/{key}",
                  icon=icon, **copy["tools"][key]) for key, icon in ICONS.items()]
    footer_names = ["privacy", "terms", "how-we-judge", "faq", "accessibility", "report-fraud", "about-the-project", "contact"]
    user = current_user()
    account_links = [("profile", "/profile"), ("cases", "/profile/history"), ("settings", "/account/settings")]
    if user and user["is_admin"]:
        account_links.append(("admin", "/admin"))
    return {"visual": {"key": "home", "group": "home"}, "locale": locale, "csrf": csrf,
            "copy": copy, "translations": {lang: {"copy": STUDIO[lang], "legalTitles": [LEGAL_TITLES[lang][name] for name in footer_names]}
                                            for lang in STUDIO}, "notifications": None,
            "home": "/", "workspace": "/tools", "comprehensive": "/tools/auto", "tools": tools,
            "login": "/login", "language": "/language", "logout": "/auth/logout",
            "tester": False, "access": {},
            "user": {"name": user["name"]} if user else None, "expert": bool(user and user["experience"] == "expert"),
            "nav": [{"label": copy["nav"][key], "url": path, "pinned": key == "directory"} for key, path in
                    [("tools", "/tools"), ("directory", "/tools/directory"),
                     ("learn", "/tools/learn"), ("about", "/tools/about")]],
            "account": [{"key": key, "label": copy["nav"][key], "url": path} for key, path in account_links] if user else [],
            "footer": [{"label": LEGAL_TITLES[locale][name], "url": "/tools/" + name}
                                     for name in footer_names],
            "year": datetime.now(ZoneInfo("Asia/Amman")).year}


def valid_verdict(result):
    return (isinstance(result, dict) and result.get("threat_level") in VERDICTS
            and isinstance(result.get("evidence"), list)
            and all(isinstance(item, dict) for item in result["evidence"])
            and isinstance(result.get("details", {}), dict))


def create_app(config=None):
    from .upload_privacy import MemoryUploadRequest, body_limit

    app = Flask(__name__, template_folder="templates", static_folder="static", static_url_path="")
    app.request_class = MemoryUploadRequest
    app.session_interface = LocalOrSecureSession()
    app.config.update(SECRET_KEY=os.environ.get("FLASK_SECRET_KEY"),
                      ENGINE_API_SECRET=os.environ.get("ENGINE_API_SECRET") or get_settings().engine_api_secret,
                      ENGINE_URL=os.environ.get("ENGINE_URL", "http://127.0.0.1:8000"),
                      ADMIN_EMAIL=os.environ.get("ADMIN_EMAIL", ""),
                      MAX_CONTENT_LENGTH=101 * 1024 * 1024,
                      SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                      PRESENTATION_ORIGIN=os.environ.get('AMANLINK_PRESENTATION_ORIGIN'),
                      PRESENTATION_UNTIL=os.environ.get('AMANLINK_PRESENTATION_UNTIL'))
    for setting in ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "GOOGLE_REDIRECT_URI"):
        app.config[setting] = os.environ.get(setting)
    app.register_blueprint(auth)
    app.register_blueprint(accounts)
    if config:
        app.config.update(config)
    if not app.config["SECRET_KEY"]:
        # Stateless site: a restart invalidates only the CSRF/language cookie.
        app.config["SECRET_KEY"] = secrets.token_bytes(32)
    if app.config.get("TESTING") and not app.config.get("ACCOUNT_DATABASE"):
        from tempfile import TemporaryDirectory
        app.extensions["account_test_directory"] = TemporaryDirectory()
        app.config["ACCOUNT_DATABASE"] = str(Path(app.extensions["account_test_directory"].name) / "test.sqlite")
    account_store = AccountStore(app.config.get("ACCOUNT_DATABASE", Path(__file__).resolve().parents[1] / ".run/flask.sqlite"),
                                 app.config["SECRET_KEY"])
    app.extensions["accounts"] = account_store
    account_store.seed_directory(json.loads((Path(__file__).parent / "data/directory_snapshot.json").read_text(encoding="utf-8")))
    def scan_headers(secret, *, job=False):
        headers = dict(engine_headers(secret), **{"X-Official-Entities": official_entities_header(account_store.directory())})
        if job:
            headers['X-AmanLink-Owner'] = scan_owner()
        return headers

    def is_expert_user():
        user = current_user()
        return bool(user and user["experience"] == "expert")

    def resolve_view_mode(explicit=None):
        requested = explicit if explicit is not None else request.args.get("view")
        if requested is None and request.method == "POST" and not request.is_json:
            requested = request.form.get("view")
        if requested == "expert":
            return "expert"
        return "simple"

    def forbidden_view_response(locale, as_json=False):
        msg = ("Expert technical report requires an authorized expert account."
               if locale == "en"
               else "التقرير التقني للخبراء متاح فقط للحسابات المصرّح لها.")
        if as_json:
            return jsonify({"error": "forbidden", "message": msg}), 403
        return render_template("account_notice.html", locale=locale, message=msg), 403

    def page(result=None, error=None, status=200, tool_path_override=None, job_id=None):
        locale = session.get("locale", "ar")
        token = session.setdefault("csrf", secrets.token_urlsafe(32))
        screen = {"/": "home", "/tools": "catalog"}.get(request.path) if not result and not error else None
        tool_name = request.path.removeprefix("/tools/").split("/", 1)[0]
        tool_path = {"qr-decoded": "/tools/qr", "auto-file": "/tools/auto"}.get(
            tool_name, f"/tools/{tool_name}" if tool_name in SCAN_TOOLS else None)
        back_url = tool_path_override or tool_path
        simple_report = None
        simple_toggle_url = None
        report = None
        if result:
            mode = resolve_view_mode()
            if mode is None:
                return forbidden_view_response(locale)
            report = build_scan_report(result, locale, CHECK_STATES)
            if mode == "simple":
                expert_url = url_for("live_scan_report", job_id=job_id, view="expert") if job_id else None
                simple_report = build_simple_report(
                    result, locale, tool_path=back_url or "/tools/auto",
                    is_expert=True, expert_url=expert_url,
                    expert_inline=not expert_url,
                )
            elif job_id:
                simple_toggle_url = url_for("live_scan_report", job_id=job_id, view="simple")
        return render_template("index.html", locale=locale, copy=COPY[locale], token=token,
                               result=result, error=error, verdicts=VERDICTS, scan_labels=report_labels(locale),
                               report=report, simple_report=simple_report,
                               simple_toggle_url=simple_toggle_url, expert_template="scan",
                               screen=screen, context=react_context(locale, token) if screen else None,
                               tool_path=back_url,
                               save_receipt=scan_receipt(result) if result else None), status

    def failed_engine_response(error, locale):
        response = error.response
        if response.status_code in {413, 422}:
            return page(error=TOOL_COPY[locale]["invalid"], status=422)
        if response.status_code == 503:
            try:
                detail = response.json().get("detail")
                code = detail.get("code") if isinstance(detail, dict) else None
                if isinstance(code, str) and code.startswith("resource_"):
                    label = RESOURCE_ERRORS.get(code.removeprefix("resource_"))
                    if label:
                        return page(error=label[0 if locale == "en" else 1], status=503)
            except (ValueError, AttributeError):
                pass
        return page(error=COPY[locale]["unavailable"], status=503)

    @app.context_processor
    def page_navigation():
        locale = session.get("locale", "ar")
        path = request.path
        if path == "/tools/image/scrub":
            path = "/tools/image"
        token = session.setdefault("csrf", secrets.token_urlsafe(32))
        return_path = path if request.url_rule and "GET" in app.url_map.bind("").allowed_methods(path) else "/tools"
        context = react_context(locale, token)
        context["nativeLanguageReturn"] = return_path if path not in ("/", "/tools") else None
        if path not in ("/", "/tools"):
            context["visual"] = {"key": "tool", "group": "checks"}
        try:
            version = (Path(app.static_folder) / "build/amanlink.js").stat().st_mtime_ns
        except FileNotFoundError:
            # Vite clears the output directory briefly during a rebuild; keep Flask pages and forms available.
            version = 0
        actions = {"account.updated": ("Account updated", "تحديث حساب"), "provider.updated": ("Integration updated", "تحديث تكامل"),
                   "directory.updated": ("Directory updated", "تحديث الدليل"), "directory.deleted": ("Directory listing removed", "حذف جهة من الدليل"),
                   "content.updated": ("Public content updated", "تحديث محتوى عام")}
        return {"nav_copy": STUDIO[locale]["nav"], "nav_token": token, "nav_return": return_path,
                "account_verdicts": VERDICTS, "admin_actions": {key: value[0 if locale == "en" else 1] for key, value in actions.items()},
                "history_titles": {**{key: info["title"] for key, info in STUDIO[locale]["tools"].items()},
                                   "redirects": "Redirect observation" if locale == "en" else "رصد إعادة التوجيه"},
                "studio_context": context, "public_copy": PUBLIC[locale], "tool_details": TOOL_DETAILS[locale],
                "asset_version": version}

    def csrf_valid():
        supplied = request.headers.get("X-CSRF-TOKEN") if request.is_json else request.form.get("csrf", "")
        return hmac.compare_digest(str(session.get("csrf", "")).encode(), str(supplied).encode()) and bool(session.get("csrf"))

    def target_page(result=None, error=None, status=200, comprehensive=False, preview_action=None,
                    online_preview=None, job_id=None):
        locale = session.get("locale", "ar")
        labels = TARGET_COPY[locale]
        receipt = None
        view = None
        simple_report = None
        simple_toggle_url = None
        if result:
            mode = resolve_view_mode()
            if mode is None:
                return forbidden_view_response(locale)
            view = report_view(result, locale)
            if result["input_type"] in {"url", "domain"}:
                analysis = view["assessment"]
                receipt = scan_receipt({"scan_type": "link", "threat_level": analysis.get("verdict"),
                                        "details": {"verdict_available": analysis.get("verdict") in VERDICTS},
                                        "evidence": analysis.get("evidence", [])})
            if mode == "simple":
                expert_url = url_for("live_scan_report", job_id=job_id, view="expert") if job_id else None
                simple_report = build_simple_report(
                    result, locale, tool_path="/tools/auto" if comprehensive else "/scan/link",
                    is_expert=True, expert_url=expert_url,
                    expert_inline=not expert_url,
                )
            elif job_id:
                simple_toggle_url = url_for("live_scan_report", job_id=job_id, view="simple")
        return render_template("target.html", locale=locale, labels=labels, result=result, scan_form=SCAN_FORM_COPY[locale],
                               error=labels[error] if error else None, states=CHECK_STATES, verdicts=VERDICTS,
                               save_receipt=receipt, report_view=view, simple_report=simple_report,
                               simple_toggle_url=simple_toggle_url, expert_template="target",
                               comprehensive=comprehensive, preview_action=preview_action,
                               online_preview=online_preview), status

    def live_report(kind, result, status, source=None, preview_action=None, online_preview=None, job_id=None):
        locale = session.get("locale", "ar")
        if result is None:
            messages = {
                403: {"en": "Reload the report and try again.",
                      "ar": "أعد تحميل التقرير وحاول مجددًا."},
                404: {"en": "This detailed report has expired or is unavailable to this session.",
                      "ar": "انتهت صلاحية التقرير التفصيلي أو أنه غير متاح لهذه الجلسة."},
                409: {"en": "The online preview is already running. Return to the report in a moment.",
                      "ar": "المعاينة من الإنترنت قيد التشغيل. ارجع إلى التقرير بعد قليل."},
                503: {"en": "The detailed report service is unavailable.",
                      "ar": "خدمة التقرير التفصيلي غير متاحة حاليًا."},
            }
            return page(error=messages.get(status, messages[503])[locale], status=status,
                        tool_path_override="/scan/link")
        if kind == "target":
            return target_page(result, comprehensive=source == 'text', preview_action=preview_action,
                               online_preview=online_preview, job_id=job_id)
        if source == 'text':
            return page(result=result, tool_path_override="/tools/auto", job_id=job_id)
        return page(result=result, tool_path_override="/tools/message" if kind == "message" else "/tools/auto",
                    job_id=job_id)

    register_scan_jobs(app, csrf_valid, lambda secret: scan_headers(secret, job=True), live_report)
    browser_demo = register_browser_preview(app, csrf_valid)

    @app.route('/scan/link/browser-demo', methods=['GET', 'POST'])
    def local_browser_demo():
        if not direct_loopback(request):
            abort(404)
        if request.method == 'POST':
            if (request.headers.get('Origin') != request.host_url.rstrip('/') or not request.is_json
                    or not csrf_valid()):
                abort(403)
            state = browser_demo.start()
        else:
            state = browser_demo.status()
        return jsonify(state=state), 200 if state in ('starting', 'ready') else 503

    @app.get("/")
    def home():
        return page()

    @app.get("/tools")
    def catalog():
        return page()

    @app.get("/browser-demo")
    @app.get("/tools/target")
    @app.get("/tools/link")
    def previous_analyzer_url():
        return redirect("/scan/link", code=308)

    @app.post("/tools/target")
    @app.route("/scan/link", methods=["GET", "POST"])
    def target_analyzer():
        locale = session.get("locale", "ar")
        labels = TARGET_COPY[locale]
        wants_json = request.is_json or (request.accept_mimetypes.best_match(
            ("text/html", "application/json")) == "application/json")

        def show(result=None, error=None, status=200, view_mode=None):
            if wants_json and request.method == "POST":
                if error is not None:
                    return jsonify({"error": error, "message": labels[error]}), status
                if view_mode == "expert":
                    return jsonify(result), status
                return jsonify(simple_api_payload(result, locale)), status
            return target_page(result, error, status)

        if request.method != "POST":
            return show()
        request.max_content_length = 32 * 1024
        try:
            if not csrf_valid():
                return show(error="csrf", status=403)
            fields = request.get_json(silent=True) if request.is_json else request.form
        except RequestEntityTooLarge:
            return show(error="invalid", status=413)
        if not hasattr(fields, "get"):
            return show(error="invalid", status=422)
        explicit_view = fields.get("view") if hasattr(fields, "get") else None
        resolved_mode = resolve_view_mode(explicit_view)
        if resolved_mode is None:
            return forbidden_view_response(locale, as_json=wants_json)
        legacy_form = not request.is_json and "target" not in fields
        value = fields.get("url" if legacy_form else "target")
        if not isinstance(value, str) or not 1 <= len(value.strip()) <= 2000:
            return show(error="invalid", status=422)
        value = value.strip()
        if "://" in value and not value.lower().startswith(("http://", "https://")):
            return show(error="invalid", status=422)
        secret = app.config["ENGINE_API_SECRET"]
        if not secret or secret == "changeme-amanlink-secret":
            return show(error="unavailable", status=503)
        combined_external = not request.is_json and not legacy_form and fields.get("external_checks") == "yes"
        payload = {"target": value}
        for key in ("dns_consent", "http_consent", "reputation_consent"):
            explicit = fields.get(key) is True if request.is_json else fields.get(key) == "yes"
            payload[key] = combined_external or explicit
        try:
            with httpx.Client(timeout=45, trust_env=False) as client:
                response = client.post(app.config["ENGINE_URL"].rstrip("/") + "/scan/target",
                                       headers=scan_headers(secret, job=True), json=payload)
                if response.status_code in (413, 422):
                    return show(error="invalid", status=response.status_code)
                if response.status_code == 429:
                    return show(error="busy", status=429)
                response.raise_for_status()
                result = response.json()
            if (result.get("input_type") not in labels["input_types"] or
                    any(not isinstance(result.get(key), dict) for key in ("target", "redirect_chain", "url_analysis", "domain_info", "ip_info"))):
                raise ValueError("Invalid target report")
        except (httpx.HTTPError, ValueError, TypeError, AttributeError):
            return show(error="unavailable", status=503)
        return show(result=result, view_mode=resolved_mode)

    @app.get("/service-worker.js")
    def legacy_worker():
        return app.send_static_file("service-worker.js")

    @app.get("/scan")
    def legacy_scan_catalog():
        return redirect("/tools")

    @app.get("/message")
    def legacy_message():
        return redirect("/tools/message")

    @app.get("/scan/<kind>")
    def legacy_scan_tool(kind):
        target = {"sms": "message", "auto": "auto"}.get(kind, kind)
        if target not in SCAN_TOOLS:
            abort(404)
        return redirect(f"/tools/{target}")

    @app.get("/privacy/image")
    def legacy_image():
        return redirect("/tools/image")

    @app.get("/safety/learn")
    def legacy_learning():
        return redirect("/tools/learn")

    @app.get("/<name>")
    def legacy_public_page(name):
        target = "about-the-project" if name == "about" else name
        if target not in PUBLIC["ar"]["legal"] and target != "directory":
            # Keep top-level static assets available through Flask's static route.
            if name in {"favicon.svg", "manifest.webmanifest"}:
                return app.send_static_file(name)
            abort(404)
        return redirect(f"/tools/{target}")

    @app.get("/tools/auto-file")
    def auto_file_form():
        return redirect("/tools/auto", code=303)

    @app.post("/tools/auto-file")
    def auto_file_scan():
        locale = session.get("locale", "ar")
        if not csrf_valid():
            return page(error=COPY[locale]["csrf"], status=403)
        if request.form.get("value", "").strip():
            return page(error=TOOL_COPY[locale]["one_input"], status=422)
        upload = request.files.get("file")
        if not upload or request.content_length is None or request.content_length > 16 * 1024 * 1024 + 4096:
            return page(error=TOOL_COPY[locale]["invalid"], status=422)
        content = upload.read(16 * 1024 * 1024 + 1)
        if not content or len(content) > 16 * 1024 * 1024:
            return page(error=TOOL_COPY[locale]["invalid"], status=422)
        secret = app.config["ENGINE_API_SECRET"]
        if not secret or secret == "changeme-amanlink-secret":
            return page(error=COPY[locale]["unavailable"], status=503)
        consent = request.form.get("external_consent") == "yes"
        filename = secure_filename(upload.filename or "")[:255] or "upload.bin"
        mime = upload.mimetype or "application/octet-stream"
        try:
            with httpx.Client(timeout=60, trust_env=False) as client:
                endpoint = app.config["ENGINE_URL"].rstrip("/")
                headers = scan_headers(secret)
                response = client.post(endpoint + "/scan/auto-file", headers=headers,
                                       data={"user_consent": str(consent).lower()},
                                       files={"file": (filename, content, mime)})
                response.raise_for_status()
                result = response.json()
            if not valid_verdict(result):
                raise ValueError("invalid verdict")
        except httpx.HTTPStatusError as error:
            return failed_engine_response(error, locale)
        except (httpx.HTTPError, ValueError, TypeError, AttributeError):
            return page(error=COPY[locale]["unavailable"], status=503)
        return page(result=result)

    @app.get("/tools/<path:name>")
    def tool_form(name):
        if name in {"learn", "awareness"}:
            from .awareness import VIDEOS
            return render_template("awareness.html", locale=session.get("locale", "ar"), videos=VIDEOS)
        legal_name = "about-the-project" if name == "about" else name
        if legal_name in PUBLIC["ar"]["legal"]:
            locale = session.get("locale", "ar")
            title, sections = document(legal_name, locale)
            custom = account_store.content(legal_name, locale)
            if custom:
                sections = [(item["title"], item["body"]) for item in custom]
            return render_template("legal.html", locale=locale, title=title, sections=sections,
                                   legal_name=legal_name)
        if name not in ICONS and name not in {"directory", "privacy", "terms", "how-we-judge", "faq", "accessibility", "report-fraud", "about-the-project", "contact", "about"}:
            abort(404)
        if name in SCAN_TOOLS:
            locale = session.get("locale", "ar")
            token = session.setdefault("csrf", secrets.token_urlsafe(32))
            scan_form = SCAN_FORM_COPY[locale]
            if name == "qr":
                return render_template("qr.html", locale=locale, token=token, scan_form=scan_form)
            if name == "auto":
                return render_template("comprehensive.html", locale=locale, token=token, scan_form=scan_form)
            return render_template("tool.html", locale=locale, token=token, name=name,
                                   title=STUDIO[locale]["tools"][name]["title"],
                                   description=STUDIO[locale]["tools"][name]["description"],
                                   copy=TOOL_COPY[locale], file_input=name in FILE_TOOLS, scan_form=scan_form)
        if name == "directory":
            locale = session.get("locale", "ar")
            snapshot = account_store.directory()
            filters = {"q": request.args.get("q", "").strip()[:100],
                       "type": request.args.get("type", ""), "country": request.args.get("country", "")}
            entities = snapshot["entities"]
            types = sorted({entity["type"] for entity in entities})
            countries = sorted({entity["country"] for entity in entities})
            chosen = [entity for entity in entities if
                      (not filters["type"] or entity["type"] == filters["type"])
                      and (not filters["country"] or entity["country"] == filters["country"])
                      and any(filters["q"].casefold() in entity[f"name_{lang}"].casefold() for lang in ("ar", "en"))]
            return render_template("directory.html", locale=locale, entities=chosen, filters=filters,
                                   types=types, countries=countries)
        return page(error=COPY[session.get("locale", "ar")]["unavailable"], status=503)

    @app.post("/tools/<name>")
    def scan_tool(name):
        if name not in SCAN_TOOLS and name != "qr-decoded":
            abort(404)
        if name == "image":
            return image_privacy(scrub=False)
        locale = session.get("locale", "ar")
        if not csrf_valid():
            return page(error=COPY[locale]["csrf"], status=403)
        if name == "auto" and request.files.get("file") and request.files["file"].filename:
            return auto_file_scan()
        if name in FILE_TOOLS:
            upload = request.files.get("file")
            limit = 16 * 1024 * 1024 if name == "file" else 5 * 1024 * 1024
            if not upload or request.content_length is None or request.content_length > limit + 4096:
                return page(error=TOOL_COPY[locale]["invalid"], status=422)
            content = upload.read(limit + 1)
            if not content or len(content) > limit:
                return page(error=TOOL_COPY[locale]["invalid"], status=422)
            upload_name = secure_filename(upload.filename or "")[:255] or "upload.bin"
            upload_mime = upload.mimetype or "application/octet-stream"
        else:
            content = request.form.get("value", "")
            if not content.strip() or len(content) > 10000:
                return page(error=TOOL_COPY[locale]["invalid"], status=422)
        consent = request.form.get("external_consent") == "yes"
        secret = app.config["ENGINE_API_SECRET"]
        if not secret or secret == "changeme-amanlink-secret":
            return page(error=COPY[locale]["unavailable"], status=503)
        if name == "qr-decoded":
            if len(content) > 8192:
                return page(error=TOOL_COPY[locale]["invalid"], status=422)
            path, payload = "/scan/qr-payload", {"payload": content}
        else:
            path, field = SCAN_TOOLS[name]
            payload = {field: content, "user_consent": consent}
        if name == "message":
            source = request.form.get("source", "other")
            if source not in {"whatsapp", "sms", "messenger", "other"}:
                return page(error=TOOL_COPY[locale]["invalid"], status=422)
            payload["source"] = source
        try:
            with httpx.Client(timeout=30, trust_env=False) as client:
                endpoint = app.config["ENGINE_URL"].rstrip("/")
                headers = scan_headers(secret, job=name == 'message')
                if name in FILE_TOOLS:
                    form = {'dns_consent': str(consent).lower()} if name == 'email' else {'user_consent': str(consent).lower()}
                    response = client.post(endpoint + path,
                                           headers=headers, data=form,
                                           files={field: (upload_name, content, upload_mime)})
                else:
                    response = client.post(endpoint + path, headers=headers, json=payload)
                if name == "auto" and response.status_code == 422:
                    return page(error=TOOL_COPY[locale]["ambiguous"], status=422)
                response.raise_for_status()
                result = response.json()
            if name == "auto":
                kind, result = result["kind"], result["result"]
                if kind == "target":
                    return target_page(result, comprehensive=True)
            if not valid_verdict(result):
                raise ValueError("invalid verdict")
        except httpx.HTTPStatusError as error:
            return failed_engine_response(error, locale)
        except (httpx.HTTPError, ValueError, TypeError, AttributeError, KeyError):
            return page(error=COPY[locale]["unavailable"], status=503)
        return page(result=result)

    @app.post("/tools/image/scrub")
    def image_scrub():
        return image_privacy(scrub=True)

    @app.post("/tools/message/extract")
    def extract_message():
        locale = session.get("locale", "ar")
        if not csrf_valid():
            return jsonify(message=COPY[locale]["csrf"]), 403
        upload = request.files.get("image")
        if not upload:
            return jsonify(message=TOOL_COPY[locale]["invalid"]), 422
        content = upload.read(5 * 1024 * 1024 + 1)
        if not 0 < len(content) <= 5 * 1024 * 1024:
            return jsonify(message=TOOL_COPY[locale]["invalid"]), 422
        secret = app.config["ENGINE_API_SECRET"]
        if not secret or secret == "changeme-amanlink-secret":
            return jsonify(message=COPY[locale]["unavailable"]), 503
        try:
            with httpx.Client(timeout=30, trust_env=False) as client:
                response = client.post(app.config["ENGINE_URL"].rstrip("/") + "/extract/message",
                                       headers={"X-Engine-Secret": secret},
                                       files={"image": ("screenshot.bin", content, "application/octet-stream")})
                response.raise_for_status()
                text = response.json().get("text")
            if not isinstance(text, str):
                raise ValueError("Invalid extraction response")
        except httpx.HTTPStatusError as error:
            if error.response.status_code in {413, 422}:
                return jsonify(message=TOOL_COPY[locale]["invalid"]), 422
            return jsonify(message=COPY[locale]["unavailable"]), 503
        except (httpx.HTTPError, ValueError, AttributeError):
            return jsonify(message=COPY[locale]["unavailable"]), 503
        return jsonify(text=text[:10000])

    def image_privacy(scrub):
        locale = session.get("locale", "ar")
        if not csrf_valid():
            return page(error=COPY[locale]["csrf"], status=403)
        upload = request.files.get("file")
        if not upload or request.content_length is None or request.content_length > 101 * 1024 * 1024:
            return page(error=TOOL_COPY[locale]["invalid"], status=422)
        stream = upload.stream
        size = stream.seek(0, 2)
        stream.seek(0)
        if not 0 < size <= 100 * 1024 * 1024:
            return page(error=TOOL_COPY[locale]["invalid"], status=422)
        secret = app.config["ENGINE_API_SECRET"]
        if not secret or secret == "changeme-amanlink-secret":
            return page(error=COPY[locale]["unavailable"], status=503)
        path = "/extract/image-scrub" if scrub else "/extract/image-inspect"
        try:
            with httpx.Client(timeout=120, trust_env=False) as client:
                response = client.post(app.config["ENGINE_URL"].rstrip("/") + path,
                                       headers={"X-Engine-Secret": secret},
                                       files={"image": ("image.bin", stream, upload.mimetype or "application/octet-stream")})
                response.raise_for_status()
                if scrub:
                    if response.headers.get("content-type", "").split(";", 1)[0] != "image/png" or len(response.content) > 16 * 1024 * 1024:
                        raise ValueError("invalid clean image")
                    return send_file(io.BytesIO(response.content), mimetype="image/png",
                                     as_attachment=True, download_name="amanlink-clean.png")
                result = response.json()
            if (result.get("format") not in {"JPEG", "PNG", "WEBP"} or
                    not isinstance(result.get("width"), int) or not isinstance(result.get("height"), int) or
                    not isinstance(result.get("metadata_fields"), list)):
                raise ValueError("invalid image inspection")
        except httpx.HTTPStatusError as error:
            return failed_engine_response(error, locale)
        except (httpx.HTTPError, ValueError, TypeError, AttributeError):
            return page(error=COPY[locale]["unavailable"], status=503)
        return render_template("image_result.html", locale=locale, result=result, scan_labels=report_labels(locale),
                               save_receipt=scan_receipt({"scan_type": "image", "observation_status": "observed"}))

    @app.post("/language")
    def language():
        if not csrf_valid():
            return page(error=COPY[session.get("locale", "ar")]["csrf"], status=403)
        data = request.get_json(silent=True) if request.is_json else request.form
        locale = data.get("locale") if hasattr(data, "get") else None
        if not isinstance(locale, str) or locale not in COPY:
            abort(400)
        session["locale"] = locale
        if request.is_json:
            return jsonify({"locale": locale})
        target = request.form.get("return_to", "/tools")
        valid = target in {"/", "/login", "/tools", "/scan/link", "/tools/auto-file", "/profile", "/profile/history",
                           "/history", "/account/settings", "/account/data", "/admin", "/admin/directory", "/admin/content"} or (
            target.startswith("/tools/") and target.removeprefix("/tools/") in ICONS.keys() |
            PUBLIC["ar"]["legal"].keys() | {"directory", "learn", "awareness"}
        )
        return redirect(target if valid else "/tools", code=303)

    @app.before_request
    def limit_request_body():
        if request.method in {'POST', 'PUT', 'PATCH'}:
            request.max_content_length = body_limit(request.path, request.content_type or '')
            request.max_form_parts = 20
            if request.content_length is not None and request.content_length > request.max_content_length:
                abort(413)

    @app.errorhandler(413)
    def request_too_large(_error):
        locale = session.get('locale', 'ar')
        if request.is_json:
            return jsonify(error='invalid', message=TOOL_COPY[locale]['invalid']), 413
        return page(error=TOOL_COPY[locale]['invalid'], status=413)

    @app.after_request
    def private_response(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Content-Security-Policy"] = "frame-ancestors 'none'; base-uri 'none'; object-src 'none'"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-AmanLink-Web"] = "Flask"
        return response

    @app.errorhandler(404)
    def not_found(_error):
        locale = session.get("locale", "ar")
        message = "Page not found" if locale == "en" else "الصفحة غير موجودة"
        return render_template("account_notice.html", locale=locale, message=message), 404

    return app
