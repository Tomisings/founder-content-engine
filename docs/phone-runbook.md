# Phone operating runbook

## Sales Console

Production URL: <https://founder-content-engine.onrender.com/>

The console prepares and records work; it never sends messages for you.

1. Open the production URL in Chrome or Safari. A free-tier cold start can take about a minute.
2. Authenticate with the console username and password from your password manager.
3. Start at **Today's queue**: work A leads first, then B leads; follow-ups, replies, and calls/proposals are separate.
4. Open a prospect to review score, fit, source, opportunity, evidence, prepared outreach, sample, routes, and history.
5. Tap **Copy outreach - primary**, or **Copy outreach - alternative** when appropriate.
6. Open the recommended contact route: LinkedIn, email, contact page, or website.
7. Review, personalize, and manually send the message in that destination.
8. Return to the prospect, choose the actual channel and draft variant (primary, alternative, or edited), then tap **Mark sent now**.
9. When a reply arrives, select its channel, paste the exact reply, and tap **Log reply**. This records `REPLY_RECEIVED` and suppresses pending follow-ups; it never replies externally.
10. Check **Follow-Ups Due** before new outreach. Verify the inbox first, then send and record any follow-up manually.
11. After real activity, record **Call booked**, **Proposal sent**, **Won**, **Lost**, or **Do not contact** as appropriate.

## Codex Cloud while the laptop is off

```text
Phone
-> ChatGPT / Codex
-> Codex Cloud
-> private founder-content-engine repository
```

1. Open ChatGPT on Android or iOS and open Codex.
2. Select the private `founder-content-engine` repository and its configured Cloud environment.
3. Start work in the hosted environment; Windows and Remote Control are not required.
4. Review Codex output and proposed changes before merging.

Useful instructions:

- `Review today's prospecting work and tell me the highest-priority next actions.`
- `Research another batch of prospects using the existing ICP and evidence contract. Do not contact anyone.`
- `Review the Founder Content Engine project and prepare today's sales report.`

Codex Cloud is for repository, research, tests, and reports. Do not add the live production `DATABASE_URL` to Codex Cloud. Never put database credentials, console passwords, or real CRM exports in prompts, files, commits, or reports.

## If something looks wrong

- Wait through a cold start, then try <https://founder-content-engine.onrender.com/health>.
- If health is unavailable, use Codex Cloud to inspect deployment status without exposing secrets.
- If authentication fails, correct the Render secret; never put it in Git.
- If CRM integrity is in doubt, stop writes. Do not delete or rewrite sales events; use Neon recovery or a verified backup process.

Email synchronization, automated social outreach, Agent Reach, and direct Codex Cloud production-database access remain out of scope.
