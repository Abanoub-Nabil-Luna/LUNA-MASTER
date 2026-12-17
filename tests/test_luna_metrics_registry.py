"""اختبارات سجل المقاييس: عدادات، توزيعات محدودة، ولمحات حتمية."""

import pytest

from modules.core.luna_metrics_registry import (
    MetricsError,
    MetricsRegistry,
    render_metrics,
)


# -- العدادات -----------------------------------------------------------------

def test_increment_accumulates_and_returns():
    registry = MetricsRegistry()
    assert registry.increment("calls.total") == 1
    assert registry.increment("calls.total", 4) == 5
    assert registry.counter_value("calls.total") == 5
    assert registry.counter_value("مجهول.valid") == 0    # القراءة لا تنشئ


def test_increment_validation_codes():
    registry = MetricsRegistry()
    with pytest.raises(MetricsError) as bad_name:
        registry.increment("Bad-Name!")
    assert bad_name.value.code == "name_invalid"
    with pytest.raises(MetricsError) as zero:
        registry.increment("calls.total", 0)
    assert zero.value.code == "amount_invalid"
    with pytest.raises(MetricsError) as negative:
        registry.increment("calls.total", -2)
    assert negative.value.code == "amount_invalid"


# -- التوزيعات ----------------------------------------------------------------

def test_observe_stats_exact_integer_math():
    registry = MetricsRegistry()
    for value in (10, 20, 30):
        registry.observe("latency.ms", value)
    stats = registry.distribution_stats("latency.ms")
    assert stats == {"count": 3, "min": 10, "max": 30, "avg": 20}
    missing = registry.distribution_stats("ghost.valid")
    assert missing == {"count": 0, "min": 0, "max": 0, "avg": 0}


def test_samples_capped_forgotten_oldest():
    registry = MetricsRegistry(max_samples=3)
    for value in (1, 2, 3, 4, 5):
        registry.observe("queue.depth", value)
    stats = registry.distribution_stats("queue.depth")
    assert stats == {"count": 3, "min": 3, "max": 5, "avg": 4}   # الآخر ثُبت


def test_name_kind_conflict_and_value_validation():
    registry = MetricsRegistry()
    registry.increment("shared.name")
    with pytest.raises(MetricsError) as conflict:
        registry.observe("shared.name", 5)
    assert conflict.value.code == "name_kind_conflict"
    with pytest.raises(MetricsError) as negative:
        registry.observe("latency.ms", -1)
    assert negative.value.code == "value_negative"
    with pytest.raises(MetricsError) as bad_name:
        registry.observe("BAD!", 1)
    assert bad_name.value.code == "name_invalid"


def test_capacity_full():
    registry = MetricsRegistry()
    with pytest.raises(MetricsError) as capacity:
        for index in range(101):
            registry.increment("metric_{}".format(index))
    assert capacity.value.code == "capacity_full"
    assert len(registry) == 100


# -- اللقطات والعرض ------------------------------------------------------------

def test_snapshot_sorted_deterministic():
    registry = MetricsRegistry()
    registry.increment("b.counter", 2)
    registry.observe("a.dist", 7)
    snapshot = registry.snapshot()
    assert list(snapshot) == ["a.dist", "b.counter"]
    assert snapshot["b.counter"] == {"counter": 2}
    assert snapshot["a.dist"]["max"] == 7


def test_render_metrics_deterministic_arabic():
    registry = MetricsRegistry()
    registry.increment("requests.ok", 12)
    registry.observe("latency.ms", 30)
    once = render_metrics(registry)
    assert once == render_metrics(registry)
    assert once.startswith("المقاييس — مسجلة: 2")
    assert "- latency.ms: عينات=1 | أدنى=30 | معدل=30 | أقصى=30" in once
    assert "- requests.ok: عداد=12" in once
    with pytest.raises(MetricsError):
        render_metrics("nope")  # type: ignore[arg-type]
