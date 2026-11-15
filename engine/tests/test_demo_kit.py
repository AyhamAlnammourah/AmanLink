import json
import unittest
import zipfile
from pathlib import Path

from core.email_scanner import scan_email
from core.file_scanner import scan_file
from core.link_scanner import scan_link
from core.message_analyzer import analyze_message
from core.qr_scanner import scan_qr


ROOT = Path(__file__).resolve().parents[2]
KIT = ROOT / "docs" / "demo-kit"


class DemoKitTest(unittest.TestCase):
    def test_link_and_sms_samples_have_expected_offline_findings(self):
        clean_url = (KIT / "links" / "benign.txt").read_text(encoding="utf-8").strip()
        suspicious_url = (KIT / "links" / "suspicious.txt").read_text(encoding="utf-8").strip()
        self.assertEqual("no_warning", scan_link(clean_url)["threat_level"])
        suspicious = scan_link(suspicious_url)
        self.assertEqual("potential_threat", suspicious["threat_level"])
        self.assertIn("userinfo", {item.get("id") for item in suspicious["signals"]})
        self.assertIn("example.org", suspicious_url)

        for language in ("en", "ar"):
            benign = (KIT / "sms" / f"benign_{language}.txt").read_text(encoding="utf-8")
            suspicious = (KIT / "sms" / f"suspicious_{language}.txt").read_text(encoding="utf-8")
            self.assertEqual("no_warning", analyze_message(benign, source="sms")["threat_level"])
            self.assertEqual("potential_threat", analyze_message(suspicious, source="sms")["threat_level"])

    def test_qr_pngs_decode_and_analyze_without_visiting_destinations(self):
        for name, expected in (("benign", "no_warning"), ("suspicious", "use_caution")):
            result = scan_qr((KIT / "qr" / f"{name}.png").read_bytes())
            self.assertEqual(expected, result["threat_level"])
            self.assertFalse(result["details"]["actions_performed"])
            self.assertEqual([], result["details"]["external_apis_used"])
            if name == "suspicious":
                self.assertIn("brand_subdomain", {item["signal"] for item in result["evidence"]})

    def test_files_are_inert_pdf_bytes_with_filename_signal_only(self):
        benign = (KIT / "files" / "student-handout.pdf").read_bytes()
        mislabeled = (KIT / "files" / "invoice.pdf.exe").read_bytes()
        self.assertEqual(benign, mislabeled)
        self.assertTrue(benign.startswith(b"%PDF-"))
        self.assertFalse(benign.startswith(b"MZ"))
        self.assertEqual("no_warning", scan_file(benign, "student-handout.pdf", "application/pdf")["threat_level"])
        result = scan_file(mislabeled, "invoice.pdf.exe", "application/octet-stream")
        self.assertEqual("potential_threat", result["threat_level"])
        self.assertIn("double_extension", {item["signal"] for item in result["evidence"]})

    def test_eml_and_pasted_copies_match_expected_claim_semantics(self):
        for name, expected in (("benign", "no_warning"), ("suspicious", "potential_threat")):
            eml = (KIT / "email" / f"{name}.eml").read_bytes()
            pasted = (KIT / "email" / f"paste_{name}.txt").read_bytes()
            self.assertEqual(eml, pasted)
            result = scan_email(eml)
            self.assertEqual(expected, result["threat_level"])
            self.assertEqual("not_performed", result["details"]["authentication_assessment"]["cryptographic_verification"]["status"])
            self.assertFalse(result["details"]["email_metadata"]["dns_requested"])

    def test_manifest_is_computed_metadata_only_and_covers_all_scanners(self):
        manifest = json.loads((KIT / "manifest.json").read_text(encoding="utf-8"))
        self.assertFalse(manifest["raw_inputs_in_manifest"])
        self.assertEqual("disabled", manifest["external_lookups"])
        self.assertEqual({"link", "sms", "qr", "file", "email"}, {row["scanner"] for row in manifest["outcomes"]})
        self.assertNotIn("url", " ".join(manifest.keys()).lower())
        self.assertNotIn("message", (KIT / "manifest.json").read_text(encoding="utf-8").lower())
        measured = {(row["scanner"], row["sample"]): row["verdict"] for row in manifest["outcomes"]}
        expected = {
            ("link", "benign"): "no_warning", ("link", "suspicious"): "potential_threat",
            ("sms", "benign_en"): "no_warning", ("sms", "suspicious_en"): "potential_threat",
            ("sms", "benign_ar"): "no_warning", ("sms", "suspicious_ar"): "potential_threat",
            ("qr", "benign"): "no_warning", ("qr", "suspicious"): "use_caution",
            ("file", "benign"): "no_warning", ("file", "suspicious"): "potential_threat",
            ("email", "benign"): "no_warning", ("email", "suspicious"): "potential_threat",
        }
        self.assertEqual(expected, measured)
        self.assertTrue(all(row["external_lookups"] == "not performed" for row in manifest["outcomes"]))

    def test_download_zip_contains_all_demo_assets(self):
        archive_path = ROOT / "docs" / "AmanLink_Demo_Kit.zip"
        with zipfile.ZipFile(archive_path) as archive:
            names = set(archive.namelist())
        for name in (
            "demo-kit/README.md", "demo-kit/manifest.json", "demo-kit/qr/benign.png",
            "demo-kit/qr/suspicious.png", "demo-kit/files/student-handout.pdf",
            "demo-kit/files/invoice.pdf.exe", "demo-kit/email/benign.eml",
            "demo-kit/email/suspicious.eml", "demo-kit/email/paste_suspicious.txt",
        ):
            self.assertIn(name, names)


if __name__ == "__main__":
    unittest.main()
