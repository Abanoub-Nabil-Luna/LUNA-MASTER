"""luna_vocab_practice — تدريب المفردات.

اختبار المفردات وتتبع التقدم. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def check_answer(word, meaning, answer):
        "فحص الإجابة."
        if not word or not meaning:
                raise ValueError("word and meaning required")
        if answer is None:
                raise ValueError("answer required")
        return answer.strip().lower() == meaning.strip().lower()


def session_score(answers):
        "درجة الجلسة."
        if not isinstance(answers, list) or not answers:
                raise ValueError("answers must be non-empty list")
        correct = sum(1 for a in answers if a)
        return round(correct / len(answers) * 100.0, 1)


def weak_words(results):
        "الكلمات الضعيفة."
        if not isinstance(results, dict):
                raise ValueError("results must be dict")
        return sorted(word for word, ok in results.items() if not ok)


def mastery_pct(results):
        "نسبة الإتقان."
        if not isinstance(results, dict) or not results:
                raise ValueError("results must be non-empty dict")
        correct = sum(1 for ok in results.values() if ok)
        return round(correct / len(results) * 100.0, 1)


def drill_plan(weak, rounds=2):
        "خطة تدريب الكلمات الضعيفة."
        if not isinstance(weak, list):
                raise ValueError("weak must be a list")
        rounds = int(rounds)
        if rounds <= 0:
                raise ValueError("rounds must be positive")
        plan = []
        for word in sorted(set(weak)):
                plan.extend([word] * rounds)
        return plan


__all__ = [
    "check_answer", "session_score", "weak_words",
    "mastery_pct", "drill_plan",
]
