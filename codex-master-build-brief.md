# CODEX MASTER BUILD BRIEF

## Project Name

**Founder Content Engine — Prospecting & Revenue OS**

## Mission

Build a practical AI-assisted prospecting, sales-intelligence, follow-up, and eventually fulfilment system whose immediate purpose is to help generate **$1,000–$2,000 in client revenue by August 31, 2026**.

This is not a portfolio project.

This is not primarily a CRM project.

This is not an experiment in making as many autonomous agents as possible.

The purpose of the system is to let AI handle roughly **80% of the repetitive preparation around selling**, while the human concentrates on the high-value 20%:

- approving prospects;
- sending outreach;
- handling conversations;
- making sales calls;
- negotiating;
- closing;
- applying creative judgment;
- approving final client work.

Revenue-producing activity has priority over software sophistication.

---

# 1. PRIMARY BUSINESS OFFER

The initial offer is:

## Founder Content Engine Pilot

**Price: $500**

A client provides one substantial source asset such as:

- podcast;
- webinar;
- YouTube video;
- interview;
- livestream;
- long talking-head video;
- recorded presentation;
- substantial voice-note or transcript.

The service transforms that material into approximately:

- 8–10 LinkedIn posts;
- 3 carousel concepts;
- 5 X posts/threads;
- 3 short-form video scripts;
- hooks and CTAs;
- a 14-day publishing calendar;
- a concise Founder Content Playbook.

The pilot should normally be positioned around delivery within approximately 72 hours.

Potential recurring offer after successful delivery:

**$750–$1,000/month**

Do not allow the prospecting system to repeatedly redesign this offer unless performance data demonstrates a compelling reason.

---

# 2. FOUNDER CONTENT PLAYBOOK

The pilot should include a concise strategic playbook.

Do not turn this into an unnecessary 40-page strategy report.

It should capture useful reusable context such as:

- audience;
- positioning;
- expertise;
- major content themes;
- 3–5 content pillars;
- communication style;
- tone and voice;
- recurring opinions or beliefs;
- stories worth revisiting;
- preferred content formats;
- hook patterns;
- CTA patterns;
- authority-building themes;
- conversion-oriented themes;
- content-to-format mapping;
- 14-day content direction.

If an existing **Playbook Skill** is available in the Codex environment, inspect and use it where appropriate.

If no suitable Playbook Skill exists, do not build it during the first revenue-critical implementation unless required. Reserve the dedicated playbook-generation skill for fulfilment Phase 3.

---

# 3. INITIAL ICP

Initial market:

## AI / Automation Experts

Prioritize:

- AI consultants;
- AI implementation consultants;
- AI automation agency founders;
- AI educators with commercial offers;
- B2B AI experts;
- founder-led AI service companies;
- selected AI SaaS founders with personal brands.

The system should prefer people who:

- sell a clear commercial product or service;
- appear capable of reasonably purchasing a $500 service;
- use expertise/content as part of customer acquisition;
- already produce substantial ideas;
- possess long-form source content;
- are recently active;
- are reachable;
- are failing to fully repurpose or distribute existing expertise.

The ideal prospect has valuable ideas already being created but under-distributed.

---

# 4. NEGATIVE ICP

Actively reject prospects such as:

- generic motivational accounts;
- meme accounts;
- hobby creators;
- students without a substantial commercial offer;
- inactive founders;
- accounts that have been dormant for months;
- companies without an identifiable expert/founder;
- creators whose core business is already professional content repurposing;
- businesses already executing sophisticated multi-channel content repurposing extremely well;
- accounts with no usable long-form source material;
- enormous celebrities unlikely to be accessible;
- tiny hobby accounts with no commercial intent;
- people whose business model has no obvious reason to invest $500 in this service;
- prospects for whom no convincing content opportunity can be established.

A core philosophy is:

> The qualification system's job is not simply to find leads. Its job is to aggressively reject bad leads.

---

# 5. CENTRAL QUALIFICATION QUESTION

Every qualified prospect must pass this test:

> Why should this specific person reasonably care about the Founder Content Engine?

