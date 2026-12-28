"""One text-only review through an already signed-in Antigravity CLI."""

from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import tempfile


_TIMEOUT = 360
_PASS = frozenset((
    "HOME USERPROFILE APPDATA LOCALAPPDATA HOMEDRIVE HOMEPATH USER USERNAME USERDOMAIN "
    "SYSTEMROOT WINDIR SYSTEMDRIVE COMSPEC PATHEXT PROGRAMDATA PROGRAMFILES PROGRAMFILES(X86) "
    "TEMP TMP TMPDIR LANG LC_ALL XDG_CONFIG_HOME XDG_DATA_HOME XDG_CACHE_HOME XDG_RUNTIME_DIR "
    "DBUS_SESSION_BUS_ADDRESS HTTP_PROXY HTTPS_PROXY ALL_PROXY NO_PROXY SSL_CERT_FILE SSL_CERT_DIR"
).split())
_WARN = re.compile(
    r"denied|permission required|not allowed|fall(?:ing)?[ -]?back|unknown model|"
    r"switch(?:ed|ing) to .*(?:billing|credits?|model|gemini|claude)|"
    r"pay.as.you.go|(?:using|charging|spending) (?:your )?(?:paid |AI )?credits",
    re.IGNORECASE,
)


def _search_path():
    """Avoid implicit, relative, or project-local executables, including symlinks."""
    cwd = Path.cwd().resolve()
    for raw in os.environ.get("PATH", "").split(os.pathsep):
        directory = Path(raw.strip('"'))
        if not directory.is_absolute():
            continue
        try:
            folder = directory.resolve(strict=True)
            if folder.is_dir() and folder != cwd and (not cwd.name or cwd not in folder.parents):
                yield folder
        except (OSError, RuntimeError):
            continue


def _executable():
    cwd = Path.cwd().resolve()
    for directory in _search_path():
        try:
            candidate = (directory / ("agy.exe" if os.name == "nt" else "agy")).resolve(strict=True)
            if candidate.parent == cwd or (cwd.name and cwd in candidate.parents):
                continue
            if candidate.is_file() and os.access(candidate, os.X_OK):
                return str(candidate)
        except (OSError, RuntimeError):
            continue
    return None


def _locate():
    try:
        return _executable()
    except (OSError, ValueError, RuntimeError):
        return None


def installed() -> bool:
    """Look for agy on PATH. This never signs in, launches the CLI or checks quota."""
    return _locate() is not None


def _environment():
    env = {k: os.environ[k] for k in os.environ if k.upper() in _PASS}
    env.update(PATH=os.pathsep.join(map(str, _search_path())), CI="true", NO_COLOR="1")
    return env


