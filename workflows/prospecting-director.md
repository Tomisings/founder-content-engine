# Prospecting Director — Phase 1 runbook

This workflow connects qualitative public research to the deterministic MVP. It is deliberately an operator/Codex workflow, not an autonomous scraping or sending service.

## 1. Discover shallowly

Use the cheapest reliable public route: Agent Reach if it becomes installed, otherwise structured web search, direct public pages, then browser interaction only when necessary. Favor AI/automation experts whose discovery result already exposes a commercial offer and long-form content.

Capture only the `prospect` block shown in `data/fixtures/a_lead.json`. Importing the same exact LinkedIn, YouTube, email, or person+company identity is rejected and logged. A shared company website with a different person is flagged for review, not silently merged.

## 2. Reject before deep research

Apply the negative ICP first. Do not spend research time on inactive accounts, hobbyists, content-repurposing providers, inaccessible celebrities, prospects with no commercial reason to buy, or prospects with no useful source asset.

## 3. Research retained candidates

For every material claim, add an `evidence` item:

- `fact`: directly observed; a public `source_url` is mandatory.
- `inference`: a conclusion supported by stated observations.
- `recommendation`: what the Founder Content Engine should do next.

Record source title/date and a timestamp, section, page, or observed behavior when available. Use `High`, `Medium`, or `Low` confidence. Unavailable sources and unverified claims must remain explicit; never convert them into facts.

## 4. Analyze and score

Complete the specific fit statement, source, content gap, opportunity, personalized angle, and timing reason. Score each category within its configured maximum. Arithmetic and A/B/C grading are performed by code. C leads are archived automatically.

## 5. Draft only evidence-based outreach

Create primary and alternative messages that cite the source or observed behavior, name the opportunity, and end with a low-friction CTA. The system never sends them.

Only A leads may receive micro-samples, capped at five per batch. The default is one attributed LinkedIn post plus one structured carousel concept. Full designed carousels are exceptional manual work.

## 6. Import and review

```powershell
python prospect.py init
python prospect.py discover data/fixtures/a_lead.json
python prospect.py queue
python prospect.py serve
```

The contact-ready gate requires A/B grade, sourced factual evidence, a real contact route, source content, a content gap, an opportunity, a fit reason, and an outreach draft. Human review remains mandatory.

