# -*- coding: utf-8 -*-
"""ذكاء الوقت (النظام 38): تحليل وتوزيع محلي فوق مكوّنات زمنية موجودة.

بناء على ما هو موجود أصلًا كما يطلب التدقيق — السلسلة الدراسية
(loky_streak) ومهام بمواعيد وجلسات تركيز مسجّلة محليًا — دون نظام
مستقل مكرر: خطة كتل تركيز ليوم، وسجل جلسات أسبوعي، واقتراح قواعده صريحة.

قاعدة الصدق: الغائب يظهر «غير متاح»، والمواعيد غير القابلة للتحليل
تُتجاهل بلا تخمين، ولا يُخترع أي رقم في الخطة أو التقرير.
"""
from __future__ import annotations

import json
import os
import threading
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

FEATURE_ID = "LOKY-038"
FEATURE_NAME = "ذكاء الوقت"

MAX_SESSION_MINUTES = 24 * 60
MAX_LABEL_CHARS = 120
_MAX_SESSIONS = 2000
_MAX_STORE_BYTES = 1024 * 1024
_MAX_TASKS = 1000


def _aware(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def parse_due(value) -> datetime | None:
    """موعد قابل للتحليل -> datetime؛ غير القابل -> None (لا تخمين)."""
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return _aware(value)
    try:
        return _aware(datetime.fromisoformat(str(value).replace("Z", "+00:00")))
    except ValueError:
        return None


def day_plan(now, tasks, *, focus_minutes=50, max_blocks=4) -> dict:
    """خطة كتل تركيز ليوم واحد: المتأخر أولاً ثم مواعيد اليوم ثم بلا موعد."""
    moment = _aware(now or datetime.now(timezone.utc))
    focus = int(focus_minutes)
    if not 20 <= focus <= 120:
        raise ValueError("كتلة التركيز بين 20 و120 دقيقة.")
    blocks_limit = int(max_blocks)
    if not 1 <= blocks_limit <= 8:
        raise ValueError("عدد كتل التركيز بين 1 و8.")
    if not isinstance(tasks, list):
        raise ValueError("المهام قائمة قواميس.")
    if len(tasks) > _MAX_TASKS:
        raise ValueError(f"خطة اليوم تقبل حتى {_MAX_TASKS} مهمة.")
    
    end_of_day = moment.replace(hour=23, minute=59, second=59, microsecond=0)
    rows = []
    for task in tasks:
        if not isinstance(task, dict):
            continue
        content = str(task.get("content", "") or "").strip()
        if len(content) > MAX_LABEL_CHARS * 4:
            content = content[:MAX_LABEL_CHARS * 4]
        if not content or task.get("done"):
            continue
        due = parse_due(task.get("due"))
        if due is not None and due < moment:
            rank, bucket = 0, "overdue"
        elif due is not None and due <= end_of_day:
            rank, bucket = 1, "today"
        elif due is None:
            rank, bucket = 2, "unscheduled"
        else:
            rank, bucket = 3, "upcoming"
        rows.append({
            "content": content,
            "due": due.isoformat() if due else None,
            "bucket": bucket,
            "_rank": rank,
            "_due": due if due is not None else datetime.max.replace(tzinfo=timezone.utc),
        })
    rows.sort(key=lambda row: (row["_rank"], row["_due"]))

    blocks: list[dict] = []
    unplanned: list[dict] = []
    for row in rows:
        if len(blocks) < blocks_limit:
            offset = timedelta(minutes=len(blocks) * (focus + 10))
            blocks.append({
                "order": len(blocks) + 1,
                "content": row["content"],
                "due": row["due"],
                "bucket": row["bucket"],
                "minutes": focus,
                "start": (moment + offset).isoformat(timespec="minutes"),
            })
        else:
            unplanned.append({"content": row["content"], "due": row["due"], "bucket": row["bucket"]})

    lines = [f"خطة اليوم ({moment.date().isoformat()}): {len(blocks)} كتلة تركيز × {focus} دقيقة."]
    for block in blocks:
        clock = block["start"][11:16]
        suffix = " (متأخر عن موعده)" if block["bucket"] == "overdue" else ""
        lines.append(f"{block['order']}. {clock} -> {block['content']}{suffix}")
    if unplanned:
        lines.append(f"و{len(unplanned)} مهمة تظل بلا كتلة اليوم — لا إخفاء ولا وعد زائف.")
    return {
        "date": moment.date().isoformat(),
        "focus_blocks": blocks,
        "unplanned": unplanned,
        "text": "\n".join(lines),
    }


class TimeLedger:
    """سجل جلسات تركيز محلي (JSON) — جلسات حقيقية فقط بلا توليد أرقام."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self._lock = threading.RLock()

    def _load(self) -> list[dict]:
        if self.path.is_symlink():
            raise ValueError("ملف سجل الوقت لا يجوز أن يكون رابطًا رمزيًا.")
        if not self.path.exists():
            return []
        if self.path.stat().st_size > _MAX_STORE_BYTES:
            raise ValueError("ملف سجل الوقت تجاوز حد الحجم الآمن.")
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError) as exc:
            raise ValueError("ملف سجل الوقت تالف؛ لم يتم استبداله تلقائيًا.") from exc
        if not isinstance(data, dict) or not isinstance(data.get("sessions"), list):
            raise ValueError("بنية سجل الوقت غير صالحة.")
        if len(data["sessions"]) > _MAX_SESSIONS:
            raise ValueError("عدد جلسات الوقت يتجاوز الحد الآمن.")
        valid: list[dict] = []
        for item in data["sessions"]:
            if not isinstance(item, dict):
                continue
            when = parse_due(item.get("when"))
            minutes = item.get("minutes")
            label = item.get("label")
            if when is None or not isinstance(minutes, int) or isinstance(minutes, bool):
                continue
            if not 1 <= minutes <= MAX_SESSION_MINUTES:
                continue
            if not isinstance(label, str) or len(label) > MAX_LABEL_CHARS:
                continue
            valid.append({
                "when": when.isoformat(timespec="seconds"),
                "minutes": minutes,
                "label": label,
            })
        return sorted(valid, key=lambda item: item["when"])[-_MAX_SESSIONS:]

    def _save(self, sessions: list[dict]) -> None:
        if len(sessions) > _MAX_SESSIONS:
            raise ValueError("تم بلوغ الحد الأقصى لجلسات الوقت.")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.path.parent.is_symlink() or self.path.is_symlink():
            raise ValueError("مسار سجل الوقت لا يجوز أن يحتوي رابطًا رمزيًا.")
        encoded = json.dumps({"sessions": sessions}, ensure_ascii=False, indent=2)
        if len(encoded.encode("utf-8")) > _MAX_STORE_BYTES:
            raise ValueError("سجل الوقت تجاوز حد الحجم الآمن.")
        tmp = self.path.with_name(f".{self.path.name}.{uuid.uuid4().hex}.tmp")
        try:
            with tmp.open("x", encoding="utf-8") as stream:
                stream.write(encoded)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(tmp, self.path)
        finally:
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass

    def add_session(self, minutes, label, when=None) -> dict:
        if not isinstance(minutes, int) or isinstance(minutes, bool):
            raise ValueError("مدة الجلسة عدد دقائق صحيح.")
        if not 1 <= minutes <= MAX_SESSION_MINUTES:
            raise ValueError(f"مدة الجلسة بين 1 و{MAX_SESSION_MINUTES} دقيقة.")
        clean_label = str(label or "").strip() or "تركيز"
        if len(clean_label) > MAX_LABEL_CHARS:
            raise ValueError(f"اسم الجلسة لا يتجاوز {MAX_LABEL_CHARS} حرفًا.")
        if when is not None and not isinstance(when, datetime):
            raise ValueError("تاريخ الجلسة يجب أن يكون datetime.")
        moment = _aware(when or datetime.now(timezone.utc))
        now = _aware(datetime.now(moment.tzinfo))
        if moment > now + timedelta(minutes=5):
            raise ValueError("لا يمكن تسجيل جلسة تركيز في المستقبل.")
        session = {
            "when": moment.isoformat(timespec="seconds"),
            "minutes": minutes,
            "label": clean_label,
        }
        with self._lock:
            sessions = self._load()
            if len(sessions) >= _MAX_SESSIONS:
                raise ValueError("تم بلوغ الحد الأقصى لجلسات الوقت.")
            sessions.append(session)
            sessions = sorted(sessions, key=lambda item: item["when"])[-_MAX_SESSIONS:]
            self._save(sessions)
            return dict(session)

    def weekly_report(self, now=None) -> dict:
        moment = _aware(now or datetime.now(timezone.utc))
        start = (moment - timedelta(days=6)).replace(hour=0, minute=0, second=0, microsecond=0)
        per_day: dict[str, int] = {}
        count = 0
        with self._lock:
            sessions = self._load()
        for session in sessions:
            try:
                when = _aware(datetime.fromisoformat(session["when"]))
                when_local = when.astimezone(moment.tzinfo)
                minutes = session["minutes"]
            except (KeyError, TypeError, ValueError):
                continue
            if when_local < start or when_local > moment:
                continue
            count += 1
            day = when_local.date().isoformat()
            per_day[day] = per_day.get(day, 0) + minutes
        total = sum(per_day.values())
        best_day = max(per_day, key=lambda k: per_day[k]) if per_day else None
        return {
            "week_start": start.date().isoformat(),
            "sessions": count,
            "total_minutes": total,
            "per_day": per_day,
            "best_day": best_day,
            "average_minutes": round(total / count) if count else 0,
        }

    def report_text(self, now=None) -> str:
        report = self.weekly_report(now)
        if not report["sessions"]:
            return "مفيش جلسات تركيز مسجلة الأسبوع — أول جلسة قصيرة النهارده تبدأ السجل بصدق."
        lines = [
            f"⏱️ آخر 7 أيام: {report['total_minutes']} دقيقة تركيز في {report['sessions']} جلسة.",
            f"📊 متوسط الجلسة: {report['average_minutes']} دقيقة.",
        ]
        if report["best_day"]:
            lines.append(f"🏆 أفضل يوم: {report['best_day']} ({report['per_day'][report['best_day']]} دقيقة).")
        return "\n".join(lines)


def streak_lines(streak_summary) -> list[str]:
    """أسطر من ملخص السلسلة الدراسية المحقون — بلا ملخص يظهر «غير متاح»."""
    if not isinstance(streak_summary, dict):
        return ["• السلسلة الدراسية: غير متاح الآن."]
    current = streak_summary.get("current")
    if not isinstance(current, int) or isinstance(current, bool):
        return ["• السلسلة الدراسية: غير متاح الآن."]
    lines = [f"• السلسلة الدراسية: {current} يوم متتالي."]
    if current and streak_summary.get("studied_today") is False:
        lines.append(f"• راجع بطاقة واحدة قبل نهاية اليوم لتحمي سلسلة الـ {current} يوم.")
    return lines


def suggest(now=None, *, weekly_minutes=None, streak_summary=None) -> dict:
    """اقتراح كتلة تركيز من قواعد صريحة على بيانات محقونة — لا أرقام مخترعة."""
    _aware(now or datetime.now(timezone.utc))
    if weekly_minutes is None:
        minutes, reason = 25, "بلا سجل أسبوعي بعد — ابدأ بكتلة قصيرة قابلة للإنجاز."
    elif weekly_minutes < 100:
        minutes, reason = 25, "أسبوعك خفيف — كتلتان قصيرتان أفضل من طموح متقطع."
    elif weekly_minutes < 400:
        minutes, reason = 50, "إيقاعك مستقر — حافظ عليه بكتلة قياسية."
    else:
        minutes, reason = 50, "أسبوعك كثيف — لا تزد، حفظ الإيقاع أهم من الزيادة."
    lines = [f"اقتراح كتلة التركيز: {minutes} دقيقة — {reason}"] + streak_lines(streak_summary)
    return {"minutes": minutes, "reason": reason, "text": "\n".join(lines)}
