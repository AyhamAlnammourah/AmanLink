"""Private SQLite job metadata. Raw inputs and scanner responses never enter this store."""
import hashlib
import json
import os
import re
import sqlite3
import time
import uuid
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path


ACTIVE = ('accepted', 'running', 'cancelling')
TERMINAL = ('completed', 'failed', 'cancelled')
PHASES = {'accepted', 'analysis_started', 'type_detected', 'local_completed', 'external_started',
          'url_parsed', 'url_features_checked', 'domain_identity_checked', 'message_context_checked',
          'external_finished', 'risk_assessed', 'cancel_requested', *TERMINAL}
KINDS = {'target', 'link', 'message', 'sms', 'text'}
FAILURES = {'interrupted', 'timeout', 'invalid_input', 'analysis_unavailable', 'cancelled'}
RETENTION = 15 * 60
MAX_ACTIVE = 4
MAX_PER_OWNER = 2
MAX_RETAINED = 2048


class JobUnavailable(Exception):
    pass


class JobCancelled(Exception):
    pass


def owner_fingerprint(value):
    if not isinstance(value, str) or not re.fullmatch(r'[a-f0-9]{64}', value):
        return None
    return hashlib.sha256(value.encode('ascii')).hexdigest()


def iso_time(timestamp):
    return datetime.fromtimestamp(timestamp, timezone.utc).isoformat(timespec='milliseconds')


def default_job_database():
    return Path(os.environ.get('AMANLINK_JOB_DATABASE') or
                Path(__file__).resolve().parents[2] / '.run' / 'scan_jobs.sqlite')


