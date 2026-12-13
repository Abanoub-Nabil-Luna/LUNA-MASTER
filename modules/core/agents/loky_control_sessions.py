"""Review and safe replay of computer-control sessions (catalog: LOKY-080
وضع المراقب الهادئ via observe_last_session/summarize_observation).

Every visual computer-agent run writes a JSONL log under ``agent_logs/``.
This module turns that log into something the user can inspect and, with an
explicit confirmation, re-run safely: only non-sensitive steps are replayed.
Anything that types text, presses keys, runs shell, drags, or touches a
sensitive target is skipped by design — replay is never a way around the
confirmation gates.
"""
from __future__ import annotations

import json
import re
import time
import webbrowser
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlsplit

import luna_gate  # الحد المركزي للصلاحيات — بدون بوابة/موافقة = رفض
from lok_web import WebError, validate_public_http_url
from loky_computer_agent import SENSITIVE, SECRET_TEXT
from modules.foundation.permissions import PermissionDenied

SAFE_ACTIONS = {"click", "double_click", "right_click", "move", "scroll", "wait", "open_app", "open_url"}
META_ACTIONS = {"done", "fail", "ask_user"}

DIAGNOSIS_SYSTEM_PROMPT = (
    "You are a calm Windows automation supervisor. You receive the JSONL timeline of a failed "
    "computer-agent session and, when available, the CURRENT screenshot. Answer in Arabic: "
    "1) what the agent was trying to do, 2) where it got stuck and the most likely cause "
    "(use the timeline and, if present, what is visible on screen), 3) 2-3 concrete next steps "
    "the user can take (rephrase the task, do one step manually, close a blocking dialog...). "
    "Never invent steps that are not in the timeline. Under 150 words."
)


def last_failed_session(log_dir: str | Path) -> dict | None:
    """Newest recorded session that finished without success, or None."""
    for session in list_sessions(log_dir, limit=25):
        if session.get("ok") is False:
            return session
    return None


def build_failure_context(path: str | Path, max_entries: int = 10) -> str:
    """Compact timeline (decisions + results + outcome) for a diagnosis prompt."""
    entries = load_session(path)
    pairs: list[dict] = []
    pending: dict | None = None
    for entry in entries:
        if isinstance(entry.get("action"), dict):
            if pending is not None:
                pairs.append(pending)
            pending = {"step": entry.get("step"), "action": entry["action"], "result": ""}
        elif isinstance(entry.get("result"), str) and pending is not None:
            pending["result"] = entry["result"]
            pairs.append(pending)
            pending = None
    if pending is not None:
        pairs.append(pending)
    finished = next((e for e in entries if "finished" in e), None)
    lines = [f"{p.get('step', '?')}. {describe_action(p['action'])}"
             + (f" -> {str(p['result'])[:120]}" if p.get("result") else "")
             for p in pairs[-max(1, int(max_entries)):]]
    if isinstance(finished, dict):
        lines.append(f"OUTCOME: {finished.get('finished', '')} (ok={finished.get('ok')})")
    return "\n".join(lines) or "(empty timeline)"


def capture_screen_jpeg(max_side: int = 1280, quality: int = 80) -> bytes:
    """One screenshot as JPEG bytes; ImportError means the optional stack is missing."""
    import io
    import mss
    from PIL import Image
    with mss.mss() as capture:
        monitor = capture.monitors[1]
        shot = capture.grab(monitor)
        image = Image.frombytes("RGB", shot.size, shot.rgb)
    image.thumbnail((max_side, max_side))
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=quality)
    return buffer.getvalue()


def diagnose_failure(path: str | Path, vision: Callable[[str, str, bytes], str],
                     screenshot: Callable[[], bytes] | None = capture_screen_jpeg) -> str:
    """Explain why a control session failed, from its timeline and optionally the live screen.

    ``screenshot`` is injectable: passing None runs log-only (used in privacy mode,
    when the optional capture stack is missing, and in tests).
    """
    context = build_failure_context(path)
    screen_note = ""
    jpeg: bytes | None = None
    if screenshot is None:
        screen_note = "\n\n(No screenshot available; diagnose from the timeline only.)"
    else:
        try:
            jpeg = screenshot()
            screen_note = "\n\nThe current screenshot is attached; use it if it clarifies the failure."
        except ImportError:
            screen_note = "\n\n(No screenshot available; diagnose from the timeline only.)"
    prompt = ("FAILED SESSION TIMELINE:\n" + context + screen_note
              + "\n\nExplain the failure and the next steps in Arabic.")
    if jpeg is not None:
        return vision(DIAGNOSIS_SYSTEM_PROMPT, prompt, jpeg)
    return vision(DIAGNOSIS_SYSTEM_PROMPT, prompt, b"")


