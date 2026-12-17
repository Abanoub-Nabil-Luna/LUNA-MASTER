"""luna_meeting_cost — تكلفة الاجتماعات.

حساب تكلفة وقت الاجتماع. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def meeting_cost(attendees, minutes, hourly_rate):
        "تكلفة اجتماع واحد."
        attendees = int(attendees)
        minutes = int(minutes)
        hourly_rate = float(hourly_rate)
        if attendees <= 0 or minutes <= 0 or hourly_rate < 0:
                raise ValueError("bad inputs")
        return round(attendees * (minutes / 60) * hourly_rate, 2)


def series_cost(meetings, hourly_rate):
        "تكلفة سلسلة اجتماعات؛ meetings: [(حضور, دقائق), ...]."
        total = 0.0
        for attendees, minutes in meetings:
                total += meeting_cost(attendees, minutes, hourly_rate)
        return round(total, 2)


def annualized_cost(weekly_cost, weeks=52):
        "التكلفة السنوية."
        weekly_cost = float(weekly_cost)
        weeks = int(weeks)
        if weekly_cost < 0 or weeks <= 0:
                raise ValueError("bad inputs")
        return round(weekly_cost * weeks, 2)


def time_budget_percent(weekly_meeting_minutes, work_minutes=2400):
        "نسبة الوقت المخصص للاجتماعات."
        weekly_meeting_minutes = int(weekly_meeting_minutes)
        work_minutes = int(work_minutes)
        if work_minutes <= 0 or weekly_meeting_minutes < 0:
                raise ValueError("bad inputs")
        return round(weekly_meeting_minutes * 100 / work_minutes, 2)


def shorter_meeting_savings(attendees, minutes_saved, hourly_rate, meetings_per_week):
        "وفر تقليص دقائق من اجتماع متكرر."
        meetings_per_week = int(meetings_per_week)
        if meetings_per_week <= 0:
                raise ValueError("meetings must be positive")
        weekly = meeting_cost(attendees, minutes_saved, hourly_rate)
        return round(weekly * meetings_per_week, 2)


__all__ = [
        "meeting_cost", "series_cost", "annualized_cost",
        "time_budget_percent", "shorter_meeting_savings",
]
