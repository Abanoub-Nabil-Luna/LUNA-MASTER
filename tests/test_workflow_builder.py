# -*- coding: utf-8 -*-
"""اختبارات منشئ سير العمل المرئي (النظام 18) — offscreen بلا تنفيذ فعلي."""
from pathlib import Path

import os

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PySide6.QtWidgets import QApplication

from loky_automation_planner import AutomationPlanner
from workflow_builder import (TRIGGER_EVENT,
                              WorkflowBuilderPanel,
                              build_workflow_spec,
                              format_preview)


def _qapp():
    return QApplication.instance() or QApplication([])


def _planner():
    return AutomationPlanner({"log": lambda params: "سجّل: " + str(params.get("msg", ""))})


def test_build_workflow_spec_chaining():
    spec = build_workflow_spec('p1', 'خطة', 'manual', '', [
        {'step_id': 'a', 'action': 'log', 'params': {}},
        {'step_id': 'b', 'action': 'log', 'params': {}},
    ])
    assert spec['steps'][0]['next_step'] == 'b'
    assert spec['steps'][1]['next_step'] is None
    assert 'event_name' not in spec
    spec2 = build_workflow_spec('p1', 'خطة', 'event', 'بدء التشغيل', [
        {'step_id': 'a', 'action': 'log', 'params': {}, 'next_step': 'b'},
        {'step_id': 'b', 'action': 'log', 'params': {}},
    ])
    assert spec2['event_name'] == 'بدء التشغيل'
    assert spec2['steps'][0]['next_step'] == 'b'  # الربط الصريح يفوز


def test_format_preview_error_and_ok():
    err = format_preview({'ok': False, 'errors': ['خطأ تجريبي']})
    assert err.startswith('❌') and 'خطأ تجريبي' in err
    ok = format_preview({'ok': True, 'name': 'ن', 'trigger': 'manual',
                         'preview': [{'step': 'a', 'action': 'log', 'params': {'msg': 'hi'}}]})
    assert '[a] log' in ok and 'hi' in ok and 'manual' in ok


def test_panel_preview_save_dry_run():
    _qapp()
    planner = _planner()
    panel = WorkflowBuilderPanel(planner, ['log'])
    panel.name_edit.setText('روتين صباحي')
    panel.plan_id_edit.setText('wf_morning')
    panel.add_step({'step_id': 's1', 'action': 'log', 'params': {'msg': 'أولى'}})
    panel.add_step({'step_id': 's2', 'action': 'log', 'params': {'msg': 'ثانية'}})
    result = panel.preview()
    assert result.get('ok') is True
    assert panel.save_button.isEnabled()
    text = panel.preview_text.toPlainText()
    assert '[s1] log' in text and 's2' in text
    assert panel.collect_spec()['steps'][0]['next_step'] == 's2'
    assert panel.collect_spec()['steps'][1]['next_step'] is None
    saved = panel.save()
    assert saved == 'wf_morning'
    assert 'wf_morning' in planner.list_plans()
    assert not panel.save_button.isEnabled()  # الحفظ قرار صريح لكل معاينة
    seq = panel.dry_run()
    assert isinstance(seq, list) and len(seq) == 2
    assert 's2' in panel.preview_text.toPlainText()


def test_panel_preview_error_disables_save():
    _qapp()
    panel = WorkflowBuilderPanel(_planner(), ['log'])
    panel.name_edit.setText('خطة فاسدة')
    panel.plan_id_edit.setText('wf_bad')
    panel.add_step({'step_id': 'a', 'action': 'ghost'})
    result = panel.preview()
    assert result.get('ok') is False
    assert not panel.save_button.isEnabled()
    assert 'فشل التحقق' in panel.preview_text.toPlainText()


def test_panel_event_trigger_requires_name():
    _qapp()
    panel = WorkflowBuilderPanel(_planner(), ['log'])
    panel.name_edit.setText('خطة حدث')
    panel.plan_id_edit.setText('wf_evt')
    idx = panel.trigger_combo.findData(TRIGGER_EVENT)
    panel.trigger_combo.setCurrentIndex(idx)
    assert panel.current_trigger() == 'event'
    assert panel.event_name_edit.isEnabled()  # الإشارة فعّلت حقل اسم الحدث
    panel.add_step({'step_id': 'a', 'action': 'log'})
    assert panel.preview().get("ok") is False  # مشغّل حدث بلا اسم حدث
    panel.event_name_edit.setText('بدء التشغيل')
    assert panel.preview().get("ok") is True


def test_panel_apply_step_rejects_bad_json():
    _qapp()
    panel = WorkflowBuilderPanel(_planner(), ['log'])
    panel.add_step({'step_id': 'a', 'action': 'log', 'params': {'msg': 'x'}})
    panel.steps_list.setCurrentRow(0)
    panel.params_edit.setPlainText('{bad json')
    assert panel.apply_step() is False
    assert 'JSON' in panel.status_label.text()
    assert panel.collect_steps()[0]['params'] == {'msg': 'x'}


def test_panel_move_and_remove():
    _qapp()
    panel = WorkflowBuilderPanel(_planner(), ['log'])
    panel.add_step({'step_id': 'a', 'action': 'log'})
    panel.add_step({'step_id': 'b', 'action': 'log'})
    panel.add_step({'step_id': 'c', 'action': 'log'})
    panel.steps_list.setCurrentRow(2)
    panel.move_step(-1)
    ids = [s['step_id'] for s in panel.collect_steps()]
    assert ids == ['a', 'c', 'b']
    panel.remove_step()
    ids = [s['step_id'] for s in panel.collect_steps()]
    assert ids == ['a', 'c']


def test_main_integration_source():
    src = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")
    assert src.count('_open_workflow_builder_dialog') >= 2
    assert 'المنشئ المرئي الحقيقي' in src
    assert 'AutomationPlanner(dict(_WORKFLOW_PLANNER_ACTIONS))' in src