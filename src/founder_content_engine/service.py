from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from .dedup import dedup_keys
from .db import insert_id, is_integrity_error
from .scoring import calculate


PROSPECT_FIELDS = {
    "first_name", "last_name", "company", "title", "niche", "website",
    "linkedin_url", "x_url", "instagram_url", "youtube_url", "email",
    "preferred_contact_channel", "discovery_source", "discovery_url",
    "reason_discovered", "offer", "target_customer", "commercial_evidence",
    "source_content_url", "source_content_title", "source_content_date",
    "source_content_type", "source_content_location", "content_gap", "opportunity",
    "personalization_angle", "timing_reason", "fit_reason", "confidence",
    "batch", "next_action",
}

EVENT_STAGE = {
    "DISCOVERED": "DISCOVERED",
    "QUALIFYING_STARTED": "QUALIFYING",
    "QUALIFIED": "QUALIFIED",
    "RESEARCH_COMPLETED": "RESEARCHED",
    "READY": "READY",
    "OUTREACH_SENT": "CONTACTED",
    "FOLLOWUP_SENT": "FOLLOW_UP",
    "REPLY_RECEIVED": "REPLIED",
    "SAMPLE_REQUESTED": "REPLIED",
    "CALL_BOOKED": "CALL_BOOKED",
    "CALL_COMPLETED": "CALL_BOOKED",
    "PROPOSAL_SENT": "PROPOSAL",
    "WON": "WON",
    "LOST": "LOST",
    "DISQUALIFIED": "DISQUALIFIED",
    "DO_NOT_CONTACT": "DISQUALIFIED",
}

STAGE_RANK = {
    "DISCOVERED": 0, "QUALIFYING": 1, "QUALIFIED": 2, "RESEARCHED": 3,
    "READY": 4, "CONTACTED": 5, "FOLLOW_UP": 6, "REPLIED": 7,
    "CALL_BOOKED": 8, "PROPOSAL": 9, "WON": 10,
}
TERMINAL_STAGES = {"WON", "LOST", "DISQUALIFIED"}


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def iso(value: datetime | None = None) -> str:
    dt = value or utc_now()
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat(timespec="seconds")


def _row(connection: sqlite3.Connection, prospect_id: int) -> sqlite3.Row:
    row = connection.execute("SELECT * FROM prospects WHERE id = ?", (prospect_id,)).fetchone()
    if row is None:
        raise ValueError(f"Prospect {prospect_id} does not exist")
    return row


def get_prospect(connection: sqlite3.Connection, prospect_id: int) -> dict[str, Any]:
    return dict(_row(connection, prospect_id))


def list_evidence(connection: sqlite3.Connection, prospect_id: int) -> list[dict[str, Any]]:
    return [dict(row) for row in connection.execute(
        "SELECT * FROM evidence WHERE prospect_id = ? ORDER BY id", (prospect_id,)
    )]


def list_events(connection: sqlite3.Connection, prospect_id: int) -> list[dict[str, Any]]:
    rows = connection.execute(
        "SELECT * FROM events WHERE prospect_id = ? ORDER BY occurred_at, id", (prospect_id,)
    )
    result = []
    for row in rows:
        item = dict(row)
        item["metadata"] = json.loads(item.pop("metadata_json"))
        result.append(item)
    return result


def _find_duplicate(connection: sqlite3.Connection, keys: dict[str, str]) -> tuple[sqlite3.Row | None, str | None]:
    exact_columns = {
        "email": "normalized_email", "linkedin": "normalized_linkedin",
        "youtube": "normalized_youtube", "person_company": "normalized_person_company",
    }
    for key, column in exact_columns.items():
        if value := keys.get(key):
            row = connection.execute(f"SELECT * FROM prospects WHERE {column} = ?", (value,)).fetchone()
            if row:
                return row, key
    return None, None


