from docx import Document
from docx.shared import Inches, Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.style import WD_STYLE_TYPE
from pathlib import Path
import re

OUT = Path("docs/AmanLink_Graduation_Project_Report_Preliminary_and_Chapter_1.docx")
doc = Document()
sec = doc.sections[0]
sec.page_width = Inches(8.5)
sec.page_height = Inches(11)
sec.left_margin = Cm(3.5)
sec.right_margin = Cm(2.5)
sec.top_margin = Cm(2.5)
sec.bottom_margin = Cm(2.5)

# Academic body defaults
styles = doc.styles
normal = styles["Normal"]
normal.font.name = "Times New Roman"
normal.font.size = Pt(12)
normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
normal.paragraph_format.line_spacing = 1.5
normal.paragraph_format.space_after = Pt(6)
for name, size in [("Title", 20), ("Heading 1", 16), ("Heading 2", 14), ("Heading 3", 12)]:
    st = styles[name]
    st.font.name = "Times New Roman"
    st._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    st.font.size = Pt(size)
    st.font.bold = True
    st.font.color.rgb = __import__("docx").shared.RGBColor(0, 0, 0)
    st.paragraph_format.keep_with_next = True
    st.paragraph_format.space_before = Pt(12 if name != "Title" else 0)
    st.paragraph_format.space_after = Pt(6)
styles["Heading 1"].paragraph_format.page_break_before = True

# Footer with page number field
footer = sec.footer.paragraphs[0]
footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
footer.add_run("AmanLink  |  Graduation Project  |  ")
fld = OxmlElement("w:fldSimple")
fld.set(qn("w:instr"), "PAGE")
footer._p.append(fld)

def set_cell_shading(cell, fill="E8EEF5"):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)

def set_repeat_table_header(row):
    trPr = row._tr.get_or_add_trPr()
    tblHeader = OxmlElement("w:tblHeader")
    tblHeader.set(qn("w:val"), "true")
    trPr.append(tblHeader)

def set_bidi(p, align=WD_ALIGN_PARAGRAPH.RIGHT):
    p.alignment = align
    pPr = p._p.get_or_add_pPr()
    bidi = OxmlElement("w:bidi")
    bidi.set(qn("w:val"), "1")
    pPr.append(bidi)
    for run in p.runs:
        rPr = run._r.get_or_add_rPr()
        rtl = OxmlElement("w:rtl")
        rtl.set(qn("w:val"), "1")
        rPr.append(rtl)

def add_p(text="", style=None, align=None, bold_prefix=None):
    p = doc.add_paragraph(style=style)
    if bold_prefix and text.startswith(bold_prefix):
        p.add_run(bold_prefix).bold = True
        p.add_run(text[len(bold_prefix):])
    else:
        p.add_run(text)
    if align is not None:
        p.alignment = align
    return p

def add_center(text, size=None, bold=False):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(text)
    r.bold = bold
    if size:
        r.font.size = Pt(size)
    r.font.name = "Times New Roman"
    return p

def add_heading(text, level=1):
    return doc.add_heading(text, level=level)

def add_table(headers, rows, widths=None):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_repeat_table_header(t.rows[0])
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]
        c.text = h
        set_cell_shading(c)
        c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        for r in c.paragraphs[0].runs:
            r.bold = True
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = val
            cells[i].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    if widths:
        for row in t.rows:
            for i, width in enumerate(widths):
                row.cells[i].width = Inches(width)
    return t

def add_toc_field():
    p = doc.add_paragraph()
    r = p.add_run()
    begin = OxmlElement("w:fldChar"); begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText"); instr.set(qn("xml:space"), "preserve"); instr.text = ' TOC \\o "1-2" \\h \\z \\u '
    separate = OxmlElement("w:fldChar"); separate.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t"); text.text = "Open in Microsoft Word and update the Table of Contents field."
    end = OxmlElement("w:fldChar"); end.set(qn("w:fldCharType"), "end")
    r._r.append(begin); r._r.append(instr); r._r.append(separate); r._r.append(text); r._r.append(end)

