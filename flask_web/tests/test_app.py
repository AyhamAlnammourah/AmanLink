import unittest
import io
import json
from pathlib import Path
import httpx
import base64
from html.parser import HTMLParser
from urllib.parse import parse_qs, urlsplit
from unittest.mock import patch

from flask_web import create_app
from flask_web.tests.target_fixtures import target_report


class FlaskWebTest(unittest.TestCase):
    def test_backend_resource_refusal_has_bilingual_reason_no_verdict(self):
        request = httpx.Request("POST", "http://127.0.0.1:8000/scan/file")
        response = httpx.Response(503, request=request, json={"detail": {"code": "resource_busy"}})
        with patch("flask_web.httpx.Client") as client:
            client.return_value.__enter__.return_value.post.return_value = response
            result = self.client.post("/tools/file", data={"csrf": self.csrf, "file": (io.BytesIO(b"fixture"), "test.txt")})
        self.assertEqual(503, result.status_code)
        self.assertIn("يجري تحليل كثيف آخر".encode(), result.data)
        self.assertNotIn(b"data-result-hero", result.data)
    def test_stale_form_returns_fresh_token_without_running_scan(self):
        with patch("flask_web.httpx.Client") as engine:
            response = self.client.post("/scan/link", data={"csrf": "expired", "url": "example.org"})
            engine.assert_not_called()
        self.assertEqual(403, response.status_code)
        self.assertIn(self.csrf.encode(), response.data)
        self.assertIn(b'action="/scan/link"', response.data)
    def test_bare_link_passes_reviewed_references_and_requires_external_opt_in(self):
        url = "example.org"
        request = httpx.Request("POST", "http://127.0.0.1:8000/scan/target")
        response = httpx.Response(200, request=request, json=target_report('domain', 'no_warning'))
        with patch("flask_web.httpx.Client") as client:
            post = client.return_value.__enter__.return_value.post
            post.return_value = response
            result = self.client.post("/scan/link", data={"csrf": self.csrf, "url": url})
            self.assertEqual(200, result.status_code)
            self.assertEqual({"target": url, "reputation_consent": False, "dns_consent": False, "http_consent": False},
                             post.call_args.kwargs["json"])
            header = post.call_args.kwargs["headers"]["X-Official-Entities"]
            registry = json.loads(base64.b64decode(header))
            self.assertIn("trc.gov.jo", [host for entity in registry["entities"] for host in entity["official_domains"]])
            self.assertIn("لم يُطلب".encode(), result.data)
            self.client.post("/scan/link", data={"csrf": self.csrf, "url": url, "link_reputation_consent": "yes"})
            self.assertIs(False, post.call_args.kwargs["json"]["reputation_consent"])
            self.client.post("/scan/link", data={"csrf": self.csrf, "target": url, "reputation_consent": "yes"})
            self.assertIs(True, post.call_args.kwargs["json"]["reputation_consent"])

    def test_link_shows_pending_and_unconfigured_checks_separately(self):
        request = httpx.Request("POST", "http://127.0.0.1:8000/scan/target")
        report = target_report()
        report['url_analysis']['reputation'] = {'status': 'unavailable', 'providers': {
            'safe_browsing': {'source': 'Google Safe Browsing', 'status': 'not_configured'},
            'virustotal': {'source': 'VirusTotal', 'status': 'pending'}}}
        response = httpx.Response(200, request=request, json=report)
        with patch("flask_web.httpx.Client") as client:
            client.return_value.__enter__.return_value.post.return_value = response
            result = self.client.post("/scan/link", data={"csrf": self.csrf, "target": "https://example.org",
                                                         "reputation_consent": "yes"})
        self.assertEqual(200, result.status_code)
        self.assertIn("غير متاح في إعدادات الموقع".encode(), result.data)
        self.assertIn("لا نتيجة بعد".encode(), result.data)

    def test_worker_replacement_does_not_intercept_requests(self):
        worker = self.client.get("/service-worker.js")
        try:
            self.assertEqual(200, worker.status_code)
            self.assertIn(b"amanlink-public-shell-", worker.data)
            self.assertIn(b"registration.unregister()", worker.data)
            self.assertNotIn(b"respondWith", worker.data)
        finally:
            worker.close()
    def test_google_checks_state_and_pkce_and_creates_a_private_account(self):
        self.client.application.config.update(
            GOOGLE_CLIENT_ID="test-client", GOOGLE_CLIENT_SECRET="test-only",
            GOOGLE_REDIRECT_URI="http://localhost/auth/google/callback",
        )
        denied = self.client.post("/auth/google")
        self.assertEqual(403, denied.status_code)
        started = self.client.post("/auth/google", data={"csrf": self.csrf})
        params = parse_qs(urlsplit(started.location).query)
        self.assertEqual(["S256"], params["code_challenge_method"])
        self.assertEqual(["openid email profile"], params["scope"])
        with patch("flask_web.google_login.httpx.Client") as client:
            self.assertEqual(400, self.client.get("/auth/google/callback?state=bad&code=test").status_code)
            client.assert_not_called()
        started = self.client.post("/auth/google", data={"csrf": self.csrf})
        params = parse_qs(urlsplit(started.location).query)
        token_request = httpx.Request("POST", "https://oauth2.googleapis.com/token")
        reply = httpx.Response(200, request=token_request, json={"id_token": "fixture", "access_token": "discard"})
        with patch("flask_web.google_login.httpx.Client") as client, patch(
                "flask_web.google_login.verify_oauth2_token",
                return_value={"sub": "12345", "nonce": params["nonce"][0], "email": "not-collected@example.org"}):
            post = client.return_value.__enter__.return_value.post
            post.return_value = reply
            result = self.client.get("/auth/google/callback", query_string={"state": params["state"][0], "code": "test"})
        self.assertEqual(303, result.status_code)
        self.assertIn("code_verifier", post.call_args.kwargs["data"])
        with self.client.session_transaction() as signed:
            self.assertEqual({"locale", "user_id", "authenticated_at", "google_signed_in_until"}, set(signed))
        self.client.get("/tools")
        with self.client.session_transaction() as signed:
            token = signed["csrf"]
        self.assertEqual(303, self.client.post("/auth/logout", data={"csrf": token}).status_code)
        with self.client.session_transaction() as signed:
            self.assertNotIn("google_signed_in_until", signed)

    def test_completed_redirect_observation_renders_hops_without_query_strings(self):
        request = httpx.Request("POST", "http://127.0.0.1:8000/scan/target")
        report = target_report()
        report['redirect_chain'] = {"status": "complete", "final_url": "https://example.org/",
                                    "hops": [{"url": "https://example.org/", "http_status": 200}]}
        reply = httpx.Response(200, request=request, json=report)
        with patch("flask_web.httpx.Client") as client:
            client.return_value.__enter__.return_value.post.return_value = reply
            result = self.client.post("/scan/link", data={"csrf": self.csrf,
                "target": "https://example.org/?id=hidden-example", "http_consent": "yes"})
            self.assertIs(True, client.return_value.__enter__.return_value.post.call_args.kwargs['json']['http_consent'])
        self.assertEqual(200, result.status_code)
        self.assertIn(b"https://example.org/", result.data)
        self.assertNotIn(b"hidden-example", result.data)

    def test_catalog_has_reachable_tool_links_and_language_returns_to_tool(self):
        class ToolLinks(HTMLParser):
            links = set()

            def handle_starttag(self, tag, attrs):
                href = dict(attrs).get("href", "")
                if tag == "a" and (href.startswith("/tools/") or href == "/scan/link"):
                    self.links.add(href)

        catalog = self.client.get("/tools")
        self.assertEqual(200, catalog.status_code)
        self.assertIn(b'data-react-screen="catalog"', catalog.data)
        parser = ToolLinks()
        parser.feed(catalog.get_data(as_text=True))
        self.assertTrue({"/scan/link", "/tools/image", "/tools/message", "/tools/auto"} <= parser.links)
        for path in sorted(parser.links):
            with self.subTest(path=path):
                entry = self.client.get(path)
                self.assertEqual(200, entry.status_code)
                self.assertIn(b'id="main"', entry.data)
        switched = self.client.post("/language", data={"csrf": self.csrf, "locale": "en",
                                                       "return_to": "/tools/image"}, follow_redirects=True)
        self.assertEqual("/tools/image", switched.request.path)
        self.assertIn(b'dir="ltr"', switched.data)
        self.assertIn(b'formaction="/tools/image/scrub"', switched.data)
        rejected = self.client.post("/language", data={"csrf": self.csrf, "locale": "ar",
                                                       "return_to": "//example.org"})
        self.assertEqual("/tools", rejected.location)

    def test_shared_studio_shell_and_restored_public_routes(self):
        for path in ("/scan/link", "/message", "/privacy/image", "/tools/learn",
                     "/how-we-judge", "/faq", "/accessibility", "/about-the-project"):
            with self.subTest(path=path):
                response = self.client.get(path, follow_redirects=True)
                self.assertEqual(200, response.status_code)
                self.assertEqual(1, response.data.count(b'id="amanlink-app"'))
                self.assertEqual(1, response.data.count(b'class="studio-footer"'))
                self.assertIn(b'href="/tools/contact"', response.data)

    def test_footer_documents_have_sections_and_directory_filters_real_records(self):
        for page in ("privacy", "terms", "how-we-judge", "faq", "accessibility",
                     "report-fraud", "about-the-project", "contact"):
            with self.subTest(page=page):
                response = self.client.get(f"/tools/{page}")
                self.assertEqual(200, response.status_code)
                self.assertIn(b'class="legal-layout"', response.data)
                self.assertGreaterEqual(response.data.count(b'<section id="section-'), 3)
                self.assertIn(b'href="#section-1"', response.data)
        directory = self.client.get("/tools/directory", query_string={"q": "Telecommunications"})
        self.assertEqual(1, directory.data.count(b'class="directory-card"'))
        self.assertIn(b"trc.gov.jo", directory.data)
        self.assertNotIn(b"psd.gov.jo", directory.data)
        none = self.client.get("/tools/directory", query_string={"type": "bank"})
        self.assertNotIn(b'class="directory-card"', none.data)

    def test_qr_restores_picker_and_camera_submits_only_to_local_decoder(self):
        form = self.client.get("/scan/qr", follow_redirects=True)
        self.assertIn(b'data-upload-zone', form.data)
        self.assertIn(b'data-qr-camera', form.data)
        self.assertIn(b'action="/tools/qr-decoded"', form.data)
        request = httpx.Request("POST", "http://127.0.0.1:8000/scan/qr-payload")
        response = httpx.Response(200, request=request, json={
            "scan_type": "qr", "threat_level": "no_warning", "evidence": [],
            "details": {"qr_type": "URL", "full_url": "https://example.org"},
        })
        with patch("flask_web.httpx.Client") as client:
            post = client.return_value.__enter__.return_value.post
            post.return_value = response
            result = self.client.post("/tools/qr-decoded", data={
                "csrf": self.csrf, "value": "https://example.org", "external_consent": "yes",
            })
        self.assertEqual(200, result.status_code)
        self.assertIn(b'<bdi dir="ltr">https://example.org</bdi>', result.data)
        self.assertNotIn(b'href="https://example.org"', result.data)
        self.assertEqual({"payload": "https://example.org"}, post.call_args.kwargs["json"])

    def test_screenshot_extraction_requires_csrf_and_projects_only_editable_text(self):
        endpoint = "/tools/message/extract"
        with patch("flask_web.httpx.Client") as client:
            self.assertEqual(403, self.client.post(endpoint).status_code)
            client.assert_not_called()
            request = httpx.Request("POST", "http://127.0.0.1:8000/extract/message")
            client.return_value.__enter__.return_value.post.return_value = httpx.Response(
                200, request=request, json={"text": "OCR for review", "extra": "not needed"})
            response = self.client.post(endpoint, data={
                "csrf": self.csrf, "image": (io.BytesIO(b"fixture"), "sample.png"),
            })
            sent = client.return_value.__enter__.return_value.post.call_args
        self.assertEqual({"text": "OCR for review"}, response.json)
        self.assertTrue(sent.args[0].endswith("/extract/message"))

    def setUp(self):
        self.client = create_app({"TESTING": True, "SECRET_KEY": "test-only-key", "ENGINE_API_SECRET": "test-engine-key"}).test_client()
        self.addCleanup(self.client.application.extensions["account_test_directory"].cleanup)
        self.client.get("/")
        with self.client.session_transaction() as session:
            self.csrf = session["csrf"]

    def test_bilingual_direction_and_csrf(self):
        self.assertIn(b'dir="rtl"', self.client.get("/").data)
        self.assertIn(b'/build/amanlink.js', self.client.get("/").data)
        asset = self.client.get("/build/amanlink.js")
        self.assertEqual(200, asset.status_code)
        asset.close()
        self.assertEqual(403, self.client.post("/language", data={"locale": "en"}).status_code)
        response = self.client.post("/language", json={"locale": "en"}, headers={"X-CSRF-TOKEN": self.csrf})
        self.assertEqual({"locale": "en"}, response.json)
        self.assertIn(b'dir="ltr"', self.client.get("/").data)
        self.assertIn(b"Privacy", self.client.get("/tools/privacy").data)

    def test_public_host_session_cookie_is_secure(self):
        client = self.client.application.test_client()
        response = client.get("/", base_url="https://example.ngrok-free.dev")
        self.assertIn("Secure", response.headers["Set-Cookie"])

    def test_directory_snapshot_contains_reviewed_public_rows_only(self):
        snapshot = json.loads((Path(__file__).parents[1] / "data/directory_snapshot.json").read_text(encoding="utf-8"))
        self.assertEqual(2, len(snapshot["entities"]))
        for item in snapshot["entities"]:
            self.assertTrue(item["verified_at"])
            self.assertEqual({"name_ar", "name_en", "type", "country", "source_url", "verified_at",
                              "domains", "phones", "channels"}, set(item))
        self.assertEqual(200, self.client.get("/tools/directory").status_code)

    def test_missing_engine_is_unavailable(self):
        self.client.application.config["ENGINE_API_SECRET"] = None
        response = self.client.post("/scan/link", data={"csrf": self.csrf, "url": "https://example.org"})
        self.assertEqual(503, response.status_code)
        self.assertNotIn(b"no_warning", response.data)

    def test_engine_validation_error_is_bilingual_invalid_input(self):
        request = httpx.Request("POST", "http://127.0.0.1:8000/scan/message")
        failed = httpx.Response(422, request=request)
        class Reply:
            def raise_for_status(self):
                raise httpx.HTTPStatusError("invalid", request=request, response=failed)
        with patch("flask_web.httpx.Client") as client:
            client.return_value.__enter__.return_value.post.return_value = Reply()
            response = self.client.post("/tools/message", data={"csrf": self.csrf, "value": "test"})
        self.assertEqual(422, response.status_code)
        self.assertIn("أدخل محتوى".encode(), response.data)
        self.assertIn(b'href="/tools/message"', response.data)
        self.assertNotIn(b'action="/scan/link"', response.data)

    def test_unavailable_verdict_does_not_render_a_safety_verdict(self):
        request = httpx.Request("POST", "http://127.0.0.1:8000/scan/target")
        reply = httpx.Response(200, request=request, json=target_report(verdict=None))
        with patch("flask_web.httpx.Client") as client:
            client.return_value.__enter__.return_value.post.return_value = reply
            response = self.client.post("/scan/link", data={"csrf": self.csrf, "url": "https://example.org"})
        self.assertIn("لا يتوفر حكم على الأمان".encode(), response.data)
        self.assertNotIn("لا تحذير من الفحوص المكتملة".encode(), response.data)

    def test_invalid_link_does_not_contact_engine(self):
        with patch("flask_web.httpx.Client") as client:
            response = self.client.post("/scan/link", data={"csrf": self.csrf, "url": "file:///secret"})
        self.assertEqual(422, response.status_code)
        client.assert_not_called()

    def test_message_tool_routes_to_engine_without_external_permission(self):
        class Reply:
            def raise_for_status(self):
                pass
            def json(self):
                return {"threat_level": "no_warning", "evidence": []}
        with patch("flask_web.httpx.Client") as client:
            client.return_value.__enter__.return_value.post.return_value = Reply()
            form = self.client.get("/tools/message")
            self.assertEqual(200, form.status_code)
            response = self.client.post("/tools/message", data={"csrf": self.csrf, "value": "hello"})
            sent = client.return_value.__enter__.return_value.post.call_args
        self.assertEqual(200, response.status_code)
        self.assertTrue(sent.args[0].endswith("/scan/message"))
        self.assertEqual(False, sent.kwargs["json"]["user_consent"])

    def test_universal_text_uses_observed_probe_before_dispatch(self):
        class Reply:
            def __init__(self, body):
                self.body = body
            def raise_for_status(self):
                pass
            def json(self):
                return self.body
        with patch("flask_web.httpx.Client") as client:
            post = client.return_value.__enter__.return_value.post
            post.side_effect = [Reply({"single_url": True}), Reply({"threat_level": "no_warning", "evidence": []})]
            response = self.client.post("/tools/auto", data={"csrf": self.csrf, "value": "https://example.org"})
            calls = post.call_args_list
        self.assertEqual(200, response.status_code)
        self.assertTrue(calls[0].args[0].endswith("/extract/auto-text"))
        self.assertTrue(calls[1].args[0].endswith("/scan/link"))

    def test_universal_file_uses_probe_to_route_qr_image(self):
        class Reply:
            def __init__(self, body):
                self.body = body
            def raise_for_status(self):
                pass
            def json(self):
                return self.body
        with patch("flask_web.httpx.Client") as client:
            post = client.return_value.__enter__.return_value.post
            post.side_effect = [Reply({"image": True, "payloads": ["https://example.org"], "coverage_limited": False}),
                                Reply({"threat_level": "use_caution", "evidence": []})]
            response = self.client.post("/tools/auto", data={"csrf": self.csrf,
                "file": (io.BytesIO(b"imagebytes"), "sample.png")}, content_type="multipart/form-data")
            calls = post.call_args_list
        self.assertEqual(200, response.status_code)
        self.assertTrue(calls[0].args[0].endswith("/extract/auto-probe"))
        self.assertTrue(calls[1].args[0].endswith("/scan/qr"))
        self.assertEqual("false", calls[1].kwargs["data"]["user_consent"])

    def test_unified_report_without_network_consent_does_not_trace(self):
        reply = httpx.Response(200, request=httpx.Request('POST', 'http://127.0.0.1:8000/scan/target'),
                               json=target_report())
        with patch("flask_web.httpx.Client") as client:
            client.return_value.__enter__.return_value.post.return_value = reply
            response = self.client.post("/scan/link", data={"csrf": self.csrf, "target": "https://example.org"})
            sent = client.return_value.__enter__.return_value.post.call_args
        self.assertEqual(200, response.status_code)
        self.assertIn("لم يُطلب".encode(), response.data)
        self.assertEqual(False, sent.kwargs["json"]["http_consent"])

    def test_file_scan_passes_sanitized_extension_and_bytes_to_engine(self):
        class Reply:
            def raise_for_status(self):
                pass
            def json(self):
                return {"threat_level": "use_caution", "evidence": []}
        with patch("flask_web.httpx.Client") as client:
            client.return_value.__enter__.return_value.post.return_value = Reply()
            response = self.client.post("/tools/file", data={"csrf": self.csrf,
                "file": (io.BytesIO(b"MZsample"), "sample.exe")}, content_type="multipart/form-data")
            sent = client.return_value.__enter__.return_value.post.call_args
        self.assertEqual(200, response.status_code)
        self.assertEqual("sample.exe", sent.kwargs["files"]["file"][0])
        self.assertEqual(b"MZsample", sent.kwargs["files"]["file"][1])

    def test_image_privacy_inspection_and_clean_download(self):
        class InspectReply:
            def raise_for_status(self):
                pass
            def json(self):
                return {"format": "PNG", "width": 2, "height": 2, "metadata_fields": [], "metadata_issues": []}
        with patch("flask_web.httpx.Client") as client:
            client.return_value.__enter__.return_value.post.return_value = InspectReply()
            response = self.client.post("/tools/image", data={"csrf": self.csrf,
                "file": (io.BytesIO(b"imagebytes"), "photo.png")}, content_type="multipart/form-data")
        self.assertEqual(200, response.status_code)
        self.assertIn("فحص بيانات الصورة".encode(), response.data)

        class CleanReply:
            headers = {"content-type": "image/png"}
            content = b"\x89PNG\r\n\x1a\n"
            def raise_for_status(self):
                pass
        with patch("flask_web.httpx.Client") as client:
            client.return_value.__enter__.return_value.post.return_value = CleanReply()
            clean = self.client.post("/tools/image/scrub", data={"csrf": self.csrf,
                "file": (io.BytesIO(b"imagebytes"), "photo.png")}, content_type="multipart/form-data")
        self.assertEqual(200, clean.status_code)
        self.assertEqual("image/png", clean.mimetype)

    def test_engine_result_uses_real_response_and_disables_external_checks(self):
        report = target_report(evidence=[
            {"signal": "example", "source": "local", "explanation": {"en": "Observed signal", "ar": "مؤشر مرصود"}}])
        reply = httpx.Response(200, request=httpx.Request('POST', 'http://127.0.0.1:8000/scan/target'), json=report)

        with patch("flask_web.httpx.Client") as client:
            client.return_value.__enter__.return_value.post.return_value = reply
            response = self.client.post("/scan/link", data={"csrf": self.csrf, "url": "https://example.org"})
            sent = client.return_value.__enter__.return_value.post.call_args
        self.assertEqual(200, response.status_code)
        self.assertIn("مؤشر مرصود".encode(), response.data)
        self.assertEqual(False, sent.kwargs["json"]["reputation_consent"])
        self.assertEqual("no-store", response.headers["Cache-Control"])


if __name__ == "__main__":
    unittest.main()
