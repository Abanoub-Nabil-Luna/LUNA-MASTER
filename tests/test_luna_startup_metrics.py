"""اختبارات جامع المقاييس (النظام 24): مراحل الإقلاع، الصفحات، الموارد، JSONL والتدوير."""

import json

import pytest

from modules.core.luna_startup_metrics import (
    KIND_RESOURCES,
    MetricsConfig,
    StartupMetrics,
    load_summary,
    percentile,
)


class _FakeClock:
    """ساعة رتيبة قابلة للحقن: كل استدعاء يعيد القيمة التالية من القائمة."""

    def __init__(self, steps):
        self._steps = list(steps)
        self._index = 0

    def __call__(self):
        value = self._steps[min(self._index, len(self._steps) - 1)]
        self._index += 1
        return value


class _FakeMemoryInfo:
    rss = 512 * 1024 * 1024


class _FakeProcess:
    def memory_info(self):
        return _FakeMemoryInfo()

    def cpu_percent(self, interval=None):
        return 12.5


class _FakePsutil:
    Process = _FakeProcess


def _metrics(clock_steps, **kwargs):
    return StartupMetrics(
        MetricsConfig(session_id="s1", **kwargs.get("config", {})),
        clock=_FakeClock(clock_steps),
        wall=_FakeClock([1000.0 + i for i in range(500)]),
        psutil_module=kwargs.get("psutil_module", _FakePsutil()),
    )


def test_stage_durations_are_deterministic():
    metrics = _metrics([0.0, 1.5, 2.0, 3.0])
    assert metrics.mark_stage("boot") == 1.5
    assert metrics.mark_stage("ui") == 0.5
    assert metrics.finish_startup() == 3.0
    snap = metrics.snapshot()
    assert snap["stages"] == {"boot": 1.5, "ui": 0.5}
    assert snap["startup_finished"] is True


def test_finish_startup_is_recorded_once():
    metrics = _metrics([0.0, 2.5, 99.0])
    first = metrics.finish_startup()
    assert first == 2.5
    assert metrics.finish_startup() == first
    total_events = [e for e in metrics._buffer if e["kind"] == "startup_total"]
    assert len(total_events) == 1


def test_page_counters_track_count_total_and_max():
    metrics = _metrics([0.0, 1.0])
    metrics.record_page("home", 100)
    metrics.record_page("home", 300)
    metrics.record_page("settings", 50)
    pages = metrics.snapshot()["pages"]
    assert pages["home"] == {"count": 2, "total_ms": 400.0, "max_ms": 300.0, "avg_ms": 200.0}
    assert pages["settings"]["count"] == 1


def test_page_and_stage_names_are_validated():
    metrics = _metrics([0.0, 1.0])
    with pytest.raises(ValueError):
        metrics.record_page("", 10)
    with pytest.raises(ValueError):
        metrics.record_page("x" * 129, 10)
    with pytest.raises(ValueError):
        metrics.mark_stage("")


def test_percentile_math():
    assert percentile([], 50) is None
    assert percentile([7.0], 50) == 7.0
    assert percentile([1.0, 2.0, 3.0, 4.0, 5.0], 50) == 3.0
    assert percentile([1.0, 2.0, 3.0, 4.0, 5.0], 0) == 1.0
    assert percentile([1.0, 2.0, 3.0, 4.0, 5.0], 100) == 5.0
    assert percentile([10.0, 20.0], 25) == 12.5
    with pytest.raises(ValueError):
        percentile([1.0], 150)


def test_resources_degrade_gracefully_without_psutil():
    metrics = _metrics([0.0, 1.0], psutil_module=None)
    assert metrics.sample_resources(force=True) is None
    unavailable = [e for e in metrics._buffer if e["kind"] == KIND_RESOURCES]
    assert len(unavailable) == 1
    assert unavailable[0]["data"]["reason"] == "psutil_missing"
    # الاستدعاءات اللاحقة لا تكرر الحدث.
    metrics.sample_resources(force=True)
    assert len([e for e in metrics._buffer if e["kind"] == KIND_RESOURCES]) == 1


def test_resources_with_fake_psutil_record_samples():
    metrics = _metrics([0.0, 1.0])
    sample = metrics.sample_resources(force=True)
    assert sample == {"available": True, "cpu_percent": 12.5, "rss_mb": 512.0}
    event = [e for e in metrics._buffer if e["kind"] == KIND_RESOURCES][0]
    assert event["session"] == "s1"


def test_resource_interval_throttles_sampling():
    metrics = StartupMetrics(
        MetricsConfig(resource_min_interval=10.0),
        clock=_FakeClock([0.0, 1.0]),
        wall=_FakeClock([1000.0, 1001.0, 1002.0]),
        psutil_module=_FakePsutil(),
    )
    assert metrics.sample_resources() is not None
    assert metrics.sample_resources() is None  # داخل الفاصل الزمني الأدنى


def test_save_and_load_summary_roundtrip(tmp_path):
    path = tmp_path / "metrics" / "events.jsonl"
    metrics = _metrics([0.0, 1.5, 2.0, 3.0, 4.0, 5.0, 6.0], config={"path": path})
    metrics.mark_stage("boot")
    metrics.mark_stage("ui")
    metrics.finish_startup()
    metrics.record_page("home", 100)
    metrics.record_page("home", 300)
    metrics.sample_resources(force=True)
    written = metrics.save()
    assert written == 6
    assert path.is_file()

    summary = load_summary(path)
    assert summary["startup_total_seconds"] == 4.5
    assert summary["startup_stages"] == {"boot": 1.5, "ui": 0.5}
    assert summary["pages"]["home"]["count"] == 2
    assert summary["pages"]["home"]["max_ms"] == 300.0
    assert summary["resources"]["available"] is True
    assert summary["resources"]["rss_avg_mb"] == 512.0
    assert summary["events_read"] == 6
    assert summary["truncated"] is False


def test_save_without_path_keeps_buffer():
    metrics = _metrics([0.0, 1.0])
    metrics.mark_stage("boot")
    before = len(metrics._buffer)
    assert metrics.save() == 0
    assert len(metrics._buffer) == before


def test_rotation_keeps_newest_half(tmp_path):
    path = tmp_path / "events.jsonl"
    metrics = StartupMetrics(
        MetricsConfig(path=path, max_bytes=200, max_events=4),
        clock=_FakeClock([0.0] + [float(i) for i in range(1, 50)]),
        wall=_FakeClock([1000.0 + i for i in range(500)]),
        psutil_module=None,
    )
    for stage in ("s1", "s2", "s3", "s4", "s5"):
        metrics.mark_stage(stage)
        metrics.save()
    lines = path.read_text(encoding="utf-8").splitlines()
    assert len(lines) <= 4
    summary = load_summary(path)
    assert summary["events_read"] == len(lines)


def test_corrupt_lines_are_ignored(tmp_path):
    path = tmp_path / "events.jsonl"
    good = {"schema": 1, "kind": "startup_total", "wall": 1.0, "data": {"seconds": 9.5}}
    path.write_text(
        "{broken json\n" + json.dumps(good, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    summary = load_summary(path)
    assert summary["events_read"] == 1
    assert summary["startup_total_seconds"] == 9.5


def test_summary_of_missing_file_has_safe_defaults(tmp_path):
    summary = load_summary(tmp_path / "does-not-exist.jsonl")
    assert summary["startup_total_seconds"] is None
    assert summary["events_read"] == 0
    assert summary["resources"]["available"] is False