# Cover
for _ in range(2): add_center("")
add_center("ZARQA UNIVERSITY", 16, True)
add_center("Faculty of Information Technology", 14, True)
add_center("Department of Cybersecurity", 14, True)
for _ in range(2): add_center("")
p = doc.add_paragraph(style="Title")
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.add_run("AmanLink: A Privacy-Preserving Bilingual Platform for Rule-Based Phishing and Social-Engineering Risk Analysis")
add_center("Graduation Project Report", 16, True)
add_center("Project category: Web Security and Cybersecurity Risk Analysis", 12, False)
for _ in range(2): add_center("")
add_center("Submitted in partial fulfillment of the requirements for the degree of", 12)
add_center("[Degree / Programme Name]", 12, True)
for _ in range(2): add_center("")
add_center("Prepared by", 12, True)
add_center("[Student Name]  |  [University ID]", 12)
add_center("Supervisor: [Supervisor Name]", 12)
for _ in range(2): add_center("")
add_center("Zarqa, Jordan", 12)
add_center("[Academic Year]", 12)
doc.add_page_break()

# Declaration
add_heading("Declaration and Authorization", 1)
add_p("Student Declaration", "Heading 2")
add_p("I declare that, subject to the acknowledgements and references stated in the completed report, this project report represents work undertaken by the named student(s) for the stated academic purpose. Material drawn from other sources is identified and cited. I understand that this declaration must be reviewed for accuracy and signed by the student(s) before submission.")
add_p("Student name: [Student Name]")
add_p("University ID: [University ID]")
add_p("Signature: ______________________________    Date: __________________")
add_p("Supervisor Authorization", "Heading 2")
add_p("The supervisor review and authorization fields below are reserved for completion by the assigned supervisor. Their presence in this draft does not indicate institutional approval.")
add_p("Supervisor name: [Supervisor Name]")
add_p("Signature: ______________________________    Date: __________________")
add_p("Department / committee authorization: ______________________________________________")
doc.add_page_break()

# English abstract
add_heading("Abstract", 1)
add_p("AmanLink is a bilingual web platform designed to help users examine potential phishing and social-engineering indicators across links, text messages, files, QR codes, email headers, domains, and selected data-breach lookups. The platform addresses a practical problem: suspicious content is encountered through multiple channels, while isolated checks and unexplained verdicts can encourage users to overestimate what a scanner has established. AmanLink combines a Laravel web application with a Python FastAPI scanning engine. Local checks apply explainable, rule-based analysis; selected external intelligence lookups are available only when the user provides the relevant consent. Results are presented as guidance with evidence and explicit coverage or availability information. The system is designed to keep ordinary scan persistence metadata-only and to avoid retaining raw messages, files, email content, screenshots, or QR destinations. A separately consented encrypted feedback-sample path is constrained by data type and expiry policy. The interface also provides larger text, simpler result guidance, and optional spoken summaries for older adults and people with less digital confidence; this support has not yet been validated in a user study. This report defines the project problem, objectives, scope, assumptions, and ethical boundaries. It treats the implemented platform as a rule-based decision-support prototype rather than a trained classifier or a guarantee that content is safe. Evaluation claims distinguish authored synthetic regression data from independent field evidence. The project’s contribution is an integrated, privacy-conscious workflow that makes uncertainty and evidence visible across common user-facing attack surfaces.")
add_p("Keywords: phishing; social engineering; privacy; explainable rules; FastAPI; Laravel; cybersecurity awareness")
doc.add_page_break()

