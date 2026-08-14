from __future__ import annotations

import html
import base64
import hashlib
import os
import re
import secrets
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from http import HTTPStatus
from pathlib import Path
from typing import Callable
from urllib.parse import parse_qs, quote, urlsplit
from wsgiref.simple_server import make_server

from .db import connect, database_target, initialize
from .followups import mark_followup_sent, mark_sent, record_reply
from .reporting import daily_queue
from .service import get_prospect, list_evidence, list_events, record_event


STYLE = """
body{font:15px system-ui,sans-serif;max-width:1120px;margin:24px auto;padding:0 16px;color:#171717;line-height:1.45}
a{color:#0645ad} nav{margin-bottom:20px}.card{border:1px solid #ddd;border-radius:8px;padding:14px;margin:12px 0}
.meta{color:#555}.score{font-weight:700}.A{color:#087830}.B{color:#9a5b00}.warning{background:#fff3cd;padding:10px}
form{display:inline-block;margin:4px 4px 4px 0}input,select,textarea,button,.action-link{font:inherit;padding:9px;min-height:42px;box-sizing:border-box}textarea{width:100%;box-sizing:border-box}
button{cursor:pointer}.primary-action,.action-link{display:inline-block;background:#0645ad;color:#fff;border:1px solid #0645ad;border-radius:6px;text-decoration:none;font-weight:700}.secondary-action{background:#fff;border:1px solid #777;border-radius:6px}.action-row{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0}.action-row form{margin:0}dl{display:grid;grid-template-columns:180px 1fr;gap:6px}dt{font-weight:700}dd{margin:0;white-space:pre-wrap}
.copybox{white-space:pre-wrap;background:#f6f6f6;padding:10px;border-radius:6px}
@media(max-width:640px){body{margin:10px auto;padding:0 10px;font-size:16px}h1{font-size:1.55rem}h2{font-size:1.25rem;margin-top:22px}.card{padding:11px;margin:9px 0}dl{display:block}dt{margin-top:10px}dd{overflow-wrap:anywhere}.action-row{display:grid;grid-template-columns:1fr}.action-row>*{width:100%;text-align:center}.action-row form button,.action-row form select{width:100%}form{display:block;margin:7px 0}form button,form select,form input{max-width:100%}.copybox{max-height:15rem;overflow:auto}.mark-sent-form{display:grid;grid-template-columns:1fr;gap:8px}.mark-sent-form>*{width:100%}}
"""

COPY_SCRIPT = """<script>
async function copyOutreach(id, button) {
  const text = document.getElementById(id).innerText;
  try {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(text);
    } else {
      const area = document.createElement('textarea');
      area.value = text; area.style.position = 'fixed'; area.style.opacity = '0';
      document.body.appendChild(area); area.select(); document.execCommand('copy'); area.remove();
    }
    const old = button.innerText; button.innerText = 'Copied';
    setTimeout(() => button.innerText = old, 1400);
  } catch (error) { window.alert('Copy failed. Press and hold the message to copy it.'); }
}
</script>"""


def esc(value: object) -> str:
    return html.escape(str(value or ""))


def safe_href(value: object) -> str:
    raw = str(value or "")
    try:
        return raw if urlsplit(raw).scheme.casefold() in {"http", "https"} else "#"
    except ValueError:
        return "#"


def safe_email_href(value: object) -> str:
    address = str(value or "").strip()
    if not address or any(char in address for char in "\r\n") or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", address):
        return "#"
    return f"mailto:{quote(address, safe='@.+-')}"


def page(title: str, body: str, notice: str = "") -> bytes:
    notice_html = f'<p class="warning">{esc(notice)}</p>' if notice else ""
    return f"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
    <title>{esc(title)}</title><style>{STYLE}</style>{COPY_SCRIPT}</head><body>
    <nav><a href="/">Today's queue</a></nav>{notice_html}<h1>{esc(title)}</h1>{body}</body></html>""".encode()