Every final prospect record must contain:

**They are a fit because: [specific evidence-backed reason].**

If the system cannot complete this statement convincingly, reject or downgrade the prospect.

---

# 6. PROJECT ARCHITECTURE

Use a simple repository structure similar to:

```text
founder-content-engine/
│
├── AGENTS.md
├── README.md
├── pyproject.toml
│
├── config/
│   ├── offer.yaml
│   ├── icp.yaml
│   ├── scoring.yaml
│   ├── guardrails.yaml
│   ├── outreach.yaml
│   └── followup.yaml
│
├── data/
│   ├── prospects.db
│   ├── exports/
│   └── fixtures/
│
├── prospects/
│   └── <prospect-slug>/
│       ├── profile.json
│       ├── evidence.md
│       ├── opportunity.md
│       ├── sample.md
│       └── outreach.md
│
├── skills/
│   ├── prospect-discovery/
│   ├── prospect-qualification/
│   ├── deep-research/
│   ├── opportunity-analysis/
│   ├── prospect-scoring/
│   ├── sample-creator/
│   ├── outreach-drafter/
│   ├── reply-intelligence/
│   ├── call-prep/
│   ├── proposal-builder/
│   ├── founder-content-playbook/
│   └── content-fulfilment/
│
├── scripts/
│   ├── deduplicate.py
│   ├── score.py
│   ├── build_queue.py
│   ├── followups.py
│   ├── analytics.py
│   └── export_pipeline.py
│
├── app/
│   └── sales_console/
│
├── tests/
│
└── reports/
    ├── daily/
    └── weekly/
```

Modify structure where technically justified, but keep it understandable and minimal.

---

# 7. AGENTS.MD — CORE OPERATING PRINCIPLE

Create a project-level `AGENTS.md`.

Include this principle prominently:

> This system exists to generate revenue before August 31, 2026. Prefer work that directly improves qualified prospect discovery, prospect quality, conversations, follow-ups, calls, proposals, closing, or paid client fulfilment. Avoid architecture, interfaces, integrations, abstractions, or automation that do not materially improve one of those outcomes.

Additional rules:

- evidence before claims;
- quality before lead volume;
- no fabricated information;
- no invented pricing;
- no invented quotations;
- public or explicitly authorized information only;
- no automated social-media cold-message sending;
- human approval before external communication;
- do not bypass access restrictions;
- use the cheapest/reliable structured mechanism before computer use;
- preserve source URLs supporting prospect claims;
- uncertain claims must be marked with confidence;
- prefer deleting weak prospects instead of padding lists;
- no unnecessary UI work;
- no premature scaling;
- no automated outreach until explicitly authorized by the user and platform-compliant.

---

# 8. EXISTING SKILLS — IMPORTANT

Before implementing duplicate capabilities, inspect the skills already installed and available in the Codex environment.

The user specifically reports having:

## Agent Reach Skill

Search for an existing skill named or related to:

- Agent Reach;
- agent-reach;
- prospect research;
- lead research;
- outreach research.

If found:

1. Read its `SKILL.md`.
2. Understand what it does.
3. Reuse it where appropriate.
4. Do not duplicate its capabilities unnecessarily.
5. Wrap or orchestrate it if this project needs additional structure.
6. Preserve useful functionality rather than rewriting working tools.

Likely use cases include:

- finding people;
- discovering companies;
- public prospect research;
- contact-route discovery;
- account research;
- prospect enrichment.

Do not assume the skill exists based only on this brief. Verify it.

---

# 9. EXISTING CAROUSEL SKILL

The user also reports having an existing **Carousel Skill**.

Inspect installed skills for it.

If available, use it during:

- high-quality A-lead micro-samples;
- paid-client carousel production;
- Founder Content Engine fulfilment.

The prospecting system should provide the Carousel Skill with:

- original source;
- extracted idea;
- target audience;
- prospect/client positioning;
- content objective;
- relevant style guidance;
- desired CTA.

Do not generate an entire carousel for every prospect.

Use it selectively.

---

