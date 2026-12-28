"""Optional single-turn text requests to explicitly selected model providers."""

import json
import re
from contextlib import closing
from http.client import HTTPSConnection
from os import getenv


_SETTINGS = {
    "claude": ("ANTHROPIC_API_KEY", "LAB_CLAUDE_MODEL"),
    "gemini": ("GEMINI_API_KEY", "LAB_GEMINI_MODEL"),
    "grok": ("XAI_API_KEY", "LAB_GROK_MODEL"),
}
_MAX_BYTES = 8 * 1024 * 1024


def _settings(seat: str) -> dict[str, str]:
    if not isinstance(seat, str) or seat not in _SETTINGS:
        raise ValueError("Choose claude, gemini, or grok.")
    return {name: (getenv(name) or "").strip() for name in _SETTINGS[seat]}


def missing(seat: str) -> list[str]:
    """Return only the names of unset or blank settings for this seat."""
    return [name for name, value in _settings(seat).items() if not value]


def _post(host: str, path: str, headers: dict, payload: dict, timeout: int) -> bytes:
    # A fresh HTTPSConnection sends one request and never follows redirects.
    try:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        with closing(HTTPSConnection(host, timeout=timeout)) as connection:
            connection.request("POST", path, body, {"Content-Type": "application/json", **headers})
            with connection.getresponse() as response:
                if response.status == 200:
                    raw = response.read(_MAX_BYTES + 1)
                    if len(raw) <= _MAX_BYTES and not response.length:
                        return raw
                    failure = "Provider response was truncated or too large."
                elif 300 <= response.status < 400:
                    failure = "Provider redirect refused."
                else:
                    failure = f"Provider request failed (HTTP {response.status:d})."
    except TimeoutError:
        failure = "Provider request timed out."
    except Exception:
        # Transport exceptions can contain headers, request data, or remote text.
        failure = "Provider request failed."
    raise RuntimeError(failure)


def _request(seat: str, key: str, model: str, prompt: str, timeout: int) -> bytes:
    if seat == "claude":
        return _post(
            "api.anthropic.com",
            "/v1/messages",
            {"x-api-key": key, "anthropic-version": "2023-06-01"},
            {"model": model, "max_tokens": 8192, "messages": [{"role": "user", "content": prompt}]},
            timeout,
        )
    if seat == "gemini":
        return _post(
            "generativelanguage.googleapis.com",
            f"/v1beta/models/{model}:generateContent",
            {"x-goog-api-key": key},
            {"contents": [{"role": "user", "parts": [{"text": prompt}]}]},
            timeout,
        )
    return _post(
        "api.grok.com",
        "/v1/responses",
        {"Authorization": f"Bearer {key}"},
        {"model": model, "input": prompt, "store": False},
        timeout,
    )


def _require_complete(reason: str, expected: str) -> None:
    if reason in ("max_tokens", "model_context_window_exceeded", "MAX_TOKENS", "incomplete"):
        raise RuntimeError("Provider response was truncated or incomplete.")
    if reason != expected:
        raise RuntimeError("Provider did not finish a normal text response.")


def _parse(seat: str, data: dict) -> dict:
    if data.get("error") is not None:
        raise RuntimeError("Provider reported an error.")
    model = data.get("modelVersion" if seat == "gemini" else "model")
    if not isinstance(model, str) or not model.strip() or not model.isprintable():
        raise RuntimeError("Provider returned no valid model ID.")

    pieces = []
    if seat == "claude":
        _require_complete(data["stop_reason"], "end_turn")
        if data.get("role", "assistant") != "assistant":
            raise ValueError
        for block in data["content"]:
            if block["type"] in ("thinking", "redacted_thinking"):
                continue
            if block["type"] != "text":
                raise ValueError
            pieces.append(block["text"])
    elif seat == "gemini":
        if data.get("promptFeedback", {}).get("blockReason"):
            raise RuntimeError("Provider blocked the request.")
        (candidate,) = data["candidates"]
        _require_complete(candidate["finishReason"], "STOP")
        if candidate["content"].get("role", "model") != "model":
            raise ValueError
        for part in candidate["content"]["parts"]:
            if not part.get("thought"):
                pieces.append(part["text"])
    else:
        _require_complete(data["status"], "completed")
        if data.get("incomplete_details") is not None:
            raise RuntimeError("Provider response was incomplete.")
        for item in data["output"]:
            if item["type"] == "reasoning":
                continue
            if item["type"] != "message" or item["role"] != "assistant":
                raise ValueError
            _require_complete(item["status"], "completed")
            for part in item["content"]:
                if part["type"] != "output_text":
                    raise ValueError
                pieces.append(part["text"])

    text = "".join(pieces).strip()
    if not text:
        raise RuntimeError("Provider returned no answer text.")
    # JSON escape sequences can still produce unpaired Unicode surrogates.
    text.encode("utf-8")
    return {"model": model, "text": text}


def ask(seat: str, prompt: str, timeout: int = 180) -> dict:
    """Send one request and return the reported model ID and final answer."""
    settings = _settings(seat)
    absent = [name for name, value in settings.items() if not value]
    if absent:
        raise RuntimeError("Missing environment variables: " + ", ".join(absent))
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("Provide a nonempty text prompt.")
    if type(timeout) is not int or timeout <= 0:
        raise ValueError("Specify a positive integer timeout in seconds.")
    key, model = settings.values()
    # The Gemini model ID is a single path segment. Never accept a URL or query.
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", model):
        raise ValueError("Provide a bare model ID.")
    if not re.fullmatch(r"[!-~]+", key) or key in model or key in prompt:
        raise ValueError("Check the API key and keep it separate from request data.")

    raw = _request(seat, key, model, prompt, timeout)
    try:
        result = _parse(seat, json.loads(raw.decode("utf-8")))
        if key in result["model"] or key in result["text"]:
            raise RuntimeError("Provider returned sensitive data.")
        return result
    except (AttributeError, KeyError, TypeError, ValueError, RecursionError):
        # Discard parser exceptions before raising. They can include response data.
        pass
    raise RuntimeError("Provider returned an invalid or incomplete response.")
