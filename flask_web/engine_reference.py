"""Translate the reviewed public snapshot to the existing engine wire contract."""
import base64
import json
from pathlib import Path

from engine.core.link_identity import validate_entities


def official_entities_header(path: Path | dict) -> str:
    entries = []
    status = "available"
    limited = False
    try:
        rows = path["entities"] if isinstance(path, dict) else json.loads(path.read_text(encoding="utf-8"))["entities"]
        if not isinstance(rows, list):
            raise ValueError("Invalid directory snapshot")
        for row in rows[:64]:
            try:
                domains = [item["domain"] for item in row["domains"] if item.get("verified_at")]
                if not domains:
                    continue
                if not row.get("source_url"):
                    raise ValueError("Missing review source")
                phones = [item["number"] for item in row.get("phones", [])]
                entry = validate_entities([{
                    "name": row["name_en"], "aliases": [row["name_en"], row["name_ar"]],
                    "official_domains": domains[:20], "official_phones": phones[:20],
                    "verified_at": row["verified_at"], "source": row["source_url"],
                }])[0]
                candidate = json.dumps({"status": status, "entities": [*entries, entry],
                                        "coverage_limited": True}, ensure_ascii=True)
                if len(base64.b64encode(candidate.encode())) > 15500:
                    limited = True
                    break
                entries.append(entry)
                limited |= len(domains) > 20 or len(phones) > 20
            except (KeyError, TypeError, ValueError, AttributeError):
                limited = True
        limited |= len(rows) > 64
    except FileNotFoundError:
        status = "absent"
    except (OSError, ValueError, KeyError, TypeError):
        status = "unsupported_schema"
        limited = True
    snapshot = {"status": status, "entities": entries, "coverage_limited": limited}
    return base64.b64encode(json.dumps(snapshot, ensure_ascii=True).encode()).decode("ascii")
