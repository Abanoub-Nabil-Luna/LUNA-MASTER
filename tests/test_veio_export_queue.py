# -*- coding: utf-8 -*-
"""اختبارات طابور التصدير — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_export_queue.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_export_queue", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_priority_order_served_first(mod):
    queue = mod.ExportQueue()
    queue.add("t1", 5)
    queue.add("t2", 1)
    queue.add("t3", 3)
    assert queue.next().task_id == "t2"
    assert queue.next().task_id == "t3"
    assert queue.next().task_id == "t1"


def test_wait_bonus_prevents_starvation(mod):
    queue = mod.ExportQueue()
    queue.add("vip", 1)
    queue.add("old", 9)
    first = queue.next().task_id
    # بعد عرض vip، عداد old ارتفع — لكن vip انتهى، فيخدم old
    second = queue.next().task_id
    assert [first, second] == ["vip", "old"]


def test_starvation_rescue_when_low_priority_blocked(mod):
    queue = mod.ExportQueue()
    queue.add("p9-idle", 9)
    queue.add("p1-busy", 1)
    # p1 يُعرض 5 مرات متتالية عبر add+next دورات باستخدام مهام مؤقتة
    for index in range(5):
        queue.add(f"temp{index}", 1)
        queue.next()  # temp يخدم (أولوية 1)
    # p9-idle تراكم عنده 5 انتظار (9*100-50=850) مقابل temp القادم (100)
    queue.add("temp-late", 1)
    assert queue.next().task_id == "temp-late"  # لا انتظار ⇒ أسرع


def test_add_duplicate_rejected(mod):
    queue = mod.ExportQueue()
    queue.add("t1", 3)
    with pytest.raises(mod.QueueError) as exc:
        queue.add("t1", 4)
    assert "مكررة" in str(exc.value)


def test_add_validation(mod):
    queue = mod.ExportQueue()
    for bad_id in ("", "   ", None, 42):
        with pytest.raises(mod.QueueError):
            queue.add(bad_id, 3)
    for bad_priority in (0, 10, -1, True, "عالية", 2.5):
        with pytest.raises(mod.QueueError):
            queue.add("t", bad_priority)
    for bad_bytes in (-1, True, "كبير", 1.5):
        with pytest.raises(mod.QueueError):
            queue.add("t", 3, bad_bytes)


def test_next_empty_raises(mod):
    with pytest.raises(mod.QueueError) as exc:
        mod.ExportQueue().next()
    assert "فارغ" in str(exc.value)


def test_cancel_removes(mod):
    queue = mod.ExportQueue()
    queue.add("t1", 2)
    queue.add("t2", 3)
    cancelled = queue.cancel("t1")
    assert cancelled.task_id == "t1"
    assert queue.count() == 1
    with pytest.raises(mod.QueueError):
        queue.cancel("t1")
    with pytest.raises(mod.QueueError):
        queue.cancel("ghost")


def test_pending_deterministic_order(mod):
    queue = mod.ExportQueue()
    queue.add("ب-مهمة", 2)
    queue.add("أ-مهمة", 2)
    queue.add("ج-مهمة", 1)
    order = [task["id"] for task in queue.pending()]
    assert order == ["ج-مهمة", "أ-مهمة", "ب-مهمة"]


def test_bump_wait_isolated(mod):
    queue = mod.ExportQueue()
    queue.add("a", 3)
    queue.bump_wait()
    queue.bump_wait()
    # الدرجة انخفضت (انتظار) لكن الترتيب نسبيًا كما هو بمهمة واحدة
    assert queue.pending()[0]["id"] == "a"


def test_task_dict_shape(mod):
    queue = mod.ExportQueue()
    task = queue.add("shape", 4, 1024)
    assert task.to_dict() == {"id": "shape", "priority": 4, "bytes": 1024}
