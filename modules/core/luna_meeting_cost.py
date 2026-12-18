"""luna_meeting_cost — تكلفة الاجتماعات.

حساب تكلفة الوقت والمال للاجتماعات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def meeting_cost(attendees, minutes, hourly_rate):
        "تكلفة الاجتماع بالمال."
        attendees = int(attendees)
        minutes = float(minutes)
        hourly_rate = float(hourly_rate)
        if attendees <= 0 or minutes < 0 or hourly_rate < 0:
                raise ValueError("bad input")
        return round(attendees * (minutes / 60.0) * hourly_rate, 2)


def meeting_hours(attendees, minutes):
        "ساعات الإنسان المستهلكة."
        attendees = int(attendees)
        minutes = float(minutes)
        if attendees <= 0 or minutes < 0:
                raise ValueError("bad input")
        return round(attendees * minutes / 60.0, 2)


def weekly_cost(meetings, attendees, minutes, hourly_rate):
        "تكلفة أسبوعية."
        meetings = int(meetings)
        if meetings < 0:
                raise ValueError("negative meetings")
        return round(meetings * meeting_cost(attendees, minutes, hourly_rate), 2)


def shorten_savings(attendees, minutes, hourly_rate, cut_minutes):
        "التوفير من تقصير الاجتماع."
        cut_minutes = float(cut_minutes)
        if cut_minutes < 0:
                raise ValueError("negative cut")
        if cut_minutes > minutes:
                raise ValueError("cut exceeds meeting")
        return meeting_cost(attendees, cut_minutes, hourly_rate)


def agenda_needed(attendees, minutes):
        "هل يلزم جدول أعمال؟"
        attendees = int(attendees)
        minutes = int(minutes)
        if attendees <= 0 or minutes < 0:
                raise ValueError("bad input")
        return attendees >= 3 and minutes >= 30


__all__ = [
    "meeting_cost", "meeting_hours", "weekly_cost",
    "shorten_savings", "agenda_needed",
]
