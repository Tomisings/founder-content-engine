from __future__ import annotations

import json
import sqlite3
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

from .config import load_config
from .service import iso, record_event


_CONFIG = load_config("followup")
DEFAULT_CADENCE = tuple(int(day) for day in _CONFIG["days_after_initial_outreach"])
STOP_EVENTS = set(_CONFIG["stop_events"])
if len(DEFAULT_CADENCE) != 2 or DEFAULT_CADENCE != tuple(sorted(DEFAULT_CADENCE)):
    raise RuntimeError("Phase 1 follow-up cadence must contain two increasing day offsets")


def parse_timestamp(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


@dataclass(frozen=True)
class FollowupDue:
    prospect_id: int
    name: str
    company: str
    sequence: int
    due_at: datetime
    days_since_contact: int
    channel: str | None
    original_message: str
    suggested_followup: str
    priority: str
    interaction_count: int

    def as_dict(self) -> dict[str, Any]:
        data = self.__dict__.copy()
        data["due_at"] = iso(self.due_at)
        return data


def followup_due_for(
    connection: sqlite3.Connection,
    prospect_id: int,
    *,
    as_of: datetime | None = None,
    cadence_days: tuple[int, int] = DEFAULT_CADENCE,
) -> FollowupDue | None:
    now = as_of or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    prospect = connection.execute("SELECT * FROM prospects WHERE id=?", (prospect_id,)).fetchone()
    if not prospect or prospect["do_not_contact"] or prospect["pipeline_stage"] in {"WON", "LOST", "DISQUALIFIED", "CALL_BOOKED", "PROPOSAL"}:
        return None
    initial = connection.execute(
        "SELECT * FROM events WHERE prospect_id=? AND event_type='OUTREACH_SENT' ORDER BY occurred_at,id LIMIT 1",
        (prospect_id,),
    ).fetchone()
    if not initial:
        return None
    blocked = connection.execute(
        f"SELECT 1 FROM events WHERE prospect_id=? AND event_type IN ({','.join('?' for _ in STOP_EVENTS)}) LIMIT 1",
        (prospect_id, *sorted(STOP_EVENTS)),
    ).fetchone()
    if blocked:
        return None
    sent_count = connection.execute(
        "SELECT COUNT(*) AS value FROM events WHERE prospect_id=? AND event_type='FOLLOWUP_SENT'",
        (prospect_id,),
    ).fetchone()["value"]
    interaction_count = connection.execute(
        "SELECT COUNT(*) AS value FROM events WHERE prospect_id=? AND event_type IN ('OUTREACH_SENT','FOLLOWUP_SENT')",
        (prospect_id,),
    ).fetchone()["value"]
    if sent_count >= len(cadence_days):
        return None
    initial_at = parse_timestamp(initial["occurred_at"])
    due_at = initial_at + timedelta(days=cadence_days[sent_count])
    if now.astimezone(timezone.utc) < due_at:
        return None
    metadata = json.loads(initial["metadata_json"] or "{}")
    name = " ".join(part for part in (prospect["first_name"], prospect["last_name"]) if part).strip()
    sequence = sent_count + 1
    if sequence == 1:
        suggestion = "Briefly follow up on the specific source/opportunity; add one useful observation and ask the same low-friction question."
        priority = "High" if prospect["grade"] == "A" else "Normal"
    else:
        suggestion = "Send a concise final follow-up, make the value concrete, and close the loop without pressure."
        priority = "Normal"
    return FollowupDue(
        prospect_id=prospect_id,
        name=name,
        company=prospect["company"],
        sequence=sequence,
        due_at=due_at,
        days_since_contact=(now.astimezone(timezone.utc) - initial_at).days,
        channel=initial["channel"],
        original_message=str(metadata.get("message_text") or ""),
        suggested_followup=suggestion,
        priority=priority,
        interaction_count=interaction_count,
    )


def all_followups_due(connection: sqlite3.Connection, *, as_of: datetime | None = None) -> list[FollowupDue]:
    ids = connection.execute(
        "SELECT DISTINCT prospect_id FROM events WHERE event_type='OUTREACH_SENT' ORDER BY prospect_id"
    )
    due = [item for row in ids if (item := followup_due_for(connection, row["prospect_id"], as_of=as_of))]
    return sorted(due, key=lambda item: (item.due_at, item.prospect_id))


def mark_sent(
    connection: sqlite3.Connection,
    prospect_id: int,
    *,
    channel: str,
    message_text: str | None = None,
    variant: str = "primary",
    sample_used: bool = False,
    sample_type: str | None = None,
    campaign: str | None = None,
    notes: str | None = None,
    occurred_at: datetime | None = None,
    idempotency_key: str | None = None,
) -> int:
    if not channel.strip():
        raise ValueError("channel is required")
    prospect = connection.execute("SELECT pipeline_stage FROM prospects WHERE id=?", (prospect_id,)).fetchone()
    if not prospect:
        raise ValueError(f"Prospect {prospect_id} does not exist")
    existing = connection.execute(
        "SELECT id FROM events WHERE prospect_id=? AND event_type='OUTREACH_SENT'", (prospect_id,)
    ).fetchone()
    if existing:
        return int(existing["id"])
    if prospect["pipeline_stage"] != "READY":
        raise ValueError("Initial outreach can only be marked sent from the READY queue")
    if message_text is None:
        draft = connection.execute(
            "SELECT primary_message,alternative_message FROM outreach_drafts WHERE prospect_id=?", (prospect_id,)
        ).fetchone()
        if not draft:
            raise ValueError("No outreach draft exists; provide message_text")
        message_text = draft["alternative_message"] if variant == "alternative" else draft["primary_message"]
    if not str(message_text or "").strip():
        raise ValueError("message_text is required")
    sent_at = iso(occurred_at)
    return record_event(
        connection, prospect_id, "OUTREACH_SENT", channel=channel, occurred_at=occurred_at,
        metadata={
            "message_variant": variant, "message_text": message_text,
            "sample_used": bool(sample_used), "sample_type": sample_type,
            "campaign": campaign, "notes": notes, "sent_at": sent_at,
        },
        idempotency_key=idempotency_key or f"initial-outreach-{prospect_id}",
    )


def mark_followup_sent(
    connection: sqlite3.Connection,
    prospect_id: int,
    *,
    message_text: str,
    channel: str | None = None,
    occurred_at: datetime | None = None,
) -> int:
    due = followup_due_for(connection, prospect_id, as_of=occurred_at)
    if not due:
        raise ValueError("No follow-up is due or outreach is suppressed")
    return record_event(
        connection, prospect_id, "FOLLOWUP_SENT", channel=channel or due.channel,
        occurred_at=occurred_at,
        metadata={"sequence": due.sequence, "message_text": message_text, "due_at": iso(due.due_at)},
        idempotency_key=f"followup-{prospect_id}-{due.sequence}",
    )


def record_reply(
    connection: sqlite3.Connection,
    prospect_id: int,
    *,
    raw_reply: str,
    channel: str | None = None,
    notes: str | None = None,
    occurred_at: datetime | None = None,
    idempotency_key: str | None = None,
) -> int:
    if not raw_reply.strip():
        raise ValueError("raw reply is required")
    analysis = analyze_reply(raw_reply)
    key = idempotency_key or f"reply-{prospect_id}-{uuid.uuid4().hex}"
    event_id = record_event(
        connection, prospect_id, "REPLY_RECEIVED", channel=channel, occurred_at=occurred_at,
        metadata={"raw_reply": raw_reply, "optional_user_notes": notes, "analysis": analysis}, idempotency_key=key,
    )
    connection.execute(
        "UPDATE prospects SET next_action=?, updated_at=? WHERE id=?",
        (analysis["best_next_action"], iso(), prospect_id),
    )
    return event_id


def analyze_reply(raw_reply: str) -> dict[str, Any]:
    """Small transparent Phase 1 heuristic; always requires human review."""
    text = raw_reply.casefold()
    if any(term in text for term in ("unsubscribe", "do not contact me", "don't contact me", "stop messaging me", "remove me from your list")):
        return {
            "classification": "possible_do_not_contact", "confidence": "Medium",
            "interpretation": "The reply may contain an opt-out; a human must confirm whether it is global or channel-specific.",
            "best_next_action": "Human review: if this is an unambiguous global opt-out, click Do not contact; otherwise honor the stated channel preference.",
            "suggested_response": "No automatic response. Confirm the scope of the prospect’s request before taking any further action.", "stop_followup": True,
        }
    if any(term in text for term in ("not now", "later", "next quarter", "next month", "circle back")):
        return {
            "classification": "not_now", "confidence": "Medium",
            "interpretation": "Timing, rather than fit, may be the main objection.",
            "best_next_action": "Human review: acknowledge timing and ask permission for a specific future check-in.",
            "suggested_response": "Understood. Would it be alright if I check back at the time you mentioned?",
            "stop_followup": True,
        }
    if any(term in text for term in ("not interested", "no thanks", "no thank you", "not a fit", "already have")):
        return {
            "classification": "negative", "confidence": "Medium",
            "interpretation": "The prospect is declining or already has a solution.",
            "best_next_action": "Human review: close the loop politely; do not continue the sequence.",
            "suggested_response": "Thanks for letting me know. I’ll close the loop here.", "stop_followup": True,
        }
    if "?" in raw_reply:
        return {
            "classification": "question", "confidence": "Medium",
            "interpretation": "The prospect asked a question and may be evaluating relevance.",
            "best_next_action": "Answer the question directly using verified facts, then offer one low-friction next step.",
            "suggested_response": "Answer their exact question first; then ask whether the small sample would be useful.",
            "stop_followup": True,
        }
    if any(term in text for term in ("interested", "tell me more", "send it", "sounds good", "let's talk", "book")):
        return {
            "classification": "positive_interest", "confidence": "Medium",
            "interpretation": "The prospect appears open to learning more.",
            "best_next_action": "Human review: respond promptly and provide the promised sample or propose a short call.",
            "suggested_response": "Great — I’ll send the small sample with a short note on how it could extend across the source.",
            "stop_followup": True,
        }
    return {
        "classification": "other", "confidence": "Low",
        "interpretation": "Intent is unclear from a lightweight heuristic.",
        "best_next_action": "Human review required; interpret the reply before responding.",
        "suggested_response": "No automatic suggestion. Respond to the prospect’s actual intent.", "stop_followup": True,
    }
