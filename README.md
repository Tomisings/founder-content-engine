# Founder Content Engine — Prospecting & Revenue OS

Phase 1 is an evidence-first prospecting and sales-feedback MVP. It prepares qualified outreach and remembers what happened; it never sends external messages. It can use local SQLite or hosted PostgreSQL.

## What is included

- SQLite prospect, evidence, contact route, outreach, sample, duplicate-audit, and event records.
- Strict 100-point scoring and A/B/C grading.
- Exact duplicate rejection plus cautious shared-domain review flags.
- A contact-ready quality gate and daily A/B queue.
- Human-recorded outreach, replies, calls, proposals, wins, losses, disqualification, and `DO_NOT_CONTACT`.
- Deterministic Day 3 and Day 7 follow-ups, stopped by reply/opt-out/disqualification/loss/call/proposal/win.
- A minimal local Sales Console and matching CLI.
- Markdown daily reports and an end-to-end fixture.

PostgreSQL/cloud operation uses the small dependency set declared in `pyproject.toml`.

## Start

From this directory:

```powershell
$env:PYTHONPATH = 'src'
python prospect.py init
python prospect.py discover data/fixtures/a_lead.json
python prospect.py serve
```

Open [http://127.0.0.1:8765](http://127.0.0.1:8765). The default database is `data/prospects.db`.

## Research and discovery

Follow [workflows/prospecting-director.md](workflows/prospecting-director.md). Copy the fixture packet and replace every fixture value with verified public research. A file may contain one packet or a JSON array of packets:

```powershell
python prospect.py discover data/my-20-prospects.json
```

Agent Reach was not installed in the inspected environment. The packet is the integration boundary: if Agent Reach becomes available later, its verified output can use this same format without changing the database or console.

## Daily operation

```powershell
python prospect.py queue
python prospect.py report
python prospect.py sent 1 --channel linkedin
python prospect.py reply 1 --text "Their reply"
python prospect.py booked 1
python prospect.py proposal 1
python prospect.py won 1 --value 500
python prospect.py lost 1 --reason "Not a priority"
python prospect.py disqualify 1 --reason "No longer fits"
python prospect.py dnc 1
```

`report` writes `reports/daily/YYYY-MM-DD.md`; add `--stdout` to print it. Use `--db path/to/test.db` before the command to select another database.

The Sales Console provides the same actions with less typing. Paste replies there or through the CLI. Phase 1 stores replies, stops follow-ups, and shows a transparent keyword-based intent summary with a suggested next action. It is a low-confidence aid, not an autonomous response writer; advanced reply intelligence remains deferred.

## Cloud Mobility

The minimal phone-operated deployment and its safety/verification gates are documented in [docs/cloud-mobility.md](docs/cloud-mobility.md). Production CRM data belongs in hosted PostgreSQL through `DATABASE_URL`; SQLite files and real prospect research packets must never be committed to Git.

## Follow-up behavior

The initial `OUTREACH_SENT` timestamp is Day 0. If no stop event exists, follow-up 1 becomes due after 72 hours and follow-up 2 after 168 hours. Both remain anchored to Day 0. Only the earliest unsent touch appears. After two sent follow-ups, the sequence stops.

No follow-up is shown after `REPLY_RECEIVED`, `DO_NOT_CONTACT`, `DISQUALIFIED`, `LOST`, `CALL_BOOKED`, `PROPOSAL_SENT`, or `WON`. The user never logs “no response.”

## Tests

```powershell
$env:PYTHONPATH = 'src'
python -m unittest discover -s tests -v
```

The real-world gate is a manually reviewed batch of 20 evidence packets. Use [reports/20-prospect-test-checklist.md](reports/20-prospect-test-checklist.md). Do not schedule discovery or expand the product until those records are judged genuinely contact-worthy.
