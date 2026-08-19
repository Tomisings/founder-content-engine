import { createHash, randomUUID, timingSafeEqual } from "node:crypto";
import type { Config, Context } from "@netlify/functions";
import { env, withDb, withTransaction, type Row } from "./_shared/db.js";
import { handleAction } from "./_shared/events.js";
import { loadProspect, loadQueue } from "./_shared/queue.js";

const STYLE = `
body{font:15px system-ui,sans-serif;max-width:1120px;margin:24px auto;padding:0 16px;color:#171717;line-height:1.45}
a{color:#0645ad}nav{margin-bottom:20px}.card{border:1px solid #ddd;border-radius:8px;padding:14px;margin:12px 0}
.meta{color:#555}.score{font-weight:700}.A{color:#087830}.B{color:#9a5b00}.warning{background:#fff3cd;padding:10px}
form{display:inline-block;margin:4px 4px 4px 0}input,select,textarea,button,.action-link{font:inherit;padding:9px;min-height:42px;box-sizing:border-box}textarea{width:100%;box-sizing:border-box}
button{cursor:pointer}.primary-action,.action-link{display:inline-block;background:#0645ad;color:#fff;border:1px solid #0645ad;border-radius:6px;text-decoration:none;font-weight:700}.secondary-action{background:#fff;border:1px solid #777;border-radius:6px}.action-row{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0}.action-row form{margin:0}dl{display:grid;grid-template-columns:180px 1fr;gap:6px}dt{font-weight:700}dd{margin:0;white-space:pre-wrap}.copybox{white-space:pre-wrap;background:#f6f6f6;padding:10px;border-radius:6px}
@media(max-width:640px){body{margin:10px auto;padding:0 10px;font-size:16px}h1{font-size:1.55rem}h2{font-size:1.25rem;margin-top:22px}.card{padding:11px;margin:9px 0}dl{display:block}dt{margin-top:10px}dd{overflow-wrap:anywhere}.action-row{display:grid;grid-template-columns:1fr}.action-row>*{width:100%;text-align:center}.action-row form button,.action-row form select{width:100%}form{display:block;margin:7px 0}form button,form select,form input{max-width:100%}.copybox{max-height:15rem;overflow:auto}.mark-sent-form{display:grid;grid-template-columns:1fr;gap:8px}.mark-sent-form>*{width:100%}}
`;
const COPY_SCRIPT = `<script>
async function copyOutreach(id,button){const text=document.getElementById(id).innerText;try{if(navigator.clipboard&&window.isSecureContext){await navigator.clipboard.writeText(text)}else{const area=document.createElement('textarea');area.value=text;area.style.position='fixed';area.style.opacity='0';document.body.appendChild(area);area.select();document.execCommand('copy');area.remove()}const old=button.innerText;button.innerText='Copied';setTimeout(()=>button.innerText=old,1400)}catch(error){window.alert('Copy failed. Press and hold the message to copy it.')}}
</script>`;

const HEADERS: Record<string, string> = {
  "Cache-Control": "no-store",
  "X-Content-Type-Options": "nosniff",
  "X-Frame-Options": "DENY",
  "Referrer-Policy": "no-referrer",
  "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'",
};

export function esc(value: unknown): string {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[char]!);
}

export function safeHref(value: unknown): string {
  try { const url = new URL(String(value || "")); return ["http:", "https:"].includes(url.protocol) ? url.toString() : "#"; }
  catch { return "#"; }
}

export function safeEmailHref(value: unknown): string {
  const address = String(value || "").trim();
  return address && !/[\r\n]/.test(address) && /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(address)
    ? `mailto:${encodeURIComponent(address).replace(/%40/g, "@").replace(/%2B/gi, "+")}` : "#";
}

function equalText(left: string, right: string): boolean {
  const a = Buffer.from(left); const b = Buffer.from(right);
  return a.length === b.length && timingSafeEqual(a, b);
}

export function authenticated(header: string | null, username: string, password: string): boolean {
  if (!header?.startsWith("Basic ")) return false;
  try {
    const supplied = Buffer.from(header.slice(6), "base64").toString("utf8");
    const split = supplied.indexOf(":");
    return split >= 0 && equalText(supplied.slice(0, split), username) && equalText(supplied.slice(split + 1), password);
  } catch { return false; }
}

export function csrfToken(secret: string): string {
  return createHash("sha256").update(secret).digest("hex");
}

export function validCsrf(supplied: string | null, expected: string): boolean {
  return supplied !== null && equalText(supplied, expected);
}