# 10. SKILL STRATEGY

Prefer modular reusable Skills instead of giant prompts.

Conceptual Skills:

```text
$discover-prospects
$qualify-prospect
$deep-research
$analyse-opportunity
$score-prospect
$create-micro-sample
$draft-outreach
$analyse-reply
$prepare-call
$build-proposal
$build-founder-playbook
$fulfil-content-engine
```

Some of these may wrap existing installed skills.

Skills should have focused responsibilities and clear input/output contracts.

Do not create multiple skills where one small deterministic Python function is more appropriate.

For example:

Deduplication should mostly be deterministic code.

Scoring arithmetic should mostly be deterministic code.

Follow-up-date calculations should be deterministic code.

Research interpretation is agentic.

Opportunity analysis is agentic.

Outreach writing is agentic.

---

# 11. MAIN ORCHESTRATOR

Use one primary orchestration workflow conceptually called:

## Prospecting Director

Its responsibility is to:

1. initiate discovery;
2. prevent duplicates;
3. route candidates to qualification;
4. reject weak candidates;
5. route strong candidates to research;
6. score prospects;
7. create opportunity analysis;
8. determine A/B/C status;
9. decide whether a micro-sample is warranted;
10. prepare outreach;
11. place the prospect in the correct human review queue.

Do not create an unnecessarily complex bespoke multi-agent framework if Codex Skills and subagents already solve the requirement.

---

# 12. SUBAGENTS

Use subagents when the task is naturally parallel.

Example:

Thirty prospects require independent qualification.

The orchestrator may delegate bounded batches or individual prospects to research subagents and consolidate results.

Subagents must:

- receive narrowly scoped instructions;
- return structured evidence;
- avoid modifying unrelated project state;
- clearly distinguish verified facts from inference.

Do not spawn agents merely to make the architecture appear advanced.

---

# 13. TOOL HIERARCHY

Prefer:

```text
Deterministic local code
        ↓
Structured search/data tools
        ↓
Normal web retrieval
        ↓
Browser interaction
        ↓
Full Computer Use
```

Use full Computer Use only where rendered-interface interaction genuinely adds value.

Do not force graphical browser automation where structured retrieval is faster and more reliable.

---

# 14. PROSPECT DISCOVERY

Discovery is intentionally shallow.

Its job is to find candidates, not deeply analyze everyone.

Potential discovery routes include:

- search engines;
- YouTube;
- podcasts;
- podcast guest pages;
- business websites;
- founder websites;
- industry directories;
- newsletters;
- event/webinar guest pages;
- other public sources accessible through installed research skills.

Particularly value discovery paths that naturally reveal long-form source content.

YouTube and podcasts are therefore valuable.

---

# 15. DISCOVERY RECORD

Minimum discovery output:

```text
Name
Company
Role
Primary niche
Website
Discovery source
Discovery URL
LinkedIn URL
YouTube URL
Other public social URLs
Possible offer
Potential source content URL
Reason discovered
Date discovered
```

Discovery should not yet produce elaborate reports.

---

# 16. DEDUPLICATION

Implement deterministic duplicate detection.

Possible keys:

- normalized website/domain;
- canonical LinkedIn URL;
- canonical YouTube URL;
- email when available;
- normalized person + company;
- known social handles.

Do fuzzy matching carefully.

Do not silently merge uncertain matches.

Log suspected duplicate decisions.

---

# 17. QUALIFICATION SCORING

Total score:

**100 points**

## Commercial Fit — 25

Clear commercial product/service: 0–10

Founder/expert important to acquisition: 0–5

Evidence of active commercial business: 0–5

Reasonable economic ability to purchase $500 service: 0–5

Do not invent revenue.

---

## Content Opportunity — 30

Long-form source material: 0–10

Recent activity: 0–5

Clear repurposing gap: 0–10

Distribution inconsistency: 0–5

Someone already executing excellent repurposing should score poorly on the gap dimension.

---

## Source Quality — 15

Source contains strong ideas: 0–5

Prospect communicates expertise: 0–5

