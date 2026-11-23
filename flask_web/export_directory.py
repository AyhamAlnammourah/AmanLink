"""Export only reviewed public directory metadata from the legacy SQLite database."""
import json
import re
import sqlite3
from pathlib import Path
from urllib.parse import urlsplit


def public_source(value):
    if not isinstance(value, str) or len(value) > 1000:
        return None
    parsed = urlsplit(value)
    return value if parsed.scheme == "https" and parsed.hostname and not parsed.username and not parsed.password else None


def export(source: Path, target: Path) -> int:
    connection = sqlite3.connect(f"file:{source.resolve().as_posix()}?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    try:
        entities = []
        for row in connection.execute(
            "SELECT id, name_ar, name_en, type, country, source_url, verified_at "
            "FROM entities WHERE status = 'verified' AND source_url IS NOT NULL "
            "AND verified_at IS NOT NULL AND verified_by IS NOT NULL ORDER BY name_en"
        ):
            domains = [dict(domain=item[0], source_url=public_source(item[1]), verified_at=item[2], kind=item[3])
                       for item in connection.execute(
                           "SELECT domain, source_url, verified_at, kind FROM entity_domains "
                           "WHERE entity_id = ? AND status = 'verified' AND verified_at IS NOT NULL "
                           "AND verified_by IS NOT NULL ORDER BY domain", (row["id"],))]
            phones = [dict(number=item[0], source_url=public_source(item[1]))
                      for item in connection.execute(
                          "SELECT number, source_url FROM entity_phones WHERE entity_id = ? "
                          "AND status = 'verified' AND verified_at IS NOT NULL AND verified_by IS NOT NULL",
                          (row["id"],)) if re.fullmatch(r"\+?[0-9]{3,18}", item[0])]
            channels = []
            for kind, value, source_url in connection.execute(
                "SELECT kind, value, source_url FROM entity_reporting_channels WHERE entity_id = ? "
                "AND status = 'verified' AND verified_at IS NOT NULL AND verified_by IS NOT NULL",
                (row["id"],)
            ):
                link = public_source(value) if kind == "website" else None
                if kind == "email" and re.fullmatch(r"[a-zA-Z0-9._+%-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", value):
                    link = f"mailto:{value}"
                if kind == "phone" and re.fullmatch(r"\+?[0-9]{3,18}", value):
                    link = f"tel:{value}"
                if link and public_source(source_url):
                    channels.append(dict(kind=kind, value=value, url=link, source_url=public_source(source_url)))
            entities.append({"name_ar": row["name_ar"], "name_en": row["name_en"],
                             "type": row["type"], "country": row["country"],
                             "source_url": public_source(row["source_url"]), "verified_at": row["verified_at"],
                             "domains": domains, "phones": phones, "channels": channels})
    finally:
        connection.close()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps({"entities": entities}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return len(entities)


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    count = export(root / "laravel/database/amanlink.sqlite", Path(__file__).parent / "data/directory_snapshot.json")
    print(f"Exported {count} verified public entities")