def list_sessions(log_dir: str | Path, limit: int = 10) -> list[dict]:
    """Return recorded agent sessions, newest first, with quick step counts."""
    root = Path(log_dir)
    if not root.is_dir():
        return []
    sessions: list[dict] = []
    for path in sorted(root.glob("agent_*.jsonl"), key=lambda p: (p.stat().st_mtime, p.name), reverse=True):
        entries = _load_entries(path)
        actions = [e for e in entries if isinstance(e.get("action"), dict)]
        finished = next((e for e in entries if "finished" in e), None)
        sessions.append({
            "name": path.name,
            "path": str(path),
            "steps": len(actions),
            "ok": bool(finished.get("ok")) if isinstance(finished, dict) else None,
            "mtime": path.stat().st_mtime,
        })
        if len(sessions) >= max(1, int(limit)):
            break
    return sessions


def observe_last_session(log_dir: str | Path) -> dict | None:
    """وضع المراقب الهادئ: حالة أحدث جلسة تحكم (حتى لو لسه شغّالة) بلا أي تدخل."""
    sessions = list_sessions(log_dir, limit=1)
    if not sessions:
        return None
    latest = sessions[0]
    entries = _load_entries(Path(latest["path"]))
    actions = [e["action"] for e in entries if isinstance(e.get("action"), dict)]
    results = {e.get("step"): e.get("result") for e in entries if isinstance(e.get("result"), str)}
    last_action = actions[-1] if actions else None
    last_result = next((results.get(e.get("step")) for e in reversed(entries)
                        if isinstance(e.get("action"), dict) and results.get(e.get("step"))), None)
    return {
        "name": latest["name"],
        "path": latest["path"],
        "steps_done": latest["steps"],
        "running": latest["ok"] is None,
        "ok": latest["ok"],
        "last_action": last_action,
        "last_result": last_result,
    }


def summarize_observation(observation: dict) -> str:
    """ملخص عربي هادئ لحالة الجلسة — يُقرأ في الشات بدون مقاطعة المستخدم."""
    if not observation:
        return "مفيش جلسات تحكم شغّالة أو مسجّلة لسه."
    state = ("جلسة شغّالة دلوقتي" if observation.get("running")
             else "جلسة اكتملت بنجاح" if observation.get("ok")
             else "جلسة متوقفة بفشل")
    lines = [f"👁️ {state}: «{observation.get('name', '؟')}» — {observation.get('steps_done', 0)} خطوة حتى الآن."]
    if observation.get("last_action") is not None:
        last = describe_action(observation["last_action"])
        mark = "🔒" if classify_action(observation["last_action"]) == "sensitive" else "🟢"
        lines.append(f"آخر إجراء {mark}: {last}")
        if observation.get("last_result"):
            lines.append(f"النتيجة: {str(observation['last_result'])[:120]}")
    return "\n".join(lines)


def _load_entries(path: Path) -> list[dict]:
    entries: list[dict] = []
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                data = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(data, dict):
                entries.append(data)
    except OSError:
        return []
    return entries


def load_session(path: str | Path) -> list[dict]:
    """Parse one session log; corrupt lines are skipped, not fatal."""
    return _load_entries(Path(path))


def classify_action(act: dict) -> str:
    """Return 'safe' when the action may be re-run without a live confirmation.

    Anything involving text input, keyboard presses, shell, drag, or a
    sensitive keyword is classified 'sensitive' and never replayed.
    """
    if not isinstance(act, dict):
        return "sensitive"
    name = str(act.get("action", ""))
    if not name or name in META_ACTIONS:
        return "sensitive"
    if str(act.get("risk", "")).lower() == "high":
        return "sensitive"
    if name not in SAFE_ACTIONS:
        return "sensitive"
    haystack = " ".join(str(act.get(k, "")) for k in ("target", "name", "url", "thought"))
    if SENSITIVE.search(haystack):
        return "sensitive"
    if name == "type" and SECRET_TEXT.search(str(act.get("text", ""))):
        return "sensitive"
    if name == "open_url" and not re.match(r"^https?://", str(act.get("url", "")), re.I):
        return "sensitive"
    return "safe"


