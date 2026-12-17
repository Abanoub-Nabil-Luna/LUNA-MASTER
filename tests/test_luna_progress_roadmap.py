"""اختبارات خارطة الطريق: كسور صادقة، أوزان، ومنع ادعاء الاكتمال."""

import pytest

from modules.core.luna_progress_roadmap import (
    Milestone,
    Roadmap,
    RoadmapError,
    render_roadmap,
)


def _milestone(key="m1", title="التحضير", done=None):
    return Milestone(
        key=key, title=title,
        weights={"تحليل": 2, "تنفيذ": 3, "مراجعة": 1},
        done=done or set(),
    )


# -- البناء والتحقق -----------------------------------------------------------

def test_milestone_validation_codes():
    cases = [
        (_milestone(key="  "), "key_invalid"),
        (_milestone(title=""), "title_invalid"),
        (Milestone(key="m", title="ع", weights={}), "items_invalid"),
        (Milestone(key="m", title="ع", weights={"بند": 0}), "weight_invalid"),
        (Milestone(key="m", title="ع", weights={"بند": 2}, done={"غير معرف"}), "done_unknown_item"),
    ]
    for milestone, expected in cases:
        with pytest.raises(RoadmapError) as err:
            milestone.__post_init__()
        assert err.value.code == expected


def test_roadmap_add_duplicate_and_unknown_key():
    roadmap = Roadmap()
    roadmap.add(_milestone())
    with pytest.raises(RoadmapError) as err:
        roadmap.add(_milestone(title="آخر"))
    assert err.value.code == "key_duplicate"
    with pytest.raises(RoadmapError) as unknown:
        roadmap.milestone("ghost")
    assert unknown.value.code == "milestone_unknown"


# -- الإنجاز والتقدم ----------------------------------------------------------

def test_check_progress_exact_fraction():
    roadmap = Roadmap()
    roadmap.add(_milestone())
    assert roadmap.milestone("m1").progress() == (0, 6)
    roadmap.check("m1", "تحليل")            # وزن 2 من 6
    assert roadmap.milestone("m1").progress() == (1, 3)  # مختزل
    roadmap.check("m1", "تنفيذ")            # 2+3=5 من 6
    assert roadmap.milestone("m1").progress() == (5, 6)
    with pytest.raises(RoadmapError) as unknown:
        roadmap.check("m1", "بند-خيالي")
    assert unknown.value.code == "item_unknown"


def test_uncheck_and_complete_requires_all_items():
    roadmap = Roadmap()
    roadmap.add(_milestone(done={"تحليل", "تنفيذ", "مراجعة"}))
    assert roadmap.milestone("m1").is_complete()
    roadmap.check("m1", "مراجعة", done=False)  # إعادة بند
    assert not roadmap.milestone("m1").is_complete()
    assert roadmap.milestone("m1").progress() == (5, 6)


def test_overall_progress_weighted_across_milestones():
    roadmap = Roadmap()
    roadmap.add(_milestone(key="a"))                              # وزن كلي 6
    roadmap.add(Milestone(key="b", title="الإطلاق", weights={"وحيد": 2}))
    roadmap.check("a", "تحليل")       # 2 من 6
    roadmap.check("b", "وحید".replace("ی", "د")) if False else roadmap.check("b", "وحيد")  # 2 من 2 كامل
    numerator, denominator = roadmap.overall_progress()
    assert (numerator, denominator) == (1, 2)  # (2+2)/(6+2) = 1/2


def test_complete_keys_only_fully_done():
    roadmap = Roadmap()
    roadmap.add(_milestone(key="half", done={"تحليل"}))
    roadmap.add(_milestone(key="full", title="آخر", done={"تحليل", "تنفيذ", "مراجعة"}))
    assert roadmap.complete_keys() == ("full",)


# -- الأحكام والعرض -----------------------------------------------------------

def test_verdicts_deterministic_states():
    roadmap = Roadmap()
    roadmap.add(_milestone(key="b-new"))
    roadmap.add(_milestone(key="a-part", done={"تحليل"}))
    roadmap.add(_milestone(key="c-done", title="ثالث", done={"تحليل", "تنفيذ", "مراجعة"}))
    verdicts = roadmap.verdicts()
    assert [verdict.key for verdict in verdicts] == ["a-part", "b-new", "c-done"]
    assert [verdict.verdict for verdict in verdicts] == ["in_progress", "not_started", "complete"]
    assert verdicts[2].complete is True


def test_render_roadmap_deterministic_arabic():
    roadmap = Roadmap()
    roadmap.add(_milestone(done={"تحليل"}))
    once = render_roadmap(roadmap)
    assert once == render_roadmap(roadmap)
    assert once.startswith("خارطة الطريق — معالم: 1 | التقدم الكلي: 1/3")
    assert "- m1: 1/3 (جارٍ)" in once
    with pytest.raises(RoadmapError):
        render_roadmap("nope")  # type: ignore[arg-type]