# Arabic abstract
add_heading("الملخص", 1)
ar = add_p("أمان لينك منصة ويب ثنائية اللغة تهدف إلى مساعدة المستخدمين على فحص مؤشرات التصيد الاحتيالي والهندسة الاجتماعية في الروابط والرسائل النصية والملفات ورموز الاستجابة السريعة وترويسات البريد الإلكتروني والنطاقات وبعض عمليات البحث عن تسرب البيانات. تعالج المنصة مشكلة عملية تتمثل في وصول المحتوى المشبوه عبر قنوات متعددة، مع احتمال أن تؤدي الفحوص المنفصلة أو الأحكام غير المفسرة إلى المبالغة في تقدير ما أثبته الفاحص فعلياً. تجمع أمان لينك بين تطبيق ويب مبني بإطار Laravel ومحرك فحص بلغة Python باستخدام FastAPI. تعتمد الفحوص المحلية على قواعد قابلة للتفسير، ولا تُستخدم بعض خدمات المعلومات الخارجية إلا بعد موافقة المستخدم على الفحص المعني. تُعرض النتائج بوصفها إرشادات مدعومة بالأدلة، مع توضيح نطاق الفحص وتوافر مصادره. صُممت المنصة بحيث تقتصر السجلات المعتادة على بيانات وصفية، وألا تحتفظ بنصوص الرسائل أو الملفات أو محتوى البريد أو لقطات الشاشة أو وجهات رموز الاستجابة السريعة الخام. ويوجد مسار منفصل ومشروط بموافقة صريحة لحفظ عينات تغذية راجعة مشفرة، ضمن أنواع بيانات وفترة احتفاظ محددين. وتوفر الواجهة تكبير النص والإرشادات المبسطة والملخصات الصوتية الاختيارية لكبار السن ومن تقل خبرتهم الرقمية، دون الادعاء بأن هذه الملاءمة اختُبرت بدراسة مستخدمين. يحدد هذا التقرير المشكلة والأهداف والنطاق والافتراضات والضوابط الأخلاقية للمشروع. ويُقيّم النظام بوصفه أداة دعم قرار قائمة على قواعد، لا مصنفاً مدرباً ولا ضماناً لسلامة المحتوى. وتُميز نتائج التقييم بين بيانات الانحدار الاصطناعية المعدّة يدوياً والأدلة الميدانية المستقلة. وتتمثل مساهمة المشروع في دمج سير عمل يراعي الخصوصية ويعرض الأدلة وحدود اليقين عبر قنوات الهجوم الشائعة.")
set_bidi(ar)
add_p("الكلمات المفتاحية: التصيد الاحتيالي؛ الهندسة الاجتماعية؛ الخصوصية؛ القواعد القابلة للتفسير؛ FastAPI؛ Laravel؛ التوعية بالأمن السيبراني")
doc.add_page_break()

# Contents and front matter lists
add_heading("Table of Contents", 1)
add_toc_field()
add_p("The report structure is planned for five chapters. Only the preliminary pages and Chapter 1 are included in this installment; later chapters will be drafted after approval.")
doc.add_page_break()
add_heading("List of Figures", 1)
add_p("No figures are included in this installment. Use-case, sequence, and data-flow diagrams are planned for Chapter 3.")
doc.add_page_break()
add_heading("List of Tables", 1)
add_p("Table 1.1  Project objectives and verification evidence")
add_p("Table 1.2  Scope boundaries and interpretation")
doc.add_page_break()
add_heading("List of Abbreviations", 1)
add_table(["Abbreviation", "Full form"], [
("API", "Application Programming Interface"),
("ASGI", "Asynchronous Server Gateway Interface"),
("CSF", "Cybersecurity Framework"),
("DKIM", "DomainKeys Identified Mail"),
("DMARC", "Domain-based Message Authentication, Reporting, and Conformance"),
("DNS", "Domain Name System"),
("FastAPI", "Python web framework for API development"),
("HIBP", "Have I Been Pwned"),
("HTTP / HTTPS", "Hypertext Transfer Protocol / Secure"),
("JSON", "JavaScript Object Notation"),
("Laravel", "PHP web application framework"),
("NIST", "National Institute of Standards and Technology"),
("OAuth", "Open Authorization"),
("QR", "Quick Response"),
("SHA-256", "Secure Hash Algorithm 256-bit"),
("SPF", "Sender Policy Framework"),
("TLS", "Transport Layer Security"),
("URL", "Uniform Resource Locator"),
("UI", "User Interface"),
])
doc.add_page_break()