def classify_entry(entry: dict) -> str:
    """Classify a raw log entry: only decided-action entries carry a class."""
    action = entry.get("action")
    if not isinstance(action, dict):
        return "meta"
    return classify_action(action)


def build_replay_plan(entries: list[dict]) -> dict:
    """Extract the safe, replayable action list plus honest skip counts."""
    actions: list[dict] = []
    replayable = skipped = 0
    for entry in entries:
        action = entry.get("action")
        if not isinstance(action, dict):
            continue
        if classify_action(action) == "safe":
            actions.append(action)
            replayable += 1
        else:
            skipped += 1
    return {"actions": actions, "replayable": replayable, "skipped": skipped,
            "total": replayable + skipped}


def filter_safe_actions(actions: list[dict]) -> list[dict]:
    """Filter raw action dicts down to the steps a replay would actually run.

    Single source of truth for the safe subset, shared by SessionReplayer,
    the confirmation preview, and the automation runner so a preview can
    never claim an action that the replayer would skip.
    """
    return [a for a in actions if isinstance(a, dict) and classify_action(a) == "safe"]


def _display_replay_url(url: str) -> str:
    """Return a display/log-safe URL; query values, fragments and credentials never escape."""
    try:
        parts = urlsplit(str(url or "").strip())
        if parts.scheme.lower() not in {"http", "https"} or not parts.hostname:
            return "[رابط محجوب]"
        if parts.username or parts.password:
            return "[رابط محجوب]"
        host = parts.hostname
        if parts.port:
            host = f"{host}:{parts.port}"
        return f"{parts.scheme.lower()}://{host}{parts.path or '/'}"[:500]
    except (TypeError, ValueError):
        return "[رابط غير صالح]"


def _safe_replay_action_for_log(action: dict) -> dict:
    """Keep only non-secret replay fields in the secondary replay log."""
    name = str(action.get("action", ""))
    safe = {"action": name}
    if name in {"click", "double_click", "right_click", "move", "scroll"}:
        for key in ("x", "y", "dy"):
            value = action.get(key)
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                safe[key] = value
    elif name == "wait":
        value = action.get("seconds")
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            safe["seconds"] = value
    elif name == "open_app":
        safe["name"] = str(action.get("name", ""))[:120]
    elif name == "open_url":
        safe["url"] = _display_replay_url(action.get("url", ""))
    return safe


def _shorten_url(url: str, limit: int = 64) -> str:
    """Readable URL preview without query parameters or fragments."""
    display = _display_replay_url(url)
    if len(display) <= limit:
        return display
    return display[: limit - 13] + "\u2026" + display[-12:]


def build_replay_preview(actions: list[dict], max_items: int = 6) -> str:
    """Arabic confirmation preview of the exact steps a replay will execute.

    Shows the action-type counts, the application names that will be
    launched, and the URLs that will be opened (long URLs truncated
    readably; long lists capped with an honest remainder). Input must be
    the already-filtered safe plan (see filter_safe_actions) so the preview
    never promises an action that will not execute.
    """
    from collections import Counter

    counts: Counter = Counter()
    apps: list[str] = []
    urls: list[str] = []
    for act in actions:
        name = str(act.get("action", "?"))
        counts[name] += 1
        if name == "open_app":
            apps.append(str(act.get("name", "?")))
        elif name == "open_url":
            urls.append(_shorten_url(act.get("url", "?")))
    lines = ["أنواع الخطوات: "
             + ("، ".join(f"{name} ×{c}" for name, c in sorted(counts.items())) or "—")]
    if apps:
        shown = apps[:max_items]
        tail = f" (+{len(apps) - len(shown)} أخرى)" if len(apps) > len(shown) else ""
        lines.append("تطبيقات هتتفتح: " + "، ".join(shown) + tail)
    if urls:
        shown = urls[:max_items]
        lines.append("روابط هتتفتح:")
        lines.extend(f"  • {u}" for u in shown)
        if len(urls) > len(shown):
            lines.append(f"  … و{len(urls) - len(shown)} رابط آخر.")
    return "\n".join(lines)


