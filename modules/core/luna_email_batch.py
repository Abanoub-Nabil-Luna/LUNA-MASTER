"""luna_email_batch — تجميع البريد.

معالجة البريد على دفعات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

BATCH_MIN = 30


def batches_needed(emails, per_batch=20):
        "عدد الدفعات."
        emails = int(emails)
        per_batch = int(per_batch)
        if emails < 0 or per_batch <= 0:
                raise ValueError("bad input")
        return (emails + per_batch - 1) // per_batch


def batch_minutes(batches):
        "دقائق المعالجة."
        batches = int(batches)
        if batches < 0:
                raise ValueError("negative batches")
        return batches * BATCH_MIN


def daily_schedule(times, emails):
        "جدول معالجة يومي."
        times = int(times)
        if times <= 0:
                raise ValueError("times must be positive")
        emails = int(emails)
        if emails < 0:
                raise ValueError("negative emails")
        per = emails // times
        remainder = emails % times
        plan = []
        for i in range(times):
            plan.append(per + (1 if i < remainder else 0))
        return plan


def unread_after(processed, incoming):
        "غير المقروء بعد المعالجة."
        processed = int(processed)
        incoming = int(incoming)
        if processed < 0 or incoming < 0:
                raise ValueError("negative input")
        return max(incoming - processed, 0)


def inbox_zero_check(unread):
        "هل الصندوق فارغ؟"
        unread = int(unread)
        if unread < 0:
                raise ValueError("negative unread")
        return unread == 0


__all__ = [
    "BATCH_MIN", "batches_needed", "batch_minutes",
    "daily_schedule", "unread_after", "inbox_zero_check",
]