function page(title: string, body: string, notice = ""): string {
  const alert = notice ? `<p class="warning">${esc(notice)}</p>` : "";
  return `<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>${esc(title)}</title><style>${STYLE}</style>${COPY_SCRIPT}</head><body><nav><a href="/">Today's queue</a></nav>${alert}<h1>${esc(title)}</h1>${body}</body></html>`;
}

function html(body: string, status = 200, headers: Record<string, string> = {}): Response {
  return new Response(body, { status, headers: { ...HEADERS, "Content-Type": "text/html; charset=utf-8", ...headers } });
}

function csrfInput(token: string): string {
  return `<input type="hidden" name="csrf_token" value="${esc(token)}">`;
}

function queueCard(item: Row, token: string): string {
  const name = [item.first_name, item.last_name].filter(Boolean).join(" ");
  return `<div class="card"><p><a href="/prospects/${item.id}"><strong>${esc(name)}</strong></a> — ${esc(item.company)} — <span class="score ${esc(item.grade)}">${esc(item.total_score)}/100 ${esc(item.grade)}</span></p>
  <p><strong>Fit:</strong> ${esc(item.fit_reason)}</p><p><strong>Opportunity:</strong> ${esc(item.opportunity)}</p>
  <p><strong>Source:</strong> <a href="${esc(safeHref(item.source_content_url))}">${esc(item.source_content_title || item.source_content_url)}</a></p>
  <p><strong>Outreach:</strong> ${esc(item.primary_message)}</p><p><strong>Sample:</strong> ${item.has_sample ? "Ready" : "None"}</p>
  <form method="post" action="/prospects/${item.id}/action">${csrfInput(token)}<input type="hidden" name="action" value="sent"><select name="channel"><option>${esc(item.recommended_channel)}</option><option>linkedin</option><option>email</option><option>x</option></select><button>Mark sent</button></form>
  <form method="post" action="/prospects/${item.id}/action">${csrfInput(token)}<input type="hidden" name="action" value="disqualify"><button>Disqualify</button></form></div>`;
}

function simpleCard(item: Row): string {
  const name = [item.first_name, item.last_name].filter(Boolean).join(" ");
  return `<div class="card"><a href="/prospects/${item.id}"><strong>${esc(name)}</strong></a> — ${esc(item.company)} — ${esc(item.pipeline_stage)}</div>`;
}

function renderHome(queue: Record<string, Row[]>, token: string): string {
  const out = ["<p>Research and drafts are prepared here. You remain the sender.</p>"];
  for (const [heading, key] of [["A Leads — Send First", "a_leads"], ["B Leads", "b_leads"]]) {
    out.push(`<h2>${heading}</h2>`);
    out.push(queue[key].length ? queue[key].map((item) => queueCard(item, token)).join("") : "<p>None.</p>");
  }
  out.push("<h2>Follow-Ups Due</h2>");
  out.push(queue.followups_due.length ? queue.followups_due.map((item) => `<div class="card"><p><a href="/prospects/${item.prospect_id}"><strong>${esc(item.name)}</strong></a> — follow-up ${esc(item.sequence)} — ${esc(item.days_since_contact)} days — ${esc(item.priority)} priority</p><p><strong>Original message:</strong> ${esc(item.original_message)}</p><p><strong>Previous outreach touches:</strong> ${esc(item.interaction_count)}</p><p><strong>Suggestion:</strong> ${esc(item.suggested_followup)}</p></div>`).join("") : "<p>None.</p>");
  out.push("<h2>Replies / Active Conversations</h2>", queue.active_replies.length ? queue.active_replies.map(simpleCard).join("") : "<p>None.</p>");
  out.push("<h2>Calls / Proposals</h2>", queue.calls_proposals.length ? queue.calls_proposals.map(simpleCard).join("") : "<p>None.</p>");
  return out.join("");
}

function contactActions(prospect: Row): string {
  const values: Record<string, string> = {};
  for (const route of prospect.contact_routes as Row[]) {
    const channel = String(route.channel || "").toLowerCase().replace(/[- ]/g, "_");
    const value = String(route.value || "").trim();
    if (channel.includes("linkedin")) values.linkedin ||= value;
    else if (channel.includes("email")) values.email ||= value;
    else if (channel.includes("contact")) values.contact ||= value;
    else if (channel.includes("website") || channel === "web") values.website ||= value;
  }
  values.linkedin ||= String(prospect.linkedin_url || ""); values.email ||= String(prospect.email || ""); values.website ||= String(prospect.website || "");
  const links: string[] = [];
  for (const [key, label] of [["linkedin", "Open LinkedIn"], ["email", "Compose email"], ["contact", "Open contact page"], ["website", "Open website"]]) {
    const href = key === "email" ? safeEmailHref(values[key]) : safeHref(values[key]);
    if (href !== "#") links.push(`<a class="action-link" href="${esc(href)}" target="_blank" rel="noopener noreferrer">${label}</a>`);
  }
  return links.length ? `<div class="action-row">${links.join("")}</div><p class="meta">Review and send manually. These links never send outreach automatically.</p>` : "<p>No verified direct contact route is stored.</p>";
}

