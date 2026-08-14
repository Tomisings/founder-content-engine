# Founder Content Engine operating rules

> This system exists to generate revenue before August 31, 2026. Prefer work that directly improves qualified prospect discovery, prospect quality, conversations, follow-ups, calls, proposals, closing, or paid client fulfilment. Avoid architecture, interfaces, integrations, abstractions, or automation that do not materially improve one of those outcomes.

## Phase boundary

- Build and operate Phase 1 only until the 20-prospect test has been reviewed.
- The human approves and sends every external message.
- Do not add automatic cold-DM sending, fulfilment automation, advanced dashboards, or new ICPs without explicit approval.

## Research and data rules

- Evidence before claims; preserve public source URLs and relevant dates/locations.
- Label every claim as fact, inference, or recommendation and give it High, Medium, or Low confidence.
- Never invent revenue, pricing, quotations, customer counts, business size, or contact details.
- Use public or explicitly authorized information only. Do not bypass access controls or platform restrictions.
- Prefer rejecting or downgrading weak prospects to padding a list.
- An active prospect needs a specific, evidence-backed `They are a fit because` statement.

## Engineering rules

- Keep deterministic work deterministic: scoring, grading, deduplication, state changes, and follow-up dates belong in tested code.
- Keep qualitative work evidence-first and import it through the documented research contract.
- SQLite events are the durable sales history. Do not delete or rewrite events to make state look cleaner.
- `DO_NOT_CONTACT` is permanent unless a human deliberately changes the database outside normal workflows.
- Prefer simple code and visible errors over hidden recovery or unnecessary abstractions.

