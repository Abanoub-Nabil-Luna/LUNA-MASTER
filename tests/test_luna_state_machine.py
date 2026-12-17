"""اختبارات luna_state_machine — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_state_machine import StateMachine, order_machine, traffic_light_machine


def test_initial_state():
    sm = traffic_light_machine()
    assert sm.state == "أخضر"


def test_fire_valid_event():
    sm = traffic_light_machine()
    assert sm.fire("انتهى الزمن") == "أصفر"


def test_fire_invalid_event():
    sm = traffic_light_machine()
    try:
        sm.fire("اعكس")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_full_cycle():
    sm = traffic_light_machine()
    for _ in range(3):
        sm.fire("انتهى الزمن")
    assert sm.state == "أخضر"


def test_history():
    sm = traffic_light_machine()
    sm.fire("انتهى الزمن")
    sm.fire("انتهى الزمن")
    assert sm.history == ["أخضر", "أصفر", "أحمر"]


def test_can_and_available():
    sm = traffic_light_machine()
    assert sm.can("انتهى الزمن") is True
    assert sm.can("تحليق") is False
    assert sm.available_events() == ["انتهى الزمن"]


def test_guard_blocks():
    sm = StateMachine("idle", [("idle", "run", "start", lambda s: False)])
    assert sm.can("start") is False
    try:
        sm.fire("start")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_guard_allows():
    sm = StateMachine("idle", [("idle", "run", "start", lambda s: True)])
    sm.fire("start")
    assert sm.state == "run"


def test_path_to():
    sm = order_machine()
    path = sm.path_to("مسلّم")
    assert path == ["ادفع", "اشحن", "تسليم"]


def test_path_to_unreachable():
    sm = order_machine()
    assert sm.path_to("الفضاء") is None


def test_is_final():
    sm = order_machine()
    assert sm.is_final(["جديد"]) is False
    sm.fire("ادفع")
    sm.fire("اشحن")
    sm.fire("تسليم")
    assert sm.is_final(["مسلّم", "ملغي"]) is True


def test_initial_validation():
    try:
        StateMachine("ghost", [("a", "b", "go")])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_dot_export():
    sm = traffic_light_machine()
    dot = sm.dot_export()
    assert dot.startswith("digraph fsm {")
    assert 'أخضر -> أصفر' in dot


def test_reset():
    sm = order_machine()
    sm.fire("ادفع")
    sm.reset()
    assert sm.state == "جديد"
    assert sm.history == ["جديد"]


def test_cancel_paths():
    sm = order_machine()
    sm.fire("إلغاء")
    assert sm.state == "ملغي"