Enough substance for meaningful repurposing: 0–5

---

## Reachability — 15

Assess legitimate public contact routes.

Examples:

- email;
- website form;
- LinkedIn;
- X;
- Instagram;
- booking/contact route.

Score access quality, not the number of platforms.

---

## Timing — 15

Useful signals:

- recent podcast;
- recent YouTube upload;
- webinar;
- new offer;
- product launch;
- recent interview;
- newly active posting;
- relevant company announcement.

Timing should help create an authentic reason for outreach.

---

# 18. GRADING

## A Lead

80–100.

Deep research.

High personalization.

Eligible for micro-sample.

Human outreach priority.

## B Lead

65–79.

Good prospect.

Personalized outreach.

No sample by default.

## C Lead

Below 65.

Reject/archive unless there is an exceptional reason.

Do not maintain bloated active lists of low-quality prospects.

---

# 19. EVIDENCE MODEL

Every material research claim requires evidence.

Example:

```text
Claim:
Prospect produces regular long-form video but underuses LinkedIn.

Evidence:
Source URL:
Date:
Observed behavior:
Relevant pages/posts:
Confidence:
High / Medium / Low

Interpretation:
...
```

Separate:

**Observed fact**

from

**Inference**

from

**Recommendation**

Never state inference as fact.

---

# 20. PRICE HANDLING

Do not invent prospect offer pricing.

Use:

```text
Pricing: Publicly verified at $X
```

only when evidence exists.

Otherwise use language such as:

```text
Pricing: Not publicly verified.
Commercial signal: Appears to sell premium B2B consulting.
Confidence: Medium.
```

---

# 21. DEEP RESEARCH

Only strong candidates receive deeper work.

Research:

- person;
- company;
- offer;
- audience;
- buyer;
- positioning;
- business model;
- content channels;
- themes;
- voice;
- recent activity;
- testimonials/case studies where relevant;
- strongest source content;
- visible content distribution patterns;
- potential repurposing gap.

Do not research irrelevant personal details.

---

# 22. OPPORTUNITY ANALYSIS

Answer:

> What commercially meaningful content opportunity exists here?

Weak:

> They need more content.

Strong:

> Prospect published several substantial AI implementation videos this month, but recent LinkedIn activity primarily promotes the video itself rather than turning individual lessons into standalone authority content.

Produce:

```text
Best source
Why this source
Content gap
Specific missed opportunity
Potential outputs
Best sales angle
Confidence
Supporting evidence
```

---

# 23. MICRO-SAMPLE SYSTEM

Only create samples for approximately the strongest **3–5 daily A leads** unless instructed otherwise.

Default micro-sample:

- one excellent LinkedIn post;
- one carousel concept.

Do not produce an entire free content package.

All content must derive from something the prospect genuinely communicated.

Store:

```text
Source URL
Source title
Date
Relevant section/timestamp if available
Core idea
Transformation rationale
Generated sample
```

Never fabricate direct quotations.

Paraphrases must remain paraphrases.

---

# 24. CAROUSEL MICRO-SAMPLES

When a prospect qualifies for a carousel sample:

Use the installed Carousel Skill if available.

The default deliverable during prospecting should be a **carousel concept**, not necessarily a fully designed 10-slide final artifact.

Suggested output:

```text
Carousel Hook
Core promise
Slide structure
Narrative progression
Key insight
CTA
Why this concept fits the prospect
```

Only create full carousel assets where strategically warranted.

---

# 25. OUTREACH DRAFTER

Generate:

```text
Primary outreach
Alternative outreach
Why this angle was chosen
Recommended channel
Evidence/source referenced
Sample available?
Desired next action
```

Avoid generic openings such as:

> I love what you're doing.

Prefer authentic evidence-backed context.

Example structure:

1. Specific source/context.
2. Specific insight noticed.
3. Specific distribution opportunity.
4. Short explanation of transformation.
5. Low-friction CTA.

Do not auto-send.

---

# 26. HUMAN APPROVAL BOUNDARY

The system prepares outreach.

The human sends it.

Especially on:

