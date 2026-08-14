"""One-time, loss-checked migration of the Phase 1 CRM from SQLite to PostgreSQL."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sqlite3
from typing import Any

from founder_content_engine.db import connect, initialize


TABLES = (
    "prospects",
    "evidence",
    "contact_routes",
    "outreach_drafts",
    "samples",
    "events",
    "duplicate_log",
)


def canonical_digest(rows: list[dict[str, Any]]) -> str:
    payload = json.dumps(rows, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def sqlite_rows(source: sqlite3.Connection, table: str) -> list[dict[str, Any]]:
    return [dict(row) for row in source.execute(f'SELECT * FROM "{table}" ORDER BY id')]


def migrate(source_path: str, target_url: str) -> dict[str, dict[str, Any]]:
    source = sqlite3.connect(source_path)
    source.row_factory = sqlite3.Row
    initialize(target_url)
    target = connect(target_url)
    report: dict[str, dict[str, Any]] = {}
    try:
        existing = target.execute("SELECT COUNT(*) AS value FROM prospects").fetchone()["value"]
        if existing:
            raise RuntimeError("Destination is not empty; migration stopped without changing it")
        with target:
            for table in TABLES:
                rows = sqlite_rows(source, table)
                if rows:
                    columns = list(rows[0])
                    sql = f'INSERT INTO "{table}" ({",".join(columns)}) VALUES ({",".join("?" for _ in columns)})'
                    for row in rows:
                        target.execute(sql, tuple(row[column] for column in columns))
                target_count = target.execute(f'SELECT COUNT(*) AS value FROM "{table}"').fetchone()["value"]
                if target_count != len(rows):
                    raise RuntimeError(f"{table}: copied {target_count}, expected {len(rows)}")
                copied = [dict(row) for row in target.execute(f'SELECT * FROM "{table}" ORDER BY id')]
                source_digest = canonical_digest(rows)
                target_digest = canonical_digest(copied)
                if source_digest != target_digest:
                    raise RuntimeError(f"{table}: content digest mismatch")
                report[table] = {"rows": len(rows), "sha256": source_digest}
            for table in TABLES:
                target.execute(
                    f"SELECT setval(pg_get_serial_sequence('{table}', 'id'), COALESCE(MAX(id), 1), MAX(id) IS NOT NULL) FROM \"{table}\""
                )
        return report
    finally:
        target.close()
        source.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default="data/validation-20.db")
    parser.add_argument("--target", default=os.environ.get("DATABASE_URL"))
    args = parser.parse_args()
    if not args.target or not args.target.startswith(("postgres://", "postgresql://")):
        parser.error("--target or DATABASE_URL must be a PostgreSQL URL")
    print(json.dumps(migrate(args.source, args.target), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
