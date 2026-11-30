import React, { useEffect, useRef, useState } from 'react';

const terminal = new Set(['completed', 'cancelled', 'failed']);
const storageKey = 'amanlink-active-job';
const jobIdPattern = /^[a-f0-9]{32}$/;
const reportPath = /^\/scan\/jobs\/([a-f0-9]{32})\/report$/;
const copy = {
    activity: ['Scan activity', 'سجل الفحص'],
    report_activity: ['This scan’s activity', 'مراحل هذا الفحص'],
    activity_loading: ['Loading scan activity…', 'جارٍ تحميل مراحل الفحص…'],
    activity_unavailable: ['This scan’s activity has expired or is unavailable.', 'انتهت صلاحية مراحل هذا الفحص أو أنها غير متاحة.'],
    open_report: ['Open full report', 'عرض التقرير الكامل'],
    report_unavailable: ['The detailed report is unavailable. The scan summary is below.', 'التقرير التفصيلي غير متاح. يظهر ملخّص الفحص أدناه.'],
    submitting: ['Submitting scan…', 'جارٍ إرسال الفحص…'],
    uploading: ['Checking the file…', 'جارٍ فحص الملف…'],
    retry: ['Reconnecting to the scan…', 'جارٍ إعادة الاتصال بالفحص…'],
    network_unavailable: ['Live scan updates are unavailable.', 'تحديثات الفحص المباشر غير متاحة.'],
    unavailable: ['Unavailable', 'غير متاح'],
    close: ['Close', 'إغلاق'], cancel: ['Cancel scan', 'إلغاء الفحص'],
    file: ['Use the regular scan button for uploaded files.', 'استخدم زر الفحص المعتاد للملفات المرفوعة.'],
    consent: ['Use the regular scan button with external permission selected.', 'استخدم زر الفحص المعتاد عند تحديد الإذن الخارجي.'],
    invalid: ['Enter a supported link or message.', 'أدخل رابطاً أو رسالةً مدعومة.'],
    one_input: ['Use a single input. Remove the file or clear the text to proceed.', 'استخدم مدخلًا واحدًا. أزل الملف أو امسح النص للمتابعة.'],
    too_large: ['Choose a file up to 16 MiB.', 'اختر ملفًا بحجم لا يتجاوز ١٦ ميبيبايت.'],
    empty_file: ['The file is empty. Choose another file.', 'الملف فارغ. اختر ملفًا آخر.'],
    normal: ['Normal', 'عادي'], expert: ['Expert', 'خبير'],
    coverage: ['Check coverage', 'تغطية الفحوص'], evidence: ['Evidence', 'الأدلة'],
    decision: ['Decision inputs', 'مدخلات القرار'],
    absent: ['No risk verdict was available for this input.', 'لم تتوفر نتيجة مخاطر لهذا المدخل.'],
    guidance: ['Use the completed checks as guidance. Verify unexpected requests independently.',
        'استرشد بالفحوص المكتملة وتحقّق من الطلبات غير المتوقعة عبر قناة مستقلة.'],
    accepted: ['Scan accepted', 'قُبل الفحص'],
    analysis_started: ['Analysis started', 'بدأ التحليل'],
    url_parsed: ['Actual hostname and URL components parsed', 'حُدّد المضيف الفعلي وأجزاء الرابط'],
    url_features_checked: ['Encoding, URL structure and connection scheme checked', 'فُحص الترميز وبنية الرابط ونوع الاتصال'],
    domain_identity_checked: ['Domain resemblance checked against local references', 'فُحص تشابه النطاق مع المراجع المحلية'],
    message_context_checked: ['Message context, negation and requested actions checked', 'فُحص سياق الرسالة والنفي والإجراءات المطلوبة'],
    scope: ['Local checks run first. Additional checks run only with your selected permissions. The isolated browser is unavailable.',
        'تبدأ الفحوص محليًا. تُنفّذ الفحوص الإضافية حسب الأذونات التي تختارها. المتصفح المعزول غير متاح حاليًا.'],
    rules_scope: ['This result uses local rules. No approved trained model was used unless listed in coverage.',
        'تستند النتيجة إلى قواعد محلية. لا يُستخدم نموذج مدرّب معتمد إلا إذا ظهر في تغطية الفحوص.'],
    type_detected: ['Input type checked', 'فُحص نوع المدخل'],
    local_completed: ['Local checks finished', 'انتهت الفحوص المحلية'],
    external_started: ['Consented checks started', 'بدأت الفحوص المصرّح بها'],
    external_finished: ['Consented checks finished', 'انتهت الفحوص المصرّح بها'],
    risk_assessed: ['Risk assessment generated', 'أُعدّ تقييم المخاطر'],
    cancel_requested: ['Cancellation requested', 'طُلب الإلغاء'],
    completed: ['Completed', 'مكتمل'], cancelled: ['Scan cancelled', 'أُلغي الفحص'],
    failed: ['Failed', 'تعذّر التنفيذ'], running: ['Scan running', 'الفحص جارٍ'],
    cancelling: ['Cancelling scan', 'جارٍ إلغاء الفحص'],
    timeout: ['The scan reached its time limit.', 'بلغ الفحص المهلة المحددة.'],
    interrupted: ['The analysis was interrupted.', 'انقطع التحليل.'],
    invalid_input: ['Choose a specific scan tool for this input.', 'اختر أداة فحص محددة لهذا المدخل.'],
    analysis_unavailable: ['Analysis was unavailable.', 'لم يتوفر التحليل.'],
    no_warning: ['No warning from completed checks', 'لم يظهر تحذير في الفحوص المكتملة'],
    use_caution: ['Needs verification', 'بحاجة للتحقّق'], potential_threat: ['Potential threat', 'تهديد محتمل'],
    no_finding: ['Completed without a warning', 'اكتمل دون تحذير'], reported: ['Reported', 'أبلغ المزوّد عن نتيجة'],
    not_requested: ['Check not requested', 'لم يُطلب الفحص'],
    not_configured: ['Not configured', 'غير مُعدّ'], pending: ['Pending', 'قيد الانتظار'],
    inconclusive: ['Inconclusive', 'غير حاسم'], not_applicable: ['Not applicable', 'لا ينطبق'],
    partial: ['Partial coverage', 'تغطية جزئية'], not_found: ['No matching record', 'لا يوجد سجل مطابق'],
    not_supported: ['Unavailable in this scan', 'غير متاح في هذا الفحص'],
    local_rules: ['Local rules', 'القواعد المحلية'], local_model: ['Supplemental URL model', 'نموذج الروابط الإضافي'],
    safe_browsing: ['Google Safe Browsing', 'تصفّح Google الآمن'], virustotal: ['VirusTotal', 'VirusTotal'],
    gemini: ['Gemini', 'Gemini'], cloudflare_workers_ai: ['Cloudflare Workers AI', 'Cloudflare Workers AI'],
    url_reputation: ['URL reputation', 'سمعة الرابط'], dns: ['DNS', 'نظام أسماء النطاقات'],
    registration: ['Registration', 'التسجيل'], domain_reputation: ['Domain reputation', 'سمعة النطاق'],
    http_observation: ['HTTP observation', 'رصد اتصال HTTP'], ip_scope: ['IP scope', 'نطاق عنوان IP'],
    isolated_browser: ['Isolated browser', 'المتصفح المعزول'],
};

