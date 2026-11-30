"""Bilingual descriptions of the checks offered by the scanner forms."""

SCAN_FORM_COPY = {
    "en": {
        "history": "Saved scan history",
        "checks": "Checks can include",
        "link": {
            "items": ("DNS lookups", "Google Safe Browsing", "VirusTotal", "Redirects"),
        },
        "message": {
            "items": ("Scam indicators", "Links in the message", "Optional Google Gemini review"),
            "scope": "Local rules look for signals such as urgency, impersonation and requests for sensitive information. Review any text extracted from a screenshot before scanning.",
        },
        "file": {
            "items": ("File type", "SHA-256 fingerprint", "Optional VirusTotal lookup"),
            "scope": "The scan reads file properties and looks for suspicious indicators without opening the file as a program.",
        },
        "email": {
            "items": ("Sender and headers", "Links and attachment names", "Optional SPF and DMARC lookups"),
            "scope": "The scan reads signals from the uploaded message. DNS lookups describe the domain’s current policy. The report separates that policy from authentication claims in the email headers.",
        },
        "image": {
            "items": ("Image format and dimensions", "Embedded metadata", "Location tags"),
            "scope": "Inspect the metadata your image contains or export a PNG with metadata removed. Visible details in the image remain visible.",
        },
        "qr": {
            "items": ("QR decoding", "Destination analysis", "Optional URL reputation on upload"),
            "scope": "Images and decoded values are discarded after the check. The camera only runs when you start it.",
        },
        "auto": {
            "items": ("Link analysis", "Message analysis", "File and QR checks"),
            "scope": "The scan selects a check based on the detected input. Email files and ambiguous inputs need the dedicated tool.",
        },
    },
    "ar": {
        "history": "سجل الفحوص المحفوظة",
        "checks": "الفحوص التي قد تُجرى",
        "link": {
            "items": ("استعلامات DNS", "Google Safe Browsing", "VirusTotal", "وجهات التحويل"),
        },
        "message": {
            "items": ("مؤشرات الاحتيال", "الروابط في الرسالة", "مراجعة اختيارية عبر Google Gemini"),
            "scope": "تبحث القواعد المحلية عن مؤشرات مثل الاستعجال وانتحال الهوية وطلب معلومات حساسة. راجع النص المستخرج من لقطة الشاشة قبل الفحص.",
        },
        "file": {
            "items": ("نوع الملف", "بصمة SHA-256", "استعلام اختياري عبر VirusTotal"),
            "scope": "يقرأ الفحص خصائص الملف ويبحث عن مؤشرات مريبة دون تشغيله.",
        },
        "email": {
            "items": ("المرسل والترويسات", "الروابط وأسماء المرفقات", "استعلامات SPF وDMARC الاختيارية"),
            "scope": "يقرأ الفحص المؤشرات من الرسالة المرفوعة. تصف استعلامات DNS سياسة النطاق الحالية. يعرض التقرير هذه السياسة بشكل منفصل عن نتائج المصادقة المذكورة في ترويسات الرسالة.",
        },
        "image": {
            "items": ("صيغة الصورة وأبعادها", "البيانات الوصفية المضمنة", "بيانات الموقع"),
            "scope": "اطّلع على البيانات الوصفية الموجودة في الصورة أو نزّل نسخة PNG بعد إزالتها. تبقى التفاصيل المرئية في الصورة ظاهرة.",
        },
        "qr": {
            "items": ("قراءة رمز QR", "تحليل الوجهة", "فحص اختياري لسمعة الرابط عند رفع الصورة"),
            "scope": "تُحذف الصور والقيم المقروءة بعد الفحص. تعمل الكاميرا فقط عند تشغيلها.",
        },
        "auto": {
            "items": ("تحليل الروابط", "تحليل الرسائل", "فحص الملفات ورموز QR"),
            "scope": "يختار الفحص الأداة بحسب نوع المدخل المكتشف. لملفات البريد والمدخلات الملتبسة استخدم الأداة المتخصصة.",
        },
    },
}
