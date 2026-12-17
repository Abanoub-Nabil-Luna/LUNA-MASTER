# -*- coding: utf-8 -*-
"""مجدول المهام الخلفية — نموذج جدولة خالص فوق veio_background_jobs (S3/16/18).

veio_background_jobs يشغّل الخطوات كوظائف قابلة للإلغاء؛ هذا المجدول يقرر
*متى* و*بأي ترتيب* تُعاد المحاولات: جداول دورية بصيغة مبسطة، تراجع أُسّي
بسقف، أولويات، رموز إلغاء منطقية، ولا I/O ولا خيوط — كل القرارات here
قابلة للاختبار offscreen، والطبقة الحية تستدعي next_due/should_retry.

العقد:
- الزمن كله UTC بوحدات ثوانٍ (epoch float) — لا استدعاءات ساعة داخل الحساب.
- schedule صيغة مبسطة: "every:120" (كل دقيقتين)، "daily:03:30"، "hourly:15"
  (كل ساعة عند الدقيقة 15). أي شيء آخر يُرفض عند البناء لا عند التشغيل.
- retry: حد أقصى للمحاولات + تراجع أُسّي بمعامل ثابت وسقف — الحساب دالّ خالص.
- الإلغاء حالة منطقية: المهمة الملغاة تخرج من next_due فورًا ولا تُحذف
  (تاريخها يبقى للعرض) — الحذف قرار المخزن لا المجدول.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping

__all__ = [
    "ScheduleSpec",
    "parse_schedule",
    "JobPolicy",
    "ScheduledJob",
    "JobScheduler",
    "next_backoff",
]

DAY_SECONDS = 86400
HOUR_SECONDS = 3600


class ScheduleError(ValueError):
    """جدولة غير مفهومة — تُرفض عند الإنشاء."""


@dataclass(frozen=True)
class ScheduleSpec:
    """جدول مُطبَّع: kind + معاملاته + فترة التكرار بالثواني إن كان دوريًا."""

    kind: str            # every | daily | hourly
    interval_seconds: int | None = None
    at_minute: int | None = None   # لـ hourly
    at_hour: int | None = None     # لـ daily
    at_minute_hourly: int | None = None

    def first_due(self, now: float) -> float:
        """أول موعد بعد now مباشرة وفق الجدول — دالّة خالصة."""
        if self.kind == "every":
            return now + float(self.interval_seconds or 0)
        if self.kind == "hourly":
            base = (int(now) // HOUR_SECONDS) * HOUR_SECONDS + (self.at_minute or 0) * 60
            if base <= now:
                base += HOUR_SECONDS
            return float(base)
        if self.kind == "daily":
            day_start = (int(now) // DAY_SECONDS) * DAY_SECONDS
            target = day_start + (self.at_hour or 0) * HOUR_SECONDS + (self.at_minute or 0) * 60
            if target <= now:
                target += DAY_SECONDS
            return float(target)
        raise ScheduleError(f"نوع جدولة غير معروف: {self.kind}")


def parse_schedule(text: str) -> ScheduleSpec:
    """يحلل صيغة الجدول المبسطة ويطبّعها — يرفع ScheduleError عند غير المفهوم."""
    if not isinstance(text, str) or not text.strip():
        raise ScheduleError("الجدول فارغ")
    parts = [p.strip() for p in text.strip().split(":", 1)]
    head = parts[0].lower()
    tail = parts[1].strip() if len(parts) > 1 else ""
    if head == "every":
        if not tail.isdigit() or int(tail) <= 0:
            raise ScheduleError(f"every يتطلب ثوانٍ موجبة: {text!r}")
        return ScheduleSpec(kind="every", interval_seconds=int(tail))
    if head == "hourly":
        if not tail.isdigit() or not (0 <= int(tail) <= 59):
            raise ScheduleError(f"hourly يتطلب دقيقة 0..59: {text!r}")
        return ScheduleSpec(kind="hourly", at_minute=int(tail))
    if head == "daily":
        hm = tail.split(":")
        if len(hm) != 2 or not hm[0].isdigit() or not hm[1].isdigit():
            raise ScheduleError(f"daily يتطلب HH:MM: {text!r}")
        hour, minute = int(hm[0]), int(hm[1])
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            raise ScheduleError(f"وقت يومي خارج النطاق: {text!r}")
        return ScheduleSpec(kind="daily", at_hour=hour, at_minute=minute)
    raise ScheduleError(f"صيغة جدولة غير معروفة: {text!r}")


def next_backoff(attempt: int, base_seconds: float = 2.0, factor: float = 2.0,
                 cap_seconds: float = 900.0) -> float:
    """تراجع أُسّي بعد المحاولة الفاشلة رقم attempt (يبدأ 1) — دالّ خالص مسقوف."""
    if attempt < 1:
        raise ValueError("attempt يبدأ من 1")
    if base_seconds <= 0 or factor < 1 or cap_seconds < base_seconds:
        raise ValueError("معاملات تراجع غير منطقية")
    delay = base_seconds * (factor ** (attempt - 1))
    return round(min(delay, cap_seconds), 3)


@dataclass(frozen=True)
class JobPolicy:
    """سياسة إعادة المحاولة والمهلة — تُشارك بين الوظائف المتشابهة."""

    max_attempts: int = 3
    base_seconds: float = 2.0
    factor: float = 2.0
    cap_seconds: float = 900.0
    timeout_seconds: float | None = None

    def __post_init__(self) -> None:
        if self.max_attempts < 1:
            raise ValueError("max_attempts على الأقل 1")
        if self.timeout_seconds is not None and self.timeout_seconds <= 0:
            raise ValueError("مهلة غير موجبة")

    def should_retry(self, attempts_used: int) -> bool:
        return attempts_used < self.max_attempts


@dataclass
class ScheduledJob:
    """وظيفة مجدولة بحالة منطقية — السجل يملك الحالة، التنفيذ للطبقة الحية."""

    job_id: str
    schedule: ScheduleSpec
    policy: JobPolicy
    state: str = "scheduled"   # scheduled | waiting_retry | cancelled
    attempts: int = 0
    next_due: float = 0.0
    last_error: str = ""

    def is_active(self) -> bool:
        return self.state in ("scheduled", "waiting_retry")


class JobScheduler:
    """سجل الوظائف الدورية المقرر تنفيذها — قرارات فقط، بلا ساعة ولا خيوط."""

    def __init__(self) -> None:
        self._jobs: dict[str, ScheduledJob] = {}

    def add(self, job_id: str, schedule_text: str, policy: JobPolicy | None = None,
            now: float = 0.0) -> ScheduledJob:
        """يسجل وظيفة جديدة — يرفع عند تكرار المعرف أو جدول غير مفهوم."""
        job_id = str(job_id).strip()
        if not job_id:
            raise ValueError("job_id مطلوب")
        if job_id in self._jobs:
            raise ValueError(f"job_id مكرر: {job_id}")
        spec = parse_schedule(schedule_text)
        used_policy = policy or JobPolicy()
        job = ScheduledJob(job_id=job_id, schedule=spec, policy=used_policy,
                           next_due=spec.first_due(float(now)))
        self._jobs[job_id] = job
        return job

    def get(self, job_id: str) -> ScheduledJob:
        job = self._jobs.get(job_id)
        if job is None:
            raise KeyError(f"وظيفة غير مسجلة: {job_id}")
        return job

    def cancel(self, job_id: str) -> None:
        """إلغاء منطقي: تخرج من الجدولة فورًا ويبقى سجلها للعرض."""
        job = self.get(job_id)
        job.state = "cancelled"
        job.next_due = 0.0

    def due_jobs(self, now: float) -> list[ScheduledJob]:
        """الوظائف النشطة المستحقة الآن، بترتيب الموعد ثم المعرف — قائمة ثابتة."""
        due = [job for job in self._jobs.values()
               if job.is_active() and job.next_due <= float(now)]
        due.sort(key=lambda j: (j.next_due, j.job_id))
        return list(due)

    def mark_started(self, job_id: str) -> None:
        """بداية محاولة: يرفع عدّاد المحاولات — يستدعيه المنفذ قبل التنفيذ."""
        self.get(job_id).attempts += 1

    def mark_success(self, job_id: str, now: float) -> None:
        """نجاح محاولة: يعود للجدولة من موعد جديد وفق الجدول الأصلي."""
        job = self.get(job_id)
        if job.state == "cancelled":
            raise ValueError(f"وظيفة ملغاة لا تُنجح: {job_id}")
        job.state = "scheduled"
        job.attempts = 0
        job.last_error = ""
        job.next_due = job.schedule.first_due(float(now))

    def mark_failure(self, job_id: str, now: float, error: str) -> str:
        """فشل محاولة: إما انتظار تراجع أو انتهاء نهائي — يعيد الحالة الجديدة.

        يعيد 'waiting_retry' أو 'exhausted'؛ المنفذ يقرر إيقاف الوظيفة
        عند exhausted بينما يبقى سجلها ظاهرًا بأسباب موثقة.
        """
        job = self.get(job_id)
        if job.state == "cancelled":
            raise ValueError(f"وظيفة ملغاة لا تفشل: {job_id}")
        job.last_error = str(error)
        if job.policy.should_retry(job.attempts):
            job.state = "waiting_retry"
            delay = next_backoff(job.attempts, job.policy.base_seconds,
                                 job.policy.factor, job.policy.cap_seconds)
            job.next_due = float(now) + delay
            return "waiting_retry"
        job.state = "exhausted"
        job.next_due = 0.0
        return "exhausted"

    def resume_cancelled(self, job_id: str, now: float) -> None:
        """إعادة تفعيل وظيفة ملغاة — قرار يدوي موثق بوقت البداية الجديد."""
        job = self.get(job_id)
        if job.state != "cancelled":
            raise ValueError(f"الاستئناف للملغاة فقط: {job_id}")
        job.state = "scheduled"
        job.attempts = 0
        job.next_due = job.schedule.first_due(float(now))

    def snapshot(self) -> list[dict]:
        """لقطة للعرض: كل الوظائف بحالتها — للوحة قياس 52 بلا حساب حي."""
        rows = []
        for job in sorted(self._jobs.values(), key=lambda j: j.job_id):
            rows.append({
                "job_id": job.job_id,
                "state": "exhausted" if job.state == "exhausted" else job.state,
                "attempts": job.attempts,
                "next_due": job.next_due,
                "last_error": job.last_error,
            })
        return rows
