"""Actual inert form parsing and controlled action enforcement. No network I/O."""
from dataclasses import dataclass, field
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import secrets
from urllib.parse import urljoin, urlsplit

from core.attack_reasoning import reason_from_evidence

FIXTURE_IDS = ('legitimate', 'cross_origin', 'insecure')
POLICY_VERSION = 'controlled_forms_v1'
SENSITIVE = {'password', 'email', 'tel'}


@dataclass
class Form:
    action: str
    method: str
    fields: list = field(default_factory=list)


class FormParser(HTMLParser):
    def __init__(self, base):
        super().__init__(convert_charrefs=True)
        self.base = base
        self.forms = []
        self.current = None
        self.field_count = 0

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == 'base' or tag == 'script':
            raise ValueError('Unsupported controlled content')
        if tag == 'form':
            if self.current is not None or len(self.forms) >= 16:
                raise ValueError('Form limit')
            self.current = Form(urljoin(self.base, values.get('action', self.base)),
                                values.get('method', 'get').lower())
            self.forms.append(self.current)
        if tag in ('input', 'textarea', 'select') and self.current is not None:
            self.field_count += 1
            if self.field_count > 256:
                raise ValueError('Field limit')
            kind = values.get('type', 'text').lower() if tag == 'input' else tag
            if kind not in ('submit', 'reset', 'button', 'file') and 'disabled' not in values:
                self.current.fields.append(kind)

    def handle_endtag(self, tag):
        if tag == 'form':
            self.current = None


def origin(value):
    parsed = urlsplit(value)
    if parsed.scheme not in ('http', 'https') or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError('Invalid form action')
    return parsed.scheme, parsed.hostname.lower(), parsed.port or (443 if parsed.scheme == 'https' else 80)


def action_decision(form, base):
    source, target = origin(base), origin(form.action)
    sensitive = bool(set(form.fields) & SENSITIVE)
    reason = 'allowed'
    if target != source:
        reason = 'unexpected_destination'
    elif sensitive and (target[0] != 'https' or form.method != 'post'):
        reason = 'insecure_sensitive_submission'
    elif form.method not in ('get', 'post'):
        reason = 'unsupported_method'
    return {'allowed': reason == 'allowed', 'reason': reason, 'sensitive_fields': sensitive,
            'destination_relation': 'same_origin' if source == target else 'cross_origin'}


def make_identity(fields):
    values = []
    for kind in fields:
        if kind == 'email':
            value = 'sample-' + secrets.token_hex(6) + '@identity.example.test'
        elif kind == 'password':
            value = secrets.token_urlsafe(24)
        elif kind == 'tel':
            value = '+12025550199'  # Reserved fictional example, used solely inside this lab.
        else:
            value = 'Lab-' + secrets.token_hex(6)
        values.append(value)
    return values


class ControlledDispatcher:
    def __init__(self):
        self.dispatch_count = 0
        self.received_field_count = 0

    def submit(self, form, base, values):
        decision = action_decision(form, base)
        if len(values) != len(form.fields):
            raise ValueError('Field mismatch')
        if decision['allowed']:
            self.dispatch_count += 1
            self.received_field_count += len(values)
        return decision


def analyze_fixture(fixture_id, consent, exercise_identity=False):
    if consent is not True or type(exercise_identity) is not bool or fixture_id not in FIXTURE_IDS:
        raise ValueError('Controlled lab consent and fixture required')
    path = Path(__file__).resolve().parents[1] / 'lab_fixtures' / (fixture_id + '.json')
    raw = path.read_bytes()
    if len(raw) > 1024 * 1024:
        raise ValueError('Fixture limit')
    fixture = json.loads(raw)
    parser = FormParser(fixture['base'])
    parser.feed(fixture['html'])
    parser.close()
    if not parser.forms or parser.current is not None:
        raise ValueError('Invalid controlled form')
    sink = ControlledDispatcher()
    evidence = []
    timeline = []
    level = 'no_warning'
    generated = 0
    for index, form in enumerate(parser.forms, 1):
        decision = action_decision(form, fixture['base'])
        timeline.append({'event': 'form_inspected', 'form': index, 'field_count': len(form.fields),
                         'destination_relation': decision['destination_relation']})
        suspicious = not decision['allowed']
        if suspicious:
            level = 'use_caution'
        signal = 'controlled_' + decision['reason']
        explanation = {
            'en': 'The inspected form matches the controlled destination and submission policy.',
            'ar': 'يطابق النموذج المفحوص سياسة الوجهة والإرسال في المختبر المضبوط.',
        }
        if suspicious:
            explanation = {
                'en': 'The inspected form requests submission outside the controlled destination or sensitive-data policy.',
                'ar': 'يطلب النموذج المفحوص إرسالًا يتجاوز سياسة الوجهة أو البيانات الحساسة في المختبر المضبوط.',
            }
        if exercise_identity:
            values = make_identity(form.fields)
            generated += len(values)
            timeline.append({'event': 'identity_fields_filled', 'form': index, 'field_count': len(values)})
            try:
                actual = sink.submit(form, fixture['base'], values)
                timeline.append({'event': 'submission_allowed' if actual['allowed'] else 'submission_blocked',
                                 'form': index, 'reason': actual['reason'], 'sensitive_fields': actual['sensitive_fields']})
            finally:
                values.clear()
            if suspicious and decision['sensitive_fields']:
                level = 'potential_threat'
        evidence.append({'signal': signal, 'stage': 'destination', 'kind': 'controlled_form',
                         'severity': 'use_caution' if suspicious else 'no_warning',
                         'explanation': explanation, 'source': POLICY_VERSION,
                         'origin': 'controlled_simulation'})
    return {'scan_type': 'message', 'threat_level': level,
            'summary': 'Controlled laboratory findings provide guidance for this authored fixture.',
            'summary_ar': 'تقدّم نتائج المختبر المضبوط إرشادًا لهذه العينة المؤلفة.',
            'indicators': [], 'evidence': evidence,
            'analysis': {'schema_version': 'amanlink-x-lab-v1', 'rules_sha256': hashlib.sha256(raw).hexdigest()},
            'details': {'analysis_status': 'ok', 'analysis_mode': 'controlled_lab', 'fixture_id': fixture_id,
                        'origin': 'controlled_simulation', 'policy_version': POLICY_VERSION,
                        'evidence': evidence, 'timeline': timeline,
                        'ghost_identity': {'exercised': exercise_identity, 'generated_field_count': generated},
                        'protection': {'dispatch_count': sink.dispatch_count, 'received_field_count': sink.received_field_count,
                                       'blocked_count': sum(event['event'] == 'submission_blocked' for event in timeline)},
                        'isolated_browser': {'status': 'unavailable', 'reason': 'isolation_not_qualified'},
                        'external_apis_used': [], 'reasoning': reason_from_evidence(evidence)}}
