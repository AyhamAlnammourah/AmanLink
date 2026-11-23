"""Account and administration orchestration; storage lives in AccountStore."""
import base64
import csv
import hmac
import io
import json
import re
import time
from functools import wraps

import httpx
from flask import Blueprint, abort, current_app, g, redirect, render_template, request, session, send_file
from .account_store import PROVIDERS, LEVELS, SCAN_TYPES
from .public_pages import PUBLIC, document

accounts = Blueprint("accounts", __name__)


def store():
    return current_app.extensions["accounts"]


def current_user():
    if "account_user" in g:
        return g.account_user
    if session.get("google_signed_in_until", 0) <= time.time():
        return None
    account = store().account(session.get("user_id"))
    if account and account["is_admin"]:
        configured = current_app.config.get("ADMIN_EMAIL", "").strip()
        account["is_admin"] = bool(configured and account["email"].casefold() == configured.casefold())
    g.account_user = account
    return account


def scan_receipt(result):
    user = current_user()
    return store().receipt(user["id"], result) if user else None


def notice(key, status=400):
    messages = {
        "csrf": ("The form expired. Reload and try again.", "انتهت صلاحية النموذج. أعد تحميل الصفحة وحاول مجددًا."),
        "invalid": ("Check the supplied values and try again.", "راجع القيم المُدخلة وحاول مجددًا."),
        "forbidden": ("Administrator access is required.", "يتطلب الوصول صلاحية مسؤول."),
        "reauth": ("Sign in again with Google before this account change.", "سجّل الدخول مجددًا بحساب Google قبل تعديل الحساب."),
    }
    locale = session.get("locale", "ar")
    return render_template("account_notice.html", locale=locale,
                           message=messages[key][0 if locale == "en" else 1], reauth=key == "reauth"), status


def protected(admin=False, recent=False):
    def decorate(function):
        @wraps(function)
        def wrapped(*args, **kwargs):
            user = current_user()
            if not user:
                return redirect("/login", code=303)
            if admin and not user["is_admin"]:
                return notice("forbidden", 403)
            if request.method == "POST":
                token = session.get("csrf", "")
                supplied = request.form.get("csrf", "")
                if not token or not hmac.compare_digest(token.encode(), supplied.encode()):
                    return notice("csrf", 403)
            if recent and time.time() - session.get("authenticated_at", 0) > 900:
                return notice("reauth", 403)
            return function(user, *args, **kwargs)
        return wrapped
    return decorate


@accounts.get("/profile")
@accounts.get("/profile/history")
@accounts.get("/history")
@accounts.get("/account/settings")
@accounts.get("/account/data")
@protected()
def profile(user):
    if request.path != "/profile":
        return redirect("/profile#" + {"/profile/history": "history", "/history": "history", "/account/settings": "settings",
                                        "/account/data": "privacy"}[request.path], code=303)
    try:
        rows = store().history(user["id"], request.args)
    except ValueError:
        return notice("invalid", 422)
    return render_template("profile.html", locale=session.get("locale", "ar"), user=user,
                           records=rows, levels=LEVELS, scan_types=SCAN_TYPES, filters=request.args)


@accounts.post("/profile/settings")
@protected()
def settings(user):
    try:
        store().settings(user["id"], request.form.get("name", ""), request.form.get("locale"), request.form.get("experience"))
    except ValueError:
        return notice("invalid", 422)
    session["locale"] = request.form["locale"]
    return redirect("/profile#settings", code=303)


@accounts.post("/profile/history/save")
@protected()
def save_history(user):
    try:
        store().save(user["id"], request.form.get("receipt", ""))
    except ValueError:
        return notice("invalid", 422)
    return redirect("/profile#history", code=303)


@accounts.post("/profile/history/delete")
@protected()
def delete_history(user):
    record = request.form.get("record")
    if not record and request.form.get("confirm") != "yes":
        return notice("invalid", 422)
    store().delete_history(user["id"], record)
    return redirect("/profile#history", code=303)


