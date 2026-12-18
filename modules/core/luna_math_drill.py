"""luna_math_drill — تدريب الحساب.

تمارين حسابية سريعة وتتبع النتائج. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def make_question(a, b, op):
        "إنشاء سؤال وإجابته."
        if op == "+":
            answer = a + b
        elif op == "-":
            answer = a - b
        elif op == "*":
            answer = a * b
        elif op == "//":
            if b == 0:
                raise ValueError("division by zero")
            answer = a // b
        else:
            raise ValueError("unknown op")
        return {"q": str(a) + " " + op + " " + str(b), "answer": answer}


def check(q, answer):
        "فحص إجابة."
        if not isinstance(q, dict):
                raise ValueError("q must be dict")
        return int(answer) == q["answer"]


def drill_results(questions, answers):
        "نتائج التدريب."
        if len(questions) != len(answers):
                raise ValueError("length mismatch")
        results = []
        for q, a in zip(questions, answers):
                results.append(check(q, a))
        return results


def accuracy(results):
        "نسبة الدقة."
        if not isinstance(results, list) or not results:
                raise ValueError("results must be non-empty list")
        correct = sum(1 for r in results if r)
        return round(correct / len(results) * 100.0, 1)


def level_for(accuracy_pct):
        "المستوى المناسب."
        accuracy_pct = float(accuracy_pct)
        if not 0 <= accuracy_pct <= 100:
                raise ValueError("accuracy must be 0..100")
        if accuracy_pct >= 90:
            return "hard"
        if accuracy_pct >= 70:
            return "medium"
        return "easy"


__all__ = [
    "make_question", "check", "drill_results",
    "accuracy", "level_for",
]
