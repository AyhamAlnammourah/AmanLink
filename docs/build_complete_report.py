"""Build the complete AmanLink graduation-report draft from the approved first installment."""
from pathlib import Path
from io import BytesIO
import importlib.util, json
from PIL import Image, ImageDraw, ImageFont
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

spec=importlib.util.spec_from_file_location("partial",Path("docs/build_graduation_report.py"))
mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); doc=mod.doc

def remove(p):
    p._element.getparent().remove(p._element)
def P(t="",style=None):
    return doc.add_paragraph(t,style=style)
def H(t,n=2): return doc.add_heading(t,n)
def T(headers,rows):
    t=doc.add_table(rows=1,cols=len(headers)); t.style="Table Grid"; t.alignment=1
    tr=t.rows[0]._tr.get_or_add_trPr(); rh=OxmlElement("w:tblHeader"); rh.set(qn("w:val"),"true"); tr.append(rh)
    for i,v in enumerate(headers):
        c=t.rows[0].cells[i]; c.text=str(v); sh=OxmlElement("w:shd"); sh.set(qn("w:fill"),"E6ECE8"); c._tc.get_or_add_tcPr().append(sh)
        for r in c.paragraphs[0].runs: r.bold=True
    for row in rows:
        cells=t.add_row().cells
        for i,v in enumerate(row): cells[i].text=str(v)
    return t
def C(label,text):
    p=P(label+"  "+text); p.paragraph_format.keep_with_next=True
    for r in p.runs: r.italic=True; r.font.size=Pt(10)
def image(data,width=5.9):
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(BytesIO(data),width=Inches(width))
def crop(path,height):
    im=Image.open(path).convert("RGB").crop((0,0,1180,min(height,Image.open(path).height)))
    if im.width>1180: im=im.resize((1180,int(im.height*1180/im.width)),Image.Resampling.LANCZOS)
    b=BytesIO(); im.save(b,format="PNG",optimize=True); return b.getvalue()
