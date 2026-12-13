# -*- coding: utf-8 -*-
"""اختبارات نقاط فحص المهام: حفظ/استرجاع/إغلاق + وجود التوصيل في حلقة الوكيل."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'modules' / 'core'))

import loky_task_checkpoints as C  # noqa: E402


def test_save_latest_mark_done(tmp_path):
    store = C.CheckpointStore(str(tmp_path / 'cp.sqlite'))
    assert store.latest('مهمة غير موجودة') is None
    store.save('لخص الملف المرفق', 2, [{'step': 1}, {'step': 2}])
    rec = store.latest('لخص الملف المرفق')
    assert rec is not None and rec['done'] is False and rec['step'] == 2
    assert len(rec['snapshot']) == 2
    store.mark_done('لخص الملف المرفق')
    assert store.latest('لخص الملف المرفق')['done'] is True
    store.close()


def test_task_key_is_stable_and_normalized():
    assert C.task_key_for('لخص  الملف') == C.task_key_for('لخص الملف')
    assert C.task_key_for('مهمة أ') != C.task_key_for('مهمة ب')


def test_list_open_returns_pending(tmp_path):
    store = C.CheckpointStore(str(tmp_path / 'cp.sqlite'))
    store.save('مهمة مفتوحة', 1, [])
    store.save('مهمة منتهية', 3, [])
    store.mark_done('مهمة منتهية')
    open_items = store.list_open()
    assert [o['task'] for o in open_items] == ['مهمة مفتوحة']
    store.close()


def test_enabled_flag_off_by_default(monkeypatch):
    monkeypatch.delenv('LOKY_TASK_CHECKPOINTS', raising=False)
    assert C.enabled() is False
    monkeypatch.setenv('LOKY_TASK_CHECKPOINTS', '1')
    assert C.enabled() is True


def test_agent_loop_has_checkpoint_wiring():
    src = (ROOT / 'modules' / 'core' / 'agents' / 'loky_agent_loop.py').read_text(encoding='utf-8')
    assert 'LOKY_TASK_CHECKPOINTS' in src
    assert 'CheckpointStore' in src or 'checkpoint' in src.lower()