function actionButton(id: number, action: string, label: string, token: string): string {
  return `<form method="post" action="/prospects/${id}/action">${csrfInput(token)}<input type="hidden" name="action" value="${action}"><button>${label}</button></form>`;
}

function renderActions(prospect: Row, token: string): string {
  const draft = prospect.draft as Row | null; const events = prospect.events as Row[];
  const preferred = prospect.preferred_contact_channel || draft?.recommended_channel || "linkedin";
  const channels = [...new Set([String(preferred).toLowerCase(), "linkedin", "email", "x"])];
  const options = channels.map((value) => `<option value="${esc(value)}">${esc(value[0].toUpperCase() + value.slice(1))}</option>`).join("");
  const variants = [`<option value="primary">Primary draft</option>`, ...(draft?.alternative_message ? [`<option value="alternative">Alternative draft</option>`] : []), `<option value="edited_primary">Edited from primary</option>`, ...(draft?.alternative_message ? [`<option value="edited_alternative">Edited from alternative</option>`] : [])].join("");
  const latest = [...events].reverse().find((event) => ["OUTREACH_SENT", "FOLLOWUP_SENT"].includes(event.event_type) && event.channel)?.channel || preferred;
  const replyOptions = [...new Set([String(latest).toLowerCase(), ...channels])].map((value) => `<option value="${esc(value)}">${esc(value[0].toUpperCase() + value.slice(1))}</option>`).join("");
  const buttons = [["booked", "Call booked"], ["proposal", "Proposal sent"], ["won", "Won"], ["lost", "Lost"], ["disqualify", "Disqualified"], ["dnc", "Do not contact"]].map(([action, label]) => actionButton(Number(prospect.id), action, label, token)).join("");
  return `<h2>Record sales activity</h2><form class="mark-sent-form" method="post" action="/prospects/${prospect.id}/action">${csrfInput(token)}<input type="hidden" name="action" value="sent"><label>Sent via <select name="channel">${options}</select></label><label>Message used <select name="variant">${variants}</select></label><button class="primary-action">Mark sent now</button></form>
  <p class="meta">The current time, prospect, selected channel, prepared message, and sample status are recorded automatically. Choose edited if you changed the draft before sending.</p>
  <form method="post" action="/prospects/${prospect.id}/action">${csrfInput(token)}<input type="hidden" name="action" value="followup"><input name="message" placeholder="Follow-up message" required><button>Mark follow-up sent</button></form>
  <h3>Paste their reply</h3><form method="post" action="/prospects/${prospect.id}/action" style="display:block">${csrfInput(token)}<input type="hidden" name="action" value="reply"><input type="hidden" name="submission_id" value="${randomUUID()}"><label>Reply channel <select name="channel">${replyOptions}</select></label><textarea name="reply" rows="5" required></textarea><button>Log reply</button></form><p>${buttons}</p>`;
}

