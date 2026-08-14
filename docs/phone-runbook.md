# Phone operating runbook

## Codex Cloud

1. Open ChatGPT on Android/iOS and open Codex.
2. Select the private `founder-content-engine` GitHub repository and its configured Cloud environment.
3. Start a cloud task such as: “Research the next evidence-first prospect batch using `workflows/prospecting-director.md`; do not send outreach.”
4. Review the returned evidence and diff before importing or merging it.

Codex Cloud checks out the private repository into a hosted container and runs `scripts/codex_cloud_setup.sh`. The Windows laptop and Codex Remote Control are not part of this workflow.

## Sales Console

1. Open the Render HTTPS URL in Chrome/Safari.
2. Enter the console username/password from your password manager.
3. The first page is **Today's queue**. A and B leads, follow-ups, active replies, and calls/proposals remain separate.
4. Open a prospect to review score, fit, source, opportunity, evidence, outreach, sample, and history.
5. Tap **Copy outreach — primary** or **Copy outreach — alternative**.
6. Tap **Open LinkedIn**, **Compose email**, **Open contact page**, or **Open website**. Review and send manually in that destination.
7. Return to the console, select the channel and the variant actually used (including an edited designation), then tap **Mark sent**. The console records the current time, prospect, channel, stored draft reference, sample status, and campaign automatically.
8. When a response arrives, open the prospect, choose the channel, paste the exact reply, and tap **Log reply**. This records `REPLY_RECEIVED` and suppresses pending follow-ups; it never replies externally.
9. Return to **Today's queue** to see due follow-ups and active conversations.

## Deployment problem

- A first request after inactivity may take roughly a minute on the free Render web tier.
- If `/health` is unavailable after waiting, open Codex Cloud from ChatGPT and ask it to inspect the latest Render deploy/build status for the private repository. Do not expose passwords or `DATABASE_URL` in the prompt.
- If authentication fails, reset the console environment variable in Render; never put the password in Git.
- If database integrity is in doubt, stop writes and use Render Recovery/PITR or a verified logical export. Do not delete or rewrite sales events.

Email synchronization and Gmail-assisted reply import remain future opportunities. Social replies are manually logged in this phase.