@contextmanager
def _guard(child):
    """Attach before writing stdin. On timeout, stop only this review and its children."""
    job = None
    try:
        if os.name == "nt":
            import ctypes as ct
            from ctypes.wintypes import HANDLE

            kernel = ct.WinDLL("kernel32", use_last_error=True)
            kernel.CreateJobObjectW.restype = HANDLE
            handle = kernel.CreateJobObjectW(None, None)
            if not handle:
                raise OSError("Could not isolate agy.")
            job = HANDLE(handle)
            if not kernel.AssignProcessToJobObject(job, HANDLE(int(child._handle))):
                raise OSError("Could not isolate agy.")
        yield
    except BaseException:
        if job is not None:
            kernel.TerminateJobObject(job, 124)
        elif os.name != "nt":
            try:
                os.killpg(child.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        if child.poll() is None:
            child.kill()
        child.wait(timeout=10)
        raise
    finally:
        if job is not None:
            kernel.CloseHandle(job)


def _run(executable, model, prompt):
    packet = json.dumps({"event": "user", "message": {"content": prompt}}, ensure_ascii=False)
    options = {"start_new_session": True}
    if os.name == "nt":
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = subprocess.SW_HIDE
        options = {"startupinfo": startup, "creationflags": subprocess.CREATE_NO_WINDOW}

    with tempfile.TemporaryDirectory(prefix="meeting-") as tmp:
        workspace = Path(tmp) / "empty"
        workspace.mkdir()
        settings = Path(tmp) / "settings.json"
        deny = ["read_file", "write_file", "command", "mcp", "read_url", "execute_url"]
        settings.write_text(json.dumps({
            "toolPermission": "strict", "allowNonWorkspaceAccess": False,
            "useG1Credits": False, "notifications": False, "modelProvider": "", "agentMode": "",
            "permissions": {"deny": [name + "(*)" for name in deny]},
        }), encoding="utf-8")
        command = [
            executable, "--no-server", "--model", model, "--settings", str(settings),
            "--disable-slash-commands", "--input-format", "stream-json",
            "--output-format", "stream-json", "--print-timeout", f"{_TIMEOUT}s",
        ]
        with subprocess.Popen(
            command, cwd=workspace, shell=False, env=_environment(),
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **options
        ) as child, _guard(child):
            out, err = child.communicate((packet + "\n").encode("utf-8"), timeout=_TIMEOUT + 12)
            return child.returncode, out, err


def _unique(pairs):
    obj = dict(pairs)
    if len(pairs) != len(obj):
        raise ValueError
    return obj


def _read_review(model, code, stdout, stderr):
    if code or len(stdout) > 8 * 1024 * 1024 or _WARN.search(stderr.decode("utf-8")):
        raise ValueError
    lines = stdout.decode("utf-8-sig").split("\n")
    events = [json.loads(line, object_pairs_hook=_unique) for line in lines if line.strip()]
    if len(events) < 2 or events[0]["event"] != "init" or events[-1]["event"] != "result":
        raise ValueError
    init = events[0]["init"]
    result = events[-1]["result"]
    cid = events[0]["conversation_id"]
    if not isinstance(cid, str) or not cid.strip():
        raise ValueError
    if init["model"] != model or init["permission_mode"] != "strict":
        raise ValueError
    if result["conversation_id"] != cid or type(result["num_turns"]) is not int or result["num_turns"] != 1:
        raise ValueError
    if result["status"] != "SUCCESS" or result.get("model", model) != model:
        raise ValueError
    if any(e["event"] != "step_update" for e in events[1:-1]):
        raise ValueError
    for event in events:
        item = event[event["event"]]
        for obj in (event, item):
            if obj.get("error") or obj.get("conversation_id", cid) != cid or obj.get("tool_calls"):
                raise ValueError
            if obj.get("state", "").upper() in {"FAILED", "ERROR", "CANCELED", "CANCELLED", "ABORTED"}:
                raise ValueError
            if re.search(r"tool|subagent", obj.get("step_type", ""), re.IGNORECASE):
                raise ValueError
            if any(k in obj for k in ("tool_info", "subagent_info", "tool_name")):
                raise ValueError
    text = result["response"]
    if not isinstance(text, str) or not text.strip() or "\0" in text:
        raise ValueError
    text.encode("utf-8")
    return {"model": init["model"], "text": text.strip()}


def valid_model(seat, model):
    return seat in ("claude", "gemini") and isinstance(model, str) and bool(re.fullmatch(
        seat + r"-[a-z0-9][a-z0-9.-]{0,110}", model
    ))


def ask(seat: str, model: str, prompt: str) -> dict:
    """Make one explicit request. Do not retry, switch providers or echo diagnostics."""
    if not valid_model(seat, model):
        raise ValueError("Use an explicit matching Gemini or Claude model from agy models.")
    if not isinstance(prompt, str) or not prompt.strip() or "\0" in prompt:
        raise ValueError("Provide one nonempty text prompt.")
    executable = _locate()
    if not executable:
        raise RuntimeError("Antigravity CLI unavailable. Check agy on PATH.")
    try:
        return _read_review(model, *_run(executable, model, prompt))
    except subprocess.TimeoutExpired:
        message = "Antigravity timed out. Check the original attempt before trying again."
    except Exception:
        # Diagnostics and parsing errors may contain private data. Discard the exception.
        message = "Unverified Antigravity review. Check login, model, limits and CLI compatibility."
    raise RuntimeError(message)