def application(db_path: str | Path | None = None) -> Callable:
    target = database_target(db_path)
    initialize(target)
    username = os.environ.get("CONSOLE_USERNAME", "")
    password = os.environ.get("CONSOLE_PASSWORD", "")
    if bool(username) != bool(password):
        raise RuntimeError("CONSOLE_USERNAME and CONSOLE_PASSWORD must either both be set or both be absent")
    csrf_seed = os.environ.get("CSRF_SECRET") or password or secrets.token_urlsafe(32)
    csrf_token = hashlib.sha256(csrf_seed.encode()).hexdigest()

    def app(environ: dict, start_response: Callable):
        try:
            method = environ.get("REQUEST_METHOD", "GET")
            path = environ.get("PATH_INFO", "/")
            if path == "/health":
                return respond(start_response, HTTPStatus.OK, b"ok", content_type="text/plain; charset=utf-8")
            if username and not authenticated(environ, username, password):
                return unauthorized(start_response)
            query = parse_qs(environ.get("QUERY_STRING", ""))
            notice = query.get("notice", [""])[0]
            if method == "GET" and path == "/":
                with closing(connect(target)) as connection:
                    content = render_home(connection, csrf_token)
                return respond(start_response, HTTPStatus.OK, page("Founder Content Engine — Sales Console", content, notice))
            if path.startswith("/prospects/"):
                parts = path.strip("/").split("/")
                prospect_id = int(parts[1])
                if method == "GET" and len(parts) == 2:
                    with closing(connect(target)) as connection:
                        content = render_detail(connection, prospect_id, csrf_token)
                    return respond(start_response, HTTPStatus.OK, page("Prospect detail", content, notice))
                if method == "POST" and len(parts) == 3 and parts[2] == "action":
                    length = int(environ.get("CONTENT_LENGTH") or 0)
                    form = {k: v[0] for k, v in parse_qs(environ["wsgi.input"].read(length).decode()).items()}
                    if not secrets.compare_digest(form.get("csrf_token", ""), csrf_token):
                        raise ValueError("Invalid or missing form security token; reload the console and try again")
                    with closing(connect(target)) as connection:
                        with connection:
                            handle_action(connection, prospect_id, form)
                    location = f"/prospects/{prospect_id}?notice=Action+recorded"
                    start_response("303 See Other", [("Location", location), ("Content-Length", "0")])
                    return [b""]
            return respond(start_response, HTTPStatus.NOT_FOUND, page("Not found", "<p>Page not found.</p>"))
        except Exception as exc:
            return respond(start_response, HTTPStatus.BAD_REQUEST, page("Action failed", f"<p>{esc(exc)}</p>"))

    return app


def authenticated(environ: dict, username: str, password: str) -> bool:
    header = environ.get("HTTP_AUTHORIZATION", "")
    if not header.startswith("Basic "):
        return False
    try:
        supplied = base64.b64decode(header[6:], validate=True).decode("utf-8")
        supplied_user, supplied_password = supplied.split(":", 1)
    except (ValueError, UnicodeDecodeError):
        return False
    return secrets.compare_digest(supplied_user, username) and secrets.compare_digest(supplied_password, password)


def unauthorized(start_response: Callable):
    payload = b"Authentication required"
    start_response("401 Unauthorized", [
        ("WWW-Authenticate", 'Basic realm="Founder Content Engine", charset="UTF-8"'),
        ("Content-Type", "text/plain; charset=utf-8"),
        ("Content-Length", str(len(payload))),
        ("Cache-Control", "no-store"),
    ])
    return [payload]


def respond(start_response: Callable, status: HTTPStatus, payload: bytes, *, content_type: str = "text/html; charset=utf-8"):
    start_response(f"{status.value} {status.phrase}", [
        ("Content-Type", content_type), ("Content-Length", str(len(payload))),
        ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"),
        ("X-Frame-Options", "DENY"), ("Referrer-Policy", "no-referrer"),
    ])
    return [payload]


def render_home(connection: sqlite3.Connection, csrf_token: str) -> str:
    queue = daily_queue(connection)
    sections = [
        ("A Leads — Send First", queue["a_leads"]),
        ("B Leads", queue["b_leads"]),
    ]
    output = ["<p>Research and drafts are prepared here. You remain the sender.</p>"]
    for heading, rows in sections:
        output.append(f"<h2>{esc(heading)}</h2>")
        if not rows:
            output.append("<p>None.</p>")
        for item in rows:
            output.append(render_queue_card(item, csrf_token))
    output.append("<h2>Follow-Ups Due</h2>")
    if not queue["followups_due"]:
        output.append("<p>None.</p>")
    for item in queue["followups_due"]:
        output.append(f"""<div class="card"><p><a href="/prospects/{item['prospect_id']}"><strong>{esc(item['name'])}</strong></a>
        — follow-up {item['sequence']} — {item['days_since_contact']} days — {esc(item['priority'])} priority</p>
        <p><strong>Original message:</strong> {esc(item['original_message'])}</p>
        <p><strong>Previous outreach touches:</strong> {item['interaction_count']}</p>
        <p><strong>Suggestion:</strong> {esc(item['suggested_followup'])}</p></div>""")
    output.append("<h2>Replies / Active Conversations</h2>")
    output.extend(render_simple_card(item) for item in queue["active_replies"])
    if not queue["active_replies"]:
        output.append("<p>None.</p>")
    output.append("<h2>Calls / Proposals</h2>")
    output.extend(render_simple_card(item) for item in queue["calls_proposals"])
    if not queue["calls_proposals"]:
        output.append("<p>None.</p>")
    return "".join(output)


