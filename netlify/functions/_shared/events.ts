import { randomUUID } from "node:crypto";
import type { Db, Row } from "./db.js";
import { followupDueFor } from "./followups.js";

export const EVENT_STAGE: Record<string, string> = {
  DISCOVERED: "DISCOVERED", QUALIFYING_STARTED: "QUALIFYING", QUALIFIED: "QUALIFIED",
  RESEARCH_COMPLETED: "RESEARCHED", READY: "READY", OUTREACH_SENT: "CONTACTED",
  FOLLOWUP_SENT: "FOLLOW_UP", REPLY_RECEIVED: "REPLIED", SAMPLE_REQUESTED: "REPLIED",
  CALL_BOOKED: "CALL_BOOKED", CALL_COMPLETED: "CALL_BOOKED", PROPOSAL_SENT: "PROPOSAL",
  WON: "WON", LOST: "LOST", DISQUALIFIED: "DISQUALIFIED", DO_NOT_CONTACT: "DISQUALIFIED",
};
const STAGE_RANK: Record<string, number> = {
  DISCOVERED: 0, QUALIFYING: 1, QUALIFIED: 2, RESEARCHED: 3, READY: 4,
  CONTACTED: 5, FOLLOW_UP: 6, REPLIED: 7, CALL_BOOKED: 8, PROPOSAL: 9, WON: 10,
};
const TERMINAL_STAGES = new Set(["WON", "LOST", "DISQUALIFIED"]);

export function iso(value = new Date()): string {
  return value.toISOString().replace(/\.\d{3}Z$/, "+00:00");
}

export function transitionStage(current: string, target: string): string {
  if (TERMINAL_STAGES.has(current) && target !== current && target !== "DISQUALIFIED") {
    throw new Error(`Cannot move terminal prospect from ${current} to ${target}`);
  }
  if (!["LOST", "DISQUALIFIED"].includes(target) && (STAGE_RANK[target] ?? -1) < (STAGE_RANK[current] ?? -1)) return current;
  return target;
}

export function initialSendDecision(existingId: number | null, stage: string): number | null {
  if (existingId !== null) return existingId;
  if (stage !== "READY") throw new Error("Initial outreach can only be marked sent from the READY queue");
  return null;
}

async function recordEvent(
  db: Db,
  prospectId: number,
  eventType: string,
  options: { channel?: string | null; occurredAt?: Date; metadata?: Record<string, unknown>; idempotencyKey?: string | null } = {},
): Promise<number> {
  eventType = eventType.toUpperCase();
  const target = EVENT_STAGE[eventType];
  if (!target) throw new Error(`Unsupported event type: ${eventType}`);
  const prospect = (await db.query("SELECT * FROM prospects WHERE id=$1 FOR UPDATE", [prospectId])).rows[0];
  if (!prospect) throw new Error(`Prospect ${prospectId} does not exist`);
  if (prospect.do_not_contact && ["OUTREACH_SENT", "FOLLOWUP_SENT"].includes(eventType)) throw new Error("DO_NOT_CONTACT permanently suppresses outreach");
  if (eventType === "OUTREACH_SENT") {
    const existing = (await db.query<{ id: number }>("SELECT id FROM events WHERE prospect_id=$1 AND event_type='OUTREACH_SENT'", [prospectId])).rows[0];
    if (existing) return Number(existing.id);
  }
  if (options.idempotencyKey) {
    const existing = (await db.query<{ id: number }>("SELECT id FROM events WHERE idempotency_key=$1", [options.idempotencyKey])).rows[0];
    if (existing) return Number(existing.id);
  }
  const nextStage = transitionStage(String(prospect.pipeline_stage), target);
  if (nextStage !== prospect.pipeline_stage) {
    await db.query("UPDATE prospects SET pipeline_stage=$1,updated_at=$2 WHERE id=$3", [nextStage, iso(), prospectId]);
  }
  const occurredAt = iso(options.occurredAt);
  const inserted = await db.query<{ id: number }>(
    "INSERT INTO events(prospect_id,event_type,channel,occurred_at,metadata_json,idempotency_key,created_at) VALUES($1,$2,$3,$4,$5,$6,$7) RETURNING id",
    [prospectId, eventType, options.channel ?? null, occurredAt, JSON.stringify(options.metadata || {}), options.idempotencyKey ?? null, iso()],
  );
  const updates: string[] = [];
  if (eventType === "OUTREACH_SENT") updates.push("outreach_status='SENT'");
  else if (eventType === "REPLY_RECEIVED") updates.push("reply_status='RECEIVED'", "next_action='Review reply and respond manually'");
  else if (eventType === "DO_NOT_CONTACT") updates.push("do_not_contact=1", "next_action='No contact permitted'");
  else if (eventType === "DISQUALIFIED") updates.push("next_action='Archived: disqualified'");
  else if (eventType === "WON") updates.push("next_action='Won: manual client handoff'");
  if (updates.length) await db.query(`UPDATE prospects SET ${updates.join(",")},updated_at=$1 WHERE id=$2`, [iso(), prospectId]);
  return Number(inserted.rows[0].id);
}

