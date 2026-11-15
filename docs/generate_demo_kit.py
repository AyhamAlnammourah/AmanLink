"""Generate synthetic, inert demonstration samples and their measured local outcomes."""
from __future__ import annotations

import json
import sys
import zipfile
from email.message import EmailMessage
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "engine"
OUT = ROOT / "docs" / "demo-kit"
sys.path.insert(0, str(ENGINE))

import cv2
from core.email_scanner import scan_email
from core.file_scanner import scan_file
from core.link_scanner import scan_link
from core.message_analyzer import analyze_message
from core.qr_scanner import scan_qr


CLEAN_URL = "https://example.com/learn/security"
SUSPICIOUS_URL = "https://google.com@attacker.example.org/login/verify"
SUSPICIOUS_QR_URL = "https://google.attacker.example.org:8443/login/verify"


def make_pdf() -> bytes:
    """Create a tiny valid one-page PDF containing only a printed demo label."""
    content = b"BT /F1 16 Tf 72 700 Td (AmanLink synthetic benign demo handout) Tj ET\n"
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
        b"<< /Length " + str(len(content)).encode() + b" >>\nstream\n" + content + b"endstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    data = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for index, body in enumerate(objects, 1):
        offsets.append(len(data))
        data.extend(f"{index} 0 obj\n".encode() + body + b"\nendobj\n")
    xref = len(data)
    data.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode())
    for offset in offsets[1:]:
        data.extend(f"{offset:010d} 00000 n \n".encode())
    data.extend(f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return bytes(data)


def qr_png(payload: str) -> bytes:
    matrix = cv2.QRCodeEncoder_create().encode(payload)
    matrix = cv2.copyMakeBorder(matrix, 4, 4, 4, 4, cv2.BORDER_CONSTANT, value=255)
    matrix = cv2.resize(matrix, None, fx=8, fy=8, interpolation=cv2.INTER_NEAREST)
    ok, encoded = cv2.imencode(".png", matrix)
    if not ok:
        raise RuntimeError("OpenCV could not encode a demo QR PNG")
    return encoded.tobytes()


def email_bytes(*, suspicious: bool) -> bytes:
    message = EmailMessage()
    message["From"] = '"support@example.com" <sender@example.org>' if suspicious else "AmanLink Demo <updates@example.com>"
    message["To"] = "Student <student@example.net>"
    message["Subject"] = "URGENT: account suspended" if suspicious else "Presentation reminder"
    if suspicious:
        message["Reply-To"] = "collector@example.net"
        message["Authentication-Results"] = (
            "mx.example.net; spf=fail smtp.mailfrom=example.org; "
            "dkim=fail header.d=example.org; dmarc=fail header.from=example.org"
        )
        message.set_content(
            "Synthetic demonstration only. Your account will be suspended today. "
            "Provide your one-time password (OTP) now. Review: " + SUSPICIOUS_URL
        )
    else:
        message["Authentication-Results"] = (
            "mx.example.net; spf=pass smtp.mailfrom=example.com; "
            "dkim=pass header.d=example.com; dmarc=pass header.from=example.com"
        )
        message.set_content("Synthetic benign-content example. The presentation begins at 10:00.")
    return message.as_bytes(policy=message.policy.clone(linesep="\r\n"))


def record(scanner: str, sample: str, result: dict) -> dict:
    evidence = result.get("signals", result.get("evidence", result.get("indicators", [])))
    signals = sorted({str(item.get("id") or item.get("signal") or "") for item in evidence if isinstance(item, dict)} - {""})
    return {"scanner": scanner, "sample": sample, "verdict": result.get("threat_level", "inconclusive"),
            "signals": signals, "external_lookups": "not performed"}


def main() -> None:
    for folder in ("links", "sms", "qr", "files", "email"):
        (OUT / folder).mkdir(parents=True, exist_ok=True)

    (OUT / "links" / "benign.txt").write_text(CLEAN_URL + "\n", encoding="utf-8")
    (OUT / "links" / "suspicious.txt").write_text(SUSPICIOUS_URL + "\n", encoding="utf-8")

    sms = {
        "benign_en.txt": "Your appointment is tomorrow at 10:00. Reply STOP to unsubscribe.\n",
        "suspicious_en.txt": f"Security alert: your account will be closed today. Send your one-time password (OTP) to restore access. {SUSPICIOUS_URL}\n",
        "benign_ar.txt": "تذكير: موعدك غداً الساعة 10. لا تشارك رمز التحقق مع أي شخص.\n",
        "suspicious_ar.txt": f"تحذير عاجل: سيتم إيقاف حسابك اليوم. أرسل رمز التحقق وكلمة المرور لإعادة التفعيل. {SUSPICIOUS_URL}\n",
    }
    for name, body in sms.items():
        (OUT / "sms" / name).write_text(body, encoding="utf-8")

    (OUT / "qr" / "benign.png").write_bytes(qr_png(CLEAN_URL))
    (OUT / "qr" / "suspicious.png").write_bytes(qr_png(SUSPICIOUS_QR_URL))

    pdf = make_pdf()
    (OUT / "files" / "student-handout.pdf").write_bytes(pdf)
    # These exact bytes are a harmless PDF. Only the deliberately misleading
    # double-extension filename should trigger the scanner's filename signal.
    (OUT / "files" / "invoice.pdf.exe").write_bytes(pdf)

    clean_eml = email_bytes(suspicious=False)
    suspicious_eml = email_bytes(suspicious=True)
    (OUT / "email" / "benign.eml").write_bytes(clean_eml)
    (OUT / "email" / "suspicious.eml").write_bytes(suspicious_eml)
    (OUT / "email" / "paste_benign.txt").write_bytes(clean_eml)
    (OUT / "email" / "paste_suspicious.txt").write_bytes(suspicious_eml)

    outcomes = [
        record("link", "benign", scan_link(CLEAN_URL)),
        record("link", "suspicious", scan_link(SUSPICIOUS_URL)),
        *[record("sms", name.removesuffix(".txt"), analyze_message(text, source="sms")) for name, text in sms.items()],
        record("qr", "benign", scan_qr((OUT / "qr" / "benign.png").read_bytes())),
        record("qr", "suspicious", scan_qr((OUT / "qr" / "suspicious.png").read_bytes())),
        record("file", "benign", scan_file(pdf, "student-handout.pdf", "application/pdf")),
        record("file", "suspicious", scan_file(pdf, "invoice.pdf.exe", "application/octet-stream")),
        record("email", "benign", scan_email(clean_eml)),
        record("email", "suspicious", scan_email(suspicious_eml)),
    ]
    manifest = {"provenance": "synthetic local demo fixtures; not real user content",
                "external_lookups": "disabled", "raw_inputs_in_manifest": False, "outcomes": outcomes}
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    readme = """# AmanLink Demo Kit / حزمة عرض AmanLink

## Safety / السلامة

All samples are synthetic. The URLs use reserved `example.com` / `example.org` names and are intended for offline rule checks. Do not enable redirect observation or external reputation lookups for this kit. No sample captures credentials or contacts a real organization.

جميع العينات اصطناعية. الروابط تستخدم نطاقات أمثلة محجوزة ومخصصة للفحص المحلي. لا تفعّل تتبع التحويلات أو استعلامات السمعة الخارجية لهذه الحزمة. لا تجمع أي عينة بيانات دخول ولا تتصل بجهة حقيقية.

`files/invoice.pdf.exe` contains the same inert PDF bytes as `student-handout.pdf`; only its filename is suspicious. **Upload it to File Analysis only; never run or open it.** It is not malware and does not contain executable code.

يحتوي `files/invoice.pdf.exe` على بايتات PDF سليمة مثل `student-handout.pdf`؛ الاسم فقط مضلل. **ارفعه إلى فحص الملفات فقط ولا تشغّله أو تفتحه.** ليس برمجية خبيثة ولا يحتوي على شيفرة قابلة للتنفيذ.

## Suggested demo / خطوات العرض

1. Scan `links/benign.txt` and `links/suspicious.txt` in Link Scan. The suspicious URL uses the `@` user-info pattern to show that the real host is the part after `@`.
2. Paste each SMS text into Message Lab; try the English and Arabic benign and suspicious examples.
3. Upload both QR PNGs in QR Scan. QR decoding extracts the reserved URL and does not visit it; the suspicious-domain example is expected to raise caution rather than prove phishing.
4. Upload the two files to File Analysis. The PDF is benign-content; the double extension should produce a filename/content warning.
5. Upload each `.eml` to Email Analysis. For pasted-email flow, copy all content of `paste_*.txt`, including headers, into the email/header input.
6. Keep every external-provider consent unchecked. Compare the app's displayed evidence with `manifest.json`, which is generated from the current local scanners.

امسح الرابطين، ثم جرّب رسائل SMS، وصور QR، والملفين، وأخيرًا ملفي `.eml`. لاختبار اللصق، انسخ محتوى `paste_*.txt` كاملًا مع الترويسات. اترك موافقات الخدمات الخارجية غير محددة. قارن الأدلة الظاهرة مع `manifest.json` الناتج مباشرة من المحللات المحلية.

## Interpretation / تفسير النتائج

`no_warning` means only that no local rule matched this synthetic sample. A warning reflects a matching indicator, not proof of fraud or malware. Email `Authentication-Results` are untrusted header claims; the tool does not cryptographically verify these samples. AmanLink is a phishing/social-engineering triage platform, **not a scanner for SQL injection, XSS, or other web-application vulnerabilities**. The suspicious link is a harmless phishing-pattern simulation, not a live vulnerable website.

`no_warning` تعني فقط أن القواعد المحلية لم تطابق العينة. والتحذير مؤشر يحتاج مراجعة، وليس إثباتًا للاحتيال أو البرمجية الخبيثة. ترويسات `Authentication-Results` ادعاءات غير موثوقة ولا يجري التحقق منها تشفيريًا. AmanLink منصة لفرز مؤشرات التصيد والهندسة الاجتماعية، **وليست ماسحًا لثغرات SQL injection أو XSS أو ثغرات تطبيقات الويب**. الرابط المريب محاكاة آمنة لنمط تصيد، وليس موقعًا حيًا ضعيفًا.
"""
    (OUT / "README.md").write_text(readme, encoding="utf-8")
    archive_path = ROOT / "docs" / "AmanLink_Demo_Kit.zip"
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(OUT.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(OUT.parent))
    print(f"Generated {len(outcomes)} measured sample outcomes under {OUT}")
    print(f"Packaged demo kit at {archive_path}")


if __name__ == "__main__":
    main()