def discover_prospect(
    connection: sqlite3.Connection,
    candidate: dict[str, Any],
    *,
    occurred_at: datetime | None = None,
) -> tuple[int, str]:
    if not str(candidate.get("first_name") or "").strip():
        raise ValueError("first_name is required")
    keys = dedup_keys(candidate)
    duplicate, matched_key = _find_duplicate(connection, keys)
    timestamp = iso(occurred_at)
    display_name = " ".join(filter(None, [candidate.get("first_name"), candidate.get("last_name")])).strip()
    if duplicate is not None and matched_key is not None:
        connection.execute(
            "INSERT INTO duplicate_log(candidate_name, matched_prospect_id, match_key, match_value, outcome, created_at) VALUES(?,?,?,?,?,?)",
            (display_name, duplicate["id"], matched_key, keys[matched_key], "REJECTED_EXACT", timestamp),
        )
        return int(duplicate["id"]), "duplicate"

    suspected = False
    if domain := keys.get("website_domain"):
        same_domain = connection.execute(
            "SELECT id FROM prospects WHERE normalized_website_domain = ? LIMIT 1", (domain,)
        ).fetchone()
        if same_domain:
            suspected = True
            connection.execute(
                "INSERT INTO duplicate_log(candidate_name, matched_prospect_id, match_key, match_value, outcome, created_at) VALUES(?,?,?,?,?,?)",
                (display_name, same_domain["id"], "website_domain", domain, "FLAGGED_SUSPECTED", timestamp),
            )

    values = {field: candidate.get(field) for field in PROSPECT_FIELDS if field in candidate}
    values.setdefault("last_name", "")
    values.setdefault("company", "")
    values.setdefault("title", "")
    values.setdefault("niche", "")
    values.setdefault("confidence", "Low")
    values["first_name"] = str(candidate["first_name"]).strip()
    values.update({
        "duplicate_review_required": int(suspected),
        "normalized_email": keys.get("email"),
        "normalized_linkedin": keys.get("linkedin"),
        "normalized_youtube": keys.get("youtube"),
        "normalized_x": keys.get("x"),
        "normalized_instagram": keys.get("instagram"),
        "normalized_person_company": keys.get("person_company"),
        "normalized_website_domain": keys.get("website_domain"),
        "created_at": timestamp,
        "updated_at": timestamp,
    })
    columns = list(values)
    placeholders = ",".join("?" for _ in columns)
    try:
        prospect_id = insert_id(connection,
            f"INSERT INTO prospects({','.join(columns)}) VALUES({placeholders})",
            tuple(values[column] for column in columns),
        )
    except Exception as exc:
        if not is_integrity_error(exc):
            raise
        raise ValueError(f"Candidate violates a uniqueness or field constraint: {exc}") from exc
    record_event(connection, prospect_id, "DISCOVERED", occurred_at=occurred_at)
    _add_candidate_routes(connection, prospect_id, candidate, timestamp)
    return prospect_id, "suspected" if suspected else "created"


def _add_candidate_routes(
    connection: sqlite3.Connection, prospect_id: int, candidate: dict[str, Any], timestamp: str
) -> None:
    routes = list(candidate.get("contact_routes") or [])
    for field, channel in (
        ("email", "email"), ("linkedin_url", "linkedin"), ("x_url", "x"),
        ("instagram_url", "instagram"), ("website", "website"),
    ):
        if candidate.get(field):
            routes.append({"channel": channel, "value": candidate[field], "source_url": candidate.get(field)})
    preferred = candidate.get("preferred_contact_channel")
    for route in routes:
        channel = str(route.get("channel") or "").strip().casefold()
        value = str(route.get("value") or "").strip()
        if not channel or not value:
            continue
        connection.execute(
            "INSERT OR IGNORE INTO contact_routes(prospect_id, channel, value, source_url, is_primary, created_at) VALUES(?,?,?,?,?,?)",
            (prospect_id, channel, value, route.get("source_url"), int(channel == preferred), timestamp),
        )


def update_prospect(connection: sqlite3.Connection, prospect_id: int, values: dict[str, Any]) -> None:
    allowed = PROSPECT_FIELDS - {"first_name"}
    invalid = set(values) - allowed
    if invalid:
        raise ValueError(f"Unsupported prospect fields: {', '.join(sorted(invalid))}")
    if not values:
        return
    values = dict(values)
    values["updated_at"] = iso()
    assignments = ",".join(f"{column} = ?" for column in values)
    connection.execute(
        f"UPDATE prospects SET {assignments} WHERE id = ?",
        (*values.values(), prospect_id),
    )


