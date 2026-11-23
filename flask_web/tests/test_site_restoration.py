import io
import json
import re
import time
import unittest
from unittest.mock import patch

import httpx

from flask_web import create_app
from flask_web.tests.target_fixtures import target_report


class SiteRestorationTest(unittest.TestCase):
    def setUp(self):
        self.app = create_app(dict(TESTING=True, SECRET_KEY="site-fixture-key", ENGINE_API_SECRET="test-engine",
                                   ADMIN_EMAIL="owner@example.org"))
        self.addCleanup(self.app.extensions["account_test_directory"].cleanup)
        self.store = self.app.extensions["accounts"]
        self.client = self.app.test_client()
        self.client.get("/")

    def token(self, client):
        with client.session_transaction() as session:
            return session["csrf"]

    def sign_in(self, client, subject, email, verified=True, fresh=True):
        user = self.store.identity(subject, "Test member", email, verified, self.app.config["ADMIN_EMAIL"])
        with client.session_transaction() as session:
            session.update(user_id=user["id"], locale="en", csrf="fixture-csrf",
                           google_signed_in_until=int(time.time()) + 3600,
                           authenticated_at=int(time.time()) - (0 if fresh else 1000))
        return user

    def test_retired_tools_and_practice_cannot_run(self):
        with patch("flask_web.httpx.Client") as engine:
            for path in ("/tools/domain", "/tools/breach", "/tools/call", "/tools/lab", "/lab/defense",
                         "/scan/domain", "/scan/vishing", "/scan/breach", "/call"):
                with self.subTest(path=path):
                    self.assertEqual(404, self.client.get(path).status_code)
                    self.assertIn(self.client.post(path, data={"csrf": self.token(self.client)}).status_code, (404, 405))
            server = self.client.get("/tools/learn")
            self.assertEqual(200, server.status_code)
            self.assertEqual(3, server.data.count(b'class="content-panel awareness-video"'))
            self.assertNotIn(b"<iframe", server.data)
            self.assertEqual(404, self.client.post("/tools/learn").status_code)
            engine.assert_not_called()

    def test_guest_can_scan_but_private_routes_redirect(self):
        self.assertIn(b'class="studio-directory-pinned"', self.client.get("/").data)
        self.assertIn(b'href="/tools/auto"', self.client.get("/").data)
        self.assertNotIn(b'data-tool="directory"', self.client.get("/tools").data)
        form = self.client.get("/tools/auto")
        self.assertIn(b'action="/tools/auto"', form.data)
        self.assertIn(b'name="value"', form.data)
        self.assertIn(b'name="file"', form.data)
        for path in ("/profile", "/history", "/account/settings", "/profile/history.csv", "/admin", "/admin/directory"):
            self.assertEqual("/login", self.client.get(path).location)
        with patch("flask_web.httpx.Client") as engine:
            response = self.client.post("/tools/auto", data={"csrf": self.token(self.client), "value": "hello",
                                                              "file": (io.BytesIO(b"file"), "fixture.txt")})
            self.assertEqual(422, response.status_code)
            engine.assert_not_called()

    def test_saved_scan_requires_explicit_action_owner_and_csrf(self):
        owner = self.sign_in(self.client, "owner", "first@example.org")
        other = self.app.test_client()
        second = self.sign_in(other, "second", "second@example.org")
        with patch("flask_web.httpx.Client") as client:
            report = target_report()
            report['url_analysis']['summary'] = {'en': 'synthetic-private-summary', 'ar': 'ملخص اختباري'}
            client.return_value.__enter__.return_value.post.return_value = httpx.Response(
                200, request=httpx.Request("POST", "http://127.0.0.1:8000/scan/target"), json=report)
            response = self.client.post("/scan/link", data={"csrf": "fixture-csrf", "target": "https://example.org/private"})
        self.assertEqual(200, response.status_code)
        token = re.search(rb'name="receipt" value="([^"]+)"', response.data)[1].decode()
        metadata = self.store.signer.loads(token)
        self.assertNotIn("private", json.dumps(metadata))
        self.assertEqual([], self.store.history(owner["id"]))
        fields = {"csrf": "fixture-csrf", "receipt": token}
        self.assertEqual(403, self.client.post("/profile/history/save", data={"receipt": token}).status_code)
        self.assertEqual(422, other.post("/profile/history/save", data=fields).status_code)
        self.assertEqual(422, self.client.post("/profile/history/save", data=fields | {"receipt": token + "x"}).status_code)
        for _ in range(2):
            self.assertEqual(303, self.client.post("/profile/history/save", data=fields).status_code)
        self.assertEqual(1, len(self.store.history(owner["id"])))
        self.assertEqual([], self.store.history(second["id"]))
        self.assertEqual(200, self.client.get("/profile?type=link").status_code)
        self.assertEqual(200, self.client.get("/profile/scans/" + metadata["id"]).status_code)
        self.assertEqual(404, other.get("/profile/scans/" + metadata["id"]).status_code)
        csv_result = self.client.get("/profile/history.csv?type=link")
        self.assertIn(b"use_caution", csv_result.data)
        self.assertNotIn(b"private", csv_result.data)
        csv_result.close()
        other.post("/profile/history/delete", data={"csrf": "fixture-csrf", "record": metadata["id"]})
        self.assertEqual(1, len(self.store.history(owner["id"])))
        self.client.post("/profile/history/delete", data={"csrf": "fixture-csrf", "record": metadata["id"]})
        self.assertEqual([], self.store.history(owner["id"]))

    def test_admin_requires_verified_role_and_recent_auth_for_writes(self):
        unverified = self.sign_in(self.client, "unverified", "owner@example.org", verified=False)
        self.assertFalse(unverified["is_admin"])
        self.assertEqual(403, self.client.get("/admin").status_code)
        self.sign_in(self.client, "admin", "owner@example.org", fresh=False)
        self.assertEqual(403, self.client.post("/admin/providers/virustotal_api_key", data={"csrf": "fixture-csrf"}).status_code)
        self.sign_in(self.client, "admin", "owner@example.org")
        fixture_key = "example-credential-not-real"
        self.assertEqual(403, self.client.post("/admin/providers/virustotal_api_key", data={"secret": fixture_key}).status_code)
        self.assertEqual(303, self.client.post("/admin/providers/virustotal_api_key", data={"csrf": "fixture-csrf",
                             "secret": fixture_key, "enabled": "yes"}).status_code)
        self.assertNotIn(fixture_key.encode(), self.store.path.read_bytes())
        self.assertEqual(fixture_key, self.store.provider_overrides()["virustotal_api_key"])
        with patch("flask_web.account_routes.httpx.Client") as engine:
            engine.return_value.__enter__.return_value.get.return_value = httpx.Response(200,
                request=httpx.Request("GET", "http://127.0.0.1:8000/internal/status"), json={"status": "ok", "providers": {}})
            admin = self.client.get("/admin")
        self.assertEqual(200, admin.status_code)
        self.assertNotIn(fixture_key.encode(), admin.data)
        for path in ("/admin/directory", "/admin/content"):
            self.assertEqual(200, self.client.get(path).status_code)
        self.assertEqual(303, self.client.post(f"/admin/users/{unverified['id']}",
                         data={"csrf": "fixture-csrf", "suspended": "yes"}).status_code)
        self.assertIsNone(self.store.account(unverified["id"]))
        self.app.config["ADMIN_EMAIL"] = ""
        self.assertEqual(403, self.client.get("/admin").status_code)

    def test_admin_public_edits_render_and_dangerous_links_are_rejected(self):
        self.sign_in(self.client, "admin", "owner@example.org")
        self.assertEqual(303, self.client.post("/admin/content", data={"csrf": "fixture-csrf", "page": "faq", "lang": "en",
            "sections": json.dumps([{"title": "Updated heading", "body": "<script>should be escaped</script>"}])}).status_code)
        public = self.client.get("/tools/faq")
        self.assertIn(b"Updated heading", public.data)
        self.assertNotIn(b"<script>should be escaped", public.data)
        entity = self.store.directory()["entities"][0]
        self.assertEqual(303, self.client.post("/admin/directory", data={"csrf": "fixture-csrf", "entity": json.dumps(entity)}).status_code)
        entity["source_url"] = "javascript:void(0)"
        self.assertEqual(422, self.client.post("/admin/directory", data={"csrf": "fixture-csrf", "entity": json.dumps(entity)}).status_code)

    def test_saved_redirect_observation_stays_readable_after_removing_the_tool(self):
        account = self.sign_in(self.client, "reader", "reader@example.org")
        receipt = self.store.receipt(account['id'], {'scan_type': 'redirects', 'observation_status': 'observed'})
        self.store.save(account['id'], receipt)
        record = self.store.history(account['id'])[0]
        result = self.client.get('/profile/scans/' + record['id'])
        self.assertEqual(200, result.status_code)
        self.assertIn(b'Redirect observation', result.data)
        self.assertIn(b'href="/scan/link"', result.data)
        self.assertNotIn(b'href="/tools/redirects"', result.data)