- LinkedIn;
- Instagram;
- X;
- other social platforms.

Do not build bot-like automated cold-DM sending into V1.

The system may open, prepare, copy, or queue information where appropriate, but an external message requires explicit human action unless the user later authorizes a compliant integration.

---

# 27. SALES FEEDBACK LOOP

This is a critical subsystem.

The system cannot improve if it does not know what happened after outreach.

Implement an **event-based sales feedback model**.

Events should include:

```text
DISCOVERED
QUALIFIED
READY
OUTREACH_SENT
REPLY_RECEIVED
FOLLOWUP_SENT
SAMPLE_REQUESTED
CALL_BOOKED
CALL_COMPLETED
PROPOSAL_SENT
WON
LOST
DISQUALIFIED
```

---

# 28. OUTREACH EVENT

When the human sends outreach, record:

```text
prospect_id
channel
sent_at
message_variant
message_text
sample_used
sample_type
campaign/batch
notes
```

This should take only a few seconds for the user.

---

# 29. REPLY EVENT

When a prospect replies, record:

```text
prospect_id
channel
received_at
raw_reply
optional_user_notes
```

Then automatically invoke Reply Intelligence.

Reply Intelligence should classify:

```text
positive_interest
neutral
question
objection
not_now
already_has_solution
not_fit
negative
unsubscribe/do_not_contact
other
```

Then recommend:

```text
Interpretation
Best next action
Suggested reply
Reasoning summary
Should follow-up sequence stop?
Should call be proposed?
Should sample be offered?
```

External replies still require human approval before sending.

---

# 30. NO-RESPONSE HANDLING

The human should **not** need to manually enter “no response.”

If `OUTREACH_SENT` exists and no `REPLY_RECEIVED` exists, the deterministic follow-up engine should determine whether the prospect is due.

Default cadence:

Day 0 — initial outreach

Day 3 — first follow-up

Day 7 — final useful follow-up

Then stop unless manually reopened.

Make cadence configurable in `followup.yaml`.

The system must never recommend a follow-up if:

- a reply has been received;
- the prospect opted out;
- the prospect was marked lost/disqualified;
- a call is booked;
- user marked `DO_NOT_CONTACT`.

---

# 31. V1 SALES CONSOLE

Create a tiny practical local Sales Console.

This is NOT permission to build an elaborate SaaS dashboard.

The console should optimize one thing:

**making feedback effortless.**

Use a minimal implementation.

A simple Streamlit app is acceptable if it remains lightweight.

Suggested views:

## Today's Prospect Queue

Show:

- name;
- company;
- score;
- grade;
- why fit;
- source content;
- outreach;
- sample status;
- contact routes.

Actions:

`Mark Sent`

`Skip`

`Disqualify`

---

## Prospect Detail

Show:

- research;
- evidence;
- opportunity;
- sample;
- outreach;
- history;
- next action.

Actions:

`Sent`

`Reply received`

`Call booked`

`Proposal sent`

`Won`

`Lost`

`Do not contact`

---

## Reply Input

Provide a field:

> Paste their reply here.

Submitting should:

1. create `REPLY_RECEIVED`;
2. stop pending automated follow-up logic;
3. run reply analysis;
4. display suggested response;
5. set recommended next action.

---

## Follow-Ups Due

Show:

- prospect;
- original message;
- days since contact;
- previous interactions;
- suggested follow-up;
- priority.

Human still sends.

---

# 32. OPTIONAL COMMAND-LINE FEEDBACK

Also expose simple CLI commands where practical.

Examples conceptually:

```text
prospect sent <id> --channel linkedin
prospect reply <id>
prospect booked <id>
prospect won <id> --value 500
prospect lost <id> --reason budget
```

Exact syntax may differ.

The GUI and CLI should use the same underlying database/event functions.

---

# 33. PROSPECT DATABASE

Use SQLite for V1 unless a compelling technical reason exists otherwise.

Core prospect fields:

