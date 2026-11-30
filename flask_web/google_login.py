"""Optional Google OpenID Connect session for the Flask site."""
import base64
import hashlib
import hmac
import re
import secrets
import time
from urllib.parse import urlencode, urlsplit

import httpx
from flask import Blueprint, current_app, redirect, render_template, request, session
from google.auth.exceptions import GoogleAuthError
from google.auth.transport.requests import Request
from google.oauth2.id_token import verify_oauth2_token


auth = Blueprint("google_login", __name__)
AUTHORIZE = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN = "https://oauth2.googleapis.com/token"


def matches(expected, actual):
    return isinstance(actual, str) and hmac.compare_digest(expected.encode(), actual.encode())


def google_settings():
    config = current_app.config
    client_id, secret, callback = (config.get(key) for key in
                                   ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "GOOGLE_REDIRECT_URI"))
    if client_id and secret and callback:
        try:
            uri = urlsplit(callback)
            port = uri.port
        except ValueError:
            return None
        if (uri.netloc and not uri.username and not uri.password and not uri.query and not uri.fragment
                and uri.hostname and port != 0 and uri.path == "/auth/google/callback"
                and (uri.scheme == "https" or (uri.scheme == "http" and uri.hostname in {"127.0.0.1", "localhost"}))):
            return client_id, secret, callback, uri
    return None


def login_view(error=False, status=200):
    return render_template("login.html", locale=session.get("locale", "ar"),
                           enabled=bool(google_settings()), error=error), status


@auth.get("/login")
def login():
    return login_view()


@auth.post("/auth/google")
def start_google():
    token = session.get("csrf", "")
    if not token or not matches(token, request.form.get("csrf", "")):
        return login_view(error=True, status=403)
    settings = google_settings()
    if not settings:
        return login_view(error=True, status=503)
    client_id, _, callback, uri = settings
    if request.host.lower() != uri.netloc.lower():
        return redirect(f"{uri.scheme}://{uri.netloc}/login", code=303)
    state, nonce, verifier = (secrets.token_urlsafe(32) for _ in range(3))
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    session["google_flow"] = {"state": state, "nonce": nonce, "verifier": verifier, "issued": int(time.time())}
    return redirect(AUTHORIZE + "?" + urlencode({
        "client_id": client_id, "redirect_uri": callback, "response_type": "code",
        "scope": "openid email profile", "state": state, "nonce": nonce,
        "code_challenge": challenge, "code_challenge_method": "S256",
    }), code=303)


@auth.get("/auth/google/callback")
def finish_google():
    settings = google_settings()
    flow = session.pop("google_flow", None)
    state, code = request.args.get("state", ""), request.args.get("code", "")
    if (not settings or not flow or request.args.get("error") or not code or len(code) > 2048
            or not state or not matches(flow["state"], state)
            or not 0 <= time.time() - flow["issued"] <= 600):
        return login_view(error=True, status=400)
    client_id, secret, callback, uri = settings
    if request.host.lower() != uri.netloc.lower():
        return login_view(error=True, status=400)
    try:
        with httpx.Client(timeout=10, trust_env=False) as client:
            reply = client.post(TOKEN, data={"code": code, "client_id": client_id, "client_secret": secret,
                                             "redirect_uri": callback, "grant_type": "authorization_code",
                                             "code_verifier": flow["verifier"]})
            reply.raise_for_status()
            raw = reply.json().get("id_token")
        if not isinstance(raw, str) or len(raw) > 16384:
            raise ValueError("Missing ID token")
        transport = Request()
        claims = verify_oauth2_token(raw, lambda url, **kw: transport(url, **(kw | {"timeout": 8})), client_id)
        subject, nonce = claims.get("sub"), claims.get("nonce")
        if (not matches(flow["nonce"], nonce)
                or not isinstance(subject, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,255}", subject)):
            raise ValueError("Invalid identity claims")
    except (GoogleAuthError, httpx.HTTPError, ValueError, AttributeError, TypeError):
        return login_view(error=True, status=502)
    email = claims.get("email", "")
    name = claims.get("name", "Google")
    email = email if isinstance(email, str) and len(email) <= 254 else ""
    name = name if isinstance(name, str) else "Google"
    user = current_app.extensions["accounts"].identity(subject, name, email, claims.get("email_verified") is True,
                                                      current_app.config.get("ADMIN_EMAIL", ""))
    if user["suspended"]:
        return login_view(error=True, status=403)
    session.clear()
    session.update(locale=user["locale"], user_id=user["id"], authenticated_at=int(time.time()),
                   google_signed_in_until=int(time.time()) + 8 * 3600)
    return redirect("/profile", code=303)


@auth.post("/auth/logout")
def logout():
    token = session.get("csrf", "")
    if not token or not matches(token, request.form.get("csrf", "")):
        return login_view(error=True, status=403)
    locale = session.get("locale", "ar")
    session.clear()
    session["locale"] = locale
    return redirect("/", code=303)