def render_queue_card(item: dict, csrf_token: str) -> str:
    name = " ".join(filter(None, (item["first_name"], item["last_name"])))
    return f"""<div class="card"><p><a href="/prospects/{item['id']}"><strong>{esc(name)}</strong></a>
    — {esc(item['company'])} — <span class="score {item['grade']}">{item['total_score']}/100 {item['grade']}</span></p>
    <p><strong>Fit:</strong> {esc(item['fit_reason'])}</p><p><strong>Opportunity:</strong> {esc(item['opportunity'])}</p>
    <p><strong>Source:</strong> <a href="{esc(safe_href(item['source_content_url']))}">{esc(item['source_content_title'] or item['source_content_url'])}</a></p>
    <p><strong>Outreach:</strong> {esc(item['primary_message'])}</p><p><strong>Sample:</strong> {'Ready' if item['has_sample'] else 'None'}</p>
    <form method="post" action="/prospects/{item['id']}/action">{csrf_input(csrf_token)}<input type="hidden" name="action" value="sent">
    <select name="channel"><option>{esc(item['recommended_channel'])}</option><option>linkedin</option><option>email</option><option>x</option></select>
    <button>Mark sent</button></form>
    <form method="post" action="/prospects/{item['id']}/action">{csrf_input(csrf_token)}<input type="hidden" name="action" value="disqualify"><button>Disqualify</button></form></div>"""


def render_simple_card(item: dict) -> str:
    name = " ".join(filter(None, (item["first_name"], item["last_name"])))
    return f'<div class="card"><a href="/prospects/{item["id"]}"><strong>{esc(name)}</strong></a> — {esc(item["company"])} — {esc(item["pipeline_stage"])}</div>'


def render_detail(connection: sqlite3.Connection, prospect_id: int, csrf_token: str) -> str:
    p = get_prospect(connection, prospect_id)
    evidence = list_evidence(connection, prospect_id)
    events = list_events(connection, prospect_id)
    draft = connection.execute("SELECT * FROM outreach_drafts WHERE prospect_id=?", (prospect_id,)).fetchone()
    sample = connection.execute("SELECT * FROM samples WHERE prospect_id=?", (prospect_id,)).fetchone()
    routes = connection.execute("SELECT * FROM contact_routes WHERE prospect_id=? ORDER BY is_primary DESC,id", (prospect_id,)).fetchall()
    name = " ".join(filter(None, (p["first_name"], p["last_name"])))
    fields = [
        ("Prospect", f"{name} — {p['company']}"), ("Score", f"{p['total_score']}/100 — {p['grade']}"),
        ("Stage", p["pipeline_stage"]), ("They are a fit because", p["fit_reason"]), ("Offer", p["offer"] or "Not publicly verified."),
        ("Best source", f"{p['source_content_title'] or ''}\n{p['source_content_url'] or ''}"), ("Content gap", p["content_gap"]),
        ("Opportunity", p["opportunity"]), ("Why now", p["timing_reason"]), ("Personalized angle", p["personalization_angle"]),
        ("Confidence", p["confidence"]), ("Next action", p["next_action"]),
    ]
    body = [f"<h2>{esc(name)}</h2><dl>{''.join(f'<dt>{esc(k)}</dt><dd>{esc(v)}</dd>' for k,v in fields)}</dl>"]
    body.append("<h2>Contact</h2>" + render_contact_actions(p, routes))
    body.append("<h2>Evidence</h2><ul>" + "".join(
        f"<li><strong>{esc(e['claim_type'])}/{esc(e['confidence'])}</strong>: {esc(e['claim'])} — <a href=\"{esc(safe_href(e['source_url']))}\">source</a></li>" for e in evidence
    ) + "</ul>")
    if draft:
        body.append(f"""<h2>Outreach</h2><h3>Primary</h3><div id="primary-outreach" class="copybox">{esc(draft['primary_message'])}</div>
        <div class="action-row"><button class="primary-action" type="button" onclick="copyOutreach('primary-outreach', this)">Copy outreach — primary</button></div>""")
        if draft["alternative_message"]:
            body.append(f"""<h3>Alternative</h3><div id="alternative-outreach" class="copybox">{esc(draft['alternative_message'])}</div>
            <div class="action-row"><button class="secondary-action" type="button" onclick="copyOutreach('alternative-outreach', this)">Copy outreach — alternative</button></div>""")
    if sample:
        body.append(f"<h2>Micro-sample</h2><h3>LinkedIn post</h3><p>{esc(sample['linkedin_post'])}</p><h3>Carousel concept</h3><p>{esc(sample['carousel_concept'])}</p>")
    reply_analysis = next((event["metadata"].get("analysis") for event in reversed(events) if event["event_type"] == "REPLY_RECEIVED" and event["metadata"].get("analysis")), None)
    if reply_analysis:
        body.append("<h2>Latest reply summary</h2><dl>" + "".join(
            f"<dt>{esc(key.replace('_',' ').title())}</dt><dd>{esc(value)}</dd>" for key, value in reply_analysis.items()
        ) + "</dl><p class=\"meta\">Lightweight heuristic only. Human review is mandatory.</p>")
    body.append(render_actions(p, draft, events, csrf_token))
    body.append("<h2>History</h2><ol>" + "".join(
        f"<li>{esc(e['occurred_at'])} — <strong>{esc(e['event_type'])}</strong> {esc(e['channel'])} {esc(e['metadata'])}</li>" for e in reversed(events)
    ) + "</ol>")
    return "".join(body)


