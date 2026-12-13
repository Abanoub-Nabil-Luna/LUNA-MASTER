"""محرك التذكيرات والإشعارات الاستباقية الخاص بـ LOK.

واجهة متوافقة مع main.py: ProactiveEngine, add_reminder,
add_recurring_reminder, pause_reminder, resume_reminder, list_reminders,
cancel_reminder, send_notification, shutdown. يدعم Cron اختياريًا.
"""
from __future__ import annotations

import json
import os
import re
import tempfile
import threading
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from PySide6.QtCore import QObject, QTimer, Signal, Slot
from PySide6.QtWidgets import QApplication, QSystemTrayIcon, QMessageBox


BASE_DIR = Path(__file__).resolve().parents[2]
REMINDERS_PATH = BASE_DIR / "reminders.json"
CHECK_INTERVAL_MS = 15_000
MAX_REMINDER_TEXT = 2_000


class RecurrenceDependencyError(ValueError):
    """A recurrence needs an optional parser or IANA timezone database that is missing."""


_WEEKDAYS = {
    "monday": 0, "mon": 0, "الاثنين": 0,
    "tuesday": 1, "tue": 1, "الثلاثاء": 1,
    "wednesday": 2, "wed": 2, "الاربعاء": 2,
    "thursday": 3, "thu": 3, "الخميس": 3,
    "friday": 4, "fri": 4, "الجمعه": 4,
    "saturday": 5, "sat": 5, "السبت": 5,
    "sunday": 6, "sun": 6, "الاحد": 6,
}


def _normalize_schedule_text(value: str) -> str:
    text = str(value or "").strip().lower().translate(
        str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
    )
    text = re.sub(r"[\u064b-\u065f\u0670\u0640]", "", text)
    return text.translate(str.maketrans({
        "أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي", "ة": "ه",
    }))


def _parse_schedule_clock(text: str) -> str:
    match = re.search(
        r"(?:الساعه|at)\s*(\d{1,2})(?::(\d{2}))?\s*"
        r"(صباحا|صباح|مساء|مساءا|am|pm)?",
        text,
        re.I,
    )
    if not match:
        raise ValueError("حدد وقتًا واضحًا مثل «الساعة 9:30 مساء».")
    hour = int(match.group(1))
    minute = int(match.group(2) or 0)
    suffix = (match.group(3) or "").lower()
    if suffix in {"مساء", "مساءا", "pm"} and 1 <= hour <= 11:
        hour += 12
    elif suffix in {"صباح", "صباحا", "am"} and hour == 12:
        hour = 0
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        raise ValueError("وقت التكرار غير صحيح.")
    return f"{hour:02d}:{minute:02d}"


def _cron_expression(value: str) -> str | None:
    """Recognize an explicit five-field cron expression without guessing natural language."""
    raw = str(value or "").strip()
    if raw.lower().startswith("cron:"):
        raw = raw.split(":", 1)[1].strip()
    elif raw.lower().startswith("cron "):
        raw = raw[5:].strip()
    fields = raw.split()
    if len(fields) != 5:
        return None
    if not all(re.fullmatch(r"[0-9*/?,\-LW#]+", field, re.I) for field in fields):
        return None
    return " ".join(fields)


def _simple_cron_fields(expression: str) -> tuple[str, str] | None:
    fields = expression.split()
    if len(fields) != 5 or fields[2:] != ["*", "*", "*"]:
        return None
    minute, hour = fields[:2]
    if minute != "*" and (not minute.isdigit() or not 0 <= int(minute) <= 59):
        return None
    if hour != "*" and (not hour.isdigit() or not 0 <= int(hour) <= 23):
        return None
    return minute, hour


def _validated_time_zone(value: Any) -> str | None:
    if value in (None, ""):
        return None
    name = str(value).strip()
    if not name or len(name) > 100 or any(ord(char) < 32 for char in name):
        raise ValueError("منطقة التوقيت غير صالحة.")
    try:
        ZoneInfo(name)
    except ZoneInfoNotFoundError:
        raise RecurrenceDependencyError(
            f"منطقة التوقيت {name} تحتاج قاعدة IANA time-zone. على Windows ثبّت tzdata الاختيارية."
        ) from None
    return name


