"""Exercise the Antigravity route with local fixtures and a mocked process only."""

from contextlib import nullcontext
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "skills" / "lab-meeting" / "scripts" / "antigravity.py"
spec = importlib.util.spec_from_file_location("meeting_agy", SCRIPT)
agy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(agy)

MODEL = "gemini-test-medium"
PROMPT = "Inspect E1.\n你如何验证？"
SECRET = "fictional-private-marker"


def events(model=MODEL):
    return [
        {"event": "init", "conversation_id": "one",
         "init": {"model": model, "permission_mode": "strict"}},
        {"event": "step_update", "step_update": {"conversation_id": "one", "state": "DONE"}},
        {"event": "result", "result": {"status": "SUCCESS", "num_turns": 1,
         "conversation_id": "one", "response": "  Check E1.  "}},
    ]


def encode(sequence):
    return b"\n".join(json.dumps(event).encode() for event in sequence) + b"\n"


class AntigravityTests(unittest.TestCase):
    def setUp(self):
        self.spawn = self.enter_patch(agy.subprocess, "Popen")
        self.child = self.spawn.return_value.__enter__.return_value
        self.child.returncode = 0
        self.enter_patch(agy, "_guard", return_value=nullcontext())
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.work = self.base / "current"
        self.work.mkdir()
        self.bin = self.base / "trusted-bin"
        self.bin.mkdir()
        self.name = "agy.exe" if os.name == "nt" else "agy"
        self.enter_patch(agy.Path, "cwd", return_value=self.work)
        self.env = {"PATH": os.pathsep.join(["", ".", str(self.work), str(self.bin)]),
                    "ANTHROPIC_API_KEY": SECRET, "GEMINI_API_KEY": SECRET,
                    "XAI_API_KEY": SECRET, "AGY_TOKEN": SECRET}
        self.enter_patch(agy.os, "environ", new=self.env)
        for folder in (self.work, self.bin):
            dummy = folder / self.name
            dummy.touch()
            dummy.chmod(0o700)

    def enter_patch(self, obj, name, **options):
        replacement = patch.object(obj, name, **options)
        self.addCleanup(replacement.stop)
        return replacement.start()

    def test_discovery_skips_cwd_and_does_not_launch(self):
        self.assertTrue(agy.installed())
        (self.bin / self.name).unlink()
        self.assertFalse(agy.installed())
        with self.assertRaises(RuntimeError):
            agy.ask("gemini", MODEL, PROMPT)
        self.spawn.assert_not_called()

    def test_text_only_transport_both_seats(self):
        for model in (MODEL, "claude-test-medium"):
            def communicate(data, timeout):
                command = self.spawn.call_args.args[0]
                options = self.spawn.call_args.kwargs
                self.assertGreater(timeout, 0)
                self.assertEqual(Path(command[0]), self.bin / self.name)
                self.assertEqual(command[command.index("--model") + 1], model)
                self.assertNotIn(PROMPT, " ".join(command))
                self.assertIn("--no-server", command)
                self.assertEqual(command.count("stream-json"), 2)
                self.assertIn("--disable-slash-commands", command)
                self.assertFalse(options["shell"])
                self.assertNotIn(SECRET, str(options["env"]))
                if os.name == "nt":
                    self.assertEqual(options["creationflags"], subprocess.CREATE_NO_WINDOW)
                    self.assertEqual(options["startupinfo"].wShowWindow, subprocess.SW_HIDE)
                else:
                    self.assertTrue(options["start_new_session"])
                workspace = options["cwd"]
                self.assertEqual(list(workspace.iterdir()), [])
                config = Path(command[command.index("--settings") + 1])
                self.assertFalse(config.is_relative_to(workspace))
                settings = json.loads(config.read_text(encoding="utf-8"))
                self.assertFalse(settings["useG1Credits"])
                self.assertFalse(settings["allowNonWorkspaceAccess"])
                self.assertEqual(settings["toolPermission"], "strict")
                self.assertEqual(set(settings["permissions"]["deny"]), {
                    "command(*)", "read_file(*)", "write_file(*)", "mcp(*)",
                    "read_url(*)", "execute_url(*)",
                })
                self.assertEqual(len(data.splitlines()), 1)
                self.assertEqual(json.loads(data), {"event": "user", "message": {"content": PROMPT}})
                return encode(events(model)), b""

            self.child.communicate.side_effect = communicate
            result = agy.ask(model.split("-")[0], model, PROMPT)
            self.assertEqual(result, {"model": model, "text": "Check E1."})
            self.assertFalse(self.spawn.call_args.kwargs["cwd"].parent.exists())
        self.assertEqual(self.spawn.call_count, 2)

    def test_input_validation_before_launch(self):
        for args in (("grok", MODEL, PROMPT), ("gemini", "claude-test", PROMPT),
                     ("claude", "--help", PROMPT), ("gemini", "gemini-x --other", PROMPT),
                     ("gemini", MODEL, "\t"), ("gemini", MODEL, "hello\0")):
            with self.assertRaises(ValueError):
                agy.ask(*args)
        self.spawn.assert_not_called()

    def assert_rejected(self, raw, err=b""):
        self.spawn.reset_mock()
        self.child.communicate.return_value = raw, err
        with self.assertRaises(RuntimeError) as raised:
            agy.ask("gemini", MODEL, PROMPT)
        self.spawn.assert_called_once()
        self.assertNotIn(SECRET, str(raised.exception))
        self.assertIsNone(raised.exception.__context__)

    def test_reject_substituted_or_incomplete_reviews(self):
        changes = (
            (0, {"model": "gemini-different"}), (0, {"permission_mode": "default"}),
            (1, {"step_type": "tool"}), (1, {"step_type": "subagent"}),
            (1, {"tool_info": {}}), (1, {"state": "FAILED"}), (1, {"error": SECRET}),
            (1, {"conversation_id": "elsewhere"}), (2, {"conversation_id": "elsewhere"}),
            (2, {"num_turns": 2}), (2, {"num_turns": True}), (2, {"error": SECRET}),
            (2, {"response": "  "}), (2, {"response": "\ud800"}), (2, {"status": "ERROR"}),
            (2, {"model": "gemini-other"}), (2, {"tool_calls": 1}),
        )
        for index, changeset in changes:
            with self.subTest(index=index, change=changeset):
                seq = events()
                seq[index][seq[index]["event"]].update(changeset)
                self.assert_rejected(encode(seq))

    def test_reject_bad_stream_or_warning_without_retry(self):
        seq = events()
        for raw in (b"", SECRET.encode(), b"\xff", encode(seq[1:]), encode(seq[:-1]),
                    encode(seq + seq), encode(seq + [None]),
                    encode(seq).replace(b'"model":', b'"model":"wrong","model":')):
            self.assert_rejected(raw)
        for err in ("falling back", "switching to paid credits", "permission required"):
            self.assert_rejected(encode(seq), (err + " " + SECRET).encode())
        self.child.returncode = 2
        self.assert_rejected(encode(seq), SECRET.encode())

    def test_timeout_and_diagnostics_do_not_escape(self):
        for exc in (subprocess.TimeoutExpired(SECRET, 1), OSError(SECRET)):
            self.child.communicate.side_effect = exc
            self.assert_rejected(b"")
            self.assertFalse(self.spawn.call_args.kwargs["cwd"].parent.exists())


if __name__ == "__main__":
    unittest.main()
