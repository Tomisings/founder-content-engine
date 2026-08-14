from __future__ import annotations

import os
import re
import sqlite3
from pathlib import Path
from typing import Any


DEFAULT_DB = Path("data/prospects.db")


SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS prospects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL DEFAULT '',
    company TEXT NOT NULL DEFAULT '',
    title TEXT NOT NULL DEFAULT '',
    niche TEXT NOT NULL DEFAULT '',
    website TEXT,
    linkedin_url TEXT,
    x_url TEXT,
    instagram_url TEXT,
    youtube_url TEXT,
    email TEXT,
    preferred_contact_channel TEXT,
    discovery_source TEXT,
    discovery_url TEXT,
    reason_discovered TEXT,
    offer TEXT,
    target_customer TEXT,
    commercial_evidence TEXT,
    source_content_url TEXT,
    source_content_title TEXT,
    source_content_date TEXT,
    source_content_type TEXT,
    source_content_location TEXT,
    content_gap TEXT,
    opportunity TEXT,
    personalization_angle TEXT,
    timing_reason TEXT,
    fit_reason TEXT,
    commercial_score INTEGER NOT NULL DEFAULT 0 CHECK(commercial_score BETWEEN 0 AND 25),
    content_score INTEGER NOT NULL DEFAULT 0 CHECK(content_score BETWEEN 0 AND 30),
    source_score INTEGER NOT NULL DEFAULT 0 CHECK(source_score BETWEEN 0 AND 15),
    reachability_score INTEGER NOT NULL DEFAULT 0 CHECK(reachability_score BETWEEN 0 AND 15),
    timing_score INTEGER NOT NULL DEFAULT 0 CHECK(timing_score BETWEEN 0 AND 15),
    total_score INTEGER NOT NULL DEFAULT 0 CHECK(total_score BETWEEN 0 AND 100),
    grade TEXT NOT NULL DEFAULT 'C' CHECK(grade IN ('A','B','C')),
    confidence TEXT NOT NULL DEFAULT 'Low' CHECK(confidence IN ('High','Medium','Low')),
    sample_status TEXT NOT NULL DEFAULT 'NONE',
    outreach_status TEXT NOT NULL DEFAULT 'NOT_DRAFTED',
    reply_status TEXT NOT NULL DEFAULT 'NONE',
    pipeline_stage TEXT NOT NULL DEFAULT 'DISCOVERED',
    rejection_reason TEXT,
    next_action TEXT,
    batch TEXT,
    do_not_contact INTEGER NOT NULL DEFAULT 0 CHECK(do_not_contact IN (0,1)),
    duplicate_review_required INTEGER NOT NULL DEFAULT 0 CHECK(duplicate_review_required IN (0,1)),
    normalized_email TEXT,
    normalized_linkedin TEXT,
    normalized_youtube TEXT,
    normalized_x TEXT,
    normalized_instagram TEXT,
    normalized_person_company TEXT,
    normalized_website_domain TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS ux_prospect_email ON prospects(normalized_email) WHERE normalized_email IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS ux_prospect_linkedin ON prospects(normalized_linkedin) WHERE normalized_linkedin IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS ux_prospect_youtube ON prospects(normalized_youtube) WHERE normalized_youtube IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS ux_prospect_person_company ON prospects(normalized_person_company) WHERE normalized_person_company IS NOT NULL;

CREATE TABLE IF NOT EXISTS evidence (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    prospect_id INTEGER NOT NULL REFERENCES prospects(id) ON DELETE CASCADE,
    claim_type TEXT NOT NULL CHECK(claim_type IN ('fact','inference','recommendation')),
    claim TEXT NOT NULL,
    source_url TEXT,
    source_title TEXT,
    source_date TEXT,
    source_location TEXT,
    observed_behavior TEXT,
    confidence TEXT NOT NULL CHECK(confidence IN ('High','Medium','Low')),
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS contact_routes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    prospect_id INTEGER NOT NULL REFERENCES prospects(id) ON DELETE CASCADE,
    channel TEXT NOT NULL,
    value TEXT NOT NULL,
    source_url TEXT,
    is_primary INTEGER NOT NULL DEFAULT 0 CHECK(is_primary IN (0,1)),
    created_at TEXT NOT NULL,
    UNIQUE(prospect_id, channel, value)
);

