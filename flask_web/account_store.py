"""SQLite account services. Scan storage is an explicit metadata allowlist."""
import base64
import hashlib
import json
import re
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from cryptography.fernet import Fernet, InvalidToken
from itsdangerous import URLSafeTimedSerializer, BadData

SCAN_TYPES = {"link", "file", "message", "qr", "email", "image", "redirects"}
LEVELS = {"potential_threat", "use_caution", "no_warning"}
PROVIDERS = {"virustotal_api_key": "VirusTotal", "safe_browsing_api_key": "Google Safe Browsing",
             "gemini_api_key": "Google Gemini", "cloudflare_workers_ai_credential": "Cloudflare Workers AI"}


def now():
    return datetime.now(ZoneInfo("Asia/Amman")).isoformat(timespec="seconds")


def _public_source(value):
    if not isinstance(value, str) or len(value) > 1000:
        return None
    parsed = urlsplit(value)
    return value if parsed.scheme == "https" and parsed.hostname and not parsed.username and not parsed.password else None


class AccountStore:
    def __init__(self, path, secret):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        raw = secret.encode() if isinstance(secret, str) else secret
        self.cipher = Fernet(base64.urlsafe_b64encode(hashlib.sha256(raw + b"/provider-storage/v1").digest()))
        self.signer = URLSafeTimedSerializer(secret, salt="scan-metadata-v1")
        with self.db() as db:
            db.executescript('''
                CREATE TABLE IF NOT EXISTS accounts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, subject_hash TEXT UNIQUE NOT NULL,
                    name TEXT NOT NULL, email TEXT NOT NULL, is_admin INTEGER NOT NULL DEFAULT 0,
                    suspended INTEGER NOT NULL DEFAULT 0, locale TEXT NOT NULL DEFAULT 'ar',
                    experience TEXT NOT NULL DEFAULT 'normal', created_at TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS history (
                    id TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
                    scan_type TEXT NOT NULL, verdict TEXT, availability TEXT NOT NULL,
                    evidence_count INTEGER NOT NULL, created_at TEXT NOT NULL);
                CREATE INDEX IF NOT EXISTS history_owner ON history(user_id, created_at);
                CREATE TABLE IF NOT EXISTS providers (
                    name TEXT PRIMARY KEY, ciphertext TEXT NOT NULL, enabled INTEGER NOT NULL);
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY, actor INTEGER NOT NULL, action TEXT NOT NULL,
                    target TEXT NOT NULL, created_at TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS content (
                    page TEXT NOT NULL, locale TEXT NOT NULL, body TEXT NOT NULL,
                    PRIMARY KEY(page, locale));
                CREATE TABLE IF NOT EXISTS directory (
                    id INTEGER PRIMARY KEY, body TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS initializations (name TEXT PRIMARY KEY);
            ''')

    @contextmanager
    def db(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        try:
            with db:
                yield db
        finally:
            db.close()

    def identity(self, subject, name, email, verified, admin_email):
        subject_hash = hashlib.sha256(subject.encode()).hexdigest()
        admin = bool(verified and email and admin_email and email.casefold() == admin_email.strip().casefold())
        with self.db() as db:
            db.execute("INSERT INTO accounts(subject_hash,name,email,is_admin,created_at) VALUES(?,?,?,?,?) "
                       "ON CONFLICT(subject_hash) DO UPDATE SET email=excluded.email,is_admin=excluded.is_admin",
                       (subject_hash, (name or "Google")[:100], email[:254] if verified else "", int(admin), now()))
            return dict(db.execute("SELECT * FROM accounts WHERE subject_hash=?", (subject_hash,)).fetchone())

    def account(self, user_id):
        if type(user_id) is not int:
            return None
        with self.db() as db:
            row = db.execute("SELECT * FROM accounts WHERE id=? AND suspended=0", (user_id,)).fetchone()
            return dict(row) if row else None

    def settings(self, user_id, name, locale, experience):
        if not name.strip() or len(name) > 100 or locale not in {"ar", "en"} or experience not in {"normal", "expert"}:
            raise ValueError("invalid settings")
        with self.db() as db:
            db.execute("UPDATE accounts SET name=?,locale=?,experience=? WHERE id=?",
                       (name.strip(), locale, experience, user_id))

    def receipt(self, user_id, result):
        kind = result.get("scan_type")
        if kind == "sms":
            kind = "message"
        if kind not in SCAN_TYPES:
            return None
        available = result.get("details", {}).get("verdict_available") is not False
        verdict = result.get("threat_level") if available else None
        availability = "reported" if verdict else "inconclusive"
        if kind in {"image", "redirects"}:
            availability = result.get("observation_status", "inconclusive")
        if verdict is not None and verdict not in LEVELS:
            return None
        return self.signer.dumps({"id": uuid.uuid4().hex, "user_id": user_id, "scan_type": kind,
                                  "verdict": verdict, "availability": availability,
                                  "evidence_count": min(len(result.get("evidence", [])), 10000), "created_at": now()})

    def save(self, user_id, token):
        try:
            row = self.signer.loads(token, max_age=1800)
        except (BadData, TypeError):
            raise ValueError("invalid receipt") from None
        fields = {"id", "user_id", "scan_type", "verdict", "availability", "evidence_count", "created_at"}
        if (not isinstance(row, dict) or set(row) != fields or row["user_id"] != user_id
                or row["scan_type"] not in SCAN_TYPES or row["verdict"] not in LEVELS | {None}
                or row["availability"] not in {"reported", "inconclusive", "observed", "unavailable"}
                or type(row["evidence_count"]) is not int or not 0 <= row["evidence_count"] <= 10000):
            raise ValueError("invalid receipt")
        with self.db() as db:
            db.execute("INSERT OR IGNORE INTO history(id,user_id,scan_type,verdict,availability,evidence_count,created_at) "
                       "VALUES(:id,:user_id,:scan_type,:verdict,:availability,:evidence_count,:created_at)", row)

    def history(self, user_id, filters=None, limit=100):
        filters = filters or {}
        clauses, args = ["user_id=?"], [user_id]
        for param, column, allowed in (("type", "scan_type", SCAN_TYPES), ("level", "verdict", LEVELS)):
            if filters.get(param) in allowed:
                clauses.append(column + "=?")
                args.append(filters[param])
        for param, operation in (("from", ">="), ("to", "<=")):
            value = filters.get(param, "")
            if value:
                try:
                    if not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', value):
                        raise ValueError("invalid date")
                    datetime.strptime(value, "%Y-%m-%d")
                except (ValueError, TypeError):
                    raise ValueError("invalid date") from None
                clauses.append(f"substr(created_at,1,10){operation}?")
                args.append(value)
        direction = "ASC" if filters.get("sort") == "oldest" else "DESC"
        with self.db() as db:
            return [dict(row) for row in db.execute(
                f"SELECT id,scan_type,verdict,availability,evidence_count,created_at FROM history WHERE {' AND '.join(clauses)} "
                f"ORDER BY created_at {direction},id LIMIT ?", (*args, limit))]

    def delete_history(self, user_id, record=None):
        with self.db() as db:
            if record:
                db.execute("DELETE FROM history WHERE user_id=? AND id=?", (user_id, record))
            else:
                db.execute("DELETE FROM history WHERE user_id=?", (user_id,))

    def record(self, user_id, record_id):
        with self.db() as db:
            row = db.execute("SELECT scan_type,verdict,availability,evidence_count,created_at FROM history "
                             "WHERE user_id=? AND id=?", (user_id, record_id)).fetchone()
            return dict(row) if row else None

    def delete_account(self, user_id):
        with self.db() as db:
            db.execute("DELETE FROM accounts WHERE id=?", (user_id,))

    @staticmethod
    def event(db, actor, action, target):
        db.execute("INSERT INTO events(actor,action,target,created_at) VALUES(?,?,?,?)", (actor, action, str(target), now()))

    def overview(self):
        with self.db() as db:
            return {"accounts": [dict(row) for row in db.execute(
                        "SELECT id,name,email,is_admin,suspended,created_at FROM accounts ORDER BY id DESC LIMIT 100")],
                    "counts": {"accounts": db.execute("SELECT count(*) FROM accounts").fetchone()[0],
                               "history": db.execute("SELECT count(*) FROM history").fetchone()[0],
                               "today": db.execute("SELECT count(*) FROM history WHERE substr(created_at,1,10)=?",
                                                   (now()[:10],)).fetchone()[0],
                               "threats": db.execute("SELECT count(*) FROM history WHERE verdict='potential_threat'").fetchone()[0]},
                    "by_tool": [dict(row) for row in db.execute(
                        "SELECT scan_type, count(*) AS scans, sum(verdict='potential_threat') AS warnings "
                        "FROM history GROUP BY scan_type ORDER BY scans DESC,scan_type")],
                    "events": [dict(row) for row in db.execute("SELECT * FROM events ORDER BY id DESC LIMIT 50")]}

    def suspend(self, actor, target, suspended):
        with self.db() as db:
            row = db.execute("SELECT is_admin FROM accounts WHERE id=?", (target,)).fetchone()
            if not row or row[0] or actor == target:
                raise ValueError("administrator cannot be suspended")
            db.execute("UPDATE accounts SET suspended=? WHERE id=?", (int(suspended), target))
            self.event(db, actor, "account.updated", target)

    def set_provider(self, actor, name, value, enabled, clear=False):
        if name not in PROVIDERS or len(value) > 1024 or (value and (len(value) < 8 or any(ord(c) < 32 for c in value))):
            raise ValueError("invalid provider")
        with self.db() as db:
            old = db.execute("SELECT ciphertext FROM providers WHERE name=?", (name,)).fetchone()
            cipher = self.cipher.encrypt(value.encode()).decode() if value else old[0] if old else ""
            if clear:
                cipher, enabled = "", False
            db.execute("INSERT INTO providers VALUES(?,?,?) ON CONFLICT(name) DO UPDATE SET "
                       "ciphertext=excluded.ciphertext,enabled=excluded.enabled", (name, cipher, int(enabled)))
            self.event(db, actor, "provider.updated", name)

    def provider_overrides(self):
        with self.db() as db:
            values = {}
            for row in db.execute("SELECT * FROM providers"):
                try:
                    values[row["name"]] = (self.cipher.decrypt(row["ciphertext"].encode()).decode()
                                           if row["enabled"] and row["ciphertext"] else "")
                except InvalidToken:
                    values[row["name"]] = ""
            return values

    def provider_states(self):
        with self.db() as db:
            saved = {row["name"]: row for row in db.execute("SELECT name,enabled,length(ciphertext)>0 AS saved FROM providers")}
            return [dict(key=key, label=label, enabled=bool(saved[key]["enabled"]) if key in saved else True,
                         saved=bool(saved[key]["saved"]) if key in saved else False)
                    for key, label in PROVIDERS.items()]

    def seed_directory(self, snapshot):
        with self.db() as db:
            if not db.execute("SELECT 1 FROM initializations WHERE name='directory'").fetchone():
                for index, entity in enumerate(snapshot["entities"], 1):
                    entity = dict(entity, id=entity.get("id", index))
                    db.execute("INSERT INTO directory(id,body) VALUES(?,?)", (entity["id"], json.dumps(entity)))
                db.execute("INSERT INTO initializations(name) VALUES('directory')")

    def directory(self):
        with self.db() as db:
            return {"entities": [json.loads(row[0]) for row in db.execute("SELECT body FROM directory ORDER BY id")]}

    def set_entity(self, actor, entity):
        # Public facts only. Publishing records requires source attribution and review.
        if (not isinstance(entity, dict) or set(entity) != {"id", "name_ar", "name_en", "type", "country", "source_url",
                "verified_at", "domains", "phones", "channels"} or type(entity["id"]) is not int or entity["id"] < 1
                or not _public_source(entity["source_url"]) or not entity["verified_at"]
                or any(not isinstance(entity[k], str) or not 1 <= len(entity[k]) <= 200 for k in ("name_ar", "name_en", "type", "country"))):
            raise ValueError("invalid entity")
        # Match the engine's reference schema.
        for kind in ("domains", "phones", "channels"):
            if not isinstance(entity[kind], list) or len(entity[kind]) > 20:
                raise ValueError("invalid records")
            for item in entity[kind]:
                if not isinstance(item, dict) or not _public_source(item.get("source_url")):
                    raise ValueError("missing record source")
                if kind == "domains":
                    domain = item.get("domain", "")
                    if (not isinstance(domain, str) or len(domain) > 253 or not re.fullmatch(r"[a-zA-Z0-9.-]+", domain)
                            or "." not in domain or not item.get("verified_at")):
                        raise ValueError("invalid domain")
                if kind == "phones" and not re.fullmatch(r"\+?[0-9]{3,18}", item.get("number", "")):
                    raise ValueError("invalid phone")
                if kind == "channels":
                    value, channel = item.get("value", ""), item.get("kind")
                    link = _public_source(value) if channel == "website" else None
                    if channel == "email" and re.fullmatch(r"[a-zA-Z0-9._+%-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", value):
                        link = "mailto:" + value
                    if channel == "phone" and re.fullmatch(r"\+?[0-9]{3,18}", value):
                        link = "tel:" + value
                    if not link:
                        raise ValueError("invalid channel")
                    item["url"] = link
        from .engine_reference import official_entities_header
        mapped = json.loads(base64.b64decode(official_entities_header({"entities": [entity]})))
        if entity["domains"] and (not mapped["entities"] or mapped["coverage_limited"]):
            raise ValueError("invalid entity")
        with self.db() as db:
            db.execute("INSERT INTO directory VALUES(?,?) ON CONFLICT(id) DO UPDATE SET body=excluded.body",
                       (entity["id"], json.dumps(entity, ensure_ascii=False)))
            self.event(db, actor, "directory.updated", entity["id"])

    def delete_entity(self, actor, entity_id):
        with self.db() as db:
            db.execute("DELETE FROM directory WHERE id=?", (entity_id,))
            self.event(db, actor, "directory.deleted", entity_id)

    def content(self, page, locale):
        with self.db() as db:
            row = db.execute("SELECT body FROM content WHERE page=? AND locale=?", (page, locale)).fetchone()
            return json.loads(row[0]) if row else None

    def set_content(self, actor, page, locale, sections):
        if locale not in {"ar", "en"} or not isinstance(sections, list) or not 1 <= len(sections) <= 30:
            raise ValueError("invalid content")
        for section in sections:
            if (not isinstance(section, dict) or set(section) != {"title", "body"}
                    or any(not isinstance(section[k], str) or not section[k].strip() or len(section[k]) > 10000 for k in section)):
                raise ValueError("invalid content")
        with self.db() as db:
            db.execute("INSERT INTO content VALUES(?,?,?) ON CONFLICT(page,locale) DO UPDATE SET body=excluded.body",
                       (page, locale, json.dumps(sections, ensure_ascii=False)))
            self.event(db, actor, "content.updated", page + "/" + locale)
