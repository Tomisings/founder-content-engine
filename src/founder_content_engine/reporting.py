from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

from .followups import all_followups_due


def _prospect_detail(connection: sqlite3.Connection, prospect_id: int) -> dict[str, Any]:
    row = connection.execute(
        """SELECT p.*, o.primary_message, o.alternative_message, o.recommended_channel,
        o.angle_reason, o.source_referenced, o.desired_next_action,
        CASE WHEN s.id IS NULL THEN 0 ELSE 1 END AS has_sample,
        s.carousel_concept, s.linkedin_post
        FROM prospects p
        LEFT JOIN outreach_drafts o ON o.prospect_id=p.id
        LEFT JOIN samples s ON s.prospect_id=p.id
        WHERE p.id=?""",
        (prospect_id,),
    ).fetchone()
    if not row:
        raise ValueError(f"Prospect {prospect_id} not found")
    result = dict(row)
    result["evidence"] = [dict(item) for item in connection.execute(
        "SELECT * FROM evidence WHERE prospect_id=? ORDER BY id", (prospect_id,)
    )]
    result["contact_routes"] = [dict(item) for item in connection.execute(
        "SELECT * FROM contact_routes WHERE prospect_id=? ORDER BY is_primary DESC,id", (prospect_id,)
    )]
    return result


def daily_queue(connection: sqlite3.Connection, *, as_of: datetime | None = None) -> dict[str, list[dict[str, Any]]]:
    ready_rows = connection.execute(
        """SELECT p.id FROM prospects p
        JOIN outreach_drafts o ON o.prospect_id=p.id
        WHERE p.pipeline_stage='READY' AND p.do_not_contact=0 AND p.grade IN ('A','B')
        ORDER BY CASE p.grade WHEN 'A' THEN 0 ELSE 1 END, p.total_score DESC, p.id"""
    ).fetchall()
    ready = [_prospect_detail(connection, row["id"]) for row in ready_rows]
    active_reply_ids = connection.execute(
        "SELECT id FROM prospects WHERE pipeline_stage='REPLIED' AND do_not_contact=0 ORDER BY updated_at DESC,id"
    ).fetchall()
    calls_ids = connection.execute(
        "SELECT id FROM prospects WHERE pipeline_stage IN ('CALL_BOOKED','PROPOSAL') ORDER BY updated_at DESC,id"
    ).fetchall()
    return {
        "a_leads": [item for item in ready if item["grade"] == "A"],
        "b_leads": [item for item in ready if item["grade"] == "B"],
        "followups_due": [item.as_dict() for item in all_followups_due(connection, as_of=as_of)],
        "active_replies": [_prospect_detail(connection, row["id"]) for row in active_reply_ids],
        "calls_proposals": [_prospect_detail(connection, row["id"]) for row in calls_ids],
    }


def render_daily_report(connection: sqlite3.Connection, *, as_of: datetime | None = None) -> str:
    queue = daily_queue(connection, as_of=as_of)
    date_label = (as_of or datetime.now()).date().isoformat()
    lines = [f"# Prospecting report — {date_label}", ""]
    lines.extend(_render_lead_section("A Leads — Send First", queue["a_leads"], detailed=True))
    lines.extend(_render_lead_section("B Leads", queue["b_leads"], detailed=False))
    lines.extend(["## Follow-Ups Due", ""])
    if queue["followups_due"]:
        for item in queue["followups_due"]:
            lines.extend([
                f"- **{item['name']} ({item['company']})** — follow-up {item['sequence']}; "
                f"{item['days_since_contact']} days since contact; {item['priority']} priority.",
                f"  Suggested: {item['suggested_followup']}",
            ])
    else:
        lines.append("None.")
    lines.extend(["", "## Replies / Active Conversations", ""])
    lines.extend(_simple_rows(queue["active_replies"], "No active replies."))
    lines.extend(["", "## Calls / Proposals", ""])
    lines.extend(_simple_rows(queue["calls_proposals"], "No calls or proposals."))
    return "\n".join(lines).rstrip() + "\n"


def _render_lead_section(title: str, leads: list[dict[str, Any]], *, detailed: bool) -> list[str]:
    lines = [f"## {title}", ""]
    if not leads:
        lines.extend(["None.", ""])
        return lines
    for item in leads:
        name = " ".join(filter(None, (item["first_name"], item["last_name"])))
        lines.extend([f"### {name} — {item['total_score']}/100 — {item['grade']}", ""])
        if detailed:
            routes = ", ".join(f"{r['channel']}: {r['value']}" for r in item["contact_routes"])
            evidence = "; ".join(
                f"[{e['claim_type']}/{e['confidence']}] {e['claim']} ({e['source_url'] or 'no URL'})"
                for e in item["evidence"]
            )
            lines.extend([
                f"- Why them: {item['fit_reason']}",
                f"- What they sell: {item['offer'] or 'Not publicly verified.'}",
                f"- Source content: {item['source_content_title'] or 'Untitled'} — {item['source_content_url']}",
                f"- Content gap: {item['content_gap']}",
                f"- Why now: {item['timing_reason'] or 'No strong timing signal recorded.'}",
                f"- Opportunity: {item['opportunity']}",
                f"- Personalized angle: {item['personalization_angle']}",
                f"- Sample: {'Ready' if item['has_sample'] else 'Not created'}",
                f"- Contact options: {routes}",
                f"- Outreach: {item['primary_message']}",
                f"- Evidence: {evidence}",
                f"- Confidence: {item['confidence']}",
                f"- Next action: {item['next_action'] or item['desired_next_action']}",
            ])
        else:
            lines.extend([
                f"- Fit: {item['fit_reason']}",
                f"- Opportunity: {item['opportunity']}",
                f"- Source: {item['source_content_url']}",
                f"- Outreach: {item['primary_message']}",
                f"- Next action: {item['next_action'] or item['desired_next_action']}",
            ])
        lines.append("")
    return lines


def _simple_rows(rows: list[dict[str, Any]], empty: str) -> list[str]:
    if not rows:
        return [empty]
    result = []
    for item in rows:
        name = " ".join(filter(None, (item["first_name"], item["last_name"])))
        result.append(f"- **{name} ({item['company']})** — {item['pipeline_stage']}; {item['next_action'] or 'Human review'}")
    return result


def write_daily_report(
    connection: sqlite3.Connection,
    output_dir: str | Path = "reports/daily",
    *,
    as_of: datetime | None = None,
) -> Path:
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    date_label = (as_of or datetime.now()).date().isoformat()
    path = directory / f"{date_label}.md"
    path.write_text(render_daily_report(connection, as_of=as_of), encoding="utf-8")
    return path