def diagram(kind):
    W,Hh=1500,760; im=Image.new("RGB",(W,Hh),"white"); d=ImageDraw.Draw(im)
    fp=r"C:\Windows\Fonts\arial.ttf"; f=ImageFont.truetype(fp,27); fb=ImageFont.truetype(fp,32)
    green="#15533F"; pale="#EAF3EF"; gray="#53635B"; ink="#17231F"; link="#81988C"
    def box(x,y,w,h,title,body=""):
        d.rounded_rectangle((x,y,x+w,y+h),radius=22,fill=pale,outline=green,width=3)
        d.text((x+18,y+16),title,font=fb,fill=ink)
        d.multiline_text((x+18,y+64),body,font=f,fill=gray,spacing=8)
    def arr(x,y,xx,yy,label):
        d.line((x,y,xx,yy),fill=link,width=5)
        import math
        a=math.atan2(yy-y,xx-x); L=18
        d.polygon([(xx,yy),(xx-L*math.cos(a-.45),yy-L*math.sin(a-.45)),(xx-L*math.cos(a+.45),yy-L*math.sin(a+.45))],fill=link)
        d.text(((x+xx)//2,(y+yy)//2-34),label,font=f,fill=ink)
    if kind=="arch":
        d.text((55,35),"AmanLink logical architecture and trust boundaries",font=fb,fill=ink)
        box(55,285,260,150,"User browser","Arabic RTL • English LTR")
        box(395,145,340,175,"Laravel web app","Auth • validation • consent\nservices • metadata")
        box(395,465,340,165,"Metadata store","SQLite / PostgreSQL\naccount-scoped")
        box(850,145,300,175,"FastAPI engine","local rule-based scanners\nbounded parsing")
        box(1185,145,265,175,"Optional provider","only after consent\nmay be unavailable")
        arr(315,350,395,245,"HTTPS"); arr(735,230,850,230,"private bridge"); arr(565,320,565,465,"metadata"); arr(1150,230,1185,230,"consented")
    elif kind=="stride":
        d.text((55,35),"STRIDE data-flow and trust boundaries",font=fb,fill=ink)
        box(50,300,250,150,"Browser","untrusted input")
        box(390,180,320,185,"Laravel","validation • identity\nconsent • orchestration")
        box(390,475,320,155,"Persistence","metadata only\nrestricted encrypted exception")
        box(825,180,300,185,"FastAPI engine","local parsers • rules\nno destination visit by default")
        box(1200,180,250,185,"Provider","optional remote\nlookup")
        arr(300,370,390,270,"TLS"); arr(710,270,825,270,"private secret"); arr(545,365,545,475,"redacted metadata"); arr(1125,270,1200,270,"consented data")
        d.text((50,685),"Threats: spoofing • tampering • repudiation • disclosure • denial of service • privilege elevation",font=f,fill=gray)
    else:
        d.text((50,30),"Sequence: reviewed scan with optional external enrichment",font=fb,fill=ink)
        xs=[170,520,900,1280]; names=["User","Laravel","Engine","Provider"]
        for x,n in zip(xs,names):
            d.rounded_rectangle((x-95,95,x+95,158),radius=16,fill=pale,outline=green,width=3); d.text((x-40,112),n,font=fb,fill=ink); d.line((x,158,x,700),fill="#A7B7AE",width=3)
        for a,b,y,s in [(0,1,225,"submit input"),(1,0,300,"review / consent"),(1,2,380,"validated request"),(2,1,455,"evidence + coverage"),(1,3,540,"optional lookup"),(3,1,615,"result / unavailable"),(1,0,680,"bilingual result")]:
            arr(xs[a],y,xs[b],y,s)
    b=BytesIO(); im.save(b,format="PNG"); return b.getvalue()

# Remove the partial references and end marker, preserving all front matter and Chapter 1.
pars=list(doc.paragraphs); start=next(i for i,p in enumerate(pars) if p.text=="References")
for p in pars[start:]: remove(p)
# Remove the partial-document marker and replace future-tense text from the first installment.
for p in list(doc.paragraphs):
    if p.text == "End of preliminary pages and Chapter 1 draft.":
        remove(p)
    elif p.text.startswith("The complete report is planned as five chapters."):
        p.text=("This report is organized into five chapters. Chapter 1 introduces the problem, objectives, significance, scope, limitations, and ethical boundaries. "
                "Chapter 2 reviews phishing and social-engineering concepts, standards, prior research, and existing tools. Chapter 3 presents requirements, threat modeling, architecture, data flows, and design decisions. "
                "Chapter 4 documents implementation and reproducible security and performance evaluation, including dataset provenance and limitations. Chapter 5 summarizes findings and prioritized future work.")
    elif p.text.startswith("The evaluation approach must separate software correctness from detection effectiveness."):
        p.text=("The evaluation separates software correctness from detection effectiveness. Passing tests show that specified behavior works for tested cases; they do not show that the rules detect all phishing attacks. "
                "The synthetic labeled examples measure regression behavior against those examples but do not establish external validity. A field evaluation would require a lawful, representative, carefully labeled dataset, an approved collection protocol, and explicit handling of class imbalance and provider coverage.")
# Update front-matter figure/table lists.
for p in doc.paragraphs:
    if p.text.startswith("No figures are included"):
        p.text=("Figure 3.1  Logical architecture\nFigure 3.2  Scan and consent sequence\nFigure 3.3  STRIDE data-flow view\n"
                "Figure 4.1–4.6  Bilingual interface screenshots\nFigure 4.7  Synthetic metric profile")
    if p.text.startswith("Table 1.1  Project objectives"):
        p.text=("Tables 1.1–1.2  Objectives and scope\nTables 2.1–2.2  Tool comparison and dataset suitability\n"
                "Tables 3.1–3.4  Requirements, STRIDE and data classes\nTables 4.1–4.6  Components, test evidence, metrics and scenarios\n"
                "Table 5.1  Prioritized future work\nTable A.1  Evidence register")

# Chapter 2 — theory, standards, prior work, and dataset suitability.
H("Chapter 2  Background and Literature Review",1)
H("2.1 Review Approach",2)
P("This chapter synthesizes primary standards and technical documentation together with peer-reviewed research relevant to AmanLink's implemented scope. Sources were selected for direct relevance to phishing, social engineering, URL and message analysis, web application security, privacy, email authentication, and evaluation datasets. Vendor documentation describes the documented role of a product; it is not treated as an independent performance benchmark. Academic studies are presented as methodological context and their results are not transferred to AmanLink because the datasets, labels, features, and execution conditions differ.")
P("The review deliberately contrasts the system's current rule-based decision-support design with blacklist and machine-learning approaches in the literature. This comparison helps explain the trade-offs between explainability, coverage, operational cost, freshness, and generalization. It does not imply that the present rules perform as well as commercial threat-intelligence or browser-protection systems.")
H("2.2 Phishing and Social Engineering",2)
H("2.2.1 Attack objectives and observable cues",3)
P("Phishing is a deceptive attempt to induce a person to disclose information, transfer value, or perform an action for an attacker. It can be delivered through email, SMS, social platforms, QR codes, compromised pages, or voice interactions. A message may imitate a trusted institution, create urgency, threaten an account, promise a reward, or request credentials or payment. CISA identifies untrusted or shortened URLs, mismatched sender addresses, urgent or emotionally appealing language, requests for personal or financial information, and unexpected attachments as warning signs [1]. Such cues help structure user education and detection rules, but none independently proves malicious intent.")
P("A central analytical distinction is between an observable feature and the attacker's intent. A scanner may observe a URL's lexical structure, a visible brand term, a file capability, or a sender field declared in a message. It generally cannot observe the user's full communication context, authenticate the human author, or determine intent with certainty. A responsible output must therefore connect its advisory verdict to evidence, name incomplete checks, and avoid claiming either that an item is safe or that it is definitively fraudulent.")
H("2.2.2 URL, domain, and redirect analysis",3)
P("URL analysis can consider the scheme, host labels, IP-literal use, encoded characters, user-information syntax, subdomain depth, and mismatches between displayed text and destination. Reputation lists add time-dependent external evidence. Domain registration data can provide contextual facts such as registration time, registrar, or status, but a recently registered domain is not automatically malicious and an old domain can be compromised. HTTPS protects a transport channel when correctly deployed; it does not establish that the site operator is honest.")
P("AmanLink's ordinary link scan is deliberately offline: it does not request the destination, follow redirects, or verify live TLS. A separate redirect-observation feature is explicit, bounded, and constrained by public-address resolution and address pinning. These operations are distinct. The lexical scanner can explain structural signals but cannot report a page's current content when it never fetched the page.")
H("2.2.3 Message analysis and language",3)
P("Text-based analysis can represent requests, pressure language, urgency, payment cues, impersonation terms, and visible links as interpretable rules. This is inexpensive and reviewable, and can avoid sending message text to an external classifier. Its weaknesses include lexical variation, misspellings, quotations of benign warnings, dialect, transliteration, code switching, and adversarial paraphrase. Arabic presents additional variation in orthography, morphology, and Arabic/Latin numeral use. A rule hit supports only the named signal; a small authored rule pack is not a trained or calibrated classifier.")
P("The UCI SMS Spam Collection contains 5,574 labeled messages with spam/ham labels [13]. That task is not equivalent to AmanLink's three permitted security verdicts: commercial spam is not necessarily phishing, and a ham label is not proof of safety. The corpus is historical and English-centric. Any future use would require a declared mapping, license review, deduplication, temporal split, and a statement that the measured task concerns spam-signal classification rather than universal phishing detection.")
H("2.2.4 QR and screenshot processing",3)
P("A QR code can conceal an address behind a visual symbol, while a screenshot may be the only way to access a message that cannot be copied as text. QR decoding is extraction, not a verdict. Comparing its destination with visible text may justify caution when domains differ, but does not prove fraud. OCR introduces a separate error channel; extracted text should be reviewed and corrected before analysis. A screenshot cannot reveal an invisible click target in a rendered button or prove the authenticity of the image or sender.")
H("2.2.5 Static file inspection",3)
P("Static inspection examines selected structures without executing the submitted file. AmanLink streams and hashes bounded input, compares signatures with filename or declared type, and inspects selected PDF, Office, and archive structures. OWASP upload guidance emphasizes layered validation and resource limits; SSRF guidance is relevant to server-side requests to user-selected destinations [20], [21]. AmanLink avoids execution, arbitrary extraction paths, and upload of file content to a provider. Hash-based reputation is separate and consent gated. Unsupported, encrypted, corrupt, or oversized structures remain incomplete or inconclusive; the absence of a known risky structure does not establish safety.")
H("2.2.6 Email claims and cryptographic authentication",3)
P("Email headers can contain sender-controlled fields and receiving-system-added authentication results. A From field, Return-Path, Received chain, or Authentication-Results header can be informative, but may be absent, forged, copied, or interpreted without its original delivery context. SPF, DKIM, and DMARC are distinct domain-level protocols standardized in IETF RFCs [9]–[11]. Reading a textual header is not equivalent to re-running a cryptographic check against the original message and receiving infrastructure.")
P("AmanLink's email interface explicitly separates header claims from cryptographic verification. The scanner analyzes available claims and contextual signals; it does not assert independent DKIM signature validation or authenticate the receiving server. Missing evidence stays unknown rather than being promoted to successful authentication.")
H("2.2.7 Registration and breach context",3)
P("RDAP and limited WHOIS fallback can return domain-registration context. Data may be redacted, incomplete, stale, or affected by registry policy, and domain age is not a verdict. Breach-notification services can indicate whether an address appears in a known corpus, but cannot establish current account compromise. Queries may disclose a domain or address to an external provider; accordingly, this project keeps such checks separate and requires the applicable user choice.")
H("2.3 Detection Approaches in Prior Work",2)
P("Phishing detection research spans blocklists, heuristics, visual similarity, page-content features, machine learning, and layered systems. A systematic review by Safi and Singh examined 80 works and reported extensive use of machine-learning techniques and PhishTank-derived data [14]. Its findings characterize a body of literature; they do not provide a head-to-head benchmark against AmanLink.")
P("Fette, Sadeh, and Tomasic proposed learning-based features for phishing email and evaluated their approach on an early corpus [15]. CANTINA+ combined page features and learning with an explicit aim of improving detection while limiting false positives [16]. These studies demonstrate a progression from message cues toward richer feature combinations. Their assumptions differ from this platform: AmanLink does not fetch arbitrary pages for content features, does not train a classifier, and is designed around user-reviewed evidence and consent boundaries.")
P("Dataset shift is a significant validity concern. Strong results on one snapshot may degrade as attacker infrastructure, language, labels, and benign-service behavior change. Tranco was proposed as a more stable and manipulation-resistant ranking for research sampling, but a popularity ranking is not ground truth that a domain is benign [17]. A verified phishing feed is time dependent and positive oriented. Evaluation must document its negative examples and must not treat absence from a list as proof of safety.")
H("2.4 Security and Privacy Standards",2)
H("2.4.1 NIST Cybersecurity Framework 2.0",3)
P("NIST CSF 2.0 organizes cybersecurity outcomes under Govern, Identify, Protect, Detect, Respond, and Recover [2]. NIST SP 800-61 Rev. 3 places incident response within this wider risk-management lifecycle [22]. AmanLink has a narrow user-facing role within this broader lifecycle: it supports awareness and detection guidance, gives consent and privacy controls, and points users toward next steps. It does not implement enterprise governance, continuous monitoring, incident-response operations, or a formal organizational CSF profile.")
H("2.4.2 OWASP ASVS",3)
P("OWASP ASVS 5.0.0 provides versioned requirements for verifying web applications and services [4]. It offers a useful checklist for authentication, access control, input handling, file processing, session management, and error responses. This report uses ASVS as a reference framework, not as a certification claim: a complete independent requirement-by-requirement assessment has not been performed.")
P("The Faculty of Information Technology's published graduation-project course plan identifies documentation guidance and milestones for requirements, UML design, implementation, testing, and result comparison [3]. Those milestones align with the chapter structure used here.")
H("2.4.3 Privacy engineering",3)
P("The NIST Privacy Framework is a voluntary enterprise risk-management tool for identifying and managing privacy risks [5]. Its lifecycle perspective complements a security checklist: data flows, purposes, access, retention, communication, and external disclosures all affect privacy risk. AmanLink's metadata-only ordinary history and explicit provider consent are application controls. The separately consented encrypted feedback-sample path is a narrow exception with restricted data types and a 30-day limit. These controls do not prove that proxies, backups, browser caches, or external providers retain nothing.")
H("2.4.4 Ethics and the Jordanian context",3)
P("The Menlo Report adapts respect for persons, beneficence, and justice to information and communication technology research, and adds respect for law and public interest [6]. It supports controlled fixtures, participant notice, data minimization, security authorization, and responsible disclosure. Jordan's Personal Data Protection Law No. 24 of 2023 provides the statutory context for personal-data processing [12]. This document is not legal advice or a compliance certification. The supervisor and university should determine whether ethics approval, participant consent, or legal review is needed before collecting human-subject data.")
H("2.4.5 Accessible and age-inclusive security guidance",3)
P("AmanLink's intended audience includes older adults and users with limited confidence using digital services. This is a design target, not a claim that age determines ability or susceptibility. Laboratory studies report group-level differences in phishing discrimination, while other findings vary by task and population; they do not justify treating every older user as vulnerable [27], [28]. The appropriate design response is to offer understandable evidence and choices without age-based profiling or shame.")
P("WCAG 2.2 provides testable accessibility criteria for perceivability, operability, understandability, and robustness [26]. AmanLink implements adjustable text size, simpler result guidance, optional speech summaries, bilingual layout, and a caregiver-guided setup. Browser speech availability, assistive-technology compatibility, readability, and task success have not been evaluated in a controlled study. These implementation features therefore support the project rationale but do not establish accessibility conformance or usability effectiveness.")
H("2.5 Comparison of Existing Tools and Studies",2)
P("Table 2.1 compares selected systems by their documented role and the gap motivating a complementary local workflow. It describes published capabilities rather than empirical performance rankings.")
T(["System / study","Primary approach","Strength","Scope or gap"],[
("Google Safe Browsing [7]","URL threat-list API","Threat intelligence for web resources","Remote lookup and service terms; not a unified message, file, and QR explanation."),
("Microsoft Defender SmartScreen [8]","Browser/OS reputation and behavior","Warnings integrated with browsing and downloads","Platform workflow; not a cross-channel user-submitted evidence report."),
("VirusTotal [18]","Aggregated URL/file reports","Broad multi-engine context","Data governance, quotas, and external disclosure require care."),
("PhishTank [19]","Community-verified phishing URL feed","Queryable reports and downloadable feeds","Time dependent and positive oriented; absence is not safety."),
("Fette et al. / CANTINA+ [15],[16]","Learned email or layered page features","Research on multi-feature detection","Datasets and assumptions are not comparable to current AmanLink tests."),
("AmanLink","Local explainable rules + consent-gated lookups","Bilingual multi-input flow and explicit uncertainty","Not trained; no universal accuracy claim; modalities have uneven evidence.")
])
C("Table 2.1","Comparison of selected tools and studies; descriptions are not performance rankings.")
H("2.6 Dataset Suitability",2)
T(["Data source","Potential use","Label / coverage caveat","AmanLink status"],[
("Authored regression cases","Regression testing of specified behavior","Synthetic labels may reflect author assumptions","Evaluated for regression only."),
("UCI SMS Spam Collection [13]","Historical SMS spam/ham experiment","Spam differs from phishing; historical and English-centric","Not downloaded or evaluated."),
("PhishTank [19]","Known phishing URL positives","Dynamic, positive-only source","No live calls in offline evaluator."),
("Tranco [17]","Candidate popular-domain sampling frame","Popularity does not verify benignness","No independent dataset assembled."),
("File, QR, email corpora","Modality-specific evaluation","No independent labeled set is bundled","No metrics reported.")
])
C("Table 2.2","Dataset suitability and current project status.")
H("2.7 Research Gap and Project Position",2)
P("AmanLink addresses an integration and communication gap more than a novel classification-algorithm gap. Browser protection focuses on navigation and downloads; threat feeds and aggregators provide reputation; academic classifiers often rely on labeled corpora, page retrieval, or learned features. AmanLink brings several user-submitted content types into a bilingual workflow, explains local rule matches and missing checks, and separates consent for external lookups. Its contribution is an implemented privacy-conscious decision-support workflow with evidence traceability. Its quality should be judged by this engineering scope and the validity of its evaluation, not by an unsupported claim that it outperforms vendor systems.")
P("The design hypothesis is that surfacing observable evidence, coverage, and a safe next step can make a cross-channel result easier to interpret than an unexplained label. The interface offers adjustable presentation for the target audience, but no controlled human-subject study has validated comprehension, task success, or usability; those remain future evaluation work.")

# Chapter 3 — requirements, design, and threat modeling.
H("Chapter 3  System Analysis, Threat Modeling and Design",1)
H("3.1 Stakeholders and Assumptions",2)
P("The primary stakeholders are users reviewing a suspicious message, link, image, QR payload, file, or email, with particular design attention to older adults and people with less digital confidence. This audience is heterogeneous; age is not used as a risk score, identity attribute, or proxy for capability. Secondary stakeholders include a caregiver assisting only with the user's permission, administrators responsible for configuration and private case review, project supervisors and examiners, and external providers contacted only after applicable consent. The assumed deployment places Laravel and FastAPI within a controlled private network; the scanning engine is not intended to be exposed publicly with its bridge secret.")
P("Submitted content is untrusted and may contain personal information, credentials, one-time codes, access tokens, or confidential documents. The platform must not assume that content is malicious, and does not need to open a URL or execute a file to analyze the supported local indicators. External services may be unavailable, rate limited, malformed, or stale.")
H("3.2 Functional Requirements",2)
T(["ID","Requirement","Verification evidence"],[
("FR-01","Authenticate users and scope private history/cases to the account.","Authentication, ownership, and access-control tests."),
("FR-02","Validate supported input types, sizes, structures and required fields.","Laravel validation and engine scanner tests."),
("FR-03","Route requests through reusable Laravel services to the private FastAPI engine.","Architecture and bridge tests."),
("FR-04","Return permitted verdicts with evidence, bilingual explanations and a next step.","Scanner, language and UI tests."),
("FR-05","Separate verdict from unavailable, partial, consent-required and not-applicable states.","Coverage and evaluator tests."),
("FR-06","Require explicit, feature-specific consent before selected external lookups.","Consent and provider adapter tests."),
("FR-07","Persist ordinary scan metadata without raw submissions; redact case URLs.","Persistence and export privacy tests."),
("FR-08","Support English LTR and Arabic RTL views, errors and explanations.","Bilingual feature and browser tests."),
("FR-09","Provide account-scoped history and metadata-oriented reports.","History, export and report tests."),
("FR-10","Emit structured security audit events without raw content or secrets.","Security audit logging tests."),
("FR-11","Offer larger text, simpler result guidance, optional read-aloud, and a caregiver-guided setup without changing scanner decisions.","Preference and caregiver-route feature tests; user study remains outstanding."),
("FR-12","During separately consented redirect observation, return allowlisted, unverified technology hints from response headers only.","Engine and Laravel contract tests; no body reads or ordinary-scan requests.")
])
C("Table 3.1","Functional requirements and verification evidence.")
H("3.3 Security and Privacy Requirements",2)
T(["ID","Requirement","Design response"],[
("SR-01","Protect traffic and credentials.","TLS at public edge; private authenticated bridge; fixed provider HTTPS transports."),
("SR-02","Prevent unauthorized access and cross-account disclosure.","OAuth/session controls, CSRF, ownership scoping, admin checks, rate limits."),
("SR-03","Treat submitted text, URLs and files as untrusted.","Validation and bounded parsers; no file execution; no destination fetch by default."),
("SR-04","Reduce SSRF and redirect risks.","Public-address pinning for outbound fetches; no implicit redirects; separate bounded redirect workflow."),
("SR-05","Minimize stored and disclosed data.","Metadata-only routine history, separate provider consent, redacted reports/logs."),
("SR-06","Fail safely when checks cannot complete.","Explicit unavailable/inconclusive states; missing evidence never becomes no_warning."),
("SR-07","Avoid false assurance.","Evidence-backed advisory language and bilingual limitations; no ML or safety guarantee claims."),
("SR-08","Limit resource exhaustion.","Body, size, archive, timeout and rate controls; proxy/multi-worker limits remain."),
("SR-09","Make security events auditable without content capture.","Categorical event type, time, severity and correlation id; no secrets or raw inputs."),
("SR-10","Make privacy choices understandable.","Separate external-check consent; separate, restricted sample-retention opt-in."),
("SR-11","Prevent optional technology observations from expanding into active scanning.","Two allowlisted headers only; existing consent, SSRF boundaries and response-header limits; no CVE or safety inference.")
])
C("Table 3.2","Security and privacy requirements.")
H("3.4 STRIDE Threat Model",2)
P("STRIDE is applied to the scoped flows and trust boundaries, not used to imply that threats have been eliminated. Assets include sessions, OAuth identity linkage, scan input, provider credentials, the engine shared secret, metadata records, consent state, audit events, and service availability. Adversaries include unauthenticated requesters, malicious authenticated users, malformed uploads, compromised provider responses, and network attackers.")
T(["STRIDE","Example threat","Controls and residual risk"],[
("Spoofing","Impersonate a user, forge forwarded address, or call engine directly.","OAuth identity checks, session protection, peer guard and shared secret; real OAuth callback still needs live validation."),
("Tampering","Alter a request, upload, receipt, or provider response.","CSRF, validation, bounded parser, response schema checks."),
("Repudiation","Deny that consent or an admin change occurred.","Consent receipts and structured audit events; host log retention is operator-owned."),
("Information disclosure","Leak messages, URLs, keys, or another account's case.","Metadata persistence, ownership scopes, restricted encrypted exception, log/export redaction; proxy/APM/backups still need review."),
("Denial of service","Exhaust CPU, memory, provider quota, or workers.","Body/parser/time/rate bounds; per-worker limits and upstream buffering remain."),
("Elevation of privilege","Abuse authentication or admin controls.","Verified identity, recent reauthentication for sensitive operations, route middleware; deployment callback still unverified.")
])
C("Table 3.3","STRIDE analysis for the documented system architecture.")
image(diagram("stride"))
C("Figure 3.3","Data-flow and trust boundaries used for the STRIDE review.")
H("3.5 Logical Architecture",2)
P("Laravel owns authentication, request validation, consent orchestration, scan credits, account-scoped persistence, presentation, and exports. Scan business logic is organized in reusable service classes. FastAPI contains core scanner implementations and bounded parsing. The bridge is private and authenticated; it is not intended to be routed publicly. External adapters are invoked only when their consent conditions are satisfied. Persistence holds account-owned metadata and the narrowly consented feedback samples under their own expiry policy. Figure 3.1 summarizes the logical architecture.")
image(diagram("arch")); C("Figure 3.1","AmanLink logical architecture and trust boundaries; optional providers are not required for local analysis.")
H("3.6 Scan Sequence and Result Contract",2)
P("Where an input is ambiguous, scanning follows a detect–review–confirm process. The user submits content; the website validates and suggests supported checks; the user reviews those checks and separately opts in to applicable external lookups; Laravel invokes the scan service; FastAPI returns structured findings; the service validates the response and persists approved metadata; the interface renders evidence, coverage and a recommended action. Missing or failed provider responses affect coverage and cannot be translated into a clean result. Figure 3.2 illustrates the request path.")
image(diagram("sequence")); C("Figure 3.2","Request and consent sequence; external provider interaction is optional and consent gated.")
H("3.7 Data Classification and Retention",2)
T(["Data class","Examples","Routine handling","Boundary"],[
("Transient input","URL, message, file bytes, email, screenshot pixels","Analyze in request scope; do not copy to ordinary scan history.","Discard after request and temporary cleanup."),
("Scan metadata","Type, verdict, evidence categories, time, account id","Persist account scoped; exclude raw URLs/content.","Retention follows account/history controls."),
("Consent record","Purpose, provider, version, timestamp","Record choice before provider request.","Keep only accountability metadata."),
("Optional feedback sample","Eligible SMS/message/link text with separate opt-in","Encrypted, restricted, excluded from logs/reports/Graphify.","Access/export expires at 30 days; scheduler required."),
("Excluded raw content","Files, emails, screenshots, standalone QR payload","Not eligible for sample-retention exception.","Never persist as feedback sample."),
("Secrets","OAuth credentials, provider keys, engine secret","Server configuration or encrypted settings; never logs.","Owner must protect and rotate.")
])
C("Table 3.4","Data classes and retention boundaries.")
P("Data minimization does not mean zero risk. The browser, OS, reverse proxy, application, database backup, and external provider each have separate boundaries. Application-level controls cannot prove that infrastructure logs or backups retain no sensitive traces. Users must review an input before disclosing it to an external service and must not submit content they lack authority to share.")
H("3.8 Mermaid Diagram Source",2)
P("The following Mermaid source is included to preserve editable diagram definitions corresponding to the rendered architecture and sequence figures.")
for source in [
"""flowchart LR
U[User browser] -->|HTTPS| L[Laravel web app]
L -->|Private bridge and shared secret| E[FastAPI engine]
L -->|Metadata only| D[(SQLite or PostgreSQL)]
E --> R[Local rule-based scanners]
E -->|Only after explicit consent| P[External provider]""",
"""sequenceDiagram
actor U as User
participant W as Laravel
participant E as FastAPI Engine
participant P as Optional Provider
U->>W: Submit content and review checks
U->>W: Confirm scan and separate provider consent
W->>E: Validated request over private bridge
E-->>W: Evidence, verdict, and coverage
opt Provider consent and configuration
W->>P: Bounded lookup
P-->>W: Result or unavailable status
end
W-->>U: Bilingual advisory result
W->>W: Persist metadata only"""]:
    p=P(); p.paragraph_format.left_indent=Inches(.2)
    r=p.add_run(source); r.font.name="Consolas"; r.font.size=Pt(8); r._element.rPr.rFonts.set(qn("w:eastAsia"),"Consolas")

# Chapter 4 — implementation and reproducible evidence.
H("Chapter 4  Implementation and Security Evaluation",1)
H("4.1 Laboratory Environment and Reproducibility",2)
P("AmanLink is a local development and test system, not a production deployment. The inspected workstation used Windows, PHP 8.3.36, and Python 3.14.7. Composer lock evidence identifies Laravel 11.57.1; the engine dependencies are pinned in engine/requirements.txt. SQLite is the default local persistence option; a disposable PostgreSQL service was used for the recorded full PHPUnit suite. Browser captures were recorded at 1280-pixel desktop width and 768/375-pixel responsive widths on 13 November 2026.")
P("Reproduction should record repository revision, runtime versions, dependency locks, Asia/Amman timezone, feature configuration, dataset manifest and SHA-256, scanner-rules fingerprint, and provider availability. The bundled evaluator report contains the dataset and rules fingerprints. No provider API was called in the offline benchmark.")
T(["Layer","Technology/configuration","Purpose"],[
("Web","Laravel 11.57.1; PHP 8.3.36","Authentication, validation, consent, orchestration, UI, metadata persistence."),
("Engine","Python 3.14.7; FastAPI and Pydantic","Reusable local scanners and bounded parser endpoints."),
("Persistence","SQLite local; disposable PostgreSQL tests","Account-owned scan metadata and configuration."),
("Browser","Blade, JavaScript, CSS; Arabic RTL / English LTR","Input review, confirmation, evidence and guidance."),
("Local media","Windows OCR/language packs; QR libraries","Screenshot text/QR extraction; some hosts report unavailable."),
("Optional lookups","VirusTotal, Safe Browsing/Web Risk, HIBP, Gemini, RDAP","Enrichment only with applicable consent and valid configuration.")
])
C("Table 4.1","Implementation components and deployment assumptions.")
H("4.2 Implementation Logic",2)
H("4.2.1 Orchestration and result model",3)
P("The web layer authenticates the user, validates inputs, and maps them to explicit scan-service data objects. The engine executes the corresponding scanner and returns structured findings. User-facing verdicts are limited to potential_threat, use_caution and no_warning, and must include evidence with bilingual explanation and source. Availability is separate: a missing key, timeout, unsupported format, missing DNS response, or absent sample cannot be treated as a benign verdict. Controllers orchestrate request and response; scan logic stays in Laravel services and Python core modules.")
H("4.2.2 Link and domain analysis",3)
P("The ordinary link scanner analyzes address text without contacting the destination. It applies explainable rules to observable patterns, including brand-token, typo, and confusable comparisons against verified official-domain references. Offline public-suffix handling supplies a registrable-domain boundary, not a safety judgment. Domain registration context is a separate RDAP lookup with restricted country-code WHOIS fallback; coverage depends on registry availability and verified directory data. Redirect analysis is a separate, explicit feature with public-address validation, pinning and bounded hops; it is not implied by entering a URL.")
P("After that same explicit redirect consent, the observer can classify a small set of `Server` and `X-Powered-By` response-header signatures into version-free technology hints. It reads no page body, executes no script, and adds no requests. These self-reported header values can be spoofed or describe an intermediary, so the result is a contextual clue rather than a verified site-technology inventory. The repository does not establish an integration with a distinct InfoHunter product; no such integration is claimed in this report.")
H("4.2.3 SMS and message analysis",3)
P("SMS rules and the message analyzer examine text for defined social-engineering indicators and visible destinations. Message analysis can combine contextual cues and bounded URL analysis. User-selected detail level changes presentation, not the detector. Arabic and English rule packs exist, but they do not provide comprehensive language understanding. New terms, dialect, code switching, and adversarial paraphrases remain blind spots.")
H("4.2.4 File and QR analysis",3)
P("The file path streams bounded data, computes SHA-256, identifies selected signatures, and inspects supported structures without execution. Archive entries and expansion are bounded; encrypted, corrupt or unsupported formats remain incomplete. PDF and Office inspection is static and partial, not a malware sandbox. QR analysis decodes supported images and extracts candidate payloads without visiting the destination. OCR text is reviewed before analysis; OCR failure does not erase independently decoded QR evidence.")
H("4.2.5 Email and exposure checks",3)
P("The email scanner parses selected RFC-style headers and distinguishes header claims from cryptographic verification. It does not independently validate DKIM signatures or authenticate the receiving server. Optional DNS/authentication context requires permission and may be unavailable. HIBP exposure checking is separate: an address inside a message is not silently transmitted.")
H("4.2.6 Privacy, logging and access control",3)
P("Ordinary scan persistence stores metadata and excludes raw messages, files, screenshots, email content, and QR payloads. Link case reports recursively remove raw url and original_url before serialization. The optional encrypted feedback path is a distinct, unchecked consent step for eligible message/link text with restricted access and a 30-day expiry. Structured audit events capture categorical event data and correlation identifiers without scan content or credentials. Infrastructure logs, caches, backups, and browser history remain deployment concerns.")
H("4.2.7 Accessible presentation for the target audience",3)
P("The web application includes a caregiver-guided setup that can apply 200% text size, simpler result guidance, and optional spoken summaries. Users can adjust text size and speech preferences in settings; normal and expert presentation levels consume the same scanner result, so the preference changes its explanation rather than its verdict. Speech depends on browser support and may be audible to people nearby, which the interface discloses. Existing feature tests check route access, consent for caregiver setup, preference persistence, and account isolation. No older-adult participant study, screen-reader validation, or formal WCAG conformance audit has been completed.")
H("4.3 User Interface",2)
P("The current bilingual interface uses the AmanLink navy, electric-blue, cyan, and white identity. Its source is the active Blade templates and shared stylesheet. No archived visual captures are used as a design source or included as evidence in this report. A fresh browser capture remains to be reviewed at phone, tablet, and desktop widths.")
H("4.4 Security Testing and Verification",2)
P("The repository work log records the following verification before report assembly. These are regression results, not a penetration-test certification. Live provider calls and a real Google OAuth round trip were not included. The offline evaluator was rerun while preparing this report and evaluated 378 authored synthetic cases without including raw samples in its aggregate output.")
T(["Test layer","Recorded outcome","Interpretation"],[
("Laravel PHPUnit","240 tests; 4,075 assertions; zero failures/errors","Full suite in disposable PostgreSQL test container; opt-in live-engine tests excluded."),
("Python engine unittest","221 passed; 2 opt-in tests skipped","Repository-required runner; pytest was unavailable in the recorded environment."),
("Browser JavaScript","23 passed","Browser logic regression; not an accessibility certification."),
("Independent evaluator tests","5 passed","Evaluator correctness tests, separate from scanner score."),
("Document structure tests","6 passed for prior installment","Checks abstracts, margins, typography, sections, citations and limits."),
("OAuth/provider integration","Not performed","Live provider console/callback and account sign-in remain manual validation."),
("Dependency audit","4 framework advisory records","Laravel 11.57.1 remains locked; remediation and regression are open.")
])
C("Table 4.2","Recorded test and audit evidence as of 14 Nov. 2026; see WORK_LOG.md and docs/SECURITY.md.")
P("The security audit also records deployment limits: static assets need equivalent response headers at the reverse proxy; server and application body limits must agree; engine rate limits are per worker; volumetric protection is an infrastructure responsibility; and OAuth callback origins must match the deployed application. An application unit test cannot certify these deployment controls.")
H("4.5 Synthetic Performance Evaluation",2)
P("The independent evaluator was rerun on the bundled authored synthetic dataset. It reports per-scanner confusion matrices, accuracy, macro precision, macro recall, macro F1 and latency while reporting not-applicable and unavailable rows separately. Metric definitions follow the standard classification-metric formulation [23]. Dataset SHA-256: 46de56ea1acea54d3840fd175e5d2734b466a9f28cf48f43cd17ee1418ae4780. Rules fingerprint: e903bd85e2f200d599643eb462c7404876a9f184697ecf0943d89d6314c364cf. No provider API was used.")
rep=json.loads(Path("docs/INDEPENDENT_EVALUATION_SYNTHETIC_REPORT.json").read_text(encoding="utf-8"))
def st(sc): return rep.get("groups",{}).get(sc,{}).get("synthetic")
rows=[]
for sc in ["sms","message","link","file","qr","email","domain","breach"]:
    q=st(sc)
    if not q: rows.append((sc,"0","0","—","—","—")); continue
    m=q.get("metrics") or {}; lat=q.get("latency_ms",{})
    if not m: rows.append((sc,str(q["samples"]),str(q["scored"]),"—","—","—")); continue
    rows.append((sc,str(q["samples"]),f'{q["scored"]}/{q["samples"]}',f'{m["accuracy"]:.3f}',
                 f'{m["macro_precision"]:.3f}/{m["macro_recall"]:.3f}/{m["macro_f1"]:.3f}',
                 f'{lat["median"]:.3f}/{lat["p95"]:.3f}'))
T(["Scanner","Rows","Scored","Accuracy","Macro P/R/F1","Median/p95 ms"],rows)
C("Table 4.3","Synthetic regression metrics. Latencies summarize attempted rows, including not-applicable cases.")
P("Interpretation is limited by support. SMS and message each scored 126 authored cases; their three-class confusion matrices are identical for this corpus. Link scored only 17 of 126 entries because 109 were not applicable; its accuracy is based on a small selected subset. File, QR and email have no labeled cases. Domain and breach are not evaluated by this offline script because they require external lookups. There is no independent, held-out, representative, or Jordanian Arabic dataset in this benchmark.")
def conf(sc):
    q=st(sc); m=q["metrics"]["confusion_matrix"]; labs=["potential_threat","use_caution","no_warning"]
    T(["Expected / predicted","Potential threat","Use caution","No warning"],[(a,*[m[a][b] for b in labs]) for a in labs])
conf("sms"); C("Table 4.4","SMS and message confusion matrix; identical counts on this authored dataset.")
conf("link"); C("Table 4.5","Link confusion matrix; only 17 examples were scored.")
def chart():
    im=Image.new("RGB",(1320,680),"white"); d=ImageDraw.Draw(im); fp=r"C:\Windows\Fonts\arial.ttf"
    f=ImageFont.truetype(fp,22); fb=ImageFont.truetype(fp,30)
    d.text((45,25),"Synthetic regression only — not field accuracy",font=fb,fill="#17231F")
    x0,y0,ch=165,560,420; cw=1080
    d.line((x0,y0,x0+cw,y0),fill="#53635B",width=3); d.line((x0,y0-ch,x0,y0),fill="#53635B",width=3)
    for k in range(11):
        y=y0-int(ch*k/10); d.line((x0,y,x0+cw,y),fill="#E1E7E3",width=2); d.text((94,y-12),f"{k/10:.1f}",font=f,fill="#53635B")
    for j,sc in enumerate(["sms","message","link"]):
        q=st(sc); m=q["metrics"]; cx=x0+190+j*330
        for col,val in enumerate([m["accuracy"],m["macro_f1"]]):
            x=cx+col*75; hh=int(ch*val); d.rectangle((x,y0-hh,x+55,y0),fill=["#15533F","#7CA490"][col]); d.text((x-5,y0-hh-30),f"{val:.3f}",font=f,fill="#17231F")
        d.text((cx-25,y0+18),f"{sc.title()} n={q['scored']}",font=f,fill="#17231F")
    d.text((850,95),"Green: accuracy",font=f,fill="#15533F"); d.text((850,130),"Light: macro F1",font=f,fill="#53635B")
    b=BytesIO(); im.save(b,format="PNG"); return b.getvalue()
image(chart()); C("Figure 4.7","Accuracy and macro F1 on authored synthetic regression cases only, not field accuracy; link n=17, SMS/message n=126.")
H("4.6 Controlled Test Scenarios",2)
P("The following scenarios describe safe, non-destructive fixtures for demonstrating expected behavior. They are not a claim that a live attack campaign or live provider lookup was performed.")
T(["Scenario","Harmless stimulus","Expected result","Evidence limit"],[
("Message cue","Authored text with pressure wording and a documentation-domain URL.","Explain only matched rules and give bounded advice.","One fixture does not measure campaign recall."),
("Suspicious URL structure","Non-routable example address.","Analyze locally; do not contact destination.","No information about live page/TLS."),
("Mislabeled file","Small inert in-memory fixture.","Report signature/type mismatch; no execution.","Not a malware scanner certification."),
("QR mismatch","Generated benign QR image plus reviewed visible text.","Decode locally; compare domains or report incomplete decoding.","Cannot prove intent or image authenticity."),
("Unavailable provider","Isolated test with no provider configuration.","Show unavailable/inconclusive; do not emit no_warning.","No live provider behavior measured."),
("Email header claims","Synthetic RFC-style header fixture.","Separate claims from cryptographic verification.","No SPF/DKIM/DMARC signature check.")
])
C("Table 4.6","Controlled scenario matrix for a supervised demonstration.")
P("The defense evidence should pair timestamped screenshots from the actual demonstration environment with the exact harmless fixture, source revision, and a short note describing what each screen proves. Do not include real personal messages or credentials. A result screenshot proves that a user interface rendered a result state; the source assertion and test log are stronger evidence of behavior.")
H("4.7 Validity and Reliability",2)
P("Construct validity is limited because examples and labels were authored to exercise intended rules; their design can encode the same assumptions as the scanner. A high synthetic score can therefore reflect fixture design rather than generalization. Link support is sparse: only 17 rows were scored. The cautious class has six SMS/message examples, so its performance estimate is particularly weak. Accuracy must be interpreted with per-class support and macro metrics.")
P("External validity is limited by the lack of independent, time-stamped representative data. The corpus has no independently labeled file, QR or email samples. Domain-registration and breach services were not called because the evaluator is offline and provider calls require explicit consent. Results cannot be generalized to current attacks, real users, Jordanian Arabic, or production traffic.")
P("Reliability requires frozen rule fingerprints, reproducible runtime and data snapshots, deduplication, held-out temporal splits when supervised models are used, and documented annotation agreement. This evaluator does not train models or tune thresholds, but repeated rule edits can still overfit the authored cases. Latency is local wall-clock time measured per evaluator row on one host; the aggregate median and p95 cover attempted rows, including not-applicable cases. They are not throughput or production-service estimates.")
P("A future independent study should stratify by language, channel, attack type and collection period; use a lawful held-out temporal cohort; report per-class support and confidence intervals; assess annotator agreement; disclose external-provider data flows; and verify negative examples rather than infer benignness from absence from a threat list.")

# Chapter 5 — conclusions and explicit open work.
H("Chapter 5  Conclusion and Future Work",1)
H("5.1 Conclusion",2)
P("This report described AmanLink as a bilingual platform for reviewing phishing and social-engineering indicators across links, text messages, files, QR content, email headers, domain context and optional breach lookups. Laravel separates authentication, consent and scan orchestration from reusable Python FastAPI scanner modules. Evidence-oriented outputs distinguish verdict from coverage, while privacy controls minimize ordinary persistence and gate selected external queries.")
P("Recorded software tests demonstrate behavior for specified regression cases; the synthetic evaluator measures behavior on authored examples. SMS and message each scored 126 synthetic cases, while link scored only 17 applicable cases. File, QR and email have no labeled examples, and domain and breach are unscored offline. These results are regression evidence, not a calibrated classifier benchmark or a claim of protection.")
P("The project has substantial application controls but documented release gaps. The locked Laravel 11.57.1 dependency audit contains four framework advisory records, including a high-severity email-validation advisory record. A supported framework upgrade and full regression are still required. The configured Google callback and real provider sign-in have not been verified end to end. Reverse-proxy headers, upload limits, backups and multi-worker rate controls also need deployment-owner review. These findings should be discussed openly in the defense.")
H("5.2 Limitations",2)
for item in [
"The local rules are not trained, calibrated, or independently validated on representative phishing data; false positives, false negatives and drift remain possible.",
"The email scanner does not cryptographically verify DKIM signatures or authenticate a receiving server; header values are treated as claims and context.",
"Ordinary URL analysis does not visit destinations and cannot verify live page content, redirects, TLS or current compromise status.",
"Static file analysis is bounded and does not execute files or replace an isolated malware-analysis sandbox.",
"OCR depends on Windows and language packs; extracted text can be wrong and needs user review.",
"Provider coverage depends on explicit consent, credentials, quotas, freshness and network availability.",
"The evaluator lacks independent file, QR and email labels; link has sparse scored support; domain and breach remain unscored offline.",
"Real Google OAuth callback validation, public-domain deployment and several infrastructure controls remain unverified.",
"The locked Laravel framework has recorded dependency advisories; remediation and regression testing remain open.",
"No controlled user study with older adults or users with limited digital confidence, formal accessibility certification, independent penetration-test certification, or production load test is claimed."
]: doc.add_paragraph(item,style="List Bullet")
H("5.3 Prioritized Future Work",2)
T(["Priority","Action","Acceptance evidence"],[
("P0","Upgrade Laravel to a currently supported framework release and resolve applicable advisories.","Clean supported dependency audit; PHP/Python/JS regressions pass; rollback plan recorded."),
("P0","Confirm the application origin and Google callback with the provider; perform real login/logout/session round trip.","Exact callback match, state retained, identity ownership checked, no credential values in logs."),
("P1","Assemble independent, ethically and legally approved Arabic/English examples with scanner-specific labels.","Source/license, consent, deduplication, annotation procedure, manifest hash, held-out set."),
("P1","Expand per-scanner evaluation with support, uncertainty intervals and coverage counts.","Relevant ground truth for each modality; unavailable separated; no inferred benign labels."),
("P1","Review proxy, backup, host log, scheduler and worker topology.","Deployment evidence for headers, data retention, alerting and rate-limit assumptions."),
("P1","Run an ethics-approved usability study with older adults and users with varied digital confidence.","Recruitment/consent approval; task completion, time, error rate, warning comprehension, and assistive-technology observations; no age-based risk labeling."),
("P2","Extend and evaluate Arabic rule coverage, dialect and code switching.","Licensed curated corpus, rule-level error review and per-language metrics."),
("P2","Assess live threat-intelligence integrations.","Consent UX, provider terms, disclosure impact, quotas, staleness and failure-state evidence.")
])
C("Table 5.1","Prioritized future work and measurable acceptance evidence.")
H("5.4 Final Assessment",2)
P("AmanLink is a substantial multi-component project whose strongest defensible contribution is its privacy-aware integration, reusable scanner architecture, bilingual evidence presentation, and disciplined separation of uncertainty from verdict. Its academic value is supported by traceable source, test and dataset evidence. The available results do not show that it detects all phishing or outperforms mature protection services. The open dependency, OAuth and deployment items mean this report cannot certify production readiness; they are explicit work items for the project team.")

# Appendices supporting reproducibility and the oral defense.
H("Appendix A  Reproducibility and Test Commands",1)
P("Run commands only against isolated test configuration. Do not direct test suites at a user, shared demonstration, or production database.")
for text in [
r"Laravel: php vendor/bin/phpunit --exclude-group live-engine --no-progress",
r"Engine: .\venv\Scripts\python.exe -B -m unittest discover -s tests -v",
r"Browser: node --test (Get-ChildItem laravel/tests/browser -Filter '*.test.mjs' | ForEach-Object FullName)",
r"Offline evaluator: .\venv\Scripts\python.exe -B -m tools.evaluate_independent --bundled-synthetic --output ..\docs\INDEPENDENT_EVALUATION_SYNTHETIC_REPORT.json",
r"Report checks: bundled-python -B -m unittest discover -s docs -p test_report_structure.py -v"
]:
    p=P(text); p.paragraph_format.left_indent=Inches(.18)
    for r in p.runs: r.font.name="Consolas"; r.font.size=Pt(9); r._element.rPr.rFonts.set(qn("w:eastAsia"),"Consolas")
P("The full PHP/Python/JS suite totals in Table 4.2 are previously recorded project verification results, not a full code-suite rerun during report assembly. The independent synthetic evaluator was rerun on 14 November 2026. Its exact aggregate is docs/INDEPENDENT_EVALUATION_SYNTHETIC_REPORT.json.")
H("Appendix B  Evidence and Screenshot Register",1)
P("The dataset provenance and evaluation protocol are documented in the project artifacts [24], while the security hardening inventory and verification basis are summarized in [25]. These repository records support traceability; they are not independent external audits.")
T(["Artifact","Source","Supports","Does not prove"],[
("Current frontend source","laravel/resources/views and laravel/public/css/app.css","Bilingual interface structure and presentation rules.","Rendered layout at every browser size."),
("Synthetic aggregate","docs/INDEPENDENT_EVALUATION_SYNTHETIC_REPORT.json","Hashes, labels, metric values and coverage counts.","Independent field performance."),
("Recorded test totals","docs/WORK_LOG.md; 14 Nov. verification entry","Regression execution outcomes.","Penetration-test or production certification."),
("Composer audit","docs/composer-audit.json and docs/SECURITY.md","Known framework advisory snapshot.","Complete OS, proxy, browser or unknown-vulnerability audit.")
])
C("Table A.1","Evidence register and interpretation limits.")
H("Appendix C  Defense Demonstration Safety Notes",1)
P("Use a disposable account and isolated local test database. Choose harmless documentation URLs and generated in-memory fixtures. Keep external-provider consent unchecked unless the demonstration genuinely requires a lookup and the data is safe to disclose. Do not use personal messages, real credentials, live suspicious attachments, or confidential account addresses. Capture only screens without personal identifiers; keep provider keys out of the report, slides and screenshots. Explain that each verdict is guidance bounded by its evidence.")
P("A clear demonstration sequence is: show the home page, submit a harmless sample, review the suggested check, confirm it, inspect evidence and coverage, show that ordinary history contains metadata rather than the original input, then show the synthetic evaluation provenance. A screen proves the interface state; corresponding assertions and logs prove the tested behavior.")

# IEEE references, numbered citations in all chapters.
H("References",1)
refs=[
"[1] Cybersecurity and Infrastructure Security Agency, “Avoid Phishing Scams with Three Simple Tips,” Secure Our World, 2023. [Online]. Available: https://www.cisa.gov/sites/default/files/2024-09/Secure-Our-World-Phishing-Tip-Sheet.pdf. [Accessed: Nov. 14, 2026].",
"[2] C. Pascoe, S. Quinn, and K. Scarfone, The NIST Cybersecurity Framework (CSF) 2.0, NIST CSWP 29, Feb. 2024, doi: 10.6028/NIST.CSWP.29.",
"[3] Zarqa University, Faculty of Information Technology, Graduation Project Course Plan, Issue 03, Oct. 2023. The listed learning resource is “IT Graduation Project Documentation Guidelines” (2024). [Online]. Available: https://www.zu.edu.jo/UploadFile/Courses/CoursePlan/CoursePlan_81443_38372.pdf.",
"[4] OWASP Foundation, Application Security Verification Standard, Version 5.0.0, May 2025. [Online]. Available: https://asvs.owasp.org/. [Accessed: Nov. 14, 2026].",
"[5] J. M. McCallister, J. M. Grance, and K. A. Scarfone, NIST Privacy Framework: A Tool for Improving Privacy through Enterprise Risk Management, Version 1.0, NIST CSWP 10, Jan. 2020, doi: 10.6028/NIST.CSWP.10.",
"[6] D. Dittrich and E. Kenneally, The Menlo Report: Ethical Principles Guiding Information and Communication Technology Research, U.S. Department of Homeland Security, 2012.",
"[7] Google, “Safe Browsing API: REST Reference,” Google for Developers. [Online]. Available: https://developers.google.com/safe-browsing/reference/rest. [Accessed: Nov. 14, 2026].",
"[8] Microsoft, “Microsoft Defender SmartScreen,” Microsoft Learn. [Online]. Available: https://learn.microsoft.com/en-us/windows/security/operating-system-security/virus-and-threat-protection/microsoft-defender-smartscreen/. [Accessed: Nov. 14, 2026].",
"[9] S. Kitterman, “Sender Policy Framework (SPF) for Authorizing Use of Domains in Email, Version 1,” RFC 7208, IETF, Apr. 2014, doi: 10.17487/RFC7208.",
"[10] D. Crocker, T. Hansen, and M. Kucherawy, Eds., “DomainKeys Identified Mail (DKIM) Signatures,” RFC 6376, IETF, Sep. 2011, doi: 10.17487/RFC6376.",
"[11] M. Kucherawy, B. Long, and M. S. Hansen, “Domain-based Message Authentication, Reporting, and Conformance (DMARC),” RFC 9989, IETF, May 2026, doi: 10.17487/RFC9989.",
"[12] Hashemite Kingdom of Jordan, Personal Data Protection Law No. 24 of 2023, Official English Translation, Ministry of Digital Economy and Entrepreneurship. [Online]. Available: https://www.modee.gov.jo/EBV4.0/Root_Storage/EN/1/PDP_Law_-_English_Version-_officail_translation.pdf. [Accessed: Nov. 14, 2026].",
"[13] T. Almeida and J. Hidalgo, “SMS Spam Collection,” UCI Machine Learning Repository, 2011, doi: 10.24432/C5CC84.",
"[14] A. Safi and S. Singh, “A systematic literature review on phishing website detection techniques,” Journal of King Saud University—Computer and Information Sciences, vol. 35, no. 2, pp. 590–611, 2023, doi: 10.1016/j.jksuci.2023.01.004.",
"[15] I. Fette, N. Sadeh, and A. Tomasic, “Learning to detect phishing emails,” in Proc. 16th Int. Conf. World Wide Web, 2007, pp. 649–656, doi: 10.1145/1242572.1242660.",
"[16] G. Xiang, J. Hong, C. P. Rose, and L. Cranor, “CANTINA+: A feature-rich machine learning framework for detecting phishing web sites,” ACM Trans. Inf. Syst. Secur., vol. 14, no. 2, Art. no. 21, 2011, doi: 10.1145/2019599.2019606.",
"[17] V. Le Pochat et al., “Tranco: A research-oriented top sites ranking hardened against manipulation,” in Proc. Network and Distributed System Security Symp., 2019, doi: 10.14722/ndss.2019.23386.",
"[18] VirusTotal, “API Overview,” Developer Documentation. [Online]. Available: https://docs.virustotal.com/docs/api-overview. [Accessed: Nov. 14, 2026].",
"[19] PhishTank, “API Information and Developer Information.” [Online]. Available: https://phishtank.org/api_info.php. [Accessed: Nov. 14, 2026].",
"[20] OWASP Foundation, “File Upload Cheat Sheet,” OWASP Cheat Sheet Series. [Online]. Available: https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html. [Accessed: Nov. 14, 2026].",
"[21] OWASP Foundation, “Server Side Request Forgery Prevention Cheat Sheet,” OWASP Cheat Sheet Series. [Online]. Available: https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html. [Accessed: Nov. 14, 2026].",
"[22] A. Nelson, S. Rekhi, M. Souppaya, and K. Scarfone, Incident Response Recommendations and Considerations for Cybersecurity Risk Management, NIST SP 800-61 Rev. 3, Apr. 2025, doi: 10.6028/NIST.SP.800-61r3.",
"[23] scikit-learn developers, “Model Evaluation: Quantifying the Quality of Predictions,” User Guide. [Online]. Available: https://scikit-learn.org/stable/modules/model_evaluation.html. [Accessed: Nov. 14, 2026].",
"[24] AmanLink project repository, “Independent scanner evaluation design and synthetic evaluation report,” docs/INDEPENDENT_EVALUATION_DESIGN.md and docs/INDEPENDENT_EVALUATION_SYNTHETIC_REPORT.json, accessed Nov. 14, 2026.",
"[25] AmanLink project repository, “Security hardening design and verification,” docs/SECURITY.md, accessed Nov. 14, 2026.",
"[26] World Wide Web Consortium, “Web Content Accessibility Guidelines (WCAG) 2.2,” W3C Recommendation, Oct. 5, 2023. [Online]. Available: https://www.w3.org/TR/WCAG22/. [Accessed: Nov. 14, 2026].",
"[27] M. D. Grilli et al., “Is This Phishing? Older Age Is Associated with Greater Difficulty Discriminating Between Safe and Malicious Emails,” J. Gerontol. B Psychol. Sci. Soc. Sci., vol. 76, no. 9, pp. 1711–1715, 2021, doi: 10.1093/geronb/gbaa228.",
"[28] T. Lin, D. E. Capecci, D. M. Ellis, H. A. Rocha, S. Dommaraju, D. S. Oliveira, and N. C. Ebner, “Susceptibility to Spear-Phishing Emails: Effects of Internet User Demographics and Email Content,” ACM Trans. Comput.-Hum. Interact., vol. 26, no. 5, Art. no. 32, 2019, doi: 10.1145/3336141."
]
for ref in refs: P(ref)

# Word should refresh the TOC field when opened; preserve all page and style setup.
update=OxmlElement("w:updateFields"); update.set(qn("w:val"),"true"); doc.settings._element.append(update)
doc.core_properties.title="AmanLink Graduation Project Report"
doc.core_properties.subject="Complete draft — Zarqa University, Faculty of Information Technology"
doc.core_properties.author="[Student Name]"
doc.core_properties.keywords="AmanLink, phishing, social engineering, cybersecurity, privacy"
out=Path("docs/AmanLink_Graduation_Project_Report_COMPLETE_DRAFT.docx")
doc.save(out)
print("Created",out,"paragraphs",len(doc.paragraphs),"tables",len(doc.tables),"images",len(doc.inline_shapes))


