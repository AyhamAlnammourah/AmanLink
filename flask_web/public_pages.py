"""Bilingual public material for the Flask site."""
import json
from pathlib import Path

DATA = Path(__file__).with_name("data")
PUBLIC = {lang: json.loads((DATA / f"public.{lang}.json").read_text(encoding="utf-8"))
          for lang in ("ar", "en")}
TOOL_DETAILS = {lang: json.loads((DATA / f"tool_details.{lang}.json").read_text(encoding="utf-8"))
                for lang in ("ar", "en")}
# The original public sections live in the locale exports. These sections
# describe behavior that changed when Flask replaced the account-based site.
SECTIONS = {
    "privacy": [
        ("Inputs and results", "All scans are available to guests. We process submitted content for the requested check without retaining raw inputs. Signed-in users can separately choose to save the tool, verdict, evidence count and time. This metadata can be exported or deleted from the profile.",
         "المدخلات والنتائج", "كل الفحوص متاحة للزوار. نعالج المحتوى للفحص المطلوب دون الاحتفاظ بالمدخلات الخام. يستطيع المستخدم المسجّل اختيار حفظ الأداة والنتيجة وعدد الأدلة والوقت بشكل منفصل، وتصدير هذه البيانات الوصفية أو حذفها من الملف الشخصي."),
        ("Language and session", "An essential signed browser cookie keeps your language, account identifier and optional sign-in expiry. It protects forms and contains no scan content.",
         "اللغة والجلسة", "يحفظ ملف ارتباط أساسي موقّع اللغة ومعرّف الحساب ووقت انتهاء الدخول الاختياري. يحمي النماذج ولا يتضمن محتوى الفحص."),
        ("Optional Google sign-in", "Google sign-in verifies your identity. We store a hashed subject identifier, display name, verified email and account settings. Google tokens are discarded. Sign-in is needed for saving history and account settings, and the configured administrator can manage accounts and public content. You can delete your Flask account in the profile.",
         "الدخول الاختياري بحساب Google", "يتحقق الدخول بحساب Google من هويتك. نحفظ بصمة معرّف الهوية والاسم الظاهر والبريد المتحقق منه وإعدادات الحساب. نتخلص من رموز Google. يلزم الدخول لحفظ السجل وإعدادات الحساب، ويمكن للمسؤول المُعيّن إدارة الحسابات والمحتوى العام. تستطيع حذف حساب Flask من الملف الشخصي."),
        ("Image and file handling", "The scanning engine processes uploads for the current request. The image privacy tool can produce a clean PNG for you to download.",
         "معالجة الصور والملفات", "يعالج محرك الفحص الملفات المرفوعة للطلب الحالي. تتيح أداة خصوصية الصور تنزيل نسخة PNG منظّفة."),
    ],
    "faq": [
        ("Do you save my message or QR image?", "The app does not keep raw messages, uploaded images or QR contents after the request. Copy any guidance you want to keep yourself.",
         "هل تحفظون رسالتي أو صورة QR؟", "لا يحتفظ التطبيق بالرسائل الخام أو الصور المرفوعة أو محتويات QR بعد الطلب. يمكنك نسخ الإرشادات التي تريد الاحتفاظ بها."),
        ("Can I use the camera?", "The camera runs only when you start it. On supported browsers, review the decoded value before submitting. Upload an image if the browser cannot decode from the camera.",
         "هل يمكن استخدام الكاميرا؟", "تعمل الكاميرا فقط عند تشغيلها. في المتصفحات المدعومة، راجع القيمة المقروءة قبل إرسالها. ارفع صورة إذا تعذّرت القراءة بالكاميرا."),
    ],
    "about-the-project": [
        ("Project idea", "AmanLink is a graduation project for understanding potential digital fraud. It brings link, message, QR, email and file checks together in Arabic and English.",
         "فكرة المشروع", "أمان لينك مشروع تخرّج لفهم مؤشرات الاحتيال الرقمي المحتمل. يجمع فحوص الروابط والرسائل وQR والبريد والملفات بالعربية والإنجليزية."),
        ("Architecture", "React renders the interface, Flask handles pages and forms, and a local FastAPI service runs the scanners. The site separates the reported verdict from gaps in coverage.",
         "البنية", "تعرض React الواجهة، ويدير Flask الصفحات والنماذج، ويشغّل FastAPI محليًا أدوات الفحص. يفصل الموقع نتيجة الفحص عن الفحوص التي تعذّر إتمامها."),
        ("Evidence and evaluation", "Review the signal, explanation and source attached to a result. Incomplete checks remain explicit. A result is guidance from observed evidence and does not establish safety or a real compromise.",
         "الأدلة والتقييم", "راجع المؤشر والتفسير والمصدر المرفق بالنتيجة. تظهر الفحوص غير المكتملة بوضوح. النتيجة إرشاد مبني على أدلة مرصودة ولا تثبت الأمان أو وقوع اختراق فعلي."),
    ],
    "contact": [
        ("Questions about a result", "Include the tool name and explain what you need help understanding. Leave out scan inputs, passwords, codes and payment details.",
         "أسئلة عن نتيجة الفحص", "اذكر اسم الأداة وما تحتاج إلى فهمه. تجنّب إرسال مدخلات الفحص أو كلمات المرور أو الرموز أو بيانات الدفع."),
        ("Report a site or accessibility issue", "Describe the page, your browser and the step where the problem occurred. If you send a screenshot, remove private information first.",
         "الإبلاغ عن مشكلة في الموقع أو الوصول", "صف الصفحة والمتصفح والخطوة التي ظهرت فيها المشكلة. إذا أرسلت لقطة شاشة، احذف المعلومات الخاصة منها أولًا."),
        ("Report suspected fraud", "Use the reviewed directory and the reporting guidance to find the appropriate organization and verify its public channel.",
         "الإبلاغ عن احتيال محتمل", "استخدم الدليل المُراجع وإرشادات الإبلاغ للعثور على الجهة المناسبة والتحقّق من قناتها العامة."),
    ],
    "accessibility": [
        ("Language and layout", "Arabic uses right-to-left reading order and English uses left-to-right. The language switch is in the header.",
         "اللغة واتجاه القراءة", "تُعرض العربية من اليمين إلى اليسار والإنجليزية من اليسار إلى اليمين. زر اللغة موجود في الترويسة."),
        ("Keyboard and focus", "Use Tab to move through controls and the skip link to reach the main content. Forms have text labels and results explain their status in text.",
         "لوحة المفاتيح والتركيز", "استخدم Tab للتنقل بين عناصر التحكم، ورابط التخطي للوصول إلى المحتوى. للنماذج تسميات نصية وتشرح النتائج حالتها كتابةً."),
        ("Motion and devices", "Animated pages have a pause control and respect the device's reduced-motion setting. Use Contact to find out how to describe an accessibility issue.",
         "الحركة والأجهزة", "توفر الصفحات المتحركة زر إيقاف وتراعي إعداد تقليل الحركة على الجهاز. راجع صفحة التواصل لمعرفة كيفية وصف مشكلة في الوصول."),
    ],
    "report-fraud": [
        ("Verify the reporting channel", "Find the institution in the directory. Check its published source and use a contact method you found independently.",
         "تحقّق من قناة الإبلاغ", "ابحث عن الجهة في الدليل، وراجع المصدر المنشور واستخدم وسيلة اتصال تحقّقت منها بشكل مستقل."),
        ("When payment information is involved", "If you shared card details or transferred money, contact your bank through its official channel. Keep relevant evidence privately for the organization that handles your report.",
         "عند مشاركة بيانات دفع", "إذا شاركت بيانات البطاقة أو حوّلت أموالًا، تواصل مع بنكك عبر قناته الرسمية. احتفظ بالأدلة ذات الصلة بشكل خاص للجهة المسؤولة عن البلاغ."),
    ],
}


def document(page, locale):
    base = PUBLIC[locale]["legal"][page]
    offset = 0 if locale == "en" else 2
    sections = [*base["sections"], *[(item[offset], item[offset + 1]) for item in SECTIONS.get(page, ())]]
    return base["title"], sections