function renderDetail(prospect: Row, token: string): string {
  const name = [prospect.first_name, prospect.last_name].filter(Boolean).join(" ");
  const fields = [["Prospect", `${name} — ${prospect.company}`], ["Score", `${prospect.total_score}/100 — ${prospect.grade}`], ["Stage", prospect.pipeline_stage], ["They are a fit because", prospect.fit_reason], ["Offer", prospect.offer || "Not publicly verified."], ["Best source", `${prospect.source_content_title || ""}\n${prospect.source_content_url || ""}`], ["Content gap", prospect.content_gap], ["Opportunity", prospect.opportunity], ["Why now", prospect.timing_reason], ["Personalized angle", prospect.personalization_angle], ["Confidence", prospect.confidence], ["Next action", prospect.next_action]];
  const out = [`<h2>${esc(name)}</h2><dl>${fields.map(([key, value]) => `<dt>${esc(key)}</dt><dd>${esc(value)}</dd>`).join("")}</dl>`, `<h2>Contact</h2>${contactActions(prospect)}`];
  out.push(`<h2>Evidence</h2><ul>${(prospect.evidence as Row[]).map((item) => `<li><strong>${esc(item.claim_type)}/${esc(item.confidence)}</strong>: ${esc(item.claim)} — <a href="${esc(safeHref(item.source_url))}">source</a></li>`).join("")}</ul>`);
  const draft = prospect.draft as Row | null;
  if (draft) {
    out.push(`<h2>Outreach</h2><h3>Primary</h3><div id="primary-outreach" class="copybox">${esc(draft.primary_message)}</div><div class="action-row"><button class="primary-action" type="button" onclick="copyOutreach('primary-outreach',this)">Copy outreach — primary</button></div>`);
    if (draft.alternative_message) out.push(`<h3>Alternative</h3><div id="alternative-outreach" class="copybox">${esc(draft.alternative_message)}</div><div class="action-row"><button class="secondary-action" type="button" onclick="copyOutreach('alternative-outreach',this)">Copy outreach — alternative</button></div>`);
  }
  const sample = prospect.sample as Row | null;
  if (sample) out.push(`<h2>Micro-sample</h2><h3>LinkedIn post</h3><p>${esc(sample.linkedin_post)}</p><h3>Carousel concept</h3><p>${esc(sample.carousel_concept)}</p>`);
  const events = prospect.events as Row[];
  const reply = [...events].reverse().find((event) => event.event_type === "REPLY_RECEIVED" && event.metadata?.analysis)?.metadata.analysis;
  if (reply) out.push(`<h2>Latest reply summary</h2><dl>${Object.entries(reply).map(([key, value]) => `<dt>${esc(key.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase()))}</dt><dd>${esc(value)}</dd>`).join("")}</dl><p class="meta">Lightweight heuristic only. Human review is mandatory.</p>`);
  out.push(renderActions(prospect, token), `<h2>History</h2><ol>${events.slice().reverse().map((event) => `<li>${esc(event.occurred_at)} — <strong>${esc(event.event_type)}</strong> ${esc(event.channel)} ${esc(JSON.stringify(event.metadata || {}))}</li>`).join("")}</ol>`);
  return out.join("");
}

function safeError(error: unknown): string {
  const message = error instanceof Error ? error.message : "Unexpected error";
  return /postgres|database_url|password|connection string/i.test(message) ? "The database request failed." : message;
}

export default async function handler(request: Request, _context: Context): Promise<Response> {
  const url = new URL(request.url); const path = url.pathname;
  if (path === "/health") return new Response("ok", { status: 200, headers: { ...HEADERS, "Content-Type": "text/plain; charset=utf-8" } });
  const username = env("CONSOLE_USERNAME") || ""; const password = env("CONSOLE_PASSWORD") || ""; const secret = env("CSRF_SECRET") || "";
  if (!username || !password || !secret) return new Response("Sales Console configuration is incomplete", { status: 503, headers: HEADERS });
  if (!authenticated(request.headers.get("authorization"), username, password)) return new Response("Authentication required", { status: 401, headers: { ...HEADERS, "Content-Type": "text/plain; charset=utf-8", "WWW-Authenticate": 'Basic realm="Founder Content Engine", charset="UTF-8"' } });
  const token = csrfToken(secret); const notice = url.searchParams.get("notice") || "";
  try {
    if (request.method === "GET" && path === "/") return html(page("Founder Content Engine — Sales Console", renderHome(await withDb((db) => loadQueue(db)), token), notice));
    const detail = path.match(/^\/prospects\/(\d+)$/);
    if (request.method === "GET" && detail) return html(page("Prospect detail", renderDetail(await withDb((db) => loadProspect(db, Number(detail[1]))), token), notice));
    const action = path.match(/^\/prospects\/(\d+)\/action$/);
    if (request.method === "POST" && action) {
      const form = new URLSearchParams(await request.text());
      if (!validCsrf(form.get("csrf_token"), token)) throw new Error("Invalid or missing form security token; reload the console and try again");
      await withTransaction((db) => handleAction(db, Number(action[1]), form));
      return new Response(null, { status: 303, headers: { ...HEADERS, Location: `/prospects/${action[1]}?notice=Action+recorded` } });
    }
    return html(page("Not found", "<p>Page not found.</p>"), 404);
  } catch (error) {
    return html(page("Action failed", `<p>${esc(safeError(error))}</p>`), 400);
  }
}

export const config: Config = {
  path: ["/", "/health", "/prospects/:id", "/prospects/:id/action"],
};
