"""luna_typing_speed — سرعة الكتابة.

حساب سرعة الكتابة ودقتها. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

STD_WORD_LEN = 5


def wpm(chars, minutes):
        "كلمات بالدقيقة."
        chars = int(chars)
        minutes = float(minutes)
        if chars < 0 or minutes <= 0:
                raise ValueError("bad input")
        return round(chars / STD_WORD_LEN / minutes, 1)


def accuracy(typed_chars, errors):
        "نسبة الدقة."
        typed_chars = int(typed_chars)
        errors = int(errors)
        if typed_chars <= 0 or errors < 0:
                raise ValueError("bad input")
        if errors > typed_chars:
                raise ValueError("errors exceed typed")
        return round((typed_chars - errors) / typed_chars * 100.0, 1)


def net_wpm(chars, minutes, errors):
        "السرعة الصافية بعد الأخطاء."
        gross = wpm(chars, minutes)
        acc = accuracy(chars, errors) / 100.0
        return round(gross * acc, 1)


def speed_label(wpm_value):
        "تصنيف السرعة."
        wpm_value = float(wpm_value)
        if wpm_value < 0:
                raise ValueError("negative wpm")
        if wpm_value < 30:
            return "beginner"
        if wpm_value < 50:
            return "average"
        if wpm_value < 80:
            return "fast"
        return "pro"


def practice_goal(current, target, weeks):
        "خطة تحسين أسبوعية."
        current = float(current)
        target = float(target)
        weeks = int(weeks)
        if weeks <= 0:
                raise ValueError("weeks must be positive")
        if target < current:
                raise ValueError("target below current")
        gain = (target - current) / weeks
        return {"per_week": round(gain, 1), "target": target}


__all__ = [
    "STD_WORD_LEN", "wpm", "accuracy",
    "net_wpm", "speed_label", "practice_goal",
]
