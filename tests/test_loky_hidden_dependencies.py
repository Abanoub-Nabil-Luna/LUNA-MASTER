# -*- coding: utf-8 -*-
"""اختبارات LOKY-073 — اكتشاف الاعتماديات الخفية."""
from __future__ import annotations
import sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import loky_hidden_dependencies as lhd  # noqa: E402


def make_finder():
    recs = [
        lhd.DependencyRecord("core", ["config"]),
        lhd.DependencyRecord("config", []),
        lhd.DependencyRecord("voice", ["core", "audio_lib"]),
        lhd.DependencyRecord("vision", ["core", "video_lib"]),
    ]
    return lhd.HiddenDependencyFinder(recs)


def test_feature_identity():
    assert "LOKY-073" in (lhd.__doc__ or "")


def test_graph_as_declared():
    g = make_finder().graph()
    assert g["voice"] == ["core", "audio_lib"]


def test_missing_declared():
    r = make_finder().declared_but_missing()
    assert ("voice", "audio_lib") in r and ("vision", "video_lib") in r


def test_hidden_from_observed_usage():
    f = make_finder()
    usage = {"core": {"config", "voice"}}  # استخدم voice دون إعلانه
    hidden = f.hidden_dependencies(usage)
    assert ("core", "voice") in hidden


def test_hidden_ignores_declared_and_self():
    f = make_finder()
    usage = {"voice": {"core", "audio_lib", "voice"}}
    assert f.hidden_dependencies(usage) == []


def test_transitive():
    f = make_finder()
    assert f.transitive("voice") == {"core", "config"}
    assert f.transitive("core") == {"config"}


def test_transitive_unknown_raises():
    try:
        make_finder().transitive("ghost")
        assert False
    except KeyError:
        pass


def test_cycle_detection():
    recs = [
        lhd.DependencyRecord("a", ["b"]),
        lhd.DependencyRecord("b", ["c"]),
        lhd.DependencyRecord("c", ["a"]),
        lhd.DependencyRecord("d", []),
    ]
    cycles = lhd.HiddenDependencyFinder(recs).cycles()
    assert len(cycles) == 1 and set(cycles[0]) == {"a", "b", "c"} and cycles[0][0] == "a"


def test_self_cycle():
    recs = [lhd.DependencyRecord("x", ["x"])]
    assert lhd.HiddenDependencyFinder(recs).cycles() == [["x"]]


def test_duplicate_record_rejected():
    recs = [lhd.DependencyRecord("a", []), lhd.DependencyRecord("a", [])]
    try:
        lhd.HiddenDependencyFinder(recs)
        assert False
    except ValueError:
        pass


def test_report_counts():
    f = make_finder()
    rep = f.report({"core": {"voice"}})
    assert rep["entities"] == 4 and rep["declared_edges"] == 4
    assert len(rep["hidden"]) == 1 and len(rep["missing"]) == 2 and rep["cycles"] == []
