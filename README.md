# AmanLink | أمان لينك

أمان لينك يساعدك على مراجعة الروابط والرسائل والملفات والبريد ورموز QR والبيانات الوصفية للصور. يعرض نتائج الفحوص والأدلة المتاحة بالعربية والإنجليزية. تبدأ الفحوص محليًا، وتحتاج الاستعلامات الخارجية إلى موافقة المستخدم.

واجهة الموقع مبنية بـ Flask وReact. ينفّذ FastAPI الفحوص عبر اتصال خاص، وتحفظ SQLite بيانات الحسابات والبيانات الوصفية للفحوصات. يعرض تقرير الروابط مقتطفًا من نص الصفحة عند توفره.

AmanLink reviews links, messages, files, email, QR codes, and image metadata. It presents scan evidence in Arabic and English. Scans start locally, and external lookups require the user's consent.

Flask and React serve the website. FastAPI runs the scans on a private connection, and SQLite stores account and scan metadata. Link reports show a text excerpt when one is available.

[طريقة التشغيل · How to run](RUN.md)