def render_contact_actions(prospect: dict, routes: list[sqlite3.Row]) -> str:
    values: dict[str, str] = {}
    for route in routes:
        channel = str(route["channel"] or "").casefold().replace("-", "_").replace(" ", "_")
        value = str(route["value"] or "").strip()
        if "linkedin" in channel:
            values.setdefault("linkedin", value)
        elif "email" in channel:
            values.setdefault("email", value)
        elif "contact" in channel:
            values.setdefault("contact", value)
        elif "website" in channel or channel == "web":
            values.setdefault("website", value)
    values.setdefault("linkedin", str(prospect.get("linkedin_url") or ""))
    values.setdefault("email", str(prospect.get("email") or ""))
    values.setdefault("website", str(prospect.get("website") or ""))
    links: list[str] = []
    for key, label in (("linkedin", "Open LinkedIn"), ("email", "Compose email"), ("contact", "Open contact page"), ("website", "Open website")):
        value = values.get(key, "")
        href = safe_email_href(value) if key == "email" else safe_href(value)
        if href != "#":
            links.append(f'<a class="action-link" href="{esc(href)}" target="_blank" rel="noopener noreferrer">{label}</a>')
    if not links:
        return "<p>No verified direct contact route is stored.</p>"
    return '<div class="action-row">' + "".join(links) + '</div><p class="meta">Review and send manually. These links never send outreach automatically.</p>'


def render_actions(prospect: dict, draft: sqlite3.Row | None, events: list[dict], csrf_token: str) -> str:
    pid = prospect["id"]
    channel = prospect["preferred_contact_channel"] or (draft["recommended_channel"] if draft else "linkedin")
    channel_values = list(dict.fromkeys([str(channel).casefold(), "linkedin", "email", "x"]))
    channel_options = "".join(f'<option value="{esc(value)}">{esc(value.title())}</option>' for value in channel_values)
    variant_options = ['<option value="primary">Primary draft</option>']
    if draft and draft["alternative_message"]:
        variant_options.append('<option value="alternative">Alternative draft</option>')
    variant_options.append('<option value="edited_primary">Edited from primary</option>')
    if draft and draft["alternative_message"]:
        variant_options.append('<option value="edited_alternative">Edited from alternative</option>')
    reply_channel = next((event.get("channel") for event in reversed(events) if event["event_type"] in {"OUTREACH_SENT", "FOLLOWUP_SENT"} and event.get("channel")), channel)
    reply_values = list(dict.fromkeys([str(reply_channel).casefold(), *channel_values]))
    reply_options = "".join(f'<option value="{esc(value)}">{esc(value.title())}</option>' for value in reply_values)
    return f"""<h2>Record sales activity</h2>
    <form class="mark-sent-form" method="post" action="/prospects/{pid}/action">{csrf_input(csrf_token)}<input type="hidden" name="action" value="sent">
    <label>Sent via <select name="channel">{channel_options}</select></label>
    <label>Message used <select name="variant">{''.join(variant_options)}</select></label>
    <button class="primary-action">Mark sent now</button></form>
    <p class="meta">The current time, prospect, selected channel, prepared message, and sample status are recorded automatically. Choose edited if you changed the draft before sending.</p>
    <form method="post" action="/prospects/{pid}/action">{csrf_input(csrf_token)}<input type="hidden" name="action" value="followup">
    <input name="message" placeholder="Follow-up message" required><button>Mark follow-up sent</button></form>
    <h3>Paste their reply</h3><form method="post" action="/prospects/{pid}/action" style="display:block">{csrf_input(csrf_token)}<input type="hidden" name="action" value="reply"><input type="hidden" name="submission_id" value="{secrets.token_urlsafe(18)}">
    <label>Reply channel <select name="channel">{reply_options}</select></label>
    <textarea name="reply" rows="5" required></textarea><button>Log reply</button></form>
    <p>{''.join(action_button(pid, action, label, csrf_token) for action,label in [('booked','Call booked'),('proposal','Proposal sent'),('won','Won'),('lost','Lost'),('disqualify','Disqualified'),('dnc','Do not contact')])}</p>"""