class ScanJobs:
    def __init__(self, path, clock=time.time):
        self.path = Path(path)
        self.clock = clock
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        # Windows deployments inherit the operator's directory permissions.
        fd = os.open(self.path, os.O_CREAT | os.O_WRONLY, 0o600)
        os.close(fd)
        with self.transaction() as db:
            db.execute('''CREATE TABLE IF NOT EXISTS scan_jobs (
                id TEXT PRIMARY KEY, owner TEXT NOT NULL, kind TEXT NOT NULL,
                status TEXT NOT NULL, created REAL NOT NULL, deadline REAL NOT NULL,
                lease_until REAL NOT NULL, expires REAL NOT NULL, reason TEXT, decision TEXT
            )''')
            db.execute('''CREATE TABLE IF NOT EXISTS scan_job_events (
                job_id TEXT NOT NULL REFERENCES scan_jobs(id) ON DELETE CASCADE,
                seq INTEGER NOT NULL, at REAL NOT NULL, phase TEXT NOT NULL,
                PRIMARY KEY (job_id, seq)
            )''')
            db.execute('CREATE INDEX IF NOT EXISTS scan_jobs_owner ON scan_jobs(owner)')
            db.execute('CREATE INDEX IF NOT EXISTS scan_jobs_expiry ON scan_jobs(expires)')

    @contextmanager
    def transaction(self, *, write=True):
        try:
            with closing(sqlite3.connect(self.path, timeout=.75)) as db:
                db.row_factory = sqlite3.Row
                db.execute('PRAGMA foreign_keys = ON')
                db.execute('PRAGMA secure_delete = ON')
                with db:
                    db.execute('BEGIN IMMEDIATE' if write else 'BEGIN')
                    yield db
        except sqlite3.Error:
            raise JobUnavailable() from None

    def _event(self, db, job_id, phase, now):
        if phase not in PHASES:
            raise ValueError('Unknown job phase')
        db.execute('''INSERT INTO scan_job_events (job_id, seq, at, phase)
            SELECT ?, COALESCE(MAX(seq), 0) + 1, ?, ? FROM scan_job_events WHERE job_id = ?''',
                   (job_id, now, phase, job_id))

    def _prune(self, db, now):
        db.execute('DELETE FROM scan_jobs WHERE expires <= ?', (now,))
        # A deadline belongs to the job even across process restarts. An active
        # worker retains its admission slot until cleanup or its recovery lease.
        expired = db.execute('''SELECT id, status FROM scan_jobs
            WHERE status IN ('accepted', 'running', 'cancelling') AND deadline <= ?''', (now,))
        for row in expired.fetchall():
            cancelled = row['status'] == 'cancelling'
            state = 'cancelled' if cancelled else 'failed'
            reason = 'cancelled' if cancelled else 'interrupted'
            db.execute('UPDATE scan_jobs SET status=?, reason=? WHERE id=?', (state, reason, row['id']))
            self._event(db, row['id'], state, now)

    def prune(self):
        with self.transaction() as db:
            self._prune(db, self.clock())

    def create(self, owner, kind, timeout):
        if kind not in KINDS or not owner:
            raise ValueError('Invalid job scope')
        job_id = uuid.uuid4().hex
        now = self.clock()
        with self.transaction() as db:
            self._prune(db, now)
            counts = db.execute('''SELECT COUNT(*) AS total,
                SUM(lease_until > ?) AS active, SUM(owner = ? AND lease_until > ?) AS owned
                FROM scan_jobs''', (now, owner, now)).fetchone()
            if (counts['total'] >= MAX_RETAINED or (counts['active'] or 0) >= MAX_ACTIVE
                    or (counts['owned'] or 0) >= MAX_PER_OWNER):
                return None
            db.execute('''INSERT INTO scan_jobs (id, owner, kind, status, created, deadline, lease_until, expires)
                VALUES (?, ?, ?, 'accepted', ?, ?, ?, ?)''',
                       (job_id, owner, kind, now, now + timeout, now + timeout + 90, now + RETENTION))
            self._event(db, job_id, 'accepted', now)
        return job_id

    def progress(self, job_id, phase):
        with self.transaction() as db:
            state = db.execute('SELECT status FROM scan_jobs WHERE id=?', (job_id,)).fetchone()
            if state is None or state['status'] not in ('accepted', 'running'):
                raise JobCancelled()
            if phase == 'analysis_started':
                db.execute("UPDATE scan_jobs SET status='running' WHERE id=?", (job_id,))
            self._event(db, job_id, phase, self.clock())

    def finish(self, job_id, state, *, result=None, reason=None, release=True):
        if state not in TERMINAL or (reason is not None and reason not in FAILURES):
            raise ValueError('Invalid terminal state')
        with self.transaction() as db:
            now = self.clock()
            row = db.execute('SELECT status FROM scan_jobs WHERE id=?', (job_id,)).fetchone()
            if row is None:
                return None
            if release:
                db.execute('UPDATE scan_jobs SET lease_until=? WHERE id=?', (now, job_id))
            if row['status'] in TERMINAL:
                return row['status']
            if row['status'] == 'cancelling':
                state, result, reason = 'cancelled', None, 'cancelled'
            decision = json.dumps(result, ensure_ascii=False, separators=(',', ':')) if result else None
            db.execute('UPDATE scan_jobs SET status=?, reason=?, decision=? WHERE id=?',
                       (state, reason, decision, job_id))
            self._event(db, job_id, state, now)
            return state

    def request_cancel(self, owner, job_id):
        with self.transaction() as db:
            now = self.clock()
            self._prune(db, now)
            row = db.execute('SELECT status FROM scan_jobs WHERE owner=? AND id=?', (owner, job_id)).fetchone()
            if row is None:
                return None
            if row['status'] in ('accepted', 'running'):
                db.execute("UPDATE scan_jobs SET status='cancelling' WHERE id=?", (job_id,))
                self._event(db, job_id, 'cancel_requested', now)
                return 'cancelling'
            return row['status']

    def snapshot(self, owner, job_id, after=0):
        with self.transaction(write=False) as db:
            now = self.clock()
            row = self._owned_job(db, owner, job_id, now)
            if row is None:
                return None
            if row['status'] not in ACTIVE or row['deadline'] > now:
                return self._read_snapshot(db, row, after)
        # Only an overdue live job needs recovery writes. Re-read after
        # obtaining the lock, since a worker could have finished in between.
        with self.transaction() as db:
            now = self.clock()
            self._prune(db, now)
            row = self._owned_job(db, owner, job_id, now)
            return self._read_snapshot(db, row, after) if row else None

    @staticmethod
    def _owned_job(db, owner, job_id, now):
        return db.execute('SELECT * FROM scan_jobs WHERE owner=? AND id=? AND expires>?',
                          (owner, job_id, now)).fetchone()

    @staticmethod
    def _read_snapshot(db, row, after):
        events = db.execute('''SELECT seq, at, phase FROM scan_job_events
                WHERE job_id=? AND seq>? ORDER BY seq LIMIT 128''', (row['id'], after)).fetchall()
        return {'id': row['id'], 'kind': row['kind'], 'status': row['status'], 'reason': row['reason'],
                'expires_at': iso_time(row['expires']),
                'events': [{'sequence': event['seq'], 'at': iso_time(event['at']),
                            'phase': event['phase'], 'source': 'engine'} for event in events],
                'decision': json.loads(row['decision']) if row['decision'] else None}