def add_evidence(connection: sqlite3.Connection, prospect_id: int, item: dict[str, Any]) -> int:
    claim_type = str(item.get("claim_type") or "").casefold()
    confidence = str(item.get("confidence") or "")
    claim = str(item.get("claim") or "").strip()
    if claim_type not in {"fact", "inference", "recommendation"}:
        raise ValueError("evidence claim_type must be fact, inference, or recommendation")
    if confidence not in {"High", "Medium", "Low"}:
        raise ValueError("evidence confidence must be High, Medium, or Low")
    if not claim:
        raise ValueError("evidence claim is required")
    if claim_type == "fact" and not item.get("source_url"):
        raise ValueError("fact evidence requires a source_url")
    return insert_id(connection,
        """INSERT INTO evidence(
            prospect_id, claim_type, claim, source_url, source_title, source_date,
            source_location, observed_behavior, confidence, created_at
        ) VALUES(?,?,?,?,?,?,?,?,?,?)""",
        (prospect_id, claim_type, claim, item.get("source_url"), item.get("source_title"),
         item.get("source_date"), item.get("source_location"), item.get("observed_behavior"),
         confidence, iso()),
    )


def qualify(connection: sqlite3.Connection, prospect_id: int, values: dict[str, int]) -> dict[str, Any]:
    score = calculate(values)
    timestamp = iso()
    connection.execute(
        """UPDATE prospects SET commercial_score=?, content_score=?, source_score=?,
        reachability_score=?, timing_score=?, total_score=?, grade=?, updated_at=? WHERE id=?""",
        (score.commercial, score.content, score.source, score.reachability, score.timing,
         score.total, score.grade, timestamp, prospect_id),
    )
    if score.grade == "C":
        record_event(
            connection, prospect_id, "DISQUALIFIED",
            metadata={"reason": "Score below 65", "score": score.total},
            idempotency_key=f"score-disqualified-{prospect_id}",
        )
        connection.execute(
            "UPDATE prospects SET rejection_reason = ?, next_action = ? WHERE id = ?",
            ("Score below 65", "Archived: insufficient qualification score", prospect_id),
        )
    else:
        record_event(
            connection, prospect_id, "QUALIFIED", metadata={"score": score.total, "grade": score.grade},
            idempotency_key=f"qualified-{prospect_id}",
        )
    return score.as_dict()


def save_outreach(connection: sqlite3.Connection, prospect_id: int, draft: dict[str, Any]) -> None:
    required = ("primary_message", "recommended_channel", "angle_reason", "source_referenced", "desired_next_action")
    missing = [field for field in required if not str(draft.get(field) or "").strip()]
    if missing:
        raise ValueError(f"Outreach draft missing: {', '.join(missing)}")
    timestamp = iso()
    connection.execute(
        """INSERT INTO outreach_drafts(
            prospect_id, primary_message, alternative_message, recommended_channel,
            angle_reason, source_referenced, sample_exists, desired_next_action, created_at, updated_at
        ) VALUES(?,?,?,?,?,?,?,?,?,?)
        ON CONFLICT(prospect_id) DO UPDATE SET
            primary_message=excluded.primary_message, alternative_message=excluded.alternative_message,
            recommended_channel=excluded.recommended_channel, angle_reason=excluded.angle_reason,
            source_referenced=excluded.source_referenced, sample_exists=excluded.sample_exists,
            desired_next_action=excluded.desired_next_action, updated_at=excluded.updated_at""",
        (prospect_id, draft["primary_message"], draft.get("alternative_message"),
         draft["recommended_channel"], draft["angle_reason"], draft["source_referenced"],
         int(bool(draft.get("sample_exists"))), draft["desired_next_action"], timestamp, timestamp),
    )
    connection.execute(
        "UPDATE prospects SET outreach_status='DRAFTED', preferred_contact_channel=?, next_action=?, updated_at=? WHERE id=?",
        (draft["recommended_channel"], draft["desired_next_action"], timestamp, prospect_id),
    )


