# 20-real-prospect validation checklist

Do this only after the controlled fixture and automated tests pass. The objective is quality calibration, not volume.

## Prepare the batch

1. Create a JSON array of 20 packets using `data/fixtures/a_lead.json` as the field contract.
2. Use current public sources. Preserve the exact URLs, publication dates, and timestamps/sections that support important claims.
3. Keep discovery shallow until a candidate clears the negative ICP.
4. Give every retained candidate at least one sourced fact, a separate inference, a specific opportunity, and a convincing `They are a fit because` statement.
5. Do not fill unknown revenue, pricing, size, contacts, or quotations. State “not publicly verified” where appropriate.
6. Reserve samples for the strongest A leads, with no more than five in the batch.

Import into a dedicated validation database so the fixture and real work remain separate:

```powershell
$env:PYTHONPATH = 'src'
python prospect.py --db data/validation-20.db init
python prospect.py --db data/validation-20.db discover data/real-prospects-20.json
python prospect.py --db data/validation-20.db report
python prospect.py --db data/validation-20.db serve --port 8765
```

## Manual QA for every retained lead

Answer yes or no:

- Is this person genuinely in the initial AI/automation ICP?
- Is there a clear commercial offer or credible commercial signal?
- Is the source content real, substantive, recent enough, and accessible?
- Is the claimed distribution gap actually visible?
- Is every material fact tied to a public source?
- Are inferences and recommendations labelled rather than presented as facts?
- Does the opportunity explain a commercially useful transformation?
- Does the score match the evidence rather than optimism?
- Is outreach specific to something the prospect communicated?
- Is the contact route legitimate and public?
- Would I genuinely want to contact this person after reading the report?

Any “no” should cause correction, downgrade, or rejection. Record recurring failures before changing criteria. Do not silently rewrite the ICP or schedule automated discovery.

## Sales feedback check

For manually approved sends, use the console or `prospect sent`. Confirm the lead leaves the send queue. On a test copy of the database, verify Day 3 and Day 7 follow-ups, then log a reply and confirm it disappears. Mark one test record `DO_NOT_CONTACT` and confirm it remains permanently suppressed.

The Phase 1 system passes real-world validation only when the user would genuinely contact the retained leads—not when it merely imports 20 rows.

