"""luna_spelling_drill — تدريب الإملاء.

فحص الكلمات المكتوبة وتتبع الأخطاء. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def is_correct(word, attempt):
        "فحص كلمة."
        if not word:
                raise ValueError("word required")
        if attempt is None:
                raise ValueError("attempt required")
        return attempt.strip().lower() == word.strip().lower()


def char_diffs(word, attempt):
        "عدد الأحرف المختلفة."
        if len(word) != len(attempt):
                raise ValueError("length mismatch")
        diffs = 0
        for a, b in zip(word, attempt):
                if a != b:
                        diffs += 1
        return diffs


def score_attempts(word, attempts):
        "درجة محاولات الكلمة."
        if not isinstance(attempts, list) or not attempts:
                raise ValueError("attempts must be non-empty list")
        correct = sum(1 for a in attempts if is_correct(word, a))
        return round(correct / len(attempts) * 100.0, 1)


def hard_words(results):
        "الكلمات الصعبة (أقل من 50)."
        if not isinstance(results, dict):
                raise ValueError("results must be dict")
        return sorted(word for word, score in results.items() if score < 50)


def drill_summary(results):
        "ملخص التدريب."
        if not isinstance(results, dict) or not results:
                raise ValueError("results must be non-empty dict")
        avg = sum(results.values()) / len(results)
        return {
            "words": len(results),
            "average": round(avg, 1),
            "hard": len(hard_words(results)),
        }


__all__ = [
    "is_correct", "char_diffs", "score_attempts",
    "hard_words", "drill_summary",
]
