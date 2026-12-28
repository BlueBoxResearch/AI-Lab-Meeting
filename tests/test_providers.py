"""Offline tests for the optional providers. No credentials or network required."""

import importlib.util
import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from http.client import HTTPResponse
from pathlib import Path
from unittest.mock import Mock, call, patch


SCRIPT = Path(__file__).resolve().parents[1] / "skills" / "lab-meeting" / "scripts" / "providers.py"
spec = importlib.util.spec_from_file_location("lab_meeting_providers", SCRIPT)
providers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(providers)

SETTINGS = {
    "claude": ("ANTHROPIC_API_KEY", "LAB_CLAUDE_MODEL"),
    "gemini": ("GEMINI_API_KEY", "LAB_GEMINI_MODEL"),
    "grok": ("XAI_API_KEY", "LAB_GROK_MODEL"),
}
KEY = "synthetic-test-credential"
MODEL = "requested-model.1"
PROMPT = "Review the evidence for Δ."
PRIVATE = "untrusted-response-data"


class ProviderTests(unittest.TestCase):
    def setUp(self):
        self.env = {}
        env_patch = patch.object(providers, "getenv", side_effect=self.env.get)
        self.getenv = env_patch.start()
        self.addCleanup(env_patch.stop)
        http_patch = patch.object(providers, "HTTPSConnection")
        self.https = http_patch.start()
        self.addCleanup(http_patch.stop)
        self.connection = self.https.return_value
        self.response = self.connection.getresponse.return_value.__enter__.return_value
        self.response.status = 200
        self.response.length = 0

    def configure(self, seat):
        key_name, model_name = SETTINGS[seat]
        self.env.update({key_name: KEY, model_name: MODEL})

    def respond(self, value):
        self.response.read.return_value = json.dumps(value).encode("utf-8")

    def check_request(self, seat, host, path, headers, body):
        self.assertEqual(self.getenv.call_args_list, [call(name) for name in SETTINGS[seat]])
        self.https.assert_called_once_with(host, timeout=17)
        self.connection.request.assert_called_once()
        method, url, raw, sent_headers = self.connection.request.call_args.args
        self.assertEqual((method, url), ("POST", path))
        self.assertEqual(sent_headers, {"Content-Type": "application/json", **headers})
        self.assertEqual(json.loads(raw), body)
        self.assertNotIn(KEY, url)
        self.assertNotIn(KEY.encode(), raw)
        self.connection.close.assert_called_once()

    def test_claude(self):
        self.configure("claude")
        self.respond({
            "model": "reported-model",
            "stop_reason": "end_turn",
            "content": [
                {"type": "thinking", "thinking": PRIVATE},
                {"type": "text", "text": "First "},
                {"type": "text", "text": "point."},
            ],
        })
        answer = providers.ask("claude", PROMPT, 17)
        self.assertEqual(answer, {"model": "reported-model", "text": "First point."})
        self.check_request(
            "claude", "api.anthropic.com", "/v1/messages",
            {"x-api-key": KEY, "anthropic-version": "2023-06-01"},
            {"model": MODEL, "max_tokens": 8192, "messages": [{"role": "user", "content": PROMPT}]},
        )

    def test_gemini(self):
        self.configure("gemini")
        self.respond({
            "modelVersion": "reported-model",
            "candidates": [{
                "finishReason": "STOP",
                "content": {"parts": [{"thought": True, "text": PRIVATE}, {"text": "Δ = 1"}]},
            }],
        })
        answer = providers.ask("gemini", PROMPT, 17)
        self.assertEqual(answer, {"model": "reported-model", "text": "Δ = 1"})
        self.check_request(
            "gemini", "generativelanguage.googleapis.com", f"/v1beta/models/{MODEL}:generateContent",
            {"x-goog-api-key": KEY}, {"contents": [{"role": "user", "parts": [{"text": PROMPT}]}]},
        )

    def test_grok(self):
        self.configure("grok")
        self.respond({
            "model": "reported-model", "status": "completed",
            "output": [
                {"type": "reasoning", "summary": PRIVATE},
                {"type": "message", "role": "assistant", "status": "completed",
                 "content": [{"type": "output_text", "text": "Answer."}]},
            ],
        })
        answer = providers.ask("grok", PROMPT, 17)
        self.assertEqual(answer, {"model": "reported-model", "text": "Answer."})
        self.check_request(
            "grok", "api.grok.com", "/v1/responses",
            {"Authorization": f"Bearer {KEY}"}, {"model": MODEL, "input": PROMPT, "store": False},
        )

    def test_missing_and_blank_settings(self):
        for seat, (key, model) in SETTINGS.items():
            with self.subTest(seat=seat):
                self.env.clear()
                self.assertEqual(providers.missing(seat), [key, model])
                self.env.update({key: "  ", model: MODEL})
                self.assertEqual(providers.missing(seat), [key])
                with self.assertRaisesRegex(RuntimeError, key):
                    providers.ask(seat, PROMPT)
                self.env.update({key: KEY, model: ""})
                self.assertEqual(providers.missing(seat), [model])
                with self.assertRaisesRegex(RuntimeError, model):
                    providers.ask(seat, PROMPT)
                self.configure(seat)
                self.assertEqual(providers.missing(seat), [])
        self.https.assert_not_called()

    def test_reject_invalid_arguments_before_sending(self):
        with self.assertRaises(ValueError):
            providers.missing("unknown")
        with self.assertRaises(ValueError):
            providers.ask("unknown", PROMPT)
        self.getenv.assert_not_called()
        self.configure("gemini")
        for prompt, timeout in [(" ", 180), (PROMPT, 0), (PROMPT, True), (KEY, 180)]:
            with self.assertRaises(ValueError):
                providers.ask("gemini", prompt, timeout)
        for model in ("../other", "custom?key=value", "model:other", KEY):
            self.env["LAB_GEMINI_MODEL"] = model
            with self.assertRaises(ValueError):
                providers.ask("gemini", PROMPT)
        self.configure("gemini")
        self.env["GEMINI_API_KEY"] = "example\r\nX-Extra: injected"
        with self.assertRaises(ValueError):
            providers.ask("gemini", PROMPT)
        self.https.assert_not_called()

    def assert_safe_failure(self, seat, pattern):
        log = io.StringIO()
        with redirect_stdout(log), redirect_stderr(log):
            with self.assertRaisesRegex(RuntimeError, pattern) as caught:
                providers.ask(seat, PROMPT)
        self.assertEqual(log.getvalue(), "")
        self.assertIsNone(caught.exception.__context__)
        for value in (KEY, PROMPT, PRIVATE):
            self.assertNotIn(value, str(caught.exception))

    def test_redirects_and_http_errors_never_retry_or_read_body(self):
        self.configure("grok")
        for code in (301, 302, 303, 307, 308, 401, 429, 503):
            with self.subTest(code=code):
                self.https.reset_mock()
                self.response.status = code
                self.assert_safe_failure("grok", "redirect" if code < 400 else str(code))
                self.https.assert_called_once_with("api.grok.com", timeout=180)
                self.connection.request.assert_called_once()
                self.response.read.assert_not_called()

    def test_transport_errors_are_sanitized(self):
        self.configure("claude")
        for error, pattern in [(TimeoutError, "timed out"), (OSError, "failed")]:
            self.https.reset_mock()
            self.connection.request.side_effect = error(KEY + PROMPT + PRIVATE)
            self.assert_safe_failure("claude", pattern)
            self.connection.request.assert_called_once()
            self.connection.close.assert_called_once()

    def test_incomplete_generations(self):
        for seat, response in [
            ("claude", {"model": MODEL, "stop_reason": "max_tokens"}),
            ("gemini", {"modelVersion": MODEL, "candidates": [{"finishReason": "MAX_TOKENS"}]}),
            ("grok", {"model": MODEL, "status": "incomplete"}),
            ("grok", {"model": MODEL, "status": "completed", "output": [
                {"type": "message", "role": "assistant", "status": "incomplete"}]}),
        ]:
            with self.subTest(seat=seat):
                self.configure(seat)
                self.respond(response)
                self.assert_safe_failure(seat, "truncated|incomplete")

    def test_provider_errors_missing_fields_and_unsafe_answers(self):
        for seat, response in [
            ("claude", {"error": {"message": PRIVATE + KEY}}),
            ("claude", {"stop_reason": "end_turn", "content": [{"type": "text", "text": PRIVATE}]}),
            ("claude", {"model": MODEL, "stop_reason": "refusal"}),
            ("claude", {"model": MODEL, "stop_reason": "end_turn",
                        "content": [{"type": "text", "text": KEY}]}),
            ("claude", {"model": MODEL, "stop_reason": "end_turn",
                        "content": [{"type": "text", "text": " "}]}),
            ("claude", {"model": MODEL, "role": "user", "stop_reason": "end_turn",
                        "content": [{"type": "text", "text": PROMPT}]}),
            ("claude", {"model": MODEL, "stop_reason": "end_turn",
                        "content": [{"type": "text", "text": "\ud800"}]}),
            ("gemini", {"modelVersion": MODEL, "promptFeedback": {"blockReason": PRIVATE}}),
            ("gemini", {"modelVersion": MODEL, "candidates": []}),
            ("gemini", {"modelVersion": MODEL, "candidates": [{"finishReason": "STOP",
                        "content": {"role": "user", "parts": [{"text": PROMPT}]}}]}),
            ("gemini", {"modelVersion": MODEL, "candidates": [{"finishReason": "SAFETY"}]}),
            ("grok", {"model": MODEL, "status": "failed", "error": {"message": PRIVATE}}),
            ("grok", {"model": MODEL, "status": "completed", "output": [{"type": "function_call"}]}),
            ("grok", {"model": MODEL, "status": "completed", "output": []}),
        ]:
            with self.subTest(seat=seat):
                self.configure(seat)
                self.respond(response)
                self.assert_safe_failure(seat, "Provider")

    def test_malformed_or_partial_response(self):
        self.configure("gemini")
        for raw in (b"\xff", PRIVATE.encode(), b"[]", b"null"):
            self.response.read.return_value = raw
            self.assert_safe_failure("gemini", "invalid")
        self.response.length = 1
        self.assert_safe_failure("gemini", "truncated")
        self.response.length = 0
        with patch.object(providers, "_MAX_BYTES", 1):
            self.assert_safe_failure("gemini", "too large")

    def test_http_length_is_checked_even_when_the_json_is_complete(self):
        self.configure("claude")
        body = json.dumps({
            "model": MODEL, "stop_reason": "end_turn",
            "content": [{"type": "text", "text": "Answer."}],
        }).encode()
        for extra in (0, 1):
            header = f"HTTP/1.1 200 OK\r\nContent-Length: {len(body) + extra}\r\n\r\n"
            sock = Mock()
            sock.makefile.return_value = io.BytesIO(header.encode() + body)
            response = HTTPResponse(sock)
            response.begin()
            self.connection.getresponse.return_value = response
            if extra:
                self.assert_safe_failure("claude", "truncated")
            else:
                self.assertEqual(providers.ask("claude", PROMPT)["text"], "Answer.")


if __name__ == "__main__":
    unittest.main()