```text
id
first_name
last_name
company
title
niche

website
linkedin_url
x_url
instagram_url
youtube_url

offer
target_customer
commercial_evidence

source_content_url
source_content_title
source_content_date
source_content_type

content_gap
opportunity
personalization_angle

commercial_score
content_score
source_score
reachability_score
timing_score
total_score
grade
confidence

email
preferred_contact_channel

sample_status
outreach_status
reply_status

pipeline_stage

created_at
updated_at
```

Use normalized related tables where appropriate rather than forcing everything into one table.

---

# 34. EVENT TABLE

Create a chronological event table.

Example fields:

```text
id
prospect_id
event_type
channel
occurred_at
metadata_json
created_at
```

The event log should be the durable record of what actually happened.

Pipeline state may be derived or updated based on events.

---

# 35. PIPELINE

Use clear lifecycle states:

```text
DISCOVERED
QUALIFYING
QUALIFIED
RESEARCHED
READY
CONTACTED
FOLLOW_UP
REPLIED
CALL_BOOKED
PROPOSAL
WON
LOST
DISQUALIFIED
```

Avoid ambiguous state combinations.

---

# 36. DAILY QUEUE

Produce a daily report such as:

```text
TODAY

A LEADS — SEND FIRST

1. Jane Doe — 91
2. John Smith — 89
3. Sarah Ray — 86

B LEADS

...

FOLLOW-UPS DUE

...

ACTIVE REPLIES

...

CALLS / PROPOSALS

...
```

For every A lead include:

```text
WHY THEM

WHAT THEY SELL

SOURCE CONTENT

CONTENT GAP

WHY NOW

BEST ANGLE

SAMPLE

CONTACT OPTIONS

OUTREACH

EVIDENCE

NEXT ACTION
```

---

# 37. DAILY TARGETS

Initial discovery aim:

30–40 candidates/day.

Qualification output:

approximately 15–25 potentially relevant prospects.

Final contact-ready list:

approximately 15–20 strong prospects/day.

Strong A leads:

approximately 3–5/day.

These are targets, not quotas.

Never lower standards to artificially hit the number.

Eight excellent prospects are better than twenty weak ones.

---

# 38. REPLY INTELLIGENCE

This belongs to Phase 2 but design the database so it can be added cleanly.

When a reply is provided, analyze:

- intent;
- interest;
- question;
- objection;
- fit;
- urgency;
- likely next step.

Produce:

```text
What the reply means
What not to do
Recommended objective
Suggested response
Alternative response
Whether to offer sample
Whether to ask for call
Whether to stop outreach
```

---

# 39. CALL INTELLIGENCE

Before sales calls eventually produce:

```text
Who they are
Company
Offer
Customer
Business model
Recent activity
Content opportunity
Important context

Likely pain points

Questions to ask

Things not to assume

Recommended package

Recommended price

Likely objections

Possible responses

Upsell path
```

Do not fabricate facts.

---

# 40. PROPOSAL SYSTEM

After the user provides call notes/transcript:

Extract:

- problem;
- desired outcome;
- scope;
- deliverables;
- timeline;
- price;
- relevant terms;
- next step.

Prepare a proposal for human review.

Do not automatically send.

---

# 41. FULFILMENT SYSTEM

Phase 3.

Once a client pays:

```text
SOURCE MATERIAL
      ↓
TRANSCRIPT
      ↓
IDEA EXTRACTION
      ↓
CONTENT THEMES
      ↓
FOUNDER CONTENT PLAYBOOK
      ↓
CONTENT SELECTION
      ↓
LINKEDIN POSTS
      ↓
X CONTENT
      ↓
CAROUSEL CONCEPTS
      ↓
SHORT-FORM VIDEO SCRIPTS
      ↓
14-DAY CALENDAR
      ↓
QUALITY CONTROL
      ↓
HUMAN REVIEW
      ↓
DELIVERY
```

Use installed specialist skills such as Carousel where appropriate.

---

# 42. LEARNING LOOP

Build analytics from actual outreach events.

Every few days evaluate:

- qualified leads by niche;
- positive replies by niche;
- positive replies by score band;
- positive replies by outreach variant;
- response by contact channel;
- sample vs no-sample;
- call booking rate;
- close rate;
- objection categories;
- revenue by segment.