function rememberedJob(value) {
    try {
        if (value === null) sessionStorage.removeItem(storageKey);
        else if (value !== undefined) sessionStorage.setItem(storageKey, JSON.stringify({id: value, path: location.pathname}));
        else {
            const saved = JSON.parse(sessionStorage.getItem(storageKey));
            return saved?.path === location.pathname && jobIdPattern.test(saved.id) ? saved.id : null;
        }
    } catch { /* The viewer also works with browser storage disabled. */ }
    return null;
}

async function jobFetch(url, options) {
    const deadline = AbortSignal.timeout(12000);
    const signal = options.signal ? AbortSignal.any([options.signal, deadline]) : deadline;
    const response = await fetch(url, {cache: 'no-store', credentials: 'same-origin', ...options, signal});
    const data = await response.json();
    if (!response.ok) throw Object.assign(new Error(data.message), {status: response.status});
    return data;
}

export function LiveScan({locale, csrf, hasResult}) {
    const label = key => copy[key]?.[locale === 'ar' ? 1 : 0];
    const reportId = hasResult ? location.pathname.match(reportPath)?.[1] : null;
    const [id, setId] = useState(() => reportId || (!hasResult && rememberedJob()) || null);
    const [job, setJob] = useState(null);
    const [events, setEvents] = useState([]);
    const [notice, setNotice] = useState(null);
    const [submitting, setSubmitting] = useState(false);
    const [uploading, setUploading] = useState(false);
    const [cancelling, setCancelling] = useState(false);
    const [expert, setExpert] = useState(false);
    const startRequest = useRef(null);
    const uploadPending = useRef(false);
    const panel = useRef(null);
    const status = job?.status;

    useEffect(() => {
        const start = async event => {
            const form = event.target;
            if (event.defaultPrevented || !(form instanceof HTMLFormElement) || !form.dataset.liveForm) return;
            const fields = form.elements;
            const kind = form.dataset.liveForm;
            const value = (kind === 'target' ? fields.target?.value : fields.value?.value)?.trim();
            const file = fields.file?.files?.[0];
            const busy = startRequest.current || uploadPending.current || (id && !terminal.has(status));
            if (!busy && file && !value && file.size > 0 && file.size <= 16 * 1024 * 1024) {
                uploadPending.current = true;
                setUploading(true);
                setNotice(null);
                setJob(null);
                setId(null);
                setEvents([]);
                rememberedJob(null);
                return;
            }
            event.preventDefault();
            if (busy) {
                panel.current?.scrollIntoView({block: 'center'});
                return;
            }
            if (!form?.reportValidity()) return;
            setNotice(null);
            if (file) {
                setNotice({key: value ? 'one_input' : file.size === 0 ? 'empty_file' : 'too_large'});
                return;
            }
            if (!value) { setNotice({key: 'invalid'}); return; }
            const submitter = event.submitter;
            const external = kind === 'target' && submitter?.name === 'external_checks' && submitter.value === 'yes';
            const controller = new AbortController();
            startRequest.current = controller;
            setSubmitting(true);
            requestAnimationFrame(() => panel.current?.scrollIntoView({block: 'center'}));
            setJob(null);
            setId(null);
            setEvents([]);
            setExpert(false);
            rememberedJob(null);
            try {
                const started = await jobFetch('/scan/jobs', {method: 'POST',
                    headers: {'Content-Type': 'application/json', 'X-CSRF-TOKEN': csrf},
                    signal: controller.signal, body: JSON.stringify({kind, value, source: fields.source?.value || 'other',
                        dns_consent: external, http_consent: external,
                        reputation_consent: external, user_consent: !!fields.external_consent?.checked})});
                if (!jobIdPattern.test(started.id)) throw new Error();
                rememberedJob(started.id);
                setId(started.id);
                requestAnimationFrame(() => panel.current?.scrollIntoView({block: 'nearest'}));
            } catch (error) {
                if (!controller.signal.aborted) setNotice({key: 'network_unavailable', message: error.status ? error.message : null});
            } finally {
                if (startRequest.current === controller) {
                    startRequest.current = null;
                    setSubmitting(false);
                }
            }
        };
        document.addEventListener('submit', start);
        return () => document.removeEventListener('submit', start);
    }, [csrf, id, status]);

    useEffect(() => {
        document.documentElement.dataset.liveScanReady = '';
        const resetUpload = () => { uploadPending.current = false; setUploading(false); };
        window.addEventListener('pageshow', resetUpload);
        return () => {
            startRequest.current?.abort();
            window.removeEventListener('pageshow', resetUpload);
            delete document.documentElement.dataset.liveScanReady;
        };
    }, []);

    useEffect(() => {
        if (!id) return;
        const controller = new AbortController();
        let cursor = 0;
        let timer;
        let failures = 0;
        const poll = async () => {
            try {
                const current = await jobFetch('/scan/jobs/' + id + '?after=' + cursor, {signal: controller.signal});
                if (controller.signal.aborted) return;
                failures = 0;
                setNotice(previous => previous?.key === 'retry' ? null : previous);
                const incoming = current.events.filter(event => event.sequence > cursor);
                cursor = incoming.at(-1)?.sequence ?? cursor;
                if (reportId) setEvents(previous => [...previous, ...incoming]);
                setJob(current);
                if (!reportId && current.status === 'completed' && current.report_available) {
                    rememberedJob(null);
                    window.location.assign('/scan/jobs/' + id + '/report');
                } else if (!terminal.has(current.status)) {
                    timer = setTimeout(poll, 700);
                }
            } catch (error) {
                if (controller.signal.aborted) return;
                if (error.status === 404 || ++failures >= 5) {
                    setNotice({key: 'network_unavailable', message: error.status ? error.message : null});
                    rememberedJob(null);
                    setId(null);
                } else {
                    setNotice({key: 'retry'});
                    timer = setTimeout(poll, 1500);
                }
            }
        };
        poll();
        return () => { controller.abort(); clearTimeout(timer); };
    }, [id, reportId]);

    const cancel = async () => {
        setCancelling(true);
        try {
            await jobFetch('/scan/jobs/' + id + '/cancel', {method: 'POST',
                headers: {'Content-Type': 'application/json', 'X-CSRF-TOKEN': csrf}, body: '{}'});
        } catch (error) { setNotice({key: 'network_unavailable', message: error.status ? error.message : null}); }
        finally { setCancelling(false); }
    };
    const close = () => { rememberedJob(null); setId(null); setJob(null); setNotice(null); setEvents([]); };
    const decision = job?.decision;
    if (!id && !notice && !submitting && !uploading) return null;
    const date = new Intl.DateTimeFormat(locale, {timeStyle: 'medium', timeZone: 'Asia/Amman'});
    const timeline = events.length > 0 && <ol role="log" aria-label={label('activity')} className="live-scan-events">
        {events.map(event => <li key={event.sequence} data-phase={event.phase}>
            <time dateTime={event.at}>{date.format(new Date(event.at))}</time> {label(event.phase)}
        </li>)}
    </ol>;
    if (reportId) {
        return <details className="flask-panel live-scan live-scan-history">
            <summary>{label('report_activity')}</summary>
            {timeline || <p role="status">{label(notice || terminal.has(status) ? 'activity_unavailable' : 'activity_loading')}</p>}
        </details>;
    }
    return <div className="live-scan-feedback" ref={panel}>
        {notice && <p role="status">{notice.message || label(notice.key)}</p>}
        {submitting && <p role="status">{label('submitting')}</p>}
        {uploading && <p role="status">{label('uploading')}</p>}
        {id && <p role="status">{label(status || 'running')} {label(job?.reason)}</p>}
        {job?.report_available && <a className="button button-primary" href={'/scan/jobs/' + id + '/report'}>{label('open_report')}</a>}
        {decision && !job.report_available && <div data-live-verdict={decision.verdict || 'observation'}>
            <p>{label('report_unavailable')}</p>
            <h3>{label(decision.verdict) || label('absent')}</h3><p>{label('guidance')}</p>
            <p>{label('rules_scope')}</p>
            <h4>{label('evidence')}</h4><ul>{decision.evidence.map(item => <li key={[item.signal,item.source,item.verdict].join(':')}>
                {item.explanation[locale]} {item.observations > 1 && <span>({item.observations})</span>}
            </li>)}</ul>
            <h4>{label('coverage')}</h4><ul>{decision.coverage.map(item => <li key={item.source}>{label(item.source)} · {label(item.status)}</li>)}</ul>
            <div className="action-row"><button type="button" className="button button-secondary" aria-pressed={!expert} onClick={() => setExpert(false)}>{label('normal')}</button>
                <button type="button" className="button button-secondary" aria-pressed={expert} onClick={() => setExpert(true)}>{label('expert')}</button></div>
            {expert && <div>
                <h4>{label('decision')} <bdi>{decision.version}</bdi></h4><ul>{decision.inputs.map(input => <li key={input.source}>{label(input.source)} · {label(input.verdict)}</li>)}</ul>
            </div>}
        </div>}
        <div className="action-row">
            {id && !terminal.has(status) && <button type="button" className="button button-secondary" disabled={cancelling || status === 'cancelling'} onClick={cancel}>{label('cancel')}</button>}
            {!submitting && (id || notice) && <button type="button" className="button button-secondary" onClick={close}>{label('close')}</button>}
        </div>
    </div>;
}
