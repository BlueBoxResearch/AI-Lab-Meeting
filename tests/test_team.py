"""Offline tests for the Codex host, Antigravity CLI and Grok Bot handoff."""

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


class TeamTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.room = Path(tmp.name)
        self.data = m.read(ROOT / "examples" / "paper-planes-en" / "brief.json")
        m.save(self.room / "brief.json", self.data)
        m.save(self.room / "decision.json", {
            "revision": self.data["revision"], "finding": "B flew farther in E1.",
            "dissent": "Order could matter.", "next_test": "Try new pairs.",
            "reopen_if": "B wins in both orders.",
        })
        settings = {"LAB_AGY_CLAUDE_MODEL": "claude-test", "LAB_AGY_GEMINI_MODEL": "gemini-test",
                    "LAB_GROK_BOT_ALIAS": "reviewer"}
        self.start(patch.dict(os.environ, settings, clear=True))
        self.installed = self.start(patch.object(m.antigravity, "installed", return_value=True))
        self.ask = self.start(patch.object(m.antigravity, "ask", side_effect=self.answer))
        api = self.start(patch.object(m.providers, "ask", side_effect=AssertionError("Unexpected API")))
        self.addCleanup(api.assert_not_called)

    def start(self, mock):
        self.addCleanup(mock.stop)
        return mock.start()

    @staticmethod
    def answer(seat, model, prompt):
        return {"model": model, "text": f"Full response from {seat}"}

    def dispatch(self, phase="first", seats=None):
        plan = m.plan(self.room, phase, seats, team=True)
        results = m.send(self.room, phase, seats, plan["approval"], team=True)
        return {result["seat"]: result for result in results}

    @staticmethod
    def packet(handoff):
        return {"task_id": handoff["task_id"], "bot": handoff["bot"], "text": "Full Bot response"}

    def test_two_rounds_require_separate_host_receipts(self):
        preview = m.plan(self.room, "first", team=True)
        self.ask.assert_not_called()
        first = self.dispatch()
        self.assertEqual(self.ask.call_count, 2)
        for seat in ("claude", "gemini"):
            self.assertEqual(first[seat]["state"], "returned")
            self.ask.assert_any_call(seat, seat + "-test", preview["requests"][seat]["prompt"])
        task = first["grok"]["handoff"]
        self.assertEqual(task["prompt"], preview["requests"]["grok"]["prompt"])
        self.assertEqual(task["bot"], "reviewer")
        self.assertEqual(first["grok"]["state"], "pending")
        self.assertEqual(m.status(self.room)["first"]["grok"], "pending")
        self.assertNotIn("grok", m.replies(self.room, self.data, "first"))
        with self.assertRaises(ValueError):
            m.close(self.room)
        packet = self.packet(task)
        m.record_bot(self.room, "first", packet)
        reply = m.replies(self.room, self.data, "first")["grok"]
        self.assertEqual(reply["text"], packet["text"])
        self.assertEqual(reply["source"], "grok-bot")
        self.assertIsNone(reply.get("model"))

        m.review(self.room)
        path = self.room / "review.json"
        draft = m.read(path)
        self.assertEqual(set(draft["points"]), set(m.SEATS))
        draft["focus"] = "Do we need new planes?"
        draft["points"] = {"claude": "Try new pairs.", "gemini": "Balance order.",
                           "grok": "Track the cost."}
        path.write_text(json.dumps(draft), encoding="utf-8")
        cross = self.dispatch("cross")["grok"]["handoff"]
        self.assertNotEqual(task["task_id"], cross["task_id"])
        self.assertIn("Balance order.", cross["prompt"])
        self.assertNotIn("Full response", cross["prompt"])
        self.assertNotIn("Full Bot response", cross["prompt"])
        with self.assertRaises(ValueError):
            m.record_bot(self.room, "cross", packet)
        m.record_bot(self.room, "cross", self.packet(cross))
        m.close(self.room)
        self.assertTrue(m.status(self.room)["closed"])
        self.assertEqual(set(m.replies(self.room, self.data, "cross")), set(m.SEATS))

    def test_preview_binds_route_seats_model_alias_and_brief(self):
        approval = m.plan(self.room, "first", team=True)["approval"]
        relay = m.plan(self.room, "first")["approval"]
        with self.assertRaises(ValueError):
            m.send(self.room, "first", None, relay, team=True)
        with self.assertRaises(ValueError):
            m.send(self.room, "first", ["claude"], approval, team=True)
        for key, value in (("LAB_AGY_GEMINI_MODEL", "gemini-other"), ("LAB_GROK_BOT_ALIAS", "other")):
            with self.subTest(key=key), patch.dict(os.environ, {key: value}), self.assertRaises(ValueError):
                m.send(self.room, "first", None, approval, team=True)
        self.data["withdrawn"].append("An old estimate is no longer valid.")
        (self.room / "brief.json").write_text(json.dumps(self.data), encoding="utf-8")
        with self.assertRaises(ValueError):
            m.send(self.room, "first", None, approval, team=True)
        self.ask.assert_not_called()
        self.assertFalse((self.room / "receipts").exists())

    def test_introductions_cannot_leak_the_research_brief(self):
        for lang in ("en", "zh"):
            room = self.room / lang
            m.save(room / "brief.json", m.greeting(lang))
            preview = m.plan(room, "first", team=True)
            prompts = [item["prompt"] for item in preview["requests"].values()]
            self.assertEqual(len(set(prompts)), 3)
            self.assertTrue(all("E1" not in p and "planes" not in p for p in prompts))
            with self.assertRaises(ValueError):
                m.plan(room, "cross", team=True)
            m.send(room, "first", ["claude", "gemini"],
                   m.plan(room, "first", ["claude", "gemini"], team=True)["approval"], team=True)
            with self.assertRaises(ValueError):
                m.review(room)

    def test_bot_packet_must_match_once(self):
        task = self.dispatch(seats=["grok"])["grok"]["handoff"]
        valid = self.packet(task)
        for change in ({"bot": "other"}, {"task_id": "0" * 32}, {"text": " "}, {"model": "made-up"}):
            with self.subTest(field=next(iter(change))), self.assertRaises(ValueError):
                m.record_bot(self.room, "first", dict(valid, **change))
        self.assertEqual(m.status(self.room)["first"]["grok"], "pending")
        m.record_bot(self.room, "first", valid)
        with self.assertRaises((ValueError, FileExistsError)):
            m.record_bot(self.room, "first", dict(valid, text="Another reply"))
        self.assertEqual(m.replies(self.room, self.data, "first")["grok"]["text"], valid["text"])
        self.ask.assert_not_called()

    def test_confirmed_failure_does_not_count_as_attendance(self):
        task = self.dispatch(seats=["gemini", "grok"])["grok"]["handoff"]
        packet = {"task_id": task["task_id"], "bot": task["bot"]}
        m.record_bot(self.room, "first", packet, unconfirmed=True)
        self.assertEqual(m.status(self.room)["first"]["grok"], "unconfirmed")
        self.assertEqual(set(m.replies(self.room, self.data, "first")), {"gemini"})
        with self.assertRaises(ValueError):
            m.review(self.room)
        m.close(self.room)

    def test_missing_route_never_falls_back_or_partially_sends(self):
        for key in ("LAB_AGY_CLAUDE_MODEL", "LAB_AGY_GEMINI_MODEL", "LAB_GROK_BOT_ALIAS"):
            with self.subTest(key=key), patch.dict(os.environ), self.assertRaises(ValueError):
                del os.environ[key]
                self.dispatch()
        with patch.dict(os.environ, LAB_AGY_CLAUDE_MODEL="gemini-test"), self.assertRaises(ValueError):
            self.dispatch()
        self.installed.return_value = False
        with self.assertRaises((ValueError, RuntimeError)):
            self.dispatch()
        self.ask.assert_not_called()
        self.assertEqual(set(m.status(self.room)["first"].values()), {"absent"})


if __name__ == "__main__":
    unittest.main()
