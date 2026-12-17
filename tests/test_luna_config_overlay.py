"""اختبارات دمج الطبقات: أسبقية صريحة، توثيق استبدال، وقراءة مسار."""

import pytest

from modules.core.luna_config_overlay import (
    OverlayError,
    merge_layers,
    merge_outcome,
)


# -- الدمج --------------------------------------------------------------------

def test_later_layers_win_and_dicts_merge_deeply():
    merged, overrides = merge_layers([
        {"log": {"level": "info", "file": "a.log"}, "retries": 3},
        {"log": {"level": "debug"}, "retries": 5},
    ])
    assert merged == {"log": {"level": "debug", "file": "a.log"}, "retries": 5}
    paths = sorted(override.path for override in overrides)
    assert paths == ["log.level", "retries"]
    replaced = {override.path: override for override in overrides}
    assert replaced["retries"].before == "3" and replaced["retries"].after == "5"
    assert replaced["log.level"].before == "'info'" and replaced["log.level"].after == "'debug'"


def test_lists_replace_whole_never_merge():
    merged, overrides = merge_layers([
        {"tags": ["أ", "ب"]},
        {"tags": ["ج"]},
    ])
    assert merged["tags"] == ["ج"]
    assert overrides[0].path == "tags"


def test_new_keys_not_reported_as_overrides():
    merged, overrides = merge_layers([
        {"أ": 1},
        {"ب": 2},
    ])
    assert merged == {"أ": 1, "ب": 2}
    assert overrides == ()


def test_merge_validation_codes():
    with pytest.raises(OverlayError) as wrong_type:
        merge_layers("طبقة")  # type: ignore[arg-type]
    assert wrong_type.value.code == "layers_invalid"
    with pytest.raises(OverlayError) as not_dict:
        merge_layers([{"س": 1}, "طبقة نصية"])
    assert not_dict.value.code == "layer_not_dict"
    with pytest.raises(OverlayError) as bad_key:
        merge_layers([{5: "رقمي"}])
    assert bad_key.value.code == "key_invalid"
    deep: dict = {"أ": {}}
    cursor = deep["أ"]
    for _ in range(15):
        cursor["تالي"] = {}
        cursor = cursor["تالي"]
    with pytest.raises(OverlayError) as too_deep:
        merge_layers([deep])
    assert too_deep.value.code == "too_deep"


# -- القراءة بمسار ------------------------------------------------------------

def test_get_by_path_exact():
    outcome = merge_outcome([{"أ": {"ب": {"ج": 42}}}])
    assert outcome.read("أ.ب.ج") == 42
    with pytest.raises(OverlayError) as missing:
        outcome.read("أ.غائب")
    assert missing.value.code == "path_missing"
    with pytest.raises(OverlayError) as through_scalar:
        outcome.read("أ.ب.ج.داخلي")
    assert through_scalar.value.code == "path_missing"
    with pytest.raises(OverlayError) as empty_path:
        outcome.read("  ")
    assert empty_path.value.code == "path_invalid"


# -- الشفافية -------------------------------------------------------------------

def test_override_chain_records_full_history_paths():
    merged, overrides = merge_layers([
        {"حد": 1},
        {"حد": 2},
        {"حد": 3},
    ])
    assert merged["حد"] == 3
    assert [(override.before, override.after) for override in overrides] == [("1", "2"), ("2", "3")]
    assert all(override.path == "حد" for override in overrides)
