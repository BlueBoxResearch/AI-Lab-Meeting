"""Keep the public question separate from the discussion in the offline exercise."""

import json
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "lab-meeting"
sys.path.insert(0, str(SKILL / "scripts"))
import meeting


class LightCaseTests(unittest.TestCase):
    def test_export_matches_the_offline_prompt(self):
        source = (SKILL / "assets" / "light-or-heat.html").read_text(encoding="utf-8")
        block = re.search(r'<script id="briefs" type="application/json">(.*?)</script>', source, re.S)
        self.assertIsNotNone(block)
        briefs = json.loads(block.group(1), object_pairs_hook=meeting.unique)
        self.assertEqual(set(briefs), {"en", "zh"})
        for lang, expected in briefs.items():
            with self.subTest(lang=lang), patch.dict("os.environ", {}, clear=True):
                folder = ROOT / "examples" / "light-or-heat" / lang
                self.assertEqual(meeting.brief(folder), expected)
                plan = meeting.plan(folder, "first", ["claude", "grok"])
                self.assertEqual(set(plan["requests"]), {"claude", "grok"})
                self.assertEqual(plan["revision"], "light-01")
                for req in plan["requests"].values():
                    data = json.loads(req["prompt"].splitlines()[-1])
                    self.assertEqual(data, {"brief": expected})
                    self.assertEqual([e["id"] for e in expected["evidence"]], ["E1", "E2", "E3"])
                    self.assertNotRegex(meeting.canonical(data), r"(?i)claude|gemini|grok|codex|peer_points")


if __name__ == "__main__":
    unittest.main()