# Chapter 1
add_heading("Chapter 1  Introduction", 1)
add_heading("1.1 Background", 2)
add_p("Digital communication has made it easy for individuals to receive links, attachments, QR codes, and account-related messages through email, SMS, social platforms, and web pages. These channels are also used to deliver phishing and other social-engineering attempts. Such attempts rely not only on technical weaknesses but also on persuasion: an attacker may imitate a trusted organization, create urgency, request credentials or payment, or direct a person to an unexpected destination. CISA identifies shortened or untrusted URLs, mismatched sender addresses, urgent language, requests for personal or financial information, and unexpected attachments as warning signs, while recommending independent verification and reporting [1]. These signs are useful indicators, but no single one proves malicious intent.")
add_p("A security tool that examines user-facing content therefore needs to balance detection assistance with epistemic restraint. A suspicious lexical pattern, an unusual URL structure, or a mismatch between visible text and a decoded QR destination can support a cautionary assessment. It cannot by itself prove who sent the content, whether a website is currently compromised, or whether a message is fraudulent. Conversely, the absence of known warning signs does not establish that content is trustworthy. A defensible system must expose the evidence it used, identify checks that were unavailable or not performed, and present its result as guidance rather than a guarantee.")
add_p("AmanLink is an implemented bilingual web platform intended to support this kind of user-centered examination. The project combines a Laravel application, which provides the web experience and coordinates scans, with a Python FastAPI engine that contains reusable scanner logic. The platform covers several input classes, including links, messages, files, QR codes, email headers, and domain or breach context. Its local checks are rule-based and designed to provide explainable signals. External services such as reputation or breach providers are optional and subject to consent for the relevant lookup. The project also emphasizes privacy: ordinary scan records retain metadata rather than raw submitted content, and the interface identifies limitations such as incomplete provider coverage.")
add_p("The project is positioned within the broader risk-management view represented by NIST Cybersecurity Framework (CSF) 2.0. The framework organizes cybersecurity outcomes into Govern, Identify, Protect, Detect, Respond, and Recover functions, and is intended to help organizations understand, assess, prioritize, and communicate risk [2]. AmanLink is a small user-facing support tool that may contribute to awareness and detection-oriented activities; it does not implement an organizational cybersecurity program or claim conformance with the full framework.")
add_heading("1.2 Project Title and Category", 2)
add_p("Project title: AmanLink: A Privacy-Preserving Bilingual Platform for Rule-Based Phishing and Social-Engineering Risk Analysis.")
add_p("Project category: Web Security and Cybersecurity Risk Analysis, with emphasis on phishing and social-engineering awareness, explainable local scanning, privacy-preserving data handling, and consent-based threat-intelligence enrichment.")
add_heading("1.3 Problem Statement", 2)
add_p("Users encounter potentially deceptive content across heterogeneous channels. A link may appear in a message; a QR code may conceal a destination; an email header may contain sender claims that are not equivalent to cryptographic authentication; a file may require inspection without uploading its contents to a third party. A user who must switch among unrelated tools may receive inconsistent signals, fail to understand what each check actually established, or disclose sensitive content without recognizing the privacy consequences.")
add_p("The engineering problem addressed by this project is to provide a unified, bilingual workflow that analyzes selected indicators from multiple content types, presents evidence in a way that can be reviewed by a non-specialist, and communicates uncertainty and coverage. The system must also limit the amount of sensitive data persisted and require explicit consent before selected external lookups. The problem is not framed as the complete prevention of phishing, a replacement for endpoint or mail security, or the automatic determination of sender legitimacy. Rather, it concerns the design and implementation of a practical decision-support platform whose outputs are constrained by the evidence available to its checks.")
add_p("The primary intended audience includes older adults and people with limited confidence using digital services. This is an inclusive design target, not an assumption that every older adult has the same abilities or needs. The interface already provides a caregiver-guided setup, text-size adjustment up to 200%, simpler result guidance, and optional spoken summaries. The project has not yet completed a controlled usability study with this audience.")
add_p("The following research question guides this report: How can a privacy-conscious, accessible web platform combine explainable, rule-based checks across common phishing and social-engineering channels while clearly communicating evidence, incomplete coverage, and the limits of each result to users with different levels of digital experience?")
add_heading("1.4 Aim and Objectives", 2)
add_p("The overall aim is to design, implement, and evaluate AmanLink as a bilingual, privacy-conscious platform that assists older adults and other users in reviewing potential phishing and social-engineering indicators across common digital channels, with accessible presentation options and clear, actionable guidance.")
add_p("The specific objectives are:")
for x in [
"Develop a web workflow that accepts supported input types and routes each request to reusable scan services and engine modules.",
"Implement local rule-based checks that produce a permitted risk verdict together with evidence and Arabic and English explanations.",
"Integrate selected external intelligence lookups behind explicit, feature-specific user consent and report unavailable provider coverage transparently.",
"Reduce privacy exposure by avoiding raw-content persistence in ordinary scan history, reports, and logs, while restricting any separately consented feedback-sample workflow.",
"Provide a consistent bilingual interface with Arabic right-to-left and English left-to-right presentation for results, limitations, errors, and consent notices.",
"Support users with different digital-confidence and presentation needs through a caregiver-guided setup, adjustable text size, simpler result guidance, and optional spoken summaries.",
"Evaluate functional behavior, privacy properties, security controls, and scanner performance with documented test cases, while distinguishing synthetic regression results from independent field evidence."
]:
    doc.add_paragraph(x, style="List Number")