def save_sample(connection: sqlite3.Connection, prospect_id: int, sample: dict[str, Any], max_per_batch: int = 5) -> None:
    prospect = _row(connection, prospect_id)
    if prospect["grade"] != "A":
        raise ValueError("Micro-samples are restricted to A leads")
    batch = prospect["batch"]
    count = connection.execute(
        """SELECT COUNT(*) AS value FROM samples s JOIN prospects p ON p.id=s.prospect_id
        WHERE COALESCE(p.batch,'')=COALESCE(?, '') AND s.prospect_id != ?""",
        (batch, prospect_id),
    ).fetchone()["value"]
    if count >= max_per_batch:
        raise ValueError(f"Batch sample cap of {max_per_batch} reached")
    required = ("source_url", "source_title", "core_idea", "transformation_rationale", "linkedin_post", "carousel_concept")
    missing = [field for field in required if not str(sample.get(field) or "").strip()]
    if missing:
        raise ValueError(f"Sample missing: {', '.join(missing)}")
    connection.execute(
        """INSERT INTO samples(
            prospect_id, source_url, source_title, source_date, source_location,
            core_idea, transformation_rationale, linkedin_post, carousel_concept, created_at
        ) VALUES(?,?,?,?,?,?,?,?,?,?)
        ON CONFLICT(prospect_id) DO UPDATE SET
            source_url=excluded.source_url, source_title=excluded.source_title,
            source_date=excluded.source_date, source_location=excluded.source_location,
            core_idea=excluded.core_idea, transformation_rationale=excluded.transformation_rationale,
            linkedin_post=excluded.linkedin_post, carousel_concept=excluded.carousel_concept""",
        (prospect_id, sample["source_url"], sample["source_title"], sample.get("source_date"),
         sample.get("source_location"), sample["core_idea"], sample["transformation_rationale"],
         sample["linkedin_post"], sample["carousel_concept"], iso()),
    )
    connection.execute("UPDATE prospects SET sample_status='READY', updated_at=? WHERE id=?", (iso(), prospect_id))


def mark_ready(connection: sqlite3.Connection, prospect_id: int) -> None:
    prospect = _row(connection, prospect_id)
    if prospect["grade"] not in {"A", "B"}:
        raise ValueError("Only A/B prospects can enter the ready queue")
    if prospect["duplicate_review_required"]:
        raise ValueError("Suspected duplicate requires human review before READY")
    required = {
        "fit_reason": prospect["fit_reason"], "opportunity": prospect["opportunity"],
        "source_content_url": prospect["source_content_url"], "content_gap": prospect["content_gap"],
    }
    missing = [key for key, value in required.items() if not str(value or "").strip()]
    if missing:
        raise ValueError(f"Prospect is not contact-ready; missing {', '.join(missing)}")
    factual_evidence = connection.execute(
        "SELECT COUNT(*) AS value FROM evidence WHERE prospect_id=? AND claim_type='fact' AND source_url IS NOT NULL",
        (prospect_id,),
    ).fetchone()["value"]
    routes = connection.execute("SELECT COUNT(*) AS value FROM contact_routes WHERE prospect_id=?", (prospect_id,)).fetchone()["value"]
    draft = connection.execute("SELECT 1 FROM outreach_drafts WHERE prospect_id=?", (prospect_id,)).fetchone()
    if not factual_evidence:
        raise ValueError("Prospect needs at least one sourced factual evidence item")
    if not routes:
        raise ValueError("Prospect needs a legitimate public contact route")
    if not draft:
        raise ValueError("Prospect needs an outreach draft")
    record_event(connection, prospect_id, "RESEARCH_COMPLETED", idempotency_key=f"researched-{prospect_id}")
    record_event(connection, prospect_id, "READY", idempotency_key=f"ready-{prospect_id}")


