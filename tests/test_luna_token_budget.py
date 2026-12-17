"""اختبارات مُقسّم الميزانية: دفعات تحت الحد، رفض صريح، وهدر دقيق."""

import pytest

from modules.core.luna_token_budget import (
    BatchPlan,
    BudgetError,
    plan_batches,
    render_plan,
    word_count,
)


# -- العدّ --------------------------------------------------------------------

def test_word_count_normalizes_whitespace():
    assert word_count("سلام   عليكم\tورحمة") == 3
    assert word_count("  ") == 0
    assert word_count("") == 0
    with pytest.raises(BudgetError) as wrong_type:
        word_count(5)  # type: ignore[arg-type]
    assert wrong_type.value.code == "text_invalid"


# -- التخطيط ------------------------------------------------------------------

def test_plan_respects_budget_in_order():
    plan = plan_batches(["واحد اثنان", "ثلاثة", "أربعة خمسة ستة"], budget=4)
    # [2, 1] ثم [3]: الدفعة الأولى 2+1=3، وإضافة 3 تكسر الميزانية.
    assert len(plan.batches) == 2
    assert plan.batches[0].indices == (0, 1) and plan.batches[0].words == 3
    assert plan.batches[1].indices == (2,) and plan.batches[1].words == 3
    assert plan.total_words == 6


def test_exact_fit_and_single_batch():
    plan = plan_batches(["أ ب", "ج د"], budget=4)
    assert len(plan.batches) == 1
    assert plan.batches[0].words == 4
    assert plan.wasted_capacity == 0


def test_empty_payloads_make_no_batches():
    plan = plan_batches([], budget=10)
    assert plan.batches == ()
    assert plan.total_words == 0
    assert plan.wasted_capacity == 0


def test_payload_larger_than_budget_rejected_honestly():
    with pytest.raises(BudgetError) as err:
        plan_batches(["س1 س2 س3 س4 س5"], budget=3)
    assert err.value.code == "payload_over_budget"
    # لا قص صامت: النص يبقى كما هو ويُطلب رفع الميزانية.


def test_plan_argument_validation():
    with pytest.raises(BudgetError) as wrong_type:
        plan_batches("nope", budget=5)  # type: ignore[arg-type]
    assert wrong_type.value.code == "payloads_invalid"
    with pytest.raises(BudgetError) as bad_budget:
        plan_batches(["نص"], budget=0)
    assert bad_budget.value.code == "budget_invalid"


def test_batch_boundaries_never_exceed_budget():
    texts = ["واحد", "اثنين ثلاثة", "أربعة", "خمسة ستة سبعة", "ثمانية"]
    plan = plan_batches(texts, budget=3)
    for batch in plan.batches:
        assert batch.words <= 3
    assert sum(batch.words for batch in plan.batches) == plan.total_words


# -- العرض الحتمي -------------------------------------------------------------

def test_render_plan_deterministic_arabic():
    plan = plan_batches(["أ ب ج", "د هـ"], budget=5)
    once = render_plan(plan)
    assert once == render_plan(plan)
    assert once.startswith("خطة الدفعات — دفعات: 1 | كلمات: 5 | الميزانية: 5 | هدر: 0")
    assert "- دفعة 1: نصوص 2 | كلمات 5" in once
    with pytest.raises(BudgetError):
        render_plan("nope")  # type: ignore[arg-type]
