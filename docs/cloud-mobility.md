# Cloud Mobility runbook

This is a deployment change for the Phase 1 Prospecting OS. It does not add Phase 2 features or automatic outreach.

## Target architecture

```text
Phone browser -> HTTPS + console login -> Render Sales Console -> Render PostgreSQL
Phone ChatGPT/Codex -> Codex Cloud -> private GitHub repository -> Render PostgreSQL
```

The repository remains the software source of truth. PostgreSQL is the operational CRM source of truth. SQLite remains available for tests and offline recovery only; production database files and real prospect packets are ignored by Git.

## Hosting choice and cost gate

`render.yaml` declares one free Python web service and the smallest persistent Render PostgreSQL compute plan (`basic-256mb`). The web service may cold-start after inactivity; the CRM data remains in paid PostgreSQL. Do not choose Render's expiring free PostgreSQL tier for production. Review Render's current database compute and storage price before creating the Blueprint.

No cloud resource is provisioned until the operator approves the provider/account and any displayed recurring charge.

## Private GitHub repository

Before the first push, review `reports/cloud-mobility/pre-migration-audit.md` and run:

```bash
git check-ignore -v data/validation-20.db data/prospects.db data/real-prospects-20.json reports/validation/2026-08-14-real-world-validation.md
git ls-files
```

Create the remote as **Private**. Never add a real `.env`; `.env.example` contains names only.

## Codex Cloud environment

Use Python 3.11 or newer. The package includes its deterministic configuration files; `FCE_CONFIG_DIR` is available only when an operator deliberately needs an alternate configuration directory.

In Codex Cloud, connect the private GitHub repository and set the setup script to:

```bash
bash scripts/codex_cloud_setup.sh
```

The script installs the project and runs the Phase 1 tests. Normal commands then work without Windows:

```bash
prospect discover path/to/researched-packets.json
prospect queue
prospect report --stdout
prospect detail 1
```

For commands that must operate on production, add the external, TLS-required PostgreSQL `DATABASE_URL` to the trusted private Codex Cloud environment. This value grants CRM access: do not place it in a prompt, file, commit, report, or log. Restrict Codex Cloud internet access to the database hostname and research sites needed for the task.

Required production variables are `DATABASE_URL`, `CONSOLE_USERNAME`, `CONSOLE_PASSWORD`, and `CSRF_SECRET`. `PORT` is supplied by Render. A real value must never be stored in Git.

## Render deployment

1. In Render, create a Blueprint from the private GitHub repository.
2. Review the web/database plans before applying it.
3. Enter a non-identifying console username and a unique password when prompted. Render generates `CSRF_SECRET`.
4. Confirm the web service health check reaches `/health` and the root URL returns `401` without credentials.
5. Run the one-time migration from a trusted environment:

```bash
python scripts/migrate_sqlite_to_postgres.py --source data/validation-20.db
```

The migration refuses a non-empty destination, preserves primary keys and every row, resets sequences, and compares canonical row digests before committing.

## Verification protocol

- Setup succeeds in a fresh Linux/Codex Cloud environment.
- All Phase 1 tests pass.
- Unauthenticated `/` returns `401`; valid credentials show the queue.
- Counts and migration digests match the pre-migration source.
- Restart/redeploy the web service and confirm the same counts and event history.
- Use a disposable verification database/deployment for a Mark Sent and Log Reply test, restart it, and confirm both events persist. Destroy the disposable database afterward. Do not delete or rewrite events in the production CRM because its event history is append-only.
- From an external Android/iOS browser, verify queue, detail, Copy outreach, Mark Sent, Log Reply, follow-ups, booked, proposal, won, lost, and DNC.

## Phone access

See the concise [phone operating runbook](phone-runbook.md).

### Sales Console

Open the Render HTTPS service URL in Chrome/Safari, enter the console credentials, and save the page to the home screen if desired. The human still reviews and sends every external message; the console only records the result.

### Codex Cloud

Open ChatGPT on Android/iOS, open Codex, select the private GitHub repository/environment, and start a cloud task. Cloud tasks run in hosted containers, so the Windows laptop can remain powered off. Do not use Remote Control for this workflow.

## Backups

Keep the existing ignored offline SQLite backups until the PostgreSQL migration and restore verification are complete. Paid Render PostgreSQL provides continuous point-in-time recovery; on a Hobby workspace the recovery window is three days. Render on-demand logical exports are retained for seven days unless downloaded to private storage. Create an export before migrations or material deployment changes, download any backup needed beyond seven days into encrypted private storage, and test a restore periodically. Never commit a database export.

Agent Reach was investigated and deliberately not installed; see [the security assessment](agent-reach-assessment.md). Gmail synchronization remains deferred.