def validate_recurrence_rule(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError("قاعدة التكرار غير صالحة.")
    kind = str(value.get("kind", "")).strip().lower()
    zone_name = _validated_time_zone(value.get("time_zone"))
    if kind == "rrule":
        expression = str(value.get("expression", "") or "").strip()
        if expression.upper().startswith("RRULE:"):
            expression = expression.split(":", 1)[1].strip()
        expression = expression.upper()
        allowed_properties = {
            "FREQ", "UNTIL", "COUNT", "INTERVAL", "BYSECOND", "BYMINUTE",
            "BYHOUR", "BYDAY", "BYMONTHDAY", "BYYEARDAY", "BYWEEKNO",
            "BYMONTH", "BYSETPOS", "WKST",
        }
        seen_properties = set()
        for segment in expression.split(";"):
            if "=" not in segment:
                raise ValueError("خاصية RRULE يجب أن تكون بصيغة KEY=VALUE.")
            property_name, property_value = segment.split("=", 1)
            if (
                property_name not in allowed_properties
                or not property_value
                or property_name in seen_properties
            ):
                raise ValueError("RRULE يحتوي على خاصية غير معروفة أو مكررة أو بلا قيمة.")
            seen_properties.add(property_name)
        if (
            not expression
            or len(expression) > 512
            or "\n" in expression
            or "\r" in expression
            or not re.fullmatch(r"[A-Z0-9=;,:+TZ.\-]+", expression)
            or not re.search(r"(?:^|;)FREQ=(?:SECONDLY|MINUTELY|HOURLY|DAILY|WEEKLY|MONTHLY|YEARLY)(?:;|$)", expression)
            or ("COUNT" in seen_properties and "UNTIL" in seen_properties)
        ):
            raise ValueError("RRULE يجب أن يكون سطر RFC 5545 واحدًا ويحتوي على FREQ صالحًا.")
        for numeric_property in ("COUNT", "INTERVAL"):
            if numeric_property in seen_properties:
                raw_number = next(
                    part.split("=", 1)[1]
                    for part in expression.split(";")
                    if part.startswith(numeric_property + "=")
                )
                if not raw_number.isdigit() or int(raw_number) <= 0:
                    raise ValueError(f"خاصية {numeric_property} يجب أن تكون عددًا صحيحًا موجبًا.")
        try:
            from dateutil.rrule import rrulestr
        except ImportError:
            pass
        else:
            sample_zone = ZoneInfo(zone_name) if zone_name else timezone.utc
            sample_start = datetime(2000, 1, 3, 9, 0, tzinfo=sample_zone)
            try:
                rrulestr(expression, dtstart=sample_start)
            except Exception:
                raise ValueError("قاعدة RRULE غير صالحة أو تحتوي على خاصية غير مدعومة.") from None
        result = {"kind": "rrule", "expression": expression}
        if zone_name:
            result["time_zone"] = zone_name
        raw_start = value.get("dtstart")
        if raw_start not in (None, ""):
            try:
                start = datetime.fromisoformat(str(raw_start).strip().replace("Z", "+00:00"))
            except (TypeError, ValueError):
                raise ValueError("DTSTART المحفوظ داخل قاعدة RRULE غير صالح.") from None
            if start.tzinfo is None:
                if zone_name:
                    zone = ZoneInfo(zone_name)
                    candidate = start.replace(tzinfo=zone, fold=0)
                    round_trip = candidate.astimezone(timezone.utc).astimezone(zone).replace(tzinfo=None)
                    if round_trip != start:
                        raise ValueError("DTSTART يقع في وقت محلي غير موجود بسبب الانتقال الصيفي.")
                    start = candidate
                else:
                    start = start.astimezone()
            elif zone_name:
                start = start.astimezone(ZoneInfo(zone_name))
            result["dtstart"] = start.isoformat()
        return result
    if kind == "cron":
        expression = _cron_expression(str(value.get("expression", "")))
        if not expression:
            raise ValueError("تعبير Cron يجب أن يحتوي على خمسة حقول صحيحة.")
        try:
            from croniter import croniter
        except ImportError:
            # Preserve advanced stored cron rules if the optional parser is absent.
            pass
        else:
            if not croniter.is_valid(expression):
                raise ValueError("تعبير Cron غير صالح.")
        result = {"kind": "cron", "expression": expression}
        if zone_name:
            result["time_zone"] = zone_name
        return result
    if kind == "interval":
        seconds = int(value.get("seconds", 0))
        if seconds < 60 or seconds > 365 * 24 * 3600:
            raise ValueError("الفاصل المتكرر يجب أن يكون من دقيقة إلى سنة.")
        result = {"kind": "interval", "seconds": seconds}
        if zone_name:
            result["time_zone"] = zone_name
        return result
    if kind in {"daily", "weekdays"}:
        clock = str(value.get("time", ""))
        if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", clock):
            raise ValueError("وقت التكرار غير صالح.")
        result = {"kind": kind, "time": clock}
        if zone_name:
            result["time_zone"] = zone_name
        return result
    if kind == "weekly":
        clock = str(value.get("time", ""))
        weekday = int(value.get("weekday", -1))
        if weekday < 0 or weekday > 6:
            raise ValueError("يوم الأسبوع غير صالح.")
        if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", clock):
            raise ValueError("وقت التكرار غير صالح.")
        result = {"kind": "weekly", "weekday": weekday, "time": clock}
        if zone_name:
            result["time_zone"] = zone_name
        return result
    raise ValueError("نوع التكرار غير مدعوم.")


def parse_recurrence_schedule(schedule: str, time_zone: str | None = None) -> dict[str, Any]:
    """Parse explicit Arabic/English repeat schedules without a cron dependency."""
    text = _normalize_schedule_text(schedule)
    if not text:
        raise ValueError("اكتب جدول التكرار المطلوب.")

    zone_name = _validated_time_zone(time_zone)
    raw_schedule = str(schedule or "").strip()
    rrule_expression = (
        raw_schedule.split(":", 1)[1].strip()
        if raw_schedule.upper().startswith("RRULE:")
        else raw_schedule
    )
    if rrule_expression.upper().startswith("FREQ="):
        return validate_recurrence_rule({
            "kind": "rrule", "expression": rrule_expression, "time_zone": zone_name
        })

    cron_expression = _cron_expression(schedule)
    if cron_expression:
        return validate_recurrence_rule({
            "kind": "cron", "expression": cron_expression, "time_zone": zone_name
        })

    interval = re.search(
        r"(?:كل|every)\s*(\d+)\s*"
        r"(ثانيه|ثواني|دقيقه|دقائق|minute|minutes|min|ساعه|ساعات|hour|hours|hr|hrs)",
        text,
        re.I,
    )
    if interval:
        amount = int(interval.group(1))
        unit = interval.group(2).lower()
        if unit in {"ثانيه", "ثواني"}:
            seconds = amount
        elif unit in {"دقيقه", "دقائق", "minute", "minutes", "min"}:
            seconds = amount * 60
        else:
            seconds = amount * 3600
        return validate_recurrence_rule({
            "kind": "interval", "seconds": seconds, "time_zone": zone_name
        })

    clock = _parse_schedule_clock(text)
    if re.search(r"(?:ايام\s+العمل|كل\s+يوم\s+عمل|weekdays|mon-fri)", text, re.I):
        return validate_recurrence_rule({"kind": "weekdays", "time": clock, "time_zone": zone_name})

    if re.search(r"(?:كل\s+اسبوع|اسبوعيا|weekly)", text, re.I):
        weekday = None
        for label, number in _WEEKDAYS.items():
            if re.search(rf"(?<!\w){re.escape(label)}(?!\w)", text, re.I):
                weekday = number
                break
        if weekday is None:
            raise ValueError(
                "حدد يوم الأسبوع أيضًا، مثل «كل أسبوع يوم الاثنين الساعة 9 صباحًا»."
            )
        return validate_recurrence_rule({
            "kind": "weekly", "weekday": weekday, "time": clock, "time_zone": zone_name
        })

    if re.search(r"(?:كل\s+يوم|يوميا|daily|every\s+day)", text, re.I):
        return validate_recurrence_rule({"kind": "daily", "time": clock, "time_zone": zone_name})

    raise ValueError(
        "لم أفهم جدول التكرار. استخدم مثلًا: «كل يوم الساعة 9 صباحًا»، "
        "«كل أسبوع يوم الاثنين الساعة 9»، أو «كل 30 دقيقة»."
    )


def next_recurrence_time(rule: dict[str, Any], after: datetime) -> datetime:
    """Return the next occurrence; IANA zones preserve wall-clock behavior across DST."""
    rule = validate_recurrence_rule(rule)
    zone_name = rule.get("time_zone")
    zone = ZoneInfo(zone_name) if zone_name else None
    reference = after.astimezone(zone) if zone else after.astimezone()
    kind = rule["kind"]
    if kind == "rrule":
        try:
            from dateutil.rrule import rrulestr
        except ImportError:
            raise RecurrenceDependencyError(
                "قواعد RRULE تحتاج الاعتماد الاختياري python-dateutil."
            ) from None
        raw_start = rule.get("dtstart")
        if raw_start:
            try:
                series_start = datetime.fromisoformat(str(raw_start).replace("Z", "+00:00"))
            except (TypeError, ValueError):
                raise ValueError("DTSTART المحفوظ داخل قاعدة RRULE غير صالح.") from None
            if zone is not None:
                if series_start.tzinfo is None:
                    series_start = series_start.replace(tzinfo=zone, fold=0)
                else:
                    series_start = series_start.astimezone(zone)
        else:
            series_start = reference
        try:
            recurrence = rrulestr(rule["expression"], dtstart=series_start)
            result = recurrence.after(reference, inc=False)
        except Exception:
            raise ValueError("تعذر حساب الموعد التالي من قاعدة RRULE.") from None
        if result is None:
            raise ValueError("انتهت كل مرات قاعدة RRULE المحددة.")
        if result.tzinfo is None and reference.tzinfo is not None:
            result = result.replace(tzinfo=reference.tzinfo)
        if zone is not None:
            return result.astimezone(zone)
        return result.astimezone(reference.tzinfo) if result.tzinfo else result
    if kind == "interval":
        # Intervals mean elapsed time, not a wall-clock jump across DST.
        return (
            reference.astimezone(timezone.utc) + timedelta(seconds=rule["seconds"])
        ).astimezone(reference.tzinfo)
    if kind == "cron":
        expression = rule["expression"]
        try:
            from croniter import croniter
        except ImportError:
            if zone is not None:
                raise RecurrenceDependencyError(
                    "تعبير Cron مع منطقة توقيت IANA يحتاج croniter."
                ) from None
            simple = _simple_cron_fields(expression)
            if simple is None:
                raise RecurrenceDependencyError(
                    "تعبير Cron هذا يحتاج croniter. ثبّت الاعتماد الاختياري من requirements-optional.txt."
                ) from None
            minute_field, hour_field = simple
            candidate = reference.replace(second=0, microsecond=0)
            if minute_field == "*" and hour_field == "*":
                return candidate + timedelta(minutes=1)
            if hour_field == "*":
                candidate = candidate.replace(minute=int(minute_field))
                return candidate if candidate > reference else candidate + timedelta(hours=1)
            target_hour = int(hour_field)
            if minute_field == "*":
                if reference.hour == target_hour:
                    next_minute = candidate + timedelta(minutes=1)
                    if next_minute.hour == target_hour:
                        return next_minute
                candidate = candidate.replace(hour=target_hour, minute=0)
            else:
                candidate = candidate.replace(hour=target_hour, minute=int(minute_field))
            return candidate if candidate > reference else candidate + timedelta(days=1)
        result = croniter(expression, reference).get_next(datetime)
        if result.tzinfo is None:
            result = result.replace(tzinfo=reference.tzinfo)
        return result.astimezone(reference.tzinfo)

    hour, minute = (int(part) for part in rule["time"].split(":"))
    if zone is None:
        candidate = reference.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if kind == "daily":
            return candidate if candidate > reference else candidate + timedelta(days=1)
        if kind == "weekly":
            days = (rule["weekday"] - reference.weekday()) % 7
            candidate += timedelta(days=days)
            return candidate if candidate > reference else candidate + timedelta(days=7)
        for offset in range(0, 8):
            candidate = reference.replace(
                hour=hour, minute=minute, second=0, microsecond=0
            ) + timedelta(days=offset)
            if candidate.weekday() < 5 and candidate > reference:
                return candidate
        raise ValueError("تعذر حساب الموعد المتكرر التالي.")

    def wall_candidate(day):
        wall = datetime(day.year, day.month, day.day, hour, minute)
        candidate = wall.replace(tzinfo=zone, fold=0)
        # Skip nonexistent spring-forward times. fold=0 chooses the earlier instant
        # for an ambiguous fall-back wall time.
        round_trip = (
            candidate.astimezone(timezone.utc).astimezone(zone).replace(tzinfo=None)
        )
        return candidate if round_trip == wall else None

    reference_utc = reference.astimezone(timezone.utc)
    for offset in range(0, 15):
        day = reference.date() + timedelta(days=offset)
        if kind == "weekly" and day.weekday() != rule["weekday"]:
            continue
        if kind == "weekdays" and day.weekday() >= 5:
            continue
        candidate = wall_candidate(day)
        if candidate is not None and candidate.astimezone(timezone.utc) > reference_utc:
            return candidate
    raise ValueError("تعذر حساب الموعد المتكرر التالي في منطقة التوقيت المحددة.")


class ProactiveEngine(QObject):
    """إدارة تذكيرات محفوظة محليًا وفحصها دوريًا داخل خيط واجهة Qt."""

    notification = Signal(str, str)
    notification_targeted = Signal(str, str, str)
    tray_notification_requested = Signal(str, str)
    reminder_due = Signal(str)
    reminder_due_for_session = Signal(str, str)
    reminders_changed = Signal(list)
    error_occurred = Signal(str)

    def __init__(self, parent: Optional[QObject] = None,
                 reminders_path: Optional[str | Path] = None,
                 check_interval_ms: int = CHECK_INTERVAL_MS):
        super().__init__(parent)
        # All tray access is marshalled to this QObject's Qt thread.
        self.tray_notification_requested.connect(self._show_tray_notification)
        self.reminders_path = Path(reminders_path or REMINDERS_PATH).expanduser().resolve()
        self._lock = threading.RLock()
        self._closed = False
        self._tray: Optional[QSystemTrayIcon] = None
        self._reminders = self._load_reminders()

        self._timer = QTimer(self)
        self._timer.setInterval(max(1_000, int(check_interval_ms)))
        self._timer.timeout.connect(self.check_reminders)
        self._timer.start()
        # التحقق عند بدء المحرك حتى لا يفوت تذكير حل موعده أثناء إغلاق التطبيق.
        QTimer.singleShot(0, self.check_reminders)

    @staticmethod
    def _normalize_datetime(value: Any, time_zone: str | None = None) -> datetime:
        if isinstance(value, datetime):
            parsed = value
        elif isinstance(value, str):
            parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        else:
            raise ValueError("موعد التذكير يجب أن يكون تاريخًا ووقتًا صالحين.")

        zone_name = _validated_time_zone(time_zone)
        if zone_name:
            zone = ZoneInfo(zone_name)
            if parsed.tzinfo is None:
                wall = parsed
                candidate = wall.replace(tzinfo=zone, fold=0)
                round_trip = (
                    candidate.astimezone(timezone.utc).astimezone(zone).replace(tzinfo=None)
                )
                if round_trip != wall:
                    raise ValueError("الوقت المحلي غير موجود بسبب الانتقال الصيفي في منطقة التوقيت المحددة.")
                # fold=0 selects the earlier instant when the wall time occurs twice.
                parsed = candidate
            else:
                parsed = parsed.astimezone(zone)
        elif parsed.tzinfo is None:
            parsed = parsed.astimezone()
        else:
            parsed = parsed.astimezone()
        return parsed

    @staticmethod
    def _now() -> datetime:
        return datetime.now().astimezone()

    def _load_reminders(self) -> list[dict[str, Any]]:
        try:
            if not self.reminders_path.exists():
                return []
            with self.reminders_path.open("r", encoding="utf-8") as file:
                data = json.load(file)
            if not isinstance(data, list):
                raise ValueError("ملف التذكيرات لا يحتوي على قائمة صحيحة.")
            valid = []
            for item in data:
                if not isinstance(item, dict):
                    continue
                text = str(item.get("message", item.get("text", item.get("title", "")))).strip()
                raw_time = item.get("date_time", item.get("time", item.get("when")))
                if not text or not raw_time:
                    continue
                zone_name = str(item.get("time_zone", "") or "").strip()[:100]
                try:
                    due = self._normalize_datetime(raw_time, zone_name or None)
                except RecurrenceDependencyError:
                    # The persisted ISO timestamp still identifies the exact instant;
                    # zone data is only needed to interpret a naive local wall time.
                    try:
                        due = self._normalize_datetime(raw_time)
                    except (TypeError, ValueError):
                        continue
                except (TypeError, ValueError):
                    continue
                raw_status = str(item.get("status", "")).strip().lower()
                is_done = bool(item.get("done", False)) or raw_status in {"done", "completed", "cancelled"}
                raw_history = item.get("history", [])
                if not isinstance(raw_history, list):
                    raw_history = []
                row = {
                    "id": str(item.get("id") or uuid.uuid4().hex),
                    "message": text[:MAX_REMINDER_TEXT],
                    "date_time": due.isoformat(),
                    "done": is_done,
                    "status": "done" if is_done else ("paused" if raw_status == "paused" else "active"),
                    "created_at": str(item.get("created_at") or self._now().isoformat()),
                    "history": [
                        str(value)[:80] for value in raw_history
                        if isinstance(value, str)
                    ][-20:],
                }
                if zone_name:
                    row["time_zone"] = zone_name
                target_session_id = str(item.get("target_session_id", "") or "").strip()
                if target_session_id and len(target_session_id) <= 128 and not any(
                    ord(char) < 32 for char in target_session_id
                ):
                    row["target_session_id"] = target_session_id
                repeat = item.get("repeat")
                if repeat is not None:
                    try:
                        row["repeat"] = validate_recurrence_rule(repeat)
                    except RecurrenceDependencyError:
                        # Keep a valid schedule visible and paused if optional zone
                        # data is missing; never silently discard a user's reminder.
                        if not isinstance(repeat, dict):
                            continue
                        legacy_rule = dict(repeat)
                        zone_name = str(legacy_rule.pop("time_zone", "") or "").strip()
                        try:
                            row["repeat"] = validate_recurrence_rule(legacy_rule)
                        except (TypeError, ValueError):
                            continue
                        row["repeat"]["time_zone"] = zone_name
                        row["status"] = "paused"
                        row["repeat_error"] = "timezone_data_required"
                    except (TypeError, ValueError):
                        continue
                    row["schedule_text"] = str(item.get("schedule_text", ""))[:160]
                    row["run_count"] = max(0, int(item.get("run_count", 0) or 0))
                    if item.get("last_fired_at"):
                        row["last_fired_at"] = str(item["last_fired_at"])[:80]
                valid.append(row)
            return valid
        except FileNotFoundError:
            return []
        except Exception as exc:
            self.error_occurred.emit(f"تعذر تحميل التذكيرات: {exc}")
            return []

    def _save_reminders(self) -> None:
        self.reminders_path.parent.mkdir(parents=True, exist_ok=True)
        fd, temp_name = tempfile.mkstemp(
            prefix=f".{self.reminders_path.stem}_",
            suffix=".tmp",
            dir=str(self.reminders_path.parent),
        )
        temp_path = Path(temp_name)
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="") as file:
                json.dump(self._reminders, file, ensure_ascii=False, indent=2)
                file.flush()
                os.fsync(file.fileno())
            os.replace(temp_path, self.reminders_path)
        finally:
            try:
                temp_path.unlink(missing_ok=True)
            except OSError:
                pass

    def _emit_changed(self) -> None:
        self.reminders_changed.emit(self.list_reminders())

    def add_reminder(
        self,
        message: str,
        date_time: datetime | str,
        time_zone: str | None = None,
        target_session_id: str | None = None,
    ) -> str:
        """Add a one-shot reminder; optional IANA zone disambiguates local wall time."""
        text = str(message or "").strip()
        if not text:
            raise ValueError("اكتب محتوى التذكير أولًا.")
        if len(text) > MAX_REMINDER_TEXT:
            raise ValueError(f"محتوى التذكير أطول من {MAX_REMINDER_TEXT} حرف.")
        zone_name = _validated_time_zone(time_zone)
        due = self._normalize_datetime(date_time, zone_name)
        if due <= self._now():
            raise ValueError("موعد التذكير يجب أن يكون في المستقبل.")

        reminder = {
            "id": uuid.uuid4().hex,
            "message": text,
            "date_time": due.isoformat(),
            "done": False,
            "status": "active",
            "history": [],
            "created_at": self._now().isoformat(),
        }
        if zone_name:
            reminder["time_zone"] = zone_name
        target = str(target_session_id or "").strip()
        if target:
            if len(target) > 128 or any(ord(char) < 32 for char in target):
                raise ValueError("معرّف جلسة المحادثة المستهدفة غير صالح.")
            reminder["target_session_id"] = target
        with self._lock:
            self._reminders.append(reminder)
            try:
                self._save_reminders()
            except Exception:
                self._reminders.pop()
                raise
        self._emit_changed()
        return reminder["id"]

    def add_recurring_reminder(
        self,
        message: str,
        schedule: str,
        time_zone: str | None = None,
        target_session_id: str | None = None,
    ) -> str:
        text = str(message or "").strip()
        if not text:
            raise ValueError("اكتب محتوى التذكير أولًا.")
        if len(text) > MAX_REMINDER_TEXT:
            raise ValueError(f"محتوى التذكير أطول من {MAX_REMINDER_TEXT} حرف.")
        rule = parse_recurrence_schedule(schedule, time_zone=time_zone)
        now = self._now()
        if rule["kind"] == "rrule":
            series_zone = ZoneInfo(rule["time_zone"]) if rule.get("time_zone") else None
            series_start = now.astimezone(series_zone) if series_zone else now.astimezone()
            rule["dtstart"] = series_start.isoformat()
            rule = validate_recurrence_rule(rule)
        due = next_recurrence_time(rule, now)
        if rule["kind"] == "rrule":
            # Anchor COUNT/INTERVAL to the first scheduled occurrence, not the
            # moment the user created the reminder.
            rule["dtstart"] = due.isoformat()
            rule = validate_recurrence_rule(rule)
        reminder = {
            "id": uuid.uuid4().hex,
            "message": text,
            "date_time": due.isoformat(),
            "done": False,
            "status": "active",
            "history": [],
            "created_at": now.isoformat(),
            "repeat": rule,
            "schedule_text": str(schedule).strip()[:160],
            "run_count": 0,
        }
        target = str(target_session_id or "").strip()
        if target:
            if len(target) > 128 or any(ord(char) < 32 for char in target):
                raise ValueError("معرّف جلسة المحادثة المستهدفة غير صالح.")
            reminder["target_session_id"] = target
        with self._lock:
            self._reminders.append(reminder)
            try:
                self._save_reminders()
            except Exception:
                self._reminders.pop()
                raise
        self._emit_changed()
        return reminder["id"]

    def list_reminders(self, include_done: bool = False) -> list[dict[str, Any]]:
        with self._lock:
            items = [dict(item) for item in self._reminders
                     if include_done or not item.get("done", False)]

        def due_in_utc(item: dict[str, Any]) -> datetime:
            try:
                return self._normalize_datetime(
                    item.get("date_time"), item.get("time_zone")
                ).astimezone(timezone.utc)
            except (TypeError, ValueError):
                # Invalid legacy rows sort last; they are never treated as due.
                return datetime.max.replace(tzinfo=timezone.utc)

        items.sort(key=due_in_utc)
        return items

    def pause_reminder(self, reminder_id: str) -> bool:
        """Pause one active reminder without deleting its due time or recurrence."""
        key = str(reminder_id or "").strip()
        if not key:
            return False
        with self._lock:
            item = next((row for row in self._reminders
                         if row.get("id") == key and not row.get("done")
                         and row.get("status", "active") == "active"), None)
            if item is None:
                return False
            previous = dict(item)
            item["status"] = "paused"
            try:
                self._save_reminders()
            except Exception:
                item.clear()
                item.update(previous)
                raise
        self._emit_changed()
        return True

    def resume_reminder(self, reminder_id: str) -> bool:
        """Resume one paused reminder; overdue reminders fire on the next timer tick."""
        key = str(reminder_id or "").strip()
        if not key:
            return False
        with self._lock:
            item = next((row for row in self._reminders
                         if row.get("id") == key and not row.get("done")
                         and row.get("status") == "paused"), None)
            if item is None:
                return False
            previous = dict(item)
            item["status"] = "active"
            item.pop("repeat_error", None)
            try:
                self._save_reminders()
            except Exception:
                item.clear()
                item.update(previous)
                raise
        self._emit_changed()
        return True

    def run_reminder_now(self, reminder_id: str) -> bool:
        """Deliver one reminder immediately without shifting a recurring reminder's schedule."""
        key = str(reminder_id or "").strip()
        if not key:
            return False
        with self._lock:
            item = next(
                (row for row in self._reminders
                 if row.get("id") == key and not row.get("done")
                 and row.get("status", "active") == "active"),
                None,
            )
            if item is None:
                return False
            previous = dict(item)
            now = self._now()
            history = item.get("history", [])
            if not isinstance(history, list):
                history = []
            history.append(now.isoformat())
            item["history"] = history[-20:]
            if item.get("repeat"):
                item["last_fired_at"] = now.isoformat()
                try:
                    item["run_count"] = max(0, int(item.get("run_count", 0) or 0)) + 1
                except (TypeError, ValueError):
                    item["run_count"] = 1
                # Keep date_time/DTSTART untouched: this is an extra manual run,
                # not a change to the recurring series or its next scheduled time.
            else:
                item["done"] = True
                item["status"] = "done"
            try:
                self._save_reminders()
            except Exception:
                item.clear()
                item.update(previous)
                raise
            delivered = dict(item)
        message = str(delivered.get("message", "تذكير جديد"))
        target = str(delivered.get("target_session_id", "") or "").strip() or None
        self.send_notification("تذكير من VEIO", message, target_session_id=target)
        self.reminder_due.emit(message)
        if target:
            self.reminder_due_for_session.emit(target, message)
        self._emit_changed()
        return True

    def cancel_reminder(self, reminder_id: str) -> bool:
        key = str(reminder_id or "").strip()
        if not key:
            return False
        with self._lock:
            index = next((i for i, item in enumerate(self._reminders)
                          if item.get("id") == key and not item.get("done")), None)
            if index is None:
                return False
            removed = self._reminders.pop(index)
            try:
                self._save_reminders()
            except Exception:
                self._reminders.insert(index, removed)
                raise
        self._emit_changed()
        return True

    @property
    def tray(self) -> Optional[QSystemTrayIcon]:
        return self._ensure_tray()

    def _ensure_tray(self) -> Optional[QSystemTrayIcon]:
        if self._tray is not None:
            return self._tray
        app = QApplication.instance()
        if not isinstance(app, QApplication) or not QSystemTrayIcon.isSystemTrayAvailable():
            return None
        tray = QSystemTrayIcon(self)
        tray.setToolTip("LOK - المساعد الشخصي")
        self._tray = tray
        return tray

    @Slot(str, str)
    def _show_tray_notification(self, title: str, message: str) -> None:
        """Touch QSystemTrayIcon only on the engine's owning Qt thread."""
        tray = self._ensure_tray()
        if tray is not None:
            try:
                tray.show()
                tray.showMessage(
                    title or "VEIO",
                    message,
                    QSystemTrayIcon.MessageIcon.Information,
                    8_000,
                )
            except Exception as exc:
                self.error_occurred.emit(
                    f"تعذر عرض إشعار النظام: {type(exc).__name__}"
                )

    def send_notification(
        self, title: str, message: str, target_session_id: str | None = None
    ) -> None:
        title = str(title or "VEIO").strip()[:120]
        message = str(message or "").strip()[:MAX_REMINDER_TEXT]
        if not message:
            return
        target = str(target_session_id or "").strip()
        if target and len(target) <= 128 and not any(ord(char) < 32 for char in target):
            self.notification_targeted.emit(target, title, message)
        else:
            self.notification.emit(title, message)
        # If called from ToolAgentWorker this signal is queued back to the GUI thread.
        self.tray_notification_requested.emit(title, message)

    def check_reminders(self) -> None:
        if self._closed:
            return
        now = self._now()
        due_items: list[dict[str, Any]] = []
        with self._lock:
            before = [dict(item) for item in self._reminders]
            for item in self._reminders:
                if item.get("done") or item.get("status", "active") == "paused":
                    continue
                try:
                    try:
                        due = self._normalize_datetime(item.get("date_time"), item.get("time_zone"))
                    except RecurrenceDependencyError:
                        due = self._normalize_datetime(item.get("date_time"))
                except (TypeError, ValueError):
                    continue
                if now >= due:
                    fired = dict(item)
                    repeat = item.get("repeat")
                    if repeat:
                        try:
                            item["date_time"] = next_recurrence_time(repeat, now).isoformat()
                        except RecurrenceDependencyError as exc:
                            # Keep schedules paused rather than losing them when an
                            # optional parser or IANA time-zone database is unavailable.
                            item["status"] = "paused"
                            error_text = str(exc).lower()
                            item["repeat_error"] = (
                                "timezone_data_required"
                                if "tzdata" in error_text or "time-zone" in error_text
                                else "rrule_parser_required" if "python-dateutil" in error_text
                                else "croniter_required"
                            )
                            item["last_fired_at"] = now.isoformat()
                            try:
                                item["run_count"] = max(0, int(item.get("run_count", 0) or 0)) + 1
                            except (TypeError, ValueError):
                                item["run_count"] = 1
                        except (TypeError, ValueError):
                            item["done"] = True
                            item["status"] = "done"
                            item["repeat_error"] = "invalid_recurrence"
                        else:
                            item["last_fired_at"] = now.isoformat()
                            try:
                                item["run_count"] = max(0, int(item.get("run_count", 0) or 0)) + 1
                            except (TypeError, ValueError):
                                item["run_count"] = 1
                    else:
                        item["done"] = True
                        item["status"] = "done"
                    history = item.setdefault("history", [])
                    if not isinstance(history, list):
                        history = []
                    history.append(now.isoformat())
                    item["history"] = history[-20:]
                    due_items.append(fired)
            if due_items:
                try:
                    self._save_reminders()
                except Exception as exc:
                    self._reminders = before
                    self.error_occurred.emit(f"تعذر حفظ حالة التذكير: {exc}")
                    return
        for item in due_items:
            message = str(item.get("message", "تذكير جديد"))
            target = str(item.get("target_session_id", "") or "").strip() or None
            self.send_notification("تذكير من VEIO", message, target_session_id=target)
            self.reminder_due.emit(message)
            if target:
                self.reminder_due_for_session.emit(target, message)
        if due_items:
            self._emit_changed()

    def shutdown(self) -> None:
        if self._closed:
            return
        self._closed = True
        if self._timer.isActive():
            self._timer.stop()
        if self._tray is not None:
            self._tray.hide()
            self._tray.deleteLater()
            self._tray = None