add_table(["Objective", "Planned evidence for later evaluation"], [
("Reusable scanning workflow", "Architecture trace and service/engine integration tests."),
("Evidence-based rule output", "Unit and feature tests for scanner signals, verdicts, and bilingual explanations."),
("Consent and provider transparency", "Tests for consent gates, unavailable providers, and coverage reporting."),
("Privacy-conscious persistence", "Database and export tests showing raw content is excluded from ordinary case snapshots."),
("Bilingual usability", "Arabic RTL / English LTR interface checks and translated error-state review."),
("Accessible presentation", "Preference/route tests and a future ethics-approved task study; no user-study result is claimed."),
("Evaluation discipline", "Per-scanner metrics with dataset provenance and explicit sample/coverage limitations."),
])
add_p("Table 1.1  Project objectives and verification evidence")
add_heading("1.5 Significance of the Project", 2)
add_p("The academic significance of AmanLink lies in integrating software architecture, applied cybersecurity, privacy engineering, and evaluation discipline in one implemented project. It provides a concrete environment in which to examine how rule-based indicators can be mapped to user-facing explanations and how missing checks should affect the interpretation of a result. This makes the system suitable for demonstrating the difference between a signal and a conclusion: a signal may justify caution, while a verdict remains limited by the checks actually performed.")
add_p("The practical significance is a consolidated workflow for reviewing content that users commonly encounter. Instead of treating every warning as an authoritative block decision, the platform aims to show why an item was flagged and which information was unavailable. Large-text settings, simpler result guidance, optional spoken summaries, and a caregiver-guided setup are intended to reduce presentation barriers for the project's target users. These features are configurable and do not presume a user's age or ability. Bilingual presentation supports Arabic and English; privacy controls minimize retention and gate external disclosures.")
add_p("For cybersecurity education, the project can serve as a demonstration of full-stack security engineering: request validation and orchestration in a web application, a separately deployable analysis engine, privacy-aware persistence, provider integration, testing, structured audit events, and user-centered risk communication. The project should be assessed against these implemented properties and the quality of its evidence, not against unsupported claims of universal detection effectiveness.")
add_heading("1.6 Scope and Limitations", 2)
add_p("The scope is limited to the current repository implementation and its documented operating model. The website is built with Laravel and uses a Python FastAPI engine for scanning. SQLite is the default persistence option in the local installation. The project includes browser-based access and authentication flows; however, a complete Google OAuth callback round trip and production-domain configuration have not been independently verified in the current project evidence. Authentication provider setup must therefore be treated as a deployment dependency rather than a demonstrated security result.")
add_table(["In scope", "Out of scope or limited"], [
("Local rule-based review of links and text for defined indicators.", "No claim that a clean result proves a URL, sender, or message is safe."),
("File metadata/hash-oriented checks and supported local file analysis.", "No general malware sandboxing or dynamic execution analysis."),
("QR extraction and comparison of visible or decoded destination context where supported.", "The platform does not visit QR destinations merely to inspect them."),
("Email-header claims and available alignment/context checks.", "Header claims are distinct from cryptographic verification; the application does not itself prove SPF, DKIM, or DMARC authentication."),
("Optional external lookups when the user consents to the relevant provider check.", "Provider availability, account quotas, network access, and data freshness may limit coverage."),
("Metadata-only ordinary scan history and evidence-oriented reports.", "Explicit feedback-sample storage is exceptional, consent-based, encrypted, restricted, and time-limited; files, emails, screenshots, and standalone QR payloads are excluded."),
("Arabic and English user-facing explanations.", "The result depends on available rules, language coverage, OCR environment, and input quality."),
("Synthetic regression evaluation and software tests.", "The bundled synthetic corpus is not representative field data and cannot establish real-world precision or recall.")
])
add_p("Table 1.2  Scope boundaries and interpretation")
add_p("Several technical limitations affect interpretation. Local link analysis does not connect to the destination and does not establish the live page contents, redirects, or TLS configuration. Rule-based text analysis can miss novel wording and may flag benign material; its performance depends on the rules and language coverage. Email-header interpretation cannot establish sender identity through cryptographic authentication unless the necessary authentication evidence is actually obtained and verified. File checks are not equivalent to executing samples in an isolated malware-analysis environment. OCR depends on the local operating system and installed language packs. External reputation and breach lookups depend on provider availability and may disclose the submitted indicator to that provider after consent.")
add_p("Current repository evaluation artifacts contain authored synthetic regression cases and explicitly identify their provenance. They are useful for regression testing but are not independent evidence of performance on real users or current attacks. Some scanner classes have sparse or no labeled evaluation data, and domain or breach checks depend on external lookups. Consequently, this report does not present synthetic accuracy as a real-world security guarantee. A complete Chapter 4 should report per-scanner denominators, confusion matrices and latency under a reproducible environment, and should state when sample size or provider coverage makes a metric inconclusive.")
add_heading("1.7 Ethical and Legal Considerations", 2)
add_p("Testing must be limited to content owned by the researcher or provided with authorization. The platform must not be used to probe, access, exploit, or disrupt third-party systems. A scan of a URL or file is not permission to interact with its host, and this project’s local link analysis is intentionally not an active penetration test. Any demonstration samples should be benign, controlled, and documented; potentially harmful files must not be opened on a production workstation.")
add_p("External intelligence requests may disclose an indicator or related information to a third-party provider. The interface and study procedure must therefore obtain explicit, informed, purpose-specific consent before each optional external check, explain the relevant data transfer, and treat an unavailable provider as unavailable rather than implying that a check passed. This is particularly important for email addresses, account identifiers, message text, and URLs that may contain access tokens or personal information.")
add_p("Privacy protections should apply throughout the data lifecycle. Ordinary scan history, logs, and exports should contain only the metadata needed to explain the scan and administer the service. Where a separately consented feedback sample is supported, consent must be explicit and recorded, withdrawal must be possible, access must be restricted, and the encrypted sample must expire under the configured retention period. The project’s stated policy excludes files, emails, screenshots, and standalone QR payloads from this exception. Study participants should be informed about the nature of the data collected, retention, withdrawal, external processing, and the limits of the tool before participating.")
add_p("The system must avoid stigmatizing users or making a final accusation based solely on automated indicators. Results are advisory and should direct users toward independent verification through trusted channels. Claims in the thesis must correspond to implemented behavior and reproducible tests. Any use of real-world examples must respect privacy, intellectual-property requirements, provider terms, and applicable Jordanian laws and university research-ethics procedures. This report is not a legal opinion; supervisor and institutional review should determine whether formal ethics approval is required for any human-participant study.")
add_heading("1.8 Methodology Overview", 2)
add_p("The project follows an iterative design-and-implementation approach. The software is decomposed into the web interface and request orchestration, reusable Laravel scan services, the FastAPI engine and its core scanner modules, optional external-provider adapters, and persistence/reporting components. Functional and security requirements are mapped to tests. Scanner behavior is examined with unit tests and controlled fixtures; privacy behavior is verified through persistence and export tests; integration behavior is assessed with the engine and provider availability stated explicitly. A later evaluation chapter should report the exact commands, versions, environment, test outcomes, dataset provenance, and metric denominators.")
add_p("The evaluation approach must separate software correctness from detection effectiveness. Passing tests can show that specified behavior works for the tested cases; they do not show that the rules detect all phishing attacks. Synthetic labeled examples can measure regression behavior against those examples but do not establish external validity. A field evaluation would require a lawful, representative, carefully labeled dataset, an approved collection protocol, and explicit handling of class imbalance and provider coverage.")
add_heading("1.9 Organization of the Report", 2)
add_p("The complete report is planned as five chapters. Chapter 1 introduces the problem, project objectives, significance, scope, limitations, and ethical boundaries. Chapter 2 will review phishing and social-engineering concepts, relevant standards, prior research, and existing tools. Chapter 3 will present requirements, threat modeling, architecture, data flows, and design decisions. Chapter 4 will document the implementation and reproducible security and performance evaluation, including the provenance and limitations of each dataset. Chapter 5 will summarize findings and identify future work. Only the preliminary pages and Chapter 1 are included in this approved installment.")
add_heading("References", 1)
add_p("[1] Cybersecurity and Infrastructure Security Agency (CISA), “Avoid Phishing Scams with Three Simple Tips,” Secure Our World, Aug. 14, 2023. [Online]. Available: https://www.cisa.gov/sites/default/files/2024-09/Secure-Our-World-Phishing-Tip-Sheet.pdf. [Accessed: Nov. 14, 2026].")
add_p("[2] C. Pascoe, S. Quinn, and K. Scarfone, The NIST Cybersecurity Framework (CSF) 2.0, NIST Cybersecurity White Paper CSWP 29, National Institute of Standards and Technology, Gaithersburg, MD, USA, Feb. 2024. doi: 10.6028/NIST.CSWP.29.")
add_p("[3] Zarqa University, Faculty of Information Technology, Graduation Project Course Plan (CoursePlan_81443_38372), issue 03, Oct. 20, 2023. [Online]. Available: https://www.zu.edu.jo/UploadFile/Courses/CoursePlan/CoursePlan_81443_38372.pdf. [Accessed: Nov. 14, 2026].")
add_p("End of preliminary pages and Chapter 1 draft.")
# Update fields when opened in Word/LibreOffice
settings = doc.settings._element
upd = OxmlElement("w:updateFields")
upd.set(qn("w:val"), "true")
settings.append(upd)
doc.core_properties.title = "AmanLink Graduation Project Report: Preliminary Pages and Chapter 1"
doc.core_properties.subject = "Cybersecurity graduation project report"
doc.core_properties.author = "[Student Name]"
doc.core_properties.keywords = "AmanLink, phishing, social engineering, cybersecurity, privacy"
OUT.parent.mkdir(parents=True, exist_ok=True)
doc.save(OUT)
print(f"Created {OUT}")
print("Chapter 1 word count:", len(" ".join(p.text for p in doc.paragraphs if p.text).split()))