The system should then produce **recommendations**, not silently rewrite the ICP.

Example:

```text
Observation:
AI agency founders scored 80+ are replying at 18%, while AI educators are replying at 4%.

Hypothesis:
Commercial urgency may be higher among agency founders.

Recommendation:
Increase the next discovery batch's agency-founder weighting from 40% to 60%.

User approval required:
Yes
```

The system must not make major strategy changes autonomously.

---

# 43. KPI MODEL

Track at minimum:

## Prospecting

Candidates discovered

Qualified

A leads

B leads

Rejected

## Outreach

Messages sent

Follow-ups sent

Samples used

## Responses

Positive replies

Neutral replies

Negative replies

No response

## Conversion

Samples requested

Calls booked

Calls completed

Proposals

Wins

Losses

## Rates

Positive reply rate

Call booking rate

Proposal rate

Close rate

## Revenue

Pipeline value

Closed revenue

Cash received

Average deal value

---

# 44. REVENUE GOALS

Store campaign goals in configuration:

```text
Campaign end:
2026-08-31

Floor:
$500

Primary target:
$1,000

Strong result:
$1,500

Stretch:
$2,000

Pilot price:
$500
```

The dashboard/report should show progress.

---

# 45. EXECUTION PHASES

## Phase 1 — Revenue-Critical MVP

BUILD NOW:

1. repository;
2. `AGENTS.md`;
3. configuration files;
4. installed-skill discovery;
5. offer definition;
6. ICP definition;
7. SQLite database;
8. event model;
9. deduplication;
10. discovery skill/workflow;
11. qualification workflow;
12. research workflow;
13. opportunity analysis;
14. deterministic scoring engine;
15. evidence storage;
16. prospect grading;
17. outreach generation;
18. micro-sample generation;
19. daily queue/report;
20. follow-up engine;
21. minimal Sales Console;
22. automated tests.

STOP.

Test on real prospects.

Do not continue building because future phases appear interesting.

---

# 46. PHASE 2 — SALES ACCELERATION

Only after V1 produces genuinely useful prospects:

- reply intelligence;
- richer follow-up recommendations;
- sales-call preparation;
- proposal builder;
- conversion analytics;
- campaign optimization.

---

# 47. PHASE 3 — FULFILMENT

Build when there is a serious buyer or paying customer:

- intake;
- transcript processing;
- idea extraction;
- Founder Content Playbook;
- LinkedIn content;
- X content;
- Carousel Skill integration;
- video scripts;
- calendar;
- QC;
- final delivery workflow.

---

# 48. PHASE 4 — CONVENIENCE

Only after revenue-critical workflows prove useful:

- richer dashboard;
- integrations;
- advanced scheduled workflows;
- additional visualizations;
- more automation;
- extra niches;
- sophisticated CRM functionality.

Do not build Phase 4 during initial implementation.

---

# 49. AUTOMATION STRATEGY

Do not schedule autonomous daily discovery until manual runs are stable.

Workflow:

```text
Build
↓
Manual test
↓
Inspect errors
↓
Improve
↓
Run again
↓
Validate prospect quality
↓
Only then consider scheduling
```

A scheduled workflow should output work for review.

It should not automatically send social outreach.

---

# 50. V1 TEST DATA

Run the system against approximately 20 real candidate prospects during validation.

Manually inspect each output.

Evaluate:

- Is this actually the ICP?
- Is there a commercial reason to buy?
- Is the source content real?
- Is the content gap real?
- Is the opportunity useful?
- Are claims supported?
- Did scoring make sense?
- Would the user genuinely contact this person?
- Is outreach specific rather than generic?
- Did duplicate detection work?
- Did the system avoid invented information?

Document failures.

Fix the workflow.

Run again.

---

# 51. V1 ACCEPTANCE CRITERIA

The MVP is not finished because code runs.

It is finished when a command/workflow can produce a prospect like:

