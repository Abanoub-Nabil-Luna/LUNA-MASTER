"""luna_course_progress — تقدم الكورس.

تتبع إتمام الدروس والاختبارات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def complete_lesson(course, lesson):
        "إتمام درس."
        if not isinstance(course, dict):
                raise ValueError("course must be dict")
        if lesson not in course["lessons"]:
                raise KeyError("unknown lesson")
        course["lessons"][lesson] = True
        return True


def completion_pct(course):
        "نسبة الإتمام."
        if not isinstance(course, dict):
                raise ValueError("course must be dict")
        lessons = course["lessons"]
        if not lessons:
                return 0.0
        done = sum(1 for v in lessons.values() if v)
        return round(done / len(lessons) * 100.0, 1)


def next_lesson(course):
        "الدرس التالي غير المكتمل."
        if not isinstance(course, dict):
                raise ValueError("course must be dict")
        for lesson, done in course["lessons"].items():
                if not done:
                        return lesson
        return None


def quiz_average(scores):
        "متوسط الاختبارات."
        if not isinstance(scores, list) or not scores:
                raise ValueError("scores must be non-empty list")
        for s in scores:
                if not 0 <= s <= 100:
                        raise ValueError("score must be 0..100")
        return round(sum(scores) / len(scores), 1)


def course_grade(completion, quiz_avg):
        "تقدير الكورس."
        completion = float(completion)
        quiz_avg = float(quiz_avg)
        if not 0 <= completion <= 100 or not 0 <= quiz_avg <= 100:
                raise ValueError("values must be 0..100")
        final = completion * 0.4 + quiz_avg * 0.6
        if final >= 90:
            return "A"
        if final >= 75:
            return "B"
        if final >= 60:
            return "C"
        return "F"


__all__ = [
    "complete_lesson", "completion_pct", "next_lesson",
    "quiz_average", "course_grade",
]
