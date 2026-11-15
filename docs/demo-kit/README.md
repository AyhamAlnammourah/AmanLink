# AmanLink Demo Kit / حزمة عرض AmanLink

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