```text
Jane Doe — 91/100 — A

Role:
Founder, XYZ AI

Offer:
AI implementation consulting.

Why qualified:
Clear commercial consulting offer, recent activity,
substantial long-form content, and visible under-distribution.

Best source:
42-minute video published August 11.

Content opportunity:
Several practical ideas exist in the video while recent
social distribution primarily promotes the original video
rather than repackaging individual insights.

Why she is a fit:
She regularly creates substantive expertise that could
be transformed into standalone authority content.

Recommended channel:
...

Micro-sample:
Ready.

Outreach:
...

Evidence:
...

Confidence:
High.

Next action:
Human review and send.
```

And the user says:

> Yes. I would actually contact this person.

That is the quality standard.

---

# 52. FOLLOW-UP ACCEPTANCE TEST

Given:

```text
August 14:
OUTREACH_SENT
```

and no reply:

On August 17:

```text
FOLLOWUP_DUE
```

should appear.

If the user logs:

```text
REPLY_RECEIVED
```

before August 17:

The follow-up must disappear.

If the user logs:

```text
DO_NOT_CONTACT
```

the system must never recommend further outreach.

---

# 53. FEEDBACK ACCEPTANCE TEST

The Sales Console should let the user:

1. open a prospect;
2. click `Mark Sent`;
3. choose channel;
4. store timestamp/message;
5. later paste a reply;
6. automatically generate reply analysis;
7. update pipeline;
8. remove inappropriate follow-ups;
9. generate a recommended next action.

This workflow should require minimal typing.

---

# 54. PERFORMANCE PRINCIPLE

Optimize for:

**human minutes required per qualified conversation.**

Do not optimize merely for:

**number of leads scraped.**

The machine succeeds when the user spends less time:

- finding;
- checking;
- researching;
- organizing;
- remembering follow-ups;

and more time:

- communicating;
- selling;
- closing.

---

# 55. IMPORTANT BUILD DISCIPLINE

Before implementing anything significant, ask:

> Does this materially improve our ability to find qualified prospects, contact them intelligently, manage conversations, close them, or fulfil paid work before August 31?

If not:

defer it.

Do not spend campaign time polishing infrastructure.

---

# 56. IMPLEMENTATION INSTRUCTIONS FOR CODEX

Begin by:

1. inspecting the current project/environment;
2. inventorying available installed Skills;
3. identifying the Agent Reach Skill;
4. identifying the Carousel Skill;
5. identifying any useful Playbook/research/outreach Skills;
6. reading their instructions before duplicating functionality;
7. creating a concise implementation plan;
8. creating the repository structure;
9. implementing only Phase 1;
10. adding automated tests as each deterministic component is added;
11. validating the database/event model;
12. validating the scoring rules;
13. validating feedback/follow-up behavior;
14. running a small end-to-end fixture/test;
15. presenting what is ready for the first real prospect test.

Use subagents for independent bounded tasks where useful.

Avoid unnecessary sequential research if parallel investigation is appropriate.

Do not build Phase 2, 3, or 4 without being asked.

---

# 57. FIRST MILESTONE

The first milestone is:

## Prospecting MVP Ready for 20-Prospect Real-World Test

Required:

- database operational;
- duplicate prevention operational;
- installed skills inspected;
- discovery functioning;
- qualification functioning;
- evidence captured;
- opportunity analysis functioning;
- scoring functioning;
- A/B/C grading functioning;
- micro-sample generation functioning;
- outreach generation functioning;
- Sales Console functioning;
- manual feedback events functioning;
- Day 3/Day 7 follow-up calculation functioning;
- daily report functioning;
- tests passing.

When this milestone is achieved:

STOP.

Present the system for human inspection.

Do not autonomously expand scope.

---

# 58. FINAL OPERATING PRINCIPLE

AI prepares.

AI researches.

AI filters.

AI analyzes.

AI drafts.

AI remembers.

AI organizes.

AI measures.

AI recommends.

**The human approves, communicates, builds relationships, exercises judgment, and closes.**

The system is successful when the human feels like a small, highly organized sales team rather than a single person manually prospecting.