def csrf_input(token: str) -> str:
    return f'<input type="hidden" name="csrf_token" value="{esc(token)}">'


def action_button(prospect_id: int, action: str, label: str, csrf_token: str) -> str:
    return f'<form method="post" action="/prospects/{prospect_id}/action">{csrf_input(csrf_token)}<input type="hidden" name="action" value="{action}"><button>{esc(label)}</button></form>'


def handle_action(connection: sqlite3.Connection, prospect_id: int, form: dict[str, str]) -> None:
    action = form.get("action")
    if action == "sent":
        p = get_prospect(connection, prospect_id)
        variant = form.get("variant") or "primary"
        allowed_variants = {"primary", "alternative", "edited_primary", "edited_alternative"}
        if variant not in allowed_variants:
            raise ValueError("Unknown outreach variant")
        draft_variant = "alternative" if variant in {"alternative", "edited_alternative"} else "primary"
        draft = connection.execute("SELECT primary_message,alternative_message FROM outreach_drafts WHERE prospect_id=?", (prospect_id,)).fetchone()
        message_text = draft[draft_variant + "_message"] if draft else None
        edited_note = "Human designated this send as edited; message_text is the source draft and the exact sent wording was not captured." if variant.startswith("edited_") else None
        mark_sent(connection, prospect_id, channel=form.get("channel") or p.get("preferred_contact_channel") or "linkedin", message_text=message_text, variant=variant, sample_used=p["sample_status"] == "READY", sample_type="micro-sample" if p["sample_status"] == "READY" else None, campaign=p.get("batch"), notes=edited_note)
    elif action == "followup":
        mark_followup_sent(connection, prospect_id, message_text=form.get("message") or "")
    elif action == "reply":
        submission_id = form.get("submission_id") or secrets.token_urlsafe(18)
        channel = form.get("channel") or latest_outreach_channel(connection, prospect_id)
        record_reply(connection, prospect_id, raw_reply=form.get("reply") or "", channel=channel, idempotency_key=f"ui-reply-{prospect_id}-{submission_id}")
    else:
        event = {"booked": "CALL_BOOKED", "proposal": "PROPOSAL_SENT", "won": "WON", "lost": "LOST", "disqualify": "DISQUALIFIED", "dnc": "DO_NOT_CONTACT"}.get(action or "")
        if not event:
            raise ValueError("Unknown action")
        record_event(connection, prospect_id, event, occurred_at=datetime.now(timezone.utc), idempotency_key=f"ui-{event}-{prospect_id}")


def latest_outreach_channel(connection: sqlite3.Connection, prospect_id: int) -> str | None:
    event = connection.execute(
        "SELECT channel FROM events WHERE prospect_id=? AND event_type IN ('OUTREACH_SENT','FOLLOWUP_SENT') AND channel IS NOT NULL ORDER BY occurred_at DESC,id DESC LIMIT 1",
        (prospect_id,),
    ).fetchone()
    if event:
        return event["channel"]
    prospect = get_prospect(connection, prospect_id)
    return prospect.get("preferred_contact_channel")


def serve(db_path: str | Path | None = None, host: str = "127.0.0.1", port: int = 8765) -> None:
    if host not in {"127.0.0.1", "localhost", "::1"} and not (
        os.environ.get("CONSOLE_USERNAME") and os.environ.get("CONSOLE_PASSWORD")
    ):
        raise ValueError("A remotely bound Sales Console requires CONSOLE_USERNAME and CONSOLE_PASSWORD")
    with make_server(host, port, application(db_path)) as server:
        print(f"Sales Console: http://{host}:{port}")
        server.serve_forever()
