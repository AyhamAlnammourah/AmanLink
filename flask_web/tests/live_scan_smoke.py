"""Run explicitly against the localhost launch with synthetic fixtures only."""
import io
import re
import unittest
from pathlib import Path

import httpx
from PIL import Image


ROOT = Path(__file__).resolve().parents[2]


class LiveScanSmoke(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = httpx.Client(base_url="http://127.0.0.1:8080", trust_env=False,
                                  headers={"Connection": "close"}, timeout=30)
        response = cls.client.get("/tools")
        response.raise_for_status()
        cls.token = re.search(r'name="csrf" value="([^"]+)"', response.text)[1]
        cls.client.post("/language", data={"csrf": cls.token, "locale": "en"}, follow_redirects=True).raise_for_status()

    @classmethod
    def tearDownClass(cls):
        cls.client.close()

    def scan(self, route, fields=None, files=None, status=200):
        response = self.client.post(route, data={"csrf": self.token, **(fields or {})}, files=files)
        self.assertEqual(status, response.status_code, route)
        self.assertEqual("Flask", response.headers.get("X-AmanLink-Web"))
        return response

    def test_links_and_messages_show_real_evidence(self):
        link = self.scan("/scan/link", {"target": "example.org"})
        self.assertIn('Link Scan', link.text)
        self.assertIn('No warning from completed checks', link.text)
        self.assertIn("not requested", link.text)
        caution = self.scan("/scan/link", {"target": "http://example.org"})
        self.assertIn('Use caution', caution.text)
        for text, signs in [("See you at the library tomorrow.", ('no_warning',)),
                            ("Your account closes today. Send your verification code and pay immediately.",
                             ('use_caution', 'potential_threat'))]:
            with self.subTest(warnings=signs):
                message = self.scan("/tools/message", {"value": text, "source": "sms"})
                self.assertTrue(any(f'data-tone="{sign}"' in message.text for sign in signs))
                self.assertIn('data-report-section="message"', message.text)
                self.assertIn("Gemini", message.text)

    def test_upload_tools_render_and_image_scrub_downloads(self):
        stream = io.BytesIO()
        with Image.new("RGB", (8, 4), "blue") as image:
            image.save(stream, format="PNG")
        photo = {"file": ("synthetic.png", stream.getvalue(), "image/png")}
        file = self.scan("/tools/file", files=photo).text
        self.assertIn("VirusTotal", file)
        self.assertIn('data-report-section="file"', file)
        image = self.scan("/tools/image", files=photo).text
        self.assertIn("Image metadata inspection", image)
        self.assertIn('data-tone="observation"', image)
        clean = self.scan("/tools/image/scrub", files=photo)
        self.assertEqual("image/png", clean.headers.get("Content-Type"))
        qr_data = (ROOT / "laravel/tests/Fixtures/sample-qr.png").read_bytes()
        qr = self.scan("/tools/qr", files={"file": ("fixture.png", qr_data, "image/png")})
        self.assertIn("Decoded QR results", qr.text)
        auto = self.scan("/tools/auto", files={"file": ("fixture.png", qr_data, "image/png")})
        self.assertIn("Decoded QR results", auto.text)
        self.assertIn('data-report-section="qr"', auto.text)
        self.assertNotIn('data-report-section="file"', auto.text)
        eml = b"From: example@example.org\r\nTo: user@example.net\r\nSubject: Test\r\n\r\nFixture message.\r\n"
        email = self.scan("/tools/email", files={"file": ("fixture.eml", eml, "message/rfc822")})
        self.assertIn("Some checks were inconclusive", email.text)
        self.assertIn('data-report-section="email"', email.text)
        self.assertIn("DMARC", email.text)

    def test_other_checks_respect_scope(self):
        self.assertIn('data-tone="no_warning"', self.scan("/tools/auto", {"value": "https://example.org"}).text)
        self.scan("/tools/redirects", {"value": "https://example.org"}, status=404)

    def test_public_pages_and_private_access(self):
        public = ("/", "/tools", "/tools/auto", "/tools/target", "/scan/link", "/tools/message", "/tools/file", "/tools/qr",
                  "/tools/email", "/tools/image", "/tools/directory", "/tools/learn",
                  "/privacy", "/terms", "/how-we-judge", "/faq", "/accessibility", "/report-fraud",
                  "/about-the-project", "/contact", "/login")
        for path in public:
            with self.subTest(path=path):
                response = self.client.get(path, follow_redirects=True)
                self.assertEqual(200, response.status_code)
                self.assertIn('class="studio-footer"', response.text)
        for path in ("/profile", "/admin", "/history", "/account/settings"):
            response = self.client.get(path)
            self.assertEqual(303, response.status_code, path)
            self.assertEqual('/login', response.headers["location"])
        for path in ("/scan/domain", "/scan/breach", "/call", "/lab/defense", "/tools/domain",
                     "/tools/breach", "/tools/call", "/tools/lab", "/tools/redirects"):
            self.assertEqual(404, self.client.get(path).status_code, path)

    def test_target_analyzer_actual_local_results(self):
        for value, kind in [('https://example.org/path?q=test', 'url'), ('example.org', 'domain'),
                            ('192.0.2.70', 'ipv4'), ('2001:db8::70', 'ipv6')]:
            with self.subTest(kind=kind):
                result = self.client.post('/scan/link', data={'csrf': self.token, 'target': value},
                                          headers={'Accept': 'application/json'})
                self.assertEqual(200, result.status_code)
                report = result.json()
                self.assertEqual(kind, report['input_type'])
                self.assertTrue({'redirect_chain', 'url_analysis', 'domain_info', 'ip_info'} <= report.keys())
                if kind in {'ipv4', 'ipv6'}:
                    self.assertIsNone(report['url_analysis']['verdict'])
                else:
                    self.assertEqual('not_requested', report['redirect_chain']['status'])


if __name__ == "__main__":
    unittest.main()
