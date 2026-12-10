# -*- coding: utf-8 -*-
"""اختبارات LOKY-071 — الحلول المتوازية."""
from __future__ import annotations
import sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import loky_parallel_solutions as lps  # noqa: E402


def make_solver(fail_ids=(), scores=None):
    scores = scores or {}
    gen = lambda task: [  # noqa: E731
        {"id": "a", "description": "الحل الأول"},
        {"id": "b", "description": "الحل الثاني"},
        {"id": "c", "description": "الحل الثالث"},
    ]
    def ex(cand):
        if cand["id"] in fail_ids:
            raise RuntimeError(f"فشل مقصود في {cand['id']}")
        return f"نتيجة {cand['id']}"
    sc = lambda r: scores.get(r, 0.0)  # noqa: E731
    return lps.ParallelSolutions(gen, ex, sc)


def test_feature_identity():
    assert "LOKY-071" in (lps.__doc__ or "")


def test_winner_is_highest_score():
    s = make_solver(scores={"نتيجة أ": 0.5, "نتيجة ب": 0.9, "نتيجة ج": 0.7})
    out = s.solve("مهمة")
    assert out.winner == "b"
    assert any("0.9" in r for r in out.reasons)


def test_failures_documented_not_fatal():
    s = make_solver(fail_ids={"a"}, scores={"نتيجة ب": 0.8, "نتيجة ج": 0.6})
    out = s.solve("مهمة")
    assert out.winner == "b"
    failed = [a for a in out.attempts if not a.ok]
    assert len(failed) == 1 and "فشل مقصود في a" in failed[0].error
    assert any("فشل 1" in r for r in out.reasons)


def test_all_fail_no_winner():
    s = make_solver(fail_ids={"a", "b", "c"})
    out = s.solve("مهمة")
    assert out.winner is None
    assert any("كل المرشحين فشلوا" in r for r in out.reasons)


def test_max_attempts_limits():
    s = make_solver(scores={"نتيجة أ": 0.1, "نتيجة ب": 0.9, "نتيجة ج": 0.5})
    out = s.solve("مهمة", max_attempts=2)
    assert len(out.attempts) == 2 and out.winner == "b"


def test_empty_candidates_rejected():
    s = lps.ParallelSolutions(lambda t: [], lambda c: 1, lambda r: 0.0)
    try:
        s.solve("مهمة")
        assert False
    except ValueError:
        pass


def test_comparison_table():
    s = make_solver(fail_ids={"c"}, scores={"نتيجة أ": 0.4, "نتيجة ب": 0.6})
    out = s.solve("مهمة")
    table = s.comparison_table(out)
    assert table[0]["id"] == "a" and table[0]["ok"] is True
    assert table[2]["ok"] is False and table[2]["error"] is not None
