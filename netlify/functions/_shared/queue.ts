import type { Db, Row } from "./db.js";
import { allFollowupsDue } from "./followups.js";

async function prospectSummary(db: Db, prospectId: number): Promise<Row> {
  const row = (await db.query(
    `SELECT p.*,o.primary_message,o.alternative_message,o.recommended_channel,o.angle_reason,
     o.source_referenced,o.desired_next_action,CASE WHEN s.id IS NULL THEN 0 ELSE 1 END AS has_sample,
     s.carousel_concept,s.linkedin_post FROM prospects p
     LEFT JOIN outreach_drafts o ON o.prospect_id=p.id LEFT JOIN samples s ON s.prospect_id=p.id WHERE p.id=$1`,
    [prospectId],
  )).rows[0];
  if (!row) throw new Error(`Prospect ${prospectId} not found`);
  row.evidence = (await db.query("SELECT * FROM evidence WHERE prospect_id=$1 ORDER BY id", [prospectId])).rows;
  row.contact_routes = (await db.query("SELECT * FROM contact_routes WHERE prospect_id=$1 ORDER BY is_primary DESC,id", [prospectId])).rows;
  return row;
}

export async function loadQueue(db: Db, asOf = new Date()): Promise<Record<string, Row[]>> {
  const readyIds = (await db.query<{ id: number }>(
    `SELECT p.id FROM prospects p JOIN outreach_drafts o ON o.prospect_id=p.id
     WHERE p.pipeline_stage='READY' AND p.do_not_contact=0 AND p.grade IN ('A','B')
     ORDER BY CASE p.grade WHEN 'A' THEN 0 ELSE 1 END,p.total_score DESC,p.id`,
  )).rows;
  const ready: Row[] = [];
  for (const row of readyIds) ready.push(await prospectSummary(db, Number(row.id)));
  const activeIds = (await db.query<{ id: number }>("SELECT id FROM prospects WHERE pipeline_stage='REPLIED' AND do_not_contact=0 ORDER BY updated_at DESC,id")).rows;
  const callsIds = (await db.query<{ id: number }>("SELECT id FROM prospects WHERE pipeline_stage IN ('CALL_BOOKED','PROPOSAL') ORDER BY updated_at DESC,id")).rows;
  const active: Row[] = [];
  const calls: Row[] = [];
  for (const row of activeIds) active.push(await prospectSummary(db, Number(row.id)));
  for (const row of callsIds) calls.push(await prospectSummary(db, Number(row.id)));
  return {
    a_leads: ready.filter((row) => row.grade === "A"),
    b_leads: ready.filter((row) => row.grade === "B"),
    followups_due: await allFollowupsDue(db, asOf),
    active_replies: active,
    calls_proposals: calls,
  };
}

export async function loadProspect(db: Db, prospectId: number): Promise<Row> {
  const prospect = (await db.query("SELECT * FROM prospects WHERE id=$1", [prospectId])).rows[0];
  if (!prospect) throw new Error(`Prospect ${prospectId} does not exist`);
  prospect.evidence = (await db.query("SELECT * FROM evidence WHERE prospect_id=$1 ORDER BY id", [prospectId])).rows;
  prospect.events = (await db.query("SELECT * FROM events WHERE prospect_id=$1 ORDER BY occurred_at,id", [prospectId])).rows.map((event) => ({
    ...event,
    metadata: typeof event.metadata_json === "string" ? JSON.parse(event.metadata_json || "{}") : (event.metadata_json || {}),
  }));
  prospect.draft = (await db.query("SELECT * FROM outreach_drafts WHERE prospect_id=$1", [prospectId])).rows[0] || null;
  prospect.sample = (await db.query("SELECT * FROM samples WHERE prospect_id=$1", [prospectId])).rows[0] || null;
  prospect.contact_routes = (await db.query("SELECT * FROM contact_routes WHERE prospect_id=$1 ORDER BY is_primary DESC,id", [prospectId])).rows;
  return prospect;
}
