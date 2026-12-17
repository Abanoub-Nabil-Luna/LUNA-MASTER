# -*- coding: utf-8 -*-
"""اختبارات سجل تشغيل الوكلاء الفرعيين — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_subagent_ledger.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_subagent_ledger", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def ledger(mod):
    return mod.SubagentLedger()


def test_register_validates_and_dedups_deps(ledger, mod):
    ledger.register("a", "coder", priority=10)
    ledger.register("b", "tester", priority=5, depends_on=["a", "a", " "])
    record = ledger.record_of("b")
    assert record.depends_on == ("a",)
    with pytest.raises(mod.LedgerError):
        ledger.register("a", "مكرر")
    with pytest.raises(mod.LedgerError):
        ledger.register("", "بلا معرف")
    with pytest.raises(mod.LedgerError):
        ledger.register("c", "بلا سلف", depends_on=["ghost"])
    with pytest.raises(mod.LedgerError):
        ledger.register("d", "على الذات", depends_on=["d"])


def test_ready_respects_deps_then_priority_then_order(ledger):
    ledger.register("z-late", "coder", priority=1)
    ledger.register("a-early", "coder", priority=1)
    ledger.register("top", "reviewer", priority=0)
    ledger.register("blocked", "tester", priority=0, depends_on=["z-late"])
    ready = [r.run_id for r in ledger.ready()]
    assert ready == ["top", "z-late", "a-early"]


def test_ready_unlocks_after_dep_completes(ledger):
    ledger.register("a", "coder")
    ledger.register("b", "tester", depends_on=["a"])
    assert [r.run_id for r in ledger.ready()] == ["a"]
    ledger.start("a")
    assert [r.run_id for r in ledger.ready()] == []
    ledger.complete("a")
    assert [r.run_id for r in ledger.ready()] == ["b"]


def test_state_machine_rejects_illegal_transitions(ledger, mod):
    ledger.register("a", "coder")
    with pytest.raises(mod.LedgerError):
        ledger.complete("a")  # pending → done مرفوض
    ledger.start("a")
    ledger.complete("a")
    with pytest.raises(mod.LedgerError):
        ledger.start("a")
    with pytest.raises(mod.LedgerError):
        ledger.fail("a")
    with pytest.raises(mod.LedgerError):
        ledger.start("ghost")


def test_cancel_cascades_to_pending_descendants(ledger):
    ledger.register("root", "coder")
    ledger.register("mid", "tester", depends_on=["root"])
    ledger.register("leaf", "writer", depends_on=["mid"])
    ledger.register("unrelated", "planner")
    cancelled = ledger.cancel("root")
    assert sorted(cancelled) == ["leaf", "mid", "root"]
    assert ledger.state_of("unrelated") == mod.PENDING
    assert ledger.state_of("leaf") == mod.CANCELLED


def test_cancel_keeps_finished_history(ledger):
    ledger.register("root", "coder")
    ledger.register("child", "tester", depends_on=["root"])
    ledger.start("child")
    ledger.complete("child")
    cancelled = ledger.cancel("root")
    assert cancelled == ["root"]
    assert ledger.state_of("child") == mod.DONE


def test_cancelled_parent_blocks_children_visibility(ledger, mod):
    ledger.register("root", "coder")
    ledger.register("child", "tester", depends_on=["root"])
    ledger.cancel("root")
    blocked = ledger.blocked()
    assert len(blocked) == 1
    assert blocked[0]["run_id"] == "child"
    assert any("عالق خلف" in reason for reason in blocked[0]["reasons"])


def test_blocked_reports_waiting_and_running(ledger, mod):
    ledger.register("run-a", "coder")
    ledger.register("run-b", "coder")
    ledger.register("waiter", "tester", depends_on=["run-a", "run-b"])
    ledger.start("run-b")
    ledger.register("child", "writer", depends_on=["waiter"])
    rows = {row["run_id"]: row["reasons"] for row in ledger.blocked()}
    assert any("ينتظر run-a" in r for r in rows["waiter"])
    assert any("جارٍ" in r for r in rows["waiter"])
    assert "waiter" in rows["child"][0]


def test_summary_counts_all_states(ledger, mod):
    ledger.register("a", "coder")
    ledger.register("b", "coder")
    ledger.register("c", "coder")
    ledger.start("a")
    ledger.complete("b")
    ledger.fail("c")
    ledger.register("d", "coder")
    ledger.cancel("d")
    summary = ledger.summary()
    assert summary == {"total": 4, "pending": 0, "running": 1, "done": 1,
                       "failed": 1, "cancelled": 1}


def test_integrity_check_clean_and_broken(ledger, mod):
    ledger.register("a", "coder")
    ledger.register("b", "tester", depends_on=["a"])
    ledger.start("a")
    ledger.complete("a")
    ledger.start("b")
    ledger.complete("b")
    assert ledger.integrity_check() == []


def test_state_of_unknown_raises(ledger, mod):
    with pytest.raises(mod.LedgerError):
        ledger.state_of("ghost")
    with pytest.raises(mod.LedgerError):
        ledger.record_of("ghost")


def test_cancel_cascade_via_running_intermediate(ledger, mod):
    ledger.register("root", "coder")
    ledger.register("mid", "tester", depends_on=["root"])
    ledger.register("leaf", "writer", depends_on=["mid"])
    ledger.start("root")
    ledger.cancel("root")
    assert ledger.state_of("mid") == mod.CANCELLED
    assert ledger.state_of("leaf") == mod.CANCELLED
    assert ledger.ready() == []
