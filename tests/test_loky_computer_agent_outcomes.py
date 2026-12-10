from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "modules" / "core"
if str(CORE) not in sys.path:
    sys.path.insert(0, str(CORE))

from loky_computer_agent import ComputerAgent  # noqa: E402


def _bare_agent() -> ComputerAgent:
    agent = ComputerAgent.__new__(ComputerAgent)
    agent.log_path = None
    return agent


def test_done_action_is_completed_and_screen_evidence_is_recorded():
    agent = _bare_agent()
    result = agent._finish("تم إنهاء المهمة.\nالدليل من الشاشة: ظهرت رسالة النجاح", 4, ok=True)
    assert result.startswith("✅ ")
    assert agent.last_outcome == {
        "status": "completed",
        "steps": 4,
        "screen_evidence": True,
    }


def test_done_without_visible_evidence_is_not_claimed_as_screen_verified():
    agent = _bare_agent()
    result = agent._finish("تم إنهاء المهمة.", 2, ok=True)
    assert result.startswith("✅ ")
    assert agent.last_outcome == {
        "status": "completed",
        "steps": 2,
        "screen_evidence": False,
    }


def test_ask_user_and_denied_confirmation_are_blocked_not_completed():
    ask_user = _bare_agent()
    ask_user._finish("محتاج منك: اكتب اسم الملف.", 1)
    assert ask_user.last_outcome["status"] == "blocked"

    denied = _bare_agent()
    denied._finish("وقفت لأنك رفضت خطوة حساسة.", 2)
    assert denied.last_outcome["status"] == "blocked"


def test_explicit_stop_is_cancelled_and_other_incomplete_runs_fail():
    stopped = _bare_agent()
    stopped._finish("تم الإيقاف بناءً على طلبك.", 3)
    assert stopped.last_outcome["status"] == "cancelled"

    failed = _bare_agent()
    failed._finish("وصلت للحد الأقصى دون إتمام المهمة.", 30)
    assert failed.last_outcome["status"] == "failed"
