# -*- coding: utf-8 -*-
"""اختبارات دفتر حالة المزودين — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "lok_provider_status.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("lok_provider_status", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


NOW = 1_766_000_000.0


def test_validation_of_constructor_args(mod):
    with pytest.raises(ValueError):
        mod.ProviderStatusBook(window_size=0)
    with pytest.raises(ValueError):
        mod.ProviderStatusBook(degraded_below=-0.1)
    with pytest.raises(ValueError):
        mod.ProviderStatusBook(cooldown_seconds=0)
    with pytest.raises(ValueError):
        mod.ProviderStatusBook().record(" ")


def test_success_rate_window(mod):
    book = mod.ProviderStatusBook(window_size=4)
    for ok in (True, True, True, False, True, False, False, False):
        book.record_attempt("p", ok, NOW)
    entry = book.record("p")
    assert len(entry.attempts) == 4
    assert entry.success_rate == 0.25


def test_empty_record_is_healthy(mod):
    book = mod.ProviderStatusBook()
    row = book.row("new")
    assert row["health"] == "healthy" and row["success_rate"] == 1.0


def test_cooling_after_401_403_only(mod):
    book = mod.ProviderStatusBook(cooldown_seconds=60)
    row = book.record_attempt("p", False, NOW, status=401)
    assert row["health"] == "cooling" and row["cooldown_remaining"] > 0
    book2 = mod.ProviderStatusBook(cooldown_seconds=60)
    row2 = book2.record_attempt("q", False, NOW, status=500)
    assert row2["health"] == "healthy"
    assert row2["last_error"] == "failure:500"


def test_cooldown_expires(mod):
    book = mod.ProviderStatusBook(cooldown_seconds=30)
    book.record_attempt("p", False, NOW, status=403)
    assert book.row("p", NOW + 29)["health"] == "cooling"
    assert book.row("p", NOW + 31)["health"] == "healthy"


def test_degraded_below_threshold(mod):
    book = mod.ProviderStatusBook(window_size=10, degraded_below=0.5)
    for ok in (True, False, True, False):
        book.record_attempt("p", ok, NOW)
    row = book.row("p", NOW)
    assert row["health"] == "degraded" and row["success_rate"] == 0.5


def test_manual_disable_overrides_everything(mod):
    book = mod.ProviderStatusBook()
    book.disable("p")
    assert book.row("p", NOW)["health"] == "disabled"
    book.enable("p")
    assert book.row("p", NOW)["health"] == "healthy"


def test_available_filters_disabled_and_cooling(mod):
    book = mod.ProviderStatusBook(cooldown_seconds=100)
    book.record_attempt("cool", False, NOW, status=401)
    book.disable("off")
    assert book.available(["cool", "off", "live", "ghost"], NOW) == ["live", "ghost"]


def test_rows_sorted_and_shape(mod):
    book = mod.ProviderStatusBook()
    book.record_attempt("zeta", True, NOW)
    book.record_attempt("alpha", True, NOW)
    rows = book.rows(NOW)
    assert [r["provider"] for r in rows] == ["alpha", "zeta"]
    assert {"provider", "health", "reason", "success_rate", "attempts_in_window",
            "last_error", "cooldown_remaining"} <= set(rows[0])


def test_last_error_recorded_with_time(mod):
    book = mod.ProviderStatusBook()
    book.record_attempt("p", False, NOW, status=429)
    entry = book.record("p")
    assert entry.last_error == "failure:429"
    assert entry.last_error_at == NOW


def test_attempt_summary_row_roundtrip(mod):
    book = mod.ProviderStatusBook()
    summary = book.record_attempt("p", True, NOW)
    assert summary["provider"] == "p"
    assert summary["attempts_in_window"] == 1