@accounts.get("/profile/history.csv")
@protected(recent=True)
def export_history(user):
    try:
        rows = store().history(user["id"], request.args, limit=10000)
    except ValueError:
        return notice("invalid", 422)
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=["id", "scan_type", "verdict", "availability", "evidence_count", "created_at"])
    writer.writeheader()
    writer.writerows(rows)
    return send_file(io.BytesIO(stream.getvalue().encode("utf-8-sig")), mimetype="text/csv", as_attachment=True,
                     download_name="amanlink-history.csv", max_age=0)


@accounts.get("/profile/scans/<record_id>")
@protected()
def history_record(user, record_id):
    if not re.fullmatch(r"[a-f0-9]{32}", record_id):
        abort(404)
    row = store().record(user["id"], record_id)
    if not row:
        abort(404)
    return render_template("history_record.html", locale=session.get("locale", "ar"), row=row)


@accounts.post("/profile/delete")
@protected(recent=True)
def delete_account(user):
    if request.form.get("confirm") != "yes":
        return notice("invalid", 422)
    store().delete_account(user["id"])
    locale = session.get("locale", "ar")
    session.clear()
    session["locale"] = locale
    return redirect("/", code=303)


@accounts.get("/admin")
@protected(admin=True)
def admin(user):
    diagnostic = None
    try:
        with httpx.Client(timeout=3, trust_env=False) as client:
            response = client.get(current_app.config["ENGINE_URL"].rstrip("/") + "/internal/status",
                                  headers=engine_headers(current_app.config["ENGINE_API_SECRET"]))
            response.raise_for_status()
            payload = response.json()
            if payload.get("status") == "ok" and isinstance(payload.get("providers"), dict):
                diagnostic = {name: value is True for name, value in payload["providers"].items() if name in PROVIDERS}
    except (httpx.HTTPError, ValueError, TypeError, AttributeError):
        pass
    return render_template("admin.html", locale=session.get("locale", "ar"), user=user,
                           overview=store().overview(), providers=store().provider_states(), diagnostic=diagnostic)


def engine_headers(secret):
    overrides = store().provider_overrides()
    headers = {"X-Engine-Secret": secret}
    if overrides:
        headers["X-Provider-Config"] = base64.b64encode(json.dumps(overrides).encode()).decode()
    return headers


@accounts.post("/admin/users/<int:target>")
@protected(admin=True, recent=True)
def update_user(user, target):
    try:
        store().suspend(user["id"], target, request.form.get("suspended") == "yes")
    except ValueError:
        return notice("invalid", 422)
    return redirect("/admin#accounts", code=303)


@accounts.post("/admin/providers/<name>")
@protected(admin=True, recent=True)
def update_provider(user, name):
    try:
        store().set_provider(user["id"], name, request.form.get("secret", ""), request.form.get("enabled") == "yes",
                             request.form.get("clear") == "yes")
    except ValueError:
        return notice("invalid", 422)
    return redirect("/admin#integrations", code=303)


@accounts.route("/admin/directory", methods=["GET", "POST"])
@protected(admin=True, recent=True)
def directory_admin(user):
    if request.method == "POST":
        try:
            if request.form.get("delete"):
                store().delete_entity(user["id"], int(request.form["delete"]))
            else:
                store().set_entity(user["id"], json.loads(request.form.get("entity", "")))
        except (ValueError, TypeError, KeyError, AttributeError):
            return notice("invalid", 422)
        return redirect("/admin/directory", code=303)
    return render_template("admin_directory.html", locale=session.get("locale", "ar"),
                           entities=store().directory()["entities"])


@accounts.route("/admin/content", methods=["GET", "POST"])
@protected(admin=True, recent=True)
def content_admin(user):
    page = request.values.get("page", "faq")
    lang = request.values.get("lang", session.get("locale", "ar"))
    if page not in PUBLIC["ar"]["legal"] or lang not in {"ar", "en"}:
        abort(404)
    if request.method == "POST":
        try:
            store().set_content(user["id"], page, lang, json.loads(request.form.get("sections", "")))
        except (ValueError, TypeError):
            return notice("invalid", 422)
        return redirect("/admin/content?page=" + page + "&lang=" + lang, code=303)
    title, original = document(page, lang)
    sections = store().content(page, lang) or [dict(title=heading, body=body) for heading, body in original]
    return render_template("admin_content.html", locale=session.get("locale", "ar"), title=title,
                           selected_page=page, lang=lang, pages=PUBLIC[lang]["legal"], sections=sections)
