"""اختبارات luna_pipeline — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_pipeline import (
    Pipeline,
    compose,
    conditional_pipeline,
    map_filter_pipeline,
)


def test_pipeline_success():
    p = Pipeline([
        ("double", lambda x: x * 2),
        ("inc", lambda x: x + 1),
    ])
    report = p.run(5)
    assert report.success is True
    assert report.final_value() == 11


def test_pipeline_stops_on_error():
    def boom(x):
        raise ValueError("انفجرت")

    p = Pipeline([
        ("ok", lambda x: x + 1),
        ("boom", boom),
        ("never", lambda x: x * 100),
    ])
    report = p.run(1)
    assert report.success is False
    assert report.failed_stages() == ["boom"]
    assert report.first_error() == "انفجرت"
    assert len(report.results) == 2


def test_pipeline_add_stage_chaining():
    p = Pipeline()
    result = p.add_stage("a", lambda x: x).add_stage("b", lambda x: x)
    assert result is p
    assert len(p.stages) == 2


def test_pipeline_non_callable_rejected():
    p = Pipeline()
    try:
        p.add_stage("bad", "not-callable")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_run_ignore_errors_continues():
    def boom(x):
        raise RuntimeError("skip me")

    p = Pipeline([
        ("a", lambda x: x + 1),
        ("boom", boom),
        ("c", lambda x: x * 2),
    ])
    report = p.run_ignore_errors(3)
    assert report.final_value() == 8
    assert report.failed_stages() == ["boom"]


def test_empty_pipeline():
    report = Pipeline().run(9)
    assert report.success is True
    assert report.final_value() is None


def test_report_to_dicts():
    p = Pipeline([("id", lambda x: x)])
    report = p.run("x")
    assert report.to_dicts()[0]["name"] == "id"
    assert report.to_dicts()[0]["ok"] is True


def test_report_bool():
    assert bool(Pipeline([("ok", lambda x: x)]).run(1)) is True
    assert bool(Pipeline([("no", lambda x: 1 / 0)]).run(1)) is False


def test_compose():
    inc = lambda x: x + 1
    dbl = lambda x: x * 2
    assert compose(inc, dbl)(3) == 8


def test_conditional_pipeline():
    yes = conditional_pipeline(True, lambda x: "T", lambda x: "F")
    no = conditional_pipeline(False, lambda x: "T", lambda x: "F")
    assert yes("in") == "T"
    assert no("in") == "F"


def test_map_filter_pipeline():
    run = map_filter_pipeline(lambda x: x * x, lambda x: x % 2 == 1)
    assert run([1, 2, 3, 4, 5]) == [1, 9, 25]