export function analyzeReply(rawReply: string): Record<string, unknown> {
  const text = rawReply.toLocaleLowerCase();
  if (["unsubscribe", "do not contact me", "don't contact me", "stop messaging me", "remove me from your list"].some((term) => text.includes(term))) return {
    classification: "possible_do_not_contact", confidence: "Medium",
    interpretation: "The reply may contain an opt-out; a human must confirm whether it is global or channel-specific.",
    best_next_action: "Human review: if this is an unambiguous global opt-out, click Do not contact; otherwise honor the stated channel preference.",
    suggested_response: "No automatic response. Confirm the scope of the prospect’s request before taking any further action.", stop_followup: true,
  };
  if (["not now", "later", "next quarter", "next month", "circle back"].some((term) => text.includes(term))) return {
    classification: "not_now", confidence: "Medium", interpretation: "Timing, rather than fit, may be the main objection.",
    best_next_action: "Human review: acknowledge timing and ask permission for a specific future check-in.",
    suggested_response: "Understood. Would it be alright if I check back at the time you mentioned?", stop_followup: true,
  };
  if (["not interested", "no thanks", "no thank you", "not a fit", "already have"].some((term) => text.includes(term))) return {
    classification: "negative", confidence: "Medium", interpretation: "The prospect is declining or already has a solution.",
    best_next_action: "Human review: close the loop politely; do not continue the sequence.",
    suggested_response: "Thanks for letting me know. I’ll close the loop here.", stop_followup: true,
  };
  if (rawReply.includes("?")) return {
    classification: "question", confidence: "Medium", interpretation: "The prospect asked a question and may be evaluating relevance.",
    best_next_action: "Answer the question directly using verified facts, then offer one low-friction next step.",
    suggested_response: "Answer their exact question first; then ask whether the small sample would be useful.", stop_followup: true,
  };
  if (["interested", "tell me more", "send it", "sounds good", "let's talk", "book"].some((term) => text.includes(term))) return {
    classification: "positive_interest", confidence: "Medium", interpretation: "The prospect appears open to learning more.",
    best_next_action: "Human review: respond promptly and provide the promised sample or propose a short call.",
    suggested_response: "Great — I’ll send the small sample with a short note on how it could extend across the source.", stop_followup: true,
  };
  return {
    classification: "other", confidence: "Low", interpretation: "Intent is unclear from a lightweight heuristic.",
    best_next_action: "Human review required; interpret the reply before responding.",
    suggested_response: "No automatic suggestion. Respond to the prospect’s actual intent.", stop_followup: true,
  };
}

async function latestOutreachChannel(db: Db, prospectId: number): Promise<string | null> {
  const event = (await db.query<{ channel: string | null }>(
    "SELECT channel FROM events WHERE prospect_id=$1 AND event_type IN ('OUTREACH_SENT','FOLLOWUP_SENT') AND channel IS NOT NULL ORDER BY occurred_at DESC,id DESC LIMIT 1",
    [prospectId],
  )).rows[0];
  if (event) return event.channel;
  return (await db.query<{ preferred_contact_channel: string | null }>("SELECT preferred_contact_channel FROM prospects WHERE id=$1", [prospectId])).rows[0]?.preferred_contact_channel ?? null;
}

