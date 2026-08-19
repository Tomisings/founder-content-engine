import assert from "node:assert/strict";
import { afterEach, describe, it } from "node:test";
import handler, { authenticated, csrfToken, safeEmailHref, safeHref, validCsrf } from "../functions/console.js";
import { analyzeReply, EVENT_STAGE, initialSendDecision, transitionStage } from "../functions/_shared/events.js";
import { followupDueFromState } from "../functions/_shared/followups.js";

const DAY_ZERO = new Date("2026-08-14T12:00:00Z");
const prospect = { id: 1, first_name: "Jane", last_name: "Doe", company: "Fixture", grade: "A", pipeline_stage: "CONTACTED", do_not_contact: 0 };
const sent = { id: 1, event_type: "OUTREACH_SENT", channel: "linkedin", occurred_at: DAY_ZERO.toISOString(), metadata_json: JSON.stringify({ message_text: "Hello" }) };
const at = (hours: number) => new Date(DAY_ZERO.getTime() + hours * 3_600_000);

describe("follow-up parity", () => {
  it("makes follow-up 1 due at exactly 72 hours", () => {
    assert.equal(followupDueFromState(prospect, [sent], at(72 - 1 / 3600)), null);
    const due = followupDueFromState(prospect, [sent], at(72));
    assert.equal(due?.sequence, 1);
    assert.equal(due?.days_since_contact, 3);
  });

  it("anchors follow-up 2 to Day 0 at exactly 168 hours", () => {
    const first = { id: 2, event_type: "FOLLOWUP_SENT", channel: "linkedin", occurred_at: at(72).toISOString(), metadata_json: "{}" };
    assert.equal(followupDueFromState(prospect, [sent, first], at(168 - 1 / 3600)), null);
    assert.equal(followupDueFromState(prospect, [sent, first], at(168))?.sequence, 2);
  });

  for (const eventType of ["REPLY_RECEIVED", "CALL_BOOKED", "PROPOSAL_SENT", "WON", "LOST", "DO_NOT_CONTACT", "DISQUALIFIED"]) {
    it(`${eventType} suppresses follow-up`, () => {
      const stop = { id: 2, event_type: eventType, occurred_at: at(24).toISOString(), metadata_json: "{}" };
      assert.equal(followupDueFromState(prospect, [sent, stop], at(240)), null);
    });
  }

  it("stops after two sent follow-ups", () => {
    const events = [
      sent,
      { id: 2, event_type: "FOLLOWUP_SENT", occurred_at: at(72).toISOString(), metadata_json: "{}" },
      { id: 3, event_type: "FOLLOWUP_SENT", occurred_at: at(168).toISOString(), metadata_json: "{}" },
    ];
    assert.equal(followupDueFromState(prospect, events, at(720)), null);
  });
});

describe("event and pipeline parity", () => {
  it("maps Sales Console events to the Python pipeline stages", () => {
    const expected = {
      OUTREACH_SENT: "CONTACTED", FOLLOWUP_SENT: "FOLLOW_UP", REPLY_RECEIVED: "REPLIED",
      CALL_BOOKED: "CALL_BOOKED", PROPOSAL_SENT: "PROPOSAL", WON: "WON", LOST: "LOST",
      DISQUALIFIED: "DISQUALIFIED", DO_NOT_CONTACT: "DISQUALIFIED",
    };
    for (const [event, stage] of Object.entries(expected)) assert.equal(EVENT_STAGE[event], stage);
  });

  it("does not regress a non-terminal pipeline stage", () => {
    assert.equal(transitionStage("REPLIED", "FOLLOW_UP"), "REPLIED");
  });

  it("allows LOST and DISQUALIFIED terminal transitions", () => {
    assert.equal(transitionStage("REPLIED", "LOST"), "LOST");
    assert.equal(transitionStage("WON", "DISQUALIFIED"), "DISQUALIFIED");
  });

  it("rejects regression from a terminal stage", () => {
    assert.throws(() => transitionStage("LOST", "REPLIED"), /Cannot move terminal prospect/);
  });

  it("returns the existing initial-send event and rejects a new send outside READY", () => {
    assert.equal(initialSendDecision(47, "CONTACTED"), 47);
    assert.throws(() => initialSendDecision(null, "CONTACTED"), /READY queue/);
    assert.equal(initialSendDecision(null, "READY"), null);
  });

  it("keeps the transparent Python reply classification", () => {
    assert.equal(analyzeReply("Thanks, tell me more.").classification, "positive_interest");
    assert.equal(analyzeReply("Please do not contact me again.").classification, "possible_do_not_contact");
  });
});

describe("authentication and CSRF", () => {
  const original = { ...process.env };
  afterEach(() => {
    for (const key of ["CONSOLE_USERNAME", "CONSOLE_PASSWORD", "CSRF_SECRET", "DATABASE_URL"]) {
      if (original[key] === undefined) delete process.env[key]; else process.env[key] = original[key];
    }
  });

  it("uses constant-time credential and CSRF comparisons", () => {
    const header = `Basic ${Buffer.from("operator:correct horse battery staple").toString("base64")}`;
    assert.equal(authenticated(header, "operator", "correct horse battery staple"), true);
    assert.equal(authenticated(header, "operator", "wrong"), false);
    const token = csrfToken("test-only-secret");
    assert.equal(validCsrf(token, token), true);
    assert.equal(validCsrf("wrong", token), false);
  });

  it("returns 401 before loading any CRM data", async () => {
    process.env.CONSOLE_USERNAME = "operator"; process.env.CONSOLE_PASSWORD = "secret"; process.env.CSRF_SECRET = "csrf";
    const response = await handler(new Request("https://example.net/"), {} as never);
    assert.equal(response.status, 401);
    assert.equal((await response.text()).includes("Jane Doe"), false);
    assert.equal(response.headers.get("cache-control"), "no-store");
  });

  it("rejects a write with an invalid CSRF token before opening the database", async () => {
    process.env.CONSOLE_USERNAME = "operator"; process.env.CONSOLE_PASSWORD = "secret"; process.env.CSRF_SECRET = "csrf";
    const auth = `Basic ${Buffer.from("operator:secret").toString("base64")}`;
    const response = await handler(new Request("https://example.net/prospects/1/action", {
      method: "POST", headers: { authorization: auth, "content-type": "application/x-www-form-urlencoded" }, body: "action=dnc&csrf_token=wrong",
    }), {} as never);
    assert.equal(response.status, 400);
    assert.match(await response.text(), /Invalid or missing form security token/);
  });

  it("keeps unsafe contact URLs out of rendered links", () => {
    assert.equal(safeHref("javascript:alert(1)"), "#");
    assert.equal(safeEmailHref("person@example.com\r\nBcc:x@example.com"), "#");
    assert.equal(safeEmailHref("person@example.com"), "mailto:person@example.com");
  });
});
