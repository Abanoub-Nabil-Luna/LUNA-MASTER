# -*- coding: utf-8 -*-
"""اختبارات بنّاء الثيمات — offscreen بالكامل (توكنز نقية بلا Qt)."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "luna_design" / "theme_builder.py"

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_design_theme_builder", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


DARK = {"bg": "#0b0f14", "surface": "#121821", "text": "#e6edf3", "accent": "#4ea1ff"}


def draft(mod, colors=None, dark=True):
    return mod.ThemeDraft(colors=dict(colors or DARK), dark=dark)


def test_normalize_color_prints_and_rejects(mod):
    assert mod.normalize_color("#AABBCC") == "#aabbcc"
    for bad in ("aabbcc", "#aabbc", "#aabbccdd", "#zzzzzz", "red", ""):
        with pytest.raises(mod.ThemeError):
            mod.normalize_color(bad)


def test_mix_hex_linear_and_validated(mod):
    assert mod.mix_hex("#000000", "#ffffff", 0.5) == "#808080"
    assert mod.mix_hex("#102030", "#102030", 0.9) == "#102030"
    with pytest.raises(mod.ThemeError):
        mod.mix_hex("#000000", "#ffffff", 1.5)


def test_draft_requires_core_roles(mod):
    with pytest.raises(mod.ThemeError):
        mod.ThemeDraft(colors={"bg": "#000000"})


def test_derive_fills_visual_roles_keeps_semantics_absent(mod):
    colors = mod.derive_missing_roles(draft(mod))
    for role in ("surface", "surface_alt", "hover", "selected", "border", "code_bg"):
        assert role in colors
    assert "success" not in colors  # لا اختراع لون دلالي
    assert colors["surface"] != colors["bg"]


def test_validate_theme_reports_low_contrast(mod):
    bad_colors = dict(DARK)
    bad_colors["text"] = "#333940"  # قريب من الخلفية الداكنة
    problems = mod.validate_theme(bad_colors)
    assert any("text" in problem and "تباين" in problem for problem in problems)


def test_validate_theme_passes_readable_dark(mod):
    assert mod.validate_theme(dict(DARK)) == []


def test_validate_theme_flags_on_accent_pair(mod):
    bad_colors = dict(DARK)
    bad_colors["on_accent"] = "#4ea1ff"  # نفس لون الـaccent — تباين 1.0
    problems = mod.validate_theme(bad_colors)
    assert any("on_accent" in problem for problem in problems)


def test_build_theme_raises_on_contract_failure(mod):
    bad = dict(DARK)
    bad["text"] = "#1a222c"
    with pytest.raises(mod.ThemeError):
        mod.build_theme(draft(mod, bad))


def test_build_theme_sorted_frozen_output(mod):
    theme = mod.build_theme(draft(mod))
    roles = list(theme)
    assert roles == sorted(roles)
    assert all(value.startswith("#") and len(value) == 7 for value in theme.values())


def test_autocontrast_fixes_and_reports(mod):
    bad = dict(DARK)
    bad["text"] = "#222a34"
    theme, adjusted = mod.build_theme_autocontrast(draft(mod, bad))
    assert adjusted and any(entry.startswith("text:") for entry in adjusted)
    assert mod.validate_theme(theme) == []


def test_autocontrast_gives_up_loudly(mod):
    impossible = {"bg": "#808080", "surface": "#808080", "text": "#7f7f7f", "accent": "#7f7f7f"}
    with pytest.raises(mod.ThemeError):
        mod.build_theme_autocontrast(draft(mod, impossible))


def test_light_mode_derivation_differs_from_dark(mod):
    dark_theme = mod.build_theme(draft(mod, dark=True))
    light_theme = mod.build_theme(draft(mod, dark=False))
    assert dark_theme["surface"] != light_theme["surface"]


def test_border_contract_enforced(mod):
    bad = dict(DARK)
    bad["border"] = "#0c1016"  # يكاد يطابق الخلفية
    problems = mod.validate_theme(bad)
    assert any("border" in problem for problem in problems)


def test_module_reuses_tokens_primitives(mod):
    import luna_design.tokens as tokens
    assert mod.COLOR_ROLES == tokens.COLOR_ROLES
    assert mod._rel_luma("#ffffff") == pytest.approx(tokens.relative_luminance("#ffffff"))
    assert mod._contrast("#000000", "#ffffff") == pytest.approx(tokens.contrast_ratio("#000000", "#ffffff"))