async function markSent(db: Db, prospectId: number, form: URLSearchParams): Promise<number> {
  const channel = form.get("channel") || "";
  if (!channel.trim()) throw new Error("channel is required");
  const prospect = (await db.query("SELECT * FROM prospects WHERE id=$1 FOR UPDATE", [prospectId])).rows[0];
  if (!prospect) throw new Error(`Prospect ${prospectId} does not exist`);
  const existing = (await db.query<{ id: number }>("SELECT id FROM events WHERE prospect_id=$1 AND event_type='OUTREACH_SENT'", [prospectId])).rows[0];
  const decision = initialSendDecision(existing ? Number(existing.id) : null, String(prospect.pipeline_stage));
  if (decision !== null) return decision;
  const variant = form.get("variant") || "primary";
  if (!["primary", "alternative", "edited_primary", "edited_alternative"].includes(variant)) throw new Error("Unknown outreach variant");
  const draft = (await db.query("SELECT primary_message,alternative_message FROM outreach_drafts WHERE prospect_id=$1", [prospectId])).rows[0];
  if (!draft) throw new Error("No outreach draft exists; provide message_text");
  const messageText = variant === "alternative" || variant === "edited_alternative" ? draft.alternative_message : draft.primary_message;
  if (!String(messageText || "").trim()) throw new Error("message_text is required");
  const occurredAt = new Date();
  return recordEvent(db, prospectId, "OUTREACH_SENT", {
    channel, occurredAt, idempotencyKey: `initial-outreach-${prospectId}`,
    metadata: {
      message_variant: variant, message_text: messageText, sample_used: prospect.sample_status === "READY",
      sample_type: prospect.sample_status === "READY" ? "micro-sample" : null, campaign: prospect.batch ?? null,
      notes: variant.startsWith("edited_") ? "Human designated this send as edited; message_text is the source draft and the exact sent wording was not captured." : null,
      sent_at: iso(occurredAt),
    },
  });
}

async function recordReply(db: Db, prospectId: number, form: URLSearchParams): Promise<number> {
  const rawReply = form.get("reply") || "";
  if (!rawReply.trim()) throw new Error("raw reply is required");
  const channel = form.get("channel") || await latestOutreachChannel(db, prospectId);
  const submissionId = form.get("submission_id") || randomUUID();
  const analysis = analyzeReply(rawReply);
  const eventId = await recordEvent(db, prospectId, "REPLY_RECEIVED", {
    channel, idempotencyKey: `ui-reply-${prospectId}-${submissionId}`,
    metadata: { raw_reply: rawReply, optional_user_notes: null, analysis },
  });
  await db.query("UPDATE prospects SET next_action=$1,updated_at=$2 WHERE id=$3", [analysis.best_next_action, iso(), prospectId]);
  return eventId;
}

export async function handleAction(db: Db, prospectId: number, form: URLSearchParams): Promise<number> {
  const action = form.get("action") || "";
  if (action === "sent") return markSent(db, prospectId, form);
  if (action === "followup") {
    const due = await followupDueFor(db, prospectId);
    if (!due) throw new Error("No follow-up is due or outreach is suppressed");
    return recordEvent(db, prospectId, "FOLLOWUP_SENT", {
      channel: due.channel, idempotencyKey: `followup-${prospectId}-${due.sequence}`,
      metadata: { sequence: due.sequence, message_text: form.get("message") || "", due_at: due.due_at },
    });
  }
  if (action === "reply") return recordReply(db, prospectId, form);
  const event = ({ booked: "CALL_BOOKED", proposal: "PROPOSAL_SENT", won: "WON", lost: "LOST", disqualify: "DISQUALIFIED", dnc: "DO_NOT_CONTACT" } as Record<string, string>)[action];
  if (!event) throw new Error("Unknown action");
  return recordEvent(db, prospectId, event, { idempotencyKey: `ui-${event}-${prospectId}` });
}