def describe_action(act: dict) -> str:
    name = str(act.get("action", "?"))
    if name == "open_url":
        detail = _display_replay_url(act.get("url", ""))[:100]
    else:
        extra = {"type": "text", "key": "keys", "shell": "command", "open_app": "name"}.get(name)
        detail = str(act.get(extra, ""))[:60] if extra else ""
    target = str(act.get("target", ""))[:60]
    return " ".join(part for part in (name, target, detail) if part)


def summarize_session(path: str | Path, max_lines: int = 12) -> str:
    """Arabic human-readable review of one recorded session."""
    entries = load_session(path)
    actions = [e for e in entries if isinstance(e.get("action"), dict)]
    if not actions:
        return "الجلسة دي مفيهاش خطوات مسجّلة قابلة للمراجعة."
    plan = build_replay_plan(entries)
    finished = next((e for e in entries if "finished" in e), None)
    outcome = "?"
    if isinstance(finished, dict):
        outcome = "اكتملت ✅" if finished.get("ok") else "لم تكتمل ⚠️"
    lines = [
        f"الجلسة: {Path(path).name}",
        f"النتيجة: {outcome} • خطوات مُنفَّذة: {len(actions)}",
        f"آمنة قابلة لإعادة التشغيل: {plan['replayable']} • حساسة (هتتخطى دايمًا): {plan['skipped']}",
        "",
        "تسلسل الخطوات:",
    ]
    for index, entry in enumerate(actions[: max(1, int(max_lines))], start=1):
        marker = "🟢" if classify_entry(entry) == "safe" else "🔒"
        lines.append(f"{index}. {marker} {describe_action(entry['action'])}")
    if len(actions) > max_lines:
        lines.append(f"… و{len(actions) - max_lines} خطوة أخرى.")
    return "\n".join(lines)