def _advance_stage(connection: sqlite3.Connection, prospect_id: int, target: str) -> None:
    prospect = _row(connection, prospect_id)
    current = prospect["pipeline_stage"]
    if current in TERMINAL_STAGES and target not in {current, "DISQUALIFIED"}:
        raise ValueError(f"Cannot move terminal prospect from {current} to {target}")
    if target in {"LOST", "DISQUALIFIED"}:
        pass
    elif STAGE_RANK.get(target, -1) < STAGE_RANK.get(current, -1):
        return
    connection.execute(
        "UPDATE prospects SET pipeline_stage=?, updated_at=? WHERE id=?", (target, iso(), prospect_id)
    )


def record_event(
    connection: sqlite3.Connection,
    prospect_id: int,
    event_type: str,
    *,
    channel: str | None = None,
    occurred_at: datetime | None = None,
    metadata: dict[str, Any] | None = None,
    idempotency_key: str | None = None,
) -> int:
    event_type = event_type.upper()
    if event_type not in EVENT_STAGE:
        raise ValueError(f"Unsupported event type: {event_type}")
    prospect = _row(connection, prospect_id)
    if prospect["do_not_contact"] and event_type in {"OUTREACH_SENT", "FOLLOWUP_SENT"}:
        raise ValueError("DO_NOT_CONTACT permanently suppresses outreach")
    if event_type == "OUTREACH_SENT":
        exists = connection.execute(
            "SELECT id FROM events WHERE prospect_id=? AND event_type='OUTREACH_SENT'", (prospect_id,)
        ).fetchone()
        if exists:
            return int(exists["id"])
    if idempotency_key:
        existing = connection.execute("SELECT id FROM events WHERE idempotency_key=?", (idempotency_key,)).fetchone()
        if existing:
            return int(existing["id"])
    target = EVENT_STAGE[event_type]
    _advance_stage(connection, prospect_id, target)
    timestamp = iso(occurred_at)
    event_id = insert_id(connection,
        "INSERT INTO events(prospect_id,event_type,channel,occurred_at,metadata_json,idempotency_key,created_at) VALUES(?,?,?,?,?,?,?)",
        (prospect_id, event_type, channel, timestamp, json.dumps(metadata or {}, sort_keys=True), idempotency_key, iso()),
    )
    updates: list[str] = []
    params: list[Any] = []
    if event_type == "OUTREACH_SENT":
        updates.append("outreach_status='SENT'")
    elif event_type == "REPLY_RECEIVED":
        updates.extend(("reply_status='RECEIVED'", "next_action='Review reply and respond manually'"))
    elif event_type == "DO_NOT_CONTACT":
        updates.extend(("do_not_contact=1", "next_action='No contact permitted'"))
    elif event_type == "DISQUALIFIED":
        updates.append("next_action='Archived: disqualified'")
    elif event_type == "WON":
        updates.append("next_action='Won: manual client handoff'" )
    if updates:
        connection.execute(f"UPDATE prospects SET {','.join(updates)}, updated_at=? WHERE id=?", (iso(), prospect_id))
    return event_id


def import_packet(connection: sqlite3.Connection, packet: dict[str, Any]) -> tuple[int, str]:
    prospect_data = dict(packet.get("prospect") or packet)
    prospect_id, outcome = discover_prospect(connection, prospect_data)
    if outcome == "duplicate":
        return prospect_id, outcome
    for item in packet.get("evidence") or []:
        add_evidence(connection, prospect_id, item)
    research = dict(packet.get("research") or {})
    if research:
        update_prospect(connection, prospect_id, research)
    if packet.get("scores"):
        score = qualify(connection, prospect_id, packet["scores"])
        if score["grade"] == "C":
            return prospect_id, "disqualified"
    if packet.get("sample"):
        save_sample(connection, prospect_id, packet["sample"])
    if packet.get("outreach"):
        save_outreach(connection, prospect_id, packet["outreach"])
    if packet.get("ready", True) and packet.get("scores"):
        mark_ready(connection, prospect_id)
    return prospect_id, outcome


def import_packets(connection: sqlite3.Connection, path: str | Path) -> list[tuple[int, str]]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    packets: Iterable[dict[str, Any]] = payload if isinstance(payload, list) else [payload]
    results = []
    for packet in packets:
        with connection:
            results.append(import_packet(connection, packet))
    return results
