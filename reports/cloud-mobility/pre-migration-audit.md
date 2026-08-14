# Cloud Mobility pre-migration audit — 2026-08-14

## Source preserved

- Live Phase 1 source: `data/validation-20.db` (excluded from Git)
- Offline recovery copy: `backups/validation-20-pre-cloud-2026-08-14.db` (excluded from Git)
- Current source SHA-256 after the three confirmed sends: `f0e2dd05904227e61b2b1f81a7f251e502f761434b463c991777dd129d0ea471`
- Both databases passed SQLite `integrity_check`.
- The backup is a logical SQLite backup, so its binary hash differs while row counts and event boundaries match.

| Table | Rows |
|---|---:|
| prospects | 20 |
| evidence | 60 |
| contact_routes | 31 |
| outreach_drafts | 20 |
| samples | 5 |
| events | 83 |
| duplicate_log | 20 |

Event time range: `2026-08-14T02:08:42+00:00` to `2026-08-14T08:39:00+00:00`.

## Outreach confirmation gate

The three outreach candidates named by the operator each have exactly one confirmed `OUTREACH_SENT` event and are now `CONTACTED`. Edited sends with uncertain exact wording are explicitly recorded as edited/manual without asserting fabricated message text. A post-write recovery copy exists at `backups/validation-20-post-confirmed-sends-2026-08-14.db`; it is excluded from Git and passed SQLite `integrity_check` with 83 events.

## Files intentionally kept out of Git

These contain operational prospect or sales data, not software source:

- `data/validation-20.db`
- `data/prospects.db`
- `data/real-prospects-20.json`
- `reports/validation/2026-08-14-real-world-validation.md`
- `backups/`

No `.env`, credential, token, private-key, cookie, or browser-session file was found by the filename and content-pattern audit. This audit records paths and counts only; it does not copy prospect content or credentials into Git.
