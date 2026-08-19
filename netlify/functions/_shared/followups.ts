import type { Db, Row } from "./db.js";

export const CADENCE_HOURS = [72, 168] as const;
export const STOP_EVENTS = new Set([
  "REPLY_RECEIVED", "DO_NOT_CONTACT", "DISQUALIFIED", "LOST",
  "CALL_BOOKED", "PROPOSAL_SENT", "WON",
]);

export interface FollowupDue {
  prospect_id: number;
  name: string;
  company: string;
  sequence: number;
  due_at: string;
  days_since_contact: number;
  channel: string | null;
  original_message: string;
  suggested_followup: string;
  priority: string;
  interaction_count: number;
}

function metadata(value: unknown): Record<string, unknown> {
  if (!value) return {};
  if (typeof value === "object") return value as Record<string, unknown>;
  try { return JSON.parse(String(value)); } catch { return {}; }
}

function timestamp(value: unknown): number {
  const parsed = Date.parse(String(value));
  if (!Number.isFinite(parsed)) throw new Error(`Invalid event timestamp: ${String(value)}`);
  return parsed;
}

export function followupDueFromState(
  prospect: Row | undefined,
  events: Row[],
  asOf = new Date(),
): FollowupDue | null {
  if (!prospect || prospect.do_not_contact || ["WON", "LOST", "DISQUALIFIED", "CALL_BOOKED", "PROPOSAL"].includes(prospect.pipeline_stage)) return null;
  const ordered = [...events].sort((a, b) => timestamp(a.occurred_at) - timestamp(b.occurred_at) || Number(a.id) - Number(b.id));
  const initial = ordered.find((event) => event.event_type === "OUTREACH_SENT");
  if (!initial || ordered.some((event) => STOP_EVENTS.has(event.event_type))) return null;
  const sentCount = ordered.filter((event) => event.event_type === "FOLLOWUP_SENT").length;
  if (sentCount >= CADENCE_HOURS.length) return null;
  const initialAt = timestamp(initial.occurred_at);
  const dueAt = initialAt + CADENCE_HOURS[sentCount] * 60 * 60 * 1000;
  if (asOf.getTime() < dueAt) return null;
  const sequence = sentCount + 1;
  return {
    prospect_id: Number(prospect.id),
    name: [prospect.first_name, prospect.last_name].filter(Boolean).join(" ").trim(),
    company: String(prospect.company || ""),
    sequence,
    due_at: new Date(dueAt).toISOString(),
    days_since_contact: Math.floor((asOf.getTime() - initialAt) / 86_400_000),
    channel: initial.channel ?? null,
    original_message: String(metadata(initial.metadata_json).message_text || ""),
    suggested_followup: sequence === 1
      ? "Briefly follow up on the specific source/opportunity; add one useful observation and ask the same low-friction question."
      : "Send a concise final follow-up, make the value concrete, and close the loop without pressure.",
    priority: sequence === 1 && prospect.grade === "A" ? "High" : "Normal",
    interaction_count: ordered.filter((event) => ["OUTREACH_SENT", "FOLLOWUP_SENT"].includes(event.event_type)).length,
  };
}

export async function followupDueFor(db: Db, prospectId: number, asOf = new Date()): Promise<FollowupDue | null> {
  const prospect = (await db.query("SELECT * FROM prospects WHERE id=$1", [prospectId])).rows[0];
  const events = (await db.query("SELECT * FROM events WHERE prospect_id=$1 ORDER BY occurred_at,id", [prospectId])).rows;
  return followupDueFromState(prospect, events, asOf);
}

export async function allFollowupsDue(db: Db, asOf = new Date()): Promise<FollowupDue[]> {
  const ids = (await db.query<{ prospect_id: number }>(
    "SELECT DISTINCT prospect_id FROM events WHERE event_type='OUTREACH_SENT' ORDER BY prospect_id",
  )).rows;
  const result: FollowupDue[] = [];
  for (const row of ids) {
    const due = await followupDueFor(db, Number(row.prospect_id), asOf);
    if (due) result.push(due);
  }
  return result.sort((a, b) => Date.parse(a.due_at) - Date.parse(b.due_at) || a.prospect_id - b.prospect_id);
}