class SessionReplayer:
    """Re-run the safe subset of a recorded session, step by step.

    Driver needs: ``size()``, ``click``, ``move``, ``scroll``. App opening goes
    through the same allow-listed launcher the agent uses, and both ``open_app``
    and ``open_url`` are centrally authorized through ``luna_gate`` immediately
    before their side effects (agent-origin by default — a replay re-executes
    agent-decided actions). Every step and the final outcome are appended to a
    replay JSONL log.
    """

    def __init__(self, driver: Any, plan_actions: list[dict],
                 launch_app: Callable[[str], tuple[bool, str]] | None = None,
                 progress: Callable[[str], None] = lambda s: None,
                 should_stop: Callable[[], bool] = lambda: False,
                 log_dir: str | Path | None = None, step_delay: float = 0.7,
                 gate_origin: str = "agent") -> None:
        self.driver = driver
        self.actions = [a for a in plan_actions if isinstance(a, dict) and classify_action(a) == "safe"]
        self.launch_app = launch_app
        self.progress = progress
        self.should_stop = should_stop
        self.step_delay = step_delay
        # Origin used for central authorization of replayed open_app/open_url.
        # Default 'agent' is truthful: replayed steps are agent-decided actions
        # being re-executed automatically. This parameter exists so trusted
        # caller code (main.py) could inject a different origin if the owner
        # later decides on a different replay authorization policy — it must
        # never be derived from replayed payload data.
        self.gate_origin = str(gate_origin)
        self.log_path: Path | None = None
        if log_dir:
            Path(log_dir).mkdir(parents=True, exist_ok=True)
            self.log_path = Path(log_dir) / f"replay_{datetime.now():%Y%m%d_%H%M%S}.jsonl"

    def _log(self, entry: dict) -> None:
        if not self.log_path:
            return
        record = {"time": datetime.now().isoformat(timespec="seconds"), **entry}
        try:
            with self.log_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        except OSError:
            pass

    def _to_px(self, x: Any, y: Any) -> tuple[int, int]:
        w, h = self.driver.size()
        fx = max(0.0, min(1000.0, float(x)))
        fy = max(0.0, min(1000.0, float(y)))
        return (max(2, min(w - 3, round(fx / 1000 * (w - 1)))),
                max(2, min(h - 3, round(fy / 1000 * (h - 1)))))

    def _execute(self, act: dict) -> str:
        name = act["action"]
        d = self.driver
        if name in ("click", "double_click", "right_click", "move"):
            x, y = self._to_px(act["x"], act["y"])
            if name == "move":
                d.move(x, y)
            else:
                d.click(x, y, button="right" if name == "right_click" else "left",
                        clicks=2 if name == "double_click" else 1)
            return f"{name} at ({x},{y})"
        if name == "scroll":
            x, y = self._to_px(act.get("x", 500), act.get("y", 500))
            d.scroll(x, y, max(-20, min(20, int(act.get("dy", 3)))))
            return "scrolled"
        if name == "wait":
            time.sleep(max(0.5, min(10.0, float(act.get("seconds", 2)))))
            return "waited"
        if name == "open_app":
            if not self.launch_app:
                return "refused: app launcher unavailable"
            # Central gate immediately before execution. A replay re-executes
            # actions that were originally decided by the AI agent, so the
            # truthful origin is 'agent' — the same rule the ComputerAgent
            # applies to the identical side effect. The user's pre-replay
            # confirmation is a separate UI safeguard and does not substitute
            # central authorization.
            try:
                luna_gate.require("app_control", str(act.get("name", "")),
                                  origin=self.gate_origin)
            except PermissionDenied as gate_error:
                return f"DENIED by central permissions: {gate_error}"
            ok, msg = self.launch_app(str(act.get("name", "")))
            return ("opened: " if ok else "failed: ") + str(msg)[:120]
        if name == "open_url":
            url = str(act.get("url", "")).strip()
            try:
                validate_public_http_url(url)
            except WebError as web_error:
                return f"refused: unsafe or non-public URL ({web_error})"
            # The central approval description omits query values and fragments,
            # while the exact URL is still sent to the browser after approval.
            # This prevents credentials/session tokens from entering approval logs.
            try:
                luna_gate.require(
                    "browser",
                    _display_replay_url(url),
                    origin=self.gate_origin,
                )
            except PermissionDenied as gate_error:
                return f"DENIED by central permissions: {gate_error}"
            webbrowser.open(url)
            return "opened url"
        return f"refused: {name} is not replayable"

    def run(self) -> str:
        total = len(self.actions)
        if not total:
            return "مفيش خطوات آمنة لإعادة التشغيل في الجلسة دي."
        attempted = 0
        denied = 0
        for index, act in enumerate(self.actions, start=1):
            if self.should_stop():
                self._log({
                    "replay_outcome": "STOPPED_BY_USER",
                    "verification": "unverified",
                    "attempted": attempted,
                    "denied": denied,
                    "total": total,
                })
                return (
                    f"⏹️ توقفت محاولة إعادة التشغيل بعد {attempted} من {total} خطوة. "
                    "لم يتم التحقق من النتيجة النهائية."
                )
            self.progress(f"إعادة خطوة {index}/{total}: {describe_action(act)}")
            self._log({"step": index, "action": _safe_replay_action_for_log(act)})
            try:
                result = self._execute(act)
            except Exception as exc:
                result = f"error {type(exc).__name__}: {str(exc)[:150]}"
            if result.startswith("DENIED by central permissions"):
                denied += 1
            self._log({"step": index, "result": result})
            attempted += 1
            if index < total and self.step_delay > 0:
                time.sleep(self.step_delay)
        self._log({
            "replay_outcome": "COMPLETED_UNVERIFIED",
            "verification": "unverified",
            "attempted": attempted,
            "denied": denied,
            "total": total,
        })
        summary = (
            f"انتهت محاولة إعادة التشغيل: تمت محاولة {attempted} خطوة آمنة "
            "(COMPLETED_UNVERIFIED)."
            + (f"\n⛔ {denied} خطوة اترفضت من صلاحيات النظام المركزية." if denied else "")
            + "\nلم يتم التحقق بشكل مستقل من تحقق الهدف النهائي؛ افحص التطبيق قبل اعتبار المهمة مكتملة."
            + (f"\nالسجل: {self.log_path.name}" if self.log_path else "")
        )
        return summary
