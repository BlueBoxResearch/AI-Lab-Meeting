"""Fictional meetings only. Never call a provider or use real environment settings."""

from contextlib import nullcontext, redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "lab-meeting" / "scripts"))
import meeting as m


class MeetingTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.room = Path(tmp.name)
        self.data = m.read(ROOT / "examples" / "paper-planes" / "brief.json")
        self.write("brief.json", self.data)
        self.base = self.room / "receipts" / self.data["revision"]
        settings = {f"LAB_{seat.upper()}_MODEL": f"{seat}-fixture" for seat in m.SEATS}
        for key in ("ANTHROPIC_API_KEY", "GEMINI_API_KEY", "XAI_API_KEY"):
            settings[key] = "fictional-test-" + key.lower()
        env = patch.dict(os.environ, settings, clear=True)
        env.start()
        self.addCleanup(env.stop)
        adapter = patch.object(m.providers, "ask", side_effect=AssertionError("Unexpected outbound call"))
        self.ask = adapter.start()
        self.addCleanup(adapter.stop)
        self.decision = {"revision": self.data["revision"], "finding": "B flew farther in E1.",
                         "dissent": "Order effect unresolved.", "next_test": "Use new pairs.",
                         "reopen_if": "Check both orders."}

    def write(self, name, value):
        (self.room / name).write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")

    def relay(self, seat, phase="first"):
        preview = m.plan(self.room, phase)
        return m.record(self.room, phase, None, preview["approval"], seat, "reported-model",
                        f"Full response from {seat} to {phase}")

    def set_review(self):
        m.review(self.room)
        draft = m.read(self.room / "review.json")
        draft["focus"] = "Would reversing the order be enough?"
        draft["points"] = {name: f"Position {i}" for i, name in enumerate(draft["points"])}
        self.write("review.json", draft)

    def test_offline_meeting_does_not_send_or_change_the_example(self):
        output = StringIO()
        with redirect_stdout(output):
            m.demo()
        self.assertIn("离线演示", output.getvalue())
        self.assertIn("70 厘米", output.getvalue())
        self.assertEqual(m.DEMO, self.data)
        self.assertIsNone(m.DEMO_ROOM.get())
        self.ask.assert_not_called()

    def test_english_demo_runs_both_rounds_offline(self):
        example = m.brief(ROOT / "examples" / "paper-planes-en")
        room = self.room / "demo"
        output = StringIO()
        with patch.object(sys, "argv", ["meeting.py", "demo", "--lang", "en"]), \
                patch.object(m.tempfile, "TemporaryDirectory", return_value=nullcontext(room)), \
                redirect_stdout(output):
            self.assertEqual(m.main(), 0)
        self.ask.assert_not_called()
        self.assertIsNone(m.DEMO_ROOM.get())
        self.assertEqual(m.brief(room), example)
        self.assertIn(example["question"], output.getvalue())
        self.assertIn("Offline demo", output.getvalue())
        self.assertNotRegex(output.getvalue(), r"[\u4e00-\u9fff]")
        base = room / "receipts" / example["revision"]
        for phase in ("first", "cross"):
            for seat in m.SEATS:
                reply = m.read(base / phase / (seat + ".receipt.json"))
                self.assertEqual(reply["source"], "demo")
                self.assertIn(reply["text"], output.getvalue())
        decision = m.read(base / "handover.json")["decision"]
        follow_up = m.read(room / "brief.next.json")
        self.assertIn(decision["next_test"], m.canonical(follow_up))
        self.assertEqual(follow_up["evidence"], [])

    def test_first_round_is_independent_and_excludes_source_paths(self):
        first = m.plan(self.room, "first")
        self.relay("claude")
        self.assertEqual(first, m.plan(self.room, "first"))
        self.assertEqual(3, len({r["prompt"] for r in first["requests"].values()}))
        for request in first["requests"].values():
            context = json.loads(request["prompt"].splitlines()[-1])
            self.assertEqual(context, {"brief": self.data})
            self.assertNotIn(str(self.room), request["prompt"])
            self.assertNotIn("Full response", request["prompt"])

    def test_edited_brief_invalidates_approval(self):
        preview = m.plan(self.room, "first")
        self.data["withdrawn"].append("Ignore earlier travel estimates.")
        self.write("brief.json", self.data)
        with self.assertRaises(ValueError):
            m.record(self.room, "first", None, preview["approval"], "claude", "fixture", "old")
        self.assertFalse(self.base.exists())

    def test_rejects_identifiers_secrets_and_unexpected_fields_before_preview(self):
        for detail in ("a@sample.invalid", "file:///notes", "password=sample",
                       "192.0.2.3", "access_token: example", os.environ["XAI_API_KEY"]):
            with self.subTest(detail=detail), self.assertRaises(ValueError):
                self.write("brief.json", dict(self.data, question=detail))
                m.plan(self.room, "first")
        for update in ({"revision": "aux"}, {"revision": ".."}, {"evidence": []},
                       {"revision": os.environ["GEMINI_API_KEY"]}, {"private_note": "don't share"},
                       {"evidence": [self.data["evidence"][0]] * 2}):
            with self.subTest(field=next(iter(update))), self.assertRaises(ValueError):
                self.write("brief.json", dict(self.data, **update))
                m.plan(self.room, "first")
        (self.room / "brief.json").write_text('{"a":"one","a":"two"}', encoding="utf-8")
        with self.assertRaises(ValueError):
            m.brief(self.room)

    def test_cross_key_mistake_is_blocked_before_dispatch(self):
        os.environ["LAB_CLAUDE_MODEL"] = os.environ["XAI_API_KEY"]
        with self.assertRaises(ValueError):
            m.plan(self.room, "first", api=True)
        self.ask.assert_not_called()

    def test_cross_review_needs_distinct_real_first_replies(self):
        self.relay("gemini")
        for seats in (None, ["gemini", "gemini"], ["gemini", "grok"]):
            with self.assertRaises(ValueError):
                m.review(self.room, seats)
        self.assertFalse((self.room / "review.json").exists())

    def test_two_respondents_do_not_invent_a_third_or_share_raw_text(self):
        self.relay("claude")
        self.relay("grok")
        self.set_review()
        cross = m.plan(self.room, "cross")
        self.assertEqual(set(cross["requests"]), {"claude", "grok"})
        prompt = cross["requests"]["claude"]["prompt"]
        context = json.loads(prompt.splitlines()[-1])
        self.assertEqual(context["earlier_position"], "Position 0")
        self.assertEqual(context["peer_points"], ["Position 1"])
        self.assertNotIn("Full response", prompt)
        self.assertNotIn("grok", prompt)
        self.relay("grok", "cross")
        self.assertEqual(m.status(self.room)["cross"]["gemini"], "absent")
        self.write("decision.json", self.decision)
        m.close(self.room)
        self.assertIn("gemini — absent", (self.base / "minutes.md").read_text(encoding="utf-8"))

    def test_review_binds_first_replies_and_changed_points_invalidate_cross(self):
        self.relay("claude")
        self.relay("gemini")
        self.set_review()
        review = m.read(self.room / "review.json")
        self.write("review.json", dict(review, first_sha256="old"))
        with self.assertRaises(ValueError):
            m.plan(self.room, "cross")
        self.write("review.json", review)
        self.relay("claude", "cross")
        self.write("review.json", dict(review, focus="Changed"))
        self.assertEqual(m.status(self.room)["cross"]["claude"], "outdated_or_invalid")
        self.write("decision.json", self.decision)
        with self.assertRaises(ValueError):
            m.close(self.room)

    def test_detached_tampered_or_simulated_receipts_do_not_count(self):
        for seat in m.SEATS:
            self.relay(seat)
        base = self.base / "first"
        (base / "claude.started").unlink()
        f = base / "gemini.receipt.json"
        self.write(f, dict(m.read(f), text="Edited"))
        for suffix in (".receipt.json", ".started"):
            f = base / ("grok" + suffix)
            self.write(f, dict(m.read(f), source="demo"))
        self.assertEqual(set(m.status(self.room)["first"].values()), {"outdated_or_invalid"})
        with self.assertRaises(ValueError):
            m.review(self.room)

    def test_paid_api_requires_exact_preview_scope_and_configuration(self):
        relay = m.plan(self.room, "first")
        api = m.plan(self.room, "first", api=True)
        self.assertNotEqual(api["approval"], relay["approval"])
        with self.assertRaises(ValueError):
            m.send(self.room, "first", None, relay["approval"])
        with self.assertRaises(ValueError):
            m.send(self.room, "first", ["gemini"], api["approval"])
        del os.environ["GEMINI_API_KEY"]
        with self.assertRaises(ValueError):
            m.send(self.room, "first", None, api["approval"])
        self.ask.assert_not_called()
        self.assertFalse(self.base.exists())

    def test_three_api_outcomes_are_distinct_and_no_retry_occurs(self):
        def answer(seat, prompt):
            if seat == "claude":
                raise RuntimeError("Provider request timed out.")
            model = "unexpected" if seat == "grok" else seat + "-fixture"
            return {"model": model, "text": "A finding."}
        self.ask.side_effect = answer
        key = m.plan(self.room, "first", api=True)["approval"]
        results = m.send(self.room, "first", None, key)
        self.assertEqual({i["seat"]: i["state"] for i in results},
                         {"claude": "unconfirmed", "gemini": "returned", "grok": "model_mismatch"})
        self.assertEqual(set(m.replies(self.room, self.data, "first")), {"gemini"})
        with self.assertRaises(ValueError):
            m.send(self.room, "first", None, key)
        self.assertEqual(self.ask.call_count, 3)
        file = self.base / "first" / "grok.receipt.json"
        self.write(file, dict(m.read(file), state="returned"))
        self.assertEqual(m.status(self.room)["first"]["grok"], "outdated_or_invalid")

    def test_late_response_is_preserved_when_input_is_being_edited(self):
        def during_edit(seat, prompt):
            (self.room / "brief.json").write_text("{", encoding="utf-8")
            return {"model": "grok-fixture", "text": "Recovered text."}
        self.ask.side_effect = during_edit
        key = m.plan(self.room, "first", ["grok"], api=True)["approval"]
        results = m.send(self.room, "first", ["grok"], key)
        self.assertEqual(results[0]["state"], "stale")
        self.write("brief.json", self.data)
        self.assertEqual(m.status(self.room)["first"]["grok"], "stale")
        self.assertEqual(m.read(self.base / "first" / "grok.receipt.json")["text"], "Recovered text.")
        self.assertEqual(m.replies(self.room, self.data, "first"), {})

    def test_no_double_relay_or_reuse_of_an_edited_revision(self):
        self.relay("claude")
        with self.assertRaises(ValueError):
            self.relay("claude")
        self.write("brief.json", dict(self.data, question="Another question"))
        with self.assertRaises(ValueError):
            self.relay("gemini")
        self.assertEqual(m.status(self.room)["first"]["claude"], "outdated_or_invalid")

    def test_pending_attempt_blocks_close_then_closed_room_blocks_late_claims(self):
        self.relay("gemini")
        self.write("decision.json", self.decision)
        def while_pending(seat, prompt):
            with self.assertRaisesRegex(ValueError, "pending"):
                m.close(self.room)
            return {"model": "claude-fixture", "text": "Complete."}
        self.ask.side_effect = while_pending
        key = m.plan(self.room, "first", ["claude"], api=True)["approval"]
        m.send(self.room, "first", ["claude"], key)
        m.close(self.room)
        with self.assertRaisesRegex(ValueError, "closed"):
            self.relay("grok")

    def test_revisit_is_a_draft_not_old_evidence_or_transcripts(self):
        self.write("decision.json", self.decision)
        with self.assertRaises(ValueError):
            m.close(self.room)
        self.relay("grok")
        m.close(self.room)
        with self.assertRaises(ValueError):
            m.close(self.room)
        with self.assertRaises(ValueError):
            m.revisit(self.room, "PLANES-01")
        m.revisit(self.room, "planes-02")
        draft = m.read(self.room / "brief.next.json")
        self.assertEqual(draft["evidence"], [])
        self.assertNotIn("Full response", m.canonical(draft))
        self.assertIn(self.decision["next_test"], m.canonical(draft))
        self.assertEqual(m.brief(self.room), self.data)
        self.write("brief.json", draft)
        with self.assertRaises(ValueError):
            m.plan(self.room, "first")


if __name__ == "__main__":
    unittest.main()
