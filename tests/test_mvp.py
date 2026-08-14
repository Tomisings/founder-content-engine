from __future__ import annotations

import io
import base64
import json
import os
import sqlite3
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from founder_content_engine.console import application, handle_action, render_detail, safe_email_href, safe_href
from founder_content_engine.db import POSTGRES_SCHEMA, PostgresConnection, connect, initialize
from founder_content_engine.dedup import normalize_domain, normalize_url, person_company_key
from founder_content_engine.followups import analyze_reply, followup_due_for, mark_followup_sent, mark_sent, record_reply
from founder_content_engine.reporting import daily_queue, render_daily_report
from founder_content_engine.scoring import calculate, grade
from founder_content_engine.service import (
    add_evidence,
    discover_prospect,
    get_prospect,
    import_packet,
    list_events,
    record_event,
    save_sample,
)


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = json.loads((ROOT / "data/fixtures/a_lead.json").read_text(encoding="utf-8"))
DAY_ZERO = datetime(2026, 8, 14, 12, 0, tzinfo=timezone.utc)


class ScoringTests(unittest.TestCase):
    def test_arithmetic_and_boundaries(self):
        maximum = calculate({"commercial": 25, "content": 30, "source": 15, "reachability": 15, "timing": 15})
        self.assertEqual((maximum.total, maximum.grade), (100, "A"))
        self.assertEqual(grade(64), "C")
        self.assertEqual(grade(65), "B")
        self.assertEqual(grade(79), "B")
        self.assertEqual(grade(80), "A")

    def test_invalid_scores_are_rejected_not_clamped(self):
        for values in (
            {"commercial": 26, "content": 0, "source": 0, "reachability": 0, "timing": 0},
            {"commercial": -1, "content": 0, "source": 0, "reachability": 0, "timing": 0},
            {"commercial": 1.5, "content": 0, "source": 0, "reachability": 0, "timing": 0},
        ):
            with self.assertRaises(ValueError):
                calculate(values)


class NormalizationTests(unittest.TestCase):
    def test_console_contact_links_reject_unsafe_schemes_and_email_headers(self):
        self.assertEqual(safe_href("javascript:alert(1)"), "#")
        self.assertEqual(safe_href("https://example.com/contact"), "https://example.com/contact")
        self.assertEqual(safe_email_href("person@example.com\r\nBcc:attacker@example.com"), "#")
        self.assertEqual(safe_email_href("person@example.com"), "mailto:person@example.com")

    def test_url_and_identity_normalization(self):
        self.assertEqual(normalize_url("HTTPS://WWW.LinkedIn.com/in/Jane/?utm_source=x#bio"), "linkedin.com/in/jane")
        self.assertEqual(normalize_domain("http://www.Example.com:80/a?b=1"), "example.com")
        self.assertEqual(person_company_key(" Jäne ", "Dóe", "Fixture-AI, Inc."), "jane doe|fixture ai inc")


class DatabaseCompatibilityTests(unittest.TestCase):
    def test_postgres_schema_and_parameter_translation_are_cloud_safe(self):
        self.assertNotIn("AUTOINCREMENT", POSTGRES_SCHEMA)
        self.assertNotIn("PRAGMA", POSTGRES_SCHEMA)
        self.assertNotIn("CREATE TRIGGER", POSTGRES_SCHEMA)

        class Raw:
            def __init__(self):
                self.call = None

            def execute(self, sql, params):
                self.call = (sql, params)
                return self

        raw = Raw()
        connection = PostgresConnection(raw)
        connection.execute("INSERT OR IGNORE INTO contact_routes(value) VALUES(?)", ("public",))
        self.assertEqual(
            raw.call,
            ("INSERT INTO contact_routes(value) VALUES(%s) ON CONFLICT DO NOTHING", ("public",)),
        )


class MvpIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp.name) / "prospects.db"
        initialize(self.db_path)
        self.connection = connect(self.db_path)

    def tearDown(self):
        self.connection.close()
        self.temp.cleanup()

    def import_ready(self) -> int:
        with self.connection:
            prospect_id, outcome = import_packet(self.connection, json.loads(json.dumps(FIXTURE)))
        self.assertEqual(outcome, "created")
        return prospect_id

    def test_fixture_runs_discovery_to_ready_and_duplicate_is_prevented(self):
        prospect_id = self.import_ready()
        prospect = get_prospect(self.connection, prospect_id)
        self.assertEqual((prospect["total_score"], prospect["grade"], prospect["pipeline_stage"]), (91, "A", "READY"))
        self.assertIn("They are a fit because", prospect["fit_reason"])
        self.assertEqual(len(daily_queue(self.connection)["a_leads"]), 1)

        duplicate = json.loads(json.dumps(FIXTURE["prospect"]))
        duplicate["linkedin_url"] = "https://linkedin.com/in/jane-doe-fixture/?utm_source=test"
        with self.connection:
            existing_id, outcome = discover_prospect(self.connection, duplicate)
        self.assertEqual((existing_id, outcome), (prospect_id, "duplicate"))
        self.assertEqual(self.connection.execute("SELECT COUNT(*) FROM prospects").fetchone()[0], 1)
        self.assertEqual(self.connection.execute("SELECT outcome FROM duplicate_log").fetchone()[0], "REJECTED_EXACT")

    def test_same_domain_different_founder_is_flagged_not_merged(self):
        self.import_ready()
        candidate = {"first_name": "John", "last_name": "Smith", "company": "Fixture AI", "website": "https://fixture-ai.example.com/team/john"}
        with self.connection:
            second_id, outcome = discover_prospect(self.connection, candidate)
        self.assertEqual(outcome, "suspected")
        self.assertEqual(get_prospect(self.connection, second_id)["duplicate_review_required"], 1)
        self.assertEqual(self.connection.execute("SELECT COUNT(*) FROM prospects").fetchone()[0], 2)

    def test_fact_requires_url_and_b_lead_cannot_get_sample(self):
        with self.connection:
            prospect_id, _ = discover_prospect(self.connection, {"first_name": "No", "last_name": "Evidence"})
            with self.assertRaises(ValueError):
                add_evidence(self.connection, prospect_id, {"claim_type": "fact", "claim": "Unsupported", "confidence": "High"})
            self.connection.execute("UPDATE prospects SET grade='B',total_score=70 WHERE id=?", (prospect_id,))
            with self.assertRaises(ValueError):
                save_sample(self.connection, prospect_id, FIXTURE["sample"])

    def test_outreach_event_and_day_three_day_seven_followups(self):
        prospect_id = self.import_ready()
        with self.connection:
            event_id = mark_sent(
                self.connection, prospect_id, channel="linkedin", occurred_at=DAY_ZERO,
                sample_used=True, sample_type="micro-sample", campaign="fixture-2026-08-14",
            )
        self.assertGreater(event_id, 0)
        self.assertEqual(get_prospect(self.connection, prospect_id)["pipeline_stage"], "CONTACTED")
        self.assertEqual(daily_queue(self.connection)["a_leads"], [])
        sent = [e for e in list_events(self.connection, prospect_id) if e["event_type"] == "OUTREACH_SENT"][0]
        self.assertEqual(sent["metadata"]["campaign"], "fixture-2026-08-14")
        self.assertTrue(sent["metadata"]["sample_used"])

        self.assertIsNone(followup_due_for(self.connection, prospect_id, as_of=DAY_ZERO + timedelta(days=3) - timedelta(seconds=1)))
        first = followup_due_for(self.connection, prospect_id, as_of=DAY_ZERO + timedelta(days=3))
        self.assertEqual(first.sequence, 1)
        with self.connection:
            mark_followup_sent(self.connection, prospect_id, message_text="Fixture follow-up one", occurred_at=DAY_ZERO + timedelta(days=3))
        self.assertIsNone(followup_due_for(self.connection, prospect_id, as_of=DAY_ZERO + timedelta(days=7) - timedelta(seconds=1)))
        second = followup_due_for(self.connection, prospect_id, as_of=DAY_ZERO + timedelta(days=7))
        self.assertEqual(second.sequence, 2)
        with self.connection:
            mark_followup_sent(self.connection, prospect_id, message_text="Fixture final follow-up", occurred_at=DAY_ZERO + timedelta(days=7))
        self.assertIsNone(followup_due_for(self.connection, prospect_id, as_of=DAY_ZERO + timedelta(days=30)))

    def test_reply_and_do_not_contact_suppress_followup(self):
        prospect_id = self.import_ready()
        with self.connection:
            mark_sent(self.connection, prospect_id, channel="linkedin", occurred_at=DAY_ZERO)
            first_reply_id = record_reply(self.connection, prospect_id, raw_reply="Thanks, tell me more.", channel="linkedin", occurred_at=DAY_ZERO + timedelta(days=1), idempotency_key="reply-form-1")
            repeated_id = record_reply(self.connection, prospect_id, raw_reply="Thanks, tell me more.", channel="linkedin", occurred_at=DAY_ZERO + timedelta(days=1), idempotency_key="reply-form-1")
            later_id = record_reply(self.connection, prospect_id, raw_reply="Thanks, tell me more.", channel="linkedin", occurred_at=DAY_ZERO + timedelta(days=2), idempotency_key="reply-form-2")
        self.assertEqual(first_reply_id, repeated_id)
        self.assertNotEqual(first_reply_id, later_id)
        self.assertEqual(get_prospect(self.connection, prospect_id)["pipeline_stage"], "REPLIED")
        self.assertEqual(analyze_reply("Thanks, tell me more.")["classification"], "positive_interest")
        self.assertIn("respond promptly", get_prospect(self.connection, prospect_id)["next_action"])
        self.assertIsNone(followup_due_for(self.connection, prospect_id, as_of=DAY_ZERO + timedelta(days=10)))

        other = json.loads(json.dumps(FIXTURE))
        other["prospect"].update({"first_name": "Janet", "linkedin_url": "https://linkedin.com/in/janet-fixture", "website": "https://janet.example.com"})
        with self.connection:
            other_id, _ = import_packet(self.connection, other)
            mark_sent(self.connection, other_id, channel="linkedin", occurred_at=DAY_ZERO)
            record_event(self.connection, other_id, "DO_NOT_CONTACT", occurred_at=DAY_ZERO + timedelta(hours=1), idempotency_key=f"dnc-{other_id}")
        self.assertEqual(get_prospect(self.connection, other_id)["do_not_contact"], 1)
        self.assertIsNone(followup_due_for(self.connection, other_id, as_of=DAY_ZERO + timedelta(days=100)))
        with self.assertRaises(ValueError):
            record_event(self.connection, other_id, "FOLLOWUP_SENT")

    def test_persistence_report_and_console_render(self):
        prospect_id = self.import_ready()
        report = render_daily_report(self.connection, as_of=DAY_ZERO)
        for expected in ("A Leads — Send First", "Jane Doe", "Why them", "Evidence", "Follow-Ups Due"):
            self.assertIn(expected, report)
        self.connection.close()
        self.connection = connect(self.db_path)
        self.assertEqual(get_prospect(self.connection, prospect_id)["pipeline_stage"], "READY")

        app = application(self.db_path)
        captured = {}
        def start_response(status, headers):
            captured["status"] = status
        environ = {
            "REQUEST_METHOD": "GET", "PATH_INFO": "/", "QUERY_STRING": "",
            "wsgi.input": io.BytesIO(b""), "CONTENT_LENGTH": "0",
        }
        payload = b"".join(app(environ, start_response)).decode()
        self.assertTrue(captured["status"].startswith("200"))
        self.assertIn("Jane Doe", payload)
        self.assertIn("Mark sent", payload)

        denied = {}
        body = b"action=dnc"
        post_environ = {
            "REQUEST_METHOD": "POST", "PATH_INFO": f"/prospects/{prospect_id}/action", "QUERY_STRING": "",
            "wsgi.input": io.BytesIO(body), "CONTENT_LENGTH": str(len(body)),
        }
        b"".join(app(post_environ, lambda status, headers: denied.update(status=status)))
        self.assertTrue(denied["status"].startswith("400"))
        self.assertEqual(get_prospect(self.connection, prospect_id)["do_not_contact"], 0)

    def test_cloud_console_requires_credentials_and_keeps_health_private_data_free(self):
        self.import_ready()
        with patch.dict(os.environ, {
            "CONSOLE_USERNAME": "operator",
            "CONSOLE_PASSWORD": "correct horse battery staple",
            "CSRF_SECRET": "test-only-csrf-secret",
        }, clear=False):
            app = application(self.db_path)

        def request(path="/", authorization=None):
            captured = {}
            environ = {
                "REQUEST_METHOD": "GET", "PATH_INFO": path, "QUERY_STRING": "",
                "wsgi.input": io.BytesIO(b""), "CONTENT_LENGTH": "0",
            }
            if authorization:
                environ["HTTP_AUTHORIZATION"] = authorization
            body = b"".join(app(environ, lambda status, headers: captured.update(status=status, headers=headers)))
            return captured, body

        denied, denied_body = request()
        self.assertTrue(denied["status"].startswith("401"))
        self.assertNotIn(b"Jane Doe", denied_body)
        health, health_body = request("/health")
        self.assertTrue(health["status"].startswith("200"))
        self.assertEqual(health_body, b"ok")
        token = base64.b64encode(b"operator:correct horse battery staple").decode()
        allowed, allowed_body = request(authorization=f"Basic {token}")
        self.assertTrue(allowed["status"].startswith("200"))
        self.assertIn(b"Jane Doe", allowed_body)
        detail, detail_body = request("/prospects/1", authorization=f"Basic {token}")
        self.assertTrue(detail["status"].startswith("200"))
        self.assertIn(b"Copy outreach", detail_body)

    def test_mobile_console_preserves_draft_variant_and_reply_channel(self):
        prospect_id = self.import_ready()
        detail = render_detail(self.connection, prospect_id, "test-csrf")
        for expected in (
            "Copy outreach — primary", "Copy outreach — alternative", "Open LinkedIn",
            "Open website", "Edited from primary", "Edited from alternative", "Mark sent now",
        ):
            self.assertIn(expected, detail)
        self.assertIn('href="https://www.linkedin.com/in/jane-doe-fixture"', detail)
        self.assertIn("Review and send manually", detail)

        with self.connection:
            handle_action(self.connection, prospect_id, {
                "action": "sent", "channel": "linkedin", "variant": "edited_alternative",
            })
            handle_action(self.connection, prospect_id, {
                "action": "reply", "reply": "Thanks, tell me more.", "submission_id": "mobile-reply-1",
            })
        events = list_events(self.connection, prospect_id)
        sent = next(event for event in events if event["event_type"] == "OUTREACH_SENT")
        reply = next(event for event in events if event["event_type"] == "REPLY_RECEIVED")
        self.assertEqual(sent["channel"], "linkedin")
        self.assertEqual(sent["metadata"]["message_variant"], "edited_alternative")
        self.assertEqual(sent["metadata"]["message_text"], FIXTURE["outreach"]["alternative_message"])
        self.assertEqual(sent["metadata"]["sent_at"], sent["occurred_at"])
        self.assertIn("exact sent wording was not captured", sent["metadata"]["notes"])
        self.assertEqual(reply["channel"], "linkedin")
        self.assertEqual(reply["metadata"]["raw_reply"], "Thanks, tell me more.")

    def test_opt_out_reply_stops_followup_but_requires_human_dnc(self):
        prospect_id = self.import_ready()
        with self.connection:
            mark_sent(self.connection, prospect_id, channel="linkedin", occurred_at=DAY_ZERO)
            record_reply(self.connection, prospect_id, raw_reply="Please remove me and do not contact me again.", occurred_at=DAY_ZERO + timedelta(hours=1))
        prospect = get_prospect(self.connection, prospect_id)
        self.assertEqual((prospect["do_not_contact"], prospect["pipeline_stage"]), (0, "REPLIED"))
        self.assertIn("click Do not contact", prospect["next_action"])
        self.assertIsNone(followup_due_for(self.connection, prospect_id, as_of=DAY_ZERO + timedelta(days=30)))
        self.assertEqual(analyze_reply("I don't contact people through LinkedIn; email me instead.")["classification"], "other")

    def test_terminal_stage_cannot_regress(self):
        prospect_id = self.import_ready()
        with self.connection:
            mark_sent(self.connection, prospect_id, channel="linkedin", occurred_at=DAY_ZERO)
            record_event(self.connection, prospect_id, "LOST", occurred_at=DAY_ZERO + timedelta(days=1))
            with self.assertRaises(ValueError):
                record_event(self.connection, prospect_id, "REPLY_RECEIVED", occurred_at=DAY_ZERO)
        self.assertEqual(get_prospect(self.connection, prospect_id)["pipeline_stage"], "LOST")

    def test_durable_event_history_prevents_prospect_deletion(self):
        prospect_id = self.import_ready()
        with self.assertRaises(sqlite3.IntegrityError):
            with self.connection:
                self.connection.execute("DELETE FROM prospects WHERE id=?", (prospect_id,))
        self.assertEqual(get_prospect(self.connection, prospect_id)["id"], prospect_id)


if __name__ == "__main__":
    unittest.main()
