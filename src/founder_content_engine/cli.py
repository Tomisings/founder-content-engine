from __future__ import annotations

import argparse
import json
import os
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from .console import serve
from .db import DEFAULT_DB, connect, database_target, initialize
from .followups import mark_followup_sent, mark_sent, record_reply
from .reporting import daily_queue, render_daily_report, write_daily_report
from .service import get_prospect, import_packets, list_evidence, list_events, record_event


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(prog="prospect", description="Founder Content Engine prospecting MVP")
    root.add_argument("--db", default=None, help="Database URL/path (defaults to DATABASE_URL, then data/prospects.db)")
    commands = root.add_subparsers(dest="command", required=True)
    commands.add_parser("init")
    ingest = commands.add_parser("discover", help="Import one or more evidence-first prospect packets")
    ingest.add_argument("input")
    commands.add_parser("queue")
    report = commands.add_parser("report")
    report.add_argument("--stdout", action="store_true")
    detail = commands.add_parser("detail")
    detail.add_argument("id", type=int)
    sent = commands.add_parser("sent")
    sent.add_argument("id", type=int); sent.add_argument("--channel", required=True); sent.add_argument("--variant", choices=("primary", "alternative"), default="primary")
    followup = commands.add_parser("followup")
    followup.add_argument("id", type=int); followup.add_argument("--message", required=True); followup.add_argument("--channel")
    reply = commands.add_parser("reply")
    reply.add_argument("id", type=int); reply.add_argument("--text"); reply.add_argument("--channel"); reply.add_argument("--notes")
    for name in ("booked", "proposal", "won", "lost", "disqualify", "dnc"):
        event = commands.add_parser(name); event.add_argument("id", type=int)
        if name == "won": event.add_argument("--value", type=float)
        if name in {"lost", "disqualify"}: event.add_argument("--reason")
    web = commands.add_parser("serve")
    web.add_argument("--host", default="127.0.0.1"); web.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8765")))
    return root


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    args.db = database_target(args.db)
    initialize(args.db)
    if args.command == "init":
        print(f"Initialized {Path(args.db).resolve()}")
        return 0
    if args.command == "serve":
        serve(args.db, args.host, args.port)
        return 0
    with closing(connect(args.db)) as connection:
        with connection:
            if args.command == "discover":
                results = import_packets(connection, args.input)
                for prospect_id, outcome in results:
                    print(f"{prospect_id}\t{outcome}")
            elif args.command == "queue":
                print(json.dumps(daily_queue(connection), indent=2, default=str))
            elif args.command == "report":
                if args.stdout:
                    print(render_daily_report(connection), end="")
                else:
                    print(write_daily_report(connection).resolve())
            elif args.command == "detail":
                payload = get_prospect(connection, args.id)
                payload["evidence"] = list_evidence(connection, args.id)
                payload["events"] = list_events(connection, args.id)
                print(json.dumps(payload, indent=2, default=str))
            elif args.command == "sent":
                p = get_prospect(connection, args.id)
                event_id = mark_sent(connection, args.id, channel=args.channel, variant=args.variant, sample_used=p["sample_status"] == "READY", sample_type="micro-sample" if p["sample_status"] == "READY" else None, campaign=p.get("batch"))
                print(event_id)
            elif args.command == "followup":
                print(mark_followup_sent(connection, args.id, message_text=args.message, channel=args.channel))
            elif args.command == "reply":
                raw_reply = args.text if args.text is not None else input("Paste reply: ")
                print(record_reply(connection, args.id, raw_reply=raw_reply, channel=args.channel, notes=args.notes))
            else:
                event_map = {"booked": "CALL_BOOKED", "proposal": "PROPOSAL_SENT", "won": "WON", "lost": "LOST", "disqualify": "DISQUALIFIED", "dnc": "DO_NOT_CONTACT"}
                metadata = {}
                if getattr(args, "value", None) is not None: metadata["value_usd"] = args.value
                if getattr(args, "reason", None): metadata["reason"] = args.reason
                print(record_event(connection, args.id, event_map[args.command], occurred_at=datetime.now(timezone.utc), metadata=metadata, idempotency_key=f"cli-{event_map[args.command]}-{args.id}"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