CREATE TABLE IF NOT EXISTS outreach_drafts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    prospect_id INTEGER NOT NULL UNIQUE REFERENCES prospects(id) ON DELETE CASCADE,
    primary_message TEXT NOT NULL,
    alternative_message TEXT,
    recommended_channel TEXT NOT NULL,
    angle_reason TEXT NOT NULL,
    source_referenced TEXT NOT NULL,
    sample_exists INTEGER NOT NULL DEFAULT 0 CHECK(sample_exists IN (0,1)),
    desired_next_action TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS samples (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    prospect_id INTEGER NOT NULL UNIQUE REFERENCES prospects(id) ON DELETE CASCADE,
    source_url TEXT NOT NULL,
    source_title TEXT NOT NULL,
    source_date TEXT,
    source_location TEXT,
    core_idea TEXT NOT NULL,
    transformation_rationale TEXT NOT NULL,
    linkedin_post TEXT NOT NULL,
    carousel_concept TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    prospect_id INTEGER NOT NULL REFERENCES prospects(id) ON DELETE RESTRICT,
    event_type TEXT NOT NULL,
    channel TEXT,
    occurred_at TEXT NOT NULL,
    metadata_json TEXT NOT NULL DEFAULT '{}',
    idempotency_key TEXT UNIQUE,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_events_prospect_time ON events(prospect_id, occurred_at, id);
CREATE INDEX IF NOT EXISTS ix_events_type ON events(event_type);

-- Preserve durable history even for databases created before the FK used RESTRICT.
CREATE TRIGGER IF NOT EXISTS prevent_prospect_delete_with_events
BEFORE DELETE ON prospects
WHEN EXISTS (SELECT 1 FROM events WHERE prospect_id = OLD.id)
BEGIN
    SELECT RAISE(ABORT, 'prospects with event history cannot be deleted');
END;

CREATE TABLE IF NOT EXISTS duplicate_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    candidate_name TEXT NOT NULL,
    matched_prospect_id INTEGER REFERENCES prospects(id),
    match_key TEXT NOT NULL,
    match_value TEXT NOT NULL,
    outcome TEXT NOT NULL CHECK(outcome IN ('REJECTED_EXACT','FLAGGED_SUSPECTED')),
    created_at TEXT NOT NULL
);
"""


POSTGRES_SCHEMA = re.sub(
    r"-- Preserve durable history.*?END;\s*",
    "",
    SCHEMA.replace("PRAGMA foreign_keys = ON;", "").replace(
        "INTEGER PRIMARY KEY AUTOINCREMENT", "BIGSERIAL PRIMARY KEY"
    ),
    flags=re.DOTALL,
)


def database_target(value: str | Path | None = None) -> str | Path:
    """Return an explicit target, then DATABASE_URL, then the local SQLite file."""
    return value or os.environ.get("DATABASE_URL") or DEFAULT_DB


def is_postgres(value: str | Path) -> bool:
    return str(value).startswith(("postgres://", "postgresql://"))


class PostgresConnection:
    """Tiny DB-API compatibility layer that preserves the Phase 1 query surface."""

    backend = "postgres"

    def __init__(self, raw: Any):
        self.raw = raw

    @staticmethod
    def _sql(sql: str) -> str:
        return sql.replace("?", "%s").replace("INSERT OR IGNORE", "INSERT")

    def execute(self, sql: str, params: tuple[Any, ...] | list[Any] = ()):
        translated = self._sql(sql)
        if "INSERT OR IGNORE" in sql:
            translated += " ON CONFLICT DO NOTHING"
        return self.raw.execute(translated, params)

    def commit(self) -> None:
        self.raw.commit()

    def rollback(self) -> None:
        self.raw.rollback()

    def close(self) -> None:
        self.raw.close()

    def __enter__(self):
        self.raw.__enter__()
        return self

    def __exit__(self, exc_type, exc, traceback):
        return self.raw.__exit__(exc_type, exc, traceback)


def connect(path: str | Path | None = None):
    target = database_target(path)
    if is_postgres(target):
        try:
            import psycopg
            from psycopg.rows import dict_row
        except ImportError as exc:
            raise RuntimeError("PostgreSQL requires the psycopg package; install the project dependencies") from exc
        return PostgresConnection(psycopg.connect(str(target), row_factory=dict_row))
    db_path = Path(target)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 5000")
    return connection


def initialize(path: str | Path | None = None) -> None:
    target = database_target(path)
    connection = connect(target)
    try:
        if is_postgres(target):
            for statement in (part.strip() for part in POSTGRES_SCHEMA.split(";")):
                if statement:
                    connection.execute(statement)
        else:
            connection.executescript(SCHEMA)
        connection.commit()
    finally:
        connection.close()


def insert_id(connection: Any, sql: str, params: tuple[Any, ...]) -> int:
    """Insert a row and return its generated id on SQLite or PostgreSQL."""
    if getattr(connection, "backend", "sqlite") == "postgres":
        row = connection.execute(f"{sql} RETURNING id", params).fetchone()
        return int(row["id"])
    return int(connection.execute(sql, params).lastrowid)


def scalar(connection: Any, sql: str, params: tuple[Any, ...] = ()) -> Any:
    row = connection.execute(f"SELECT ({sql}) AS value", params).fetchone()
    return row["value"]


def is_integrity_error(exc: Exception) -> bool:
    return isinstance(exc, sqlite3.IntegrityError) or (
        exc.__class__.__module__.startswith("psycopg") and "Integrity" in exc.__class__.__name__
    )
