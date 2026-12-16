"""اختبارات لوحة محاكي القرار — نظام #39 (decision_simulator)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
pytest.importorskip('PySide6')

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "modules" / "core"
for candidate in (str(ROOT), str(CORE), str(ROOT / "modules" / "ui")):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

from PySide6.QtWidgets import QApplication  # noqa: E402

from decision_simulator_panel import (  # noqa: E402
    build_decision_simulator_panel,
    format_ranking,
    parse_pairs_text,
)
from features.loky_decision_simulator import ScenarioLab  # noqa: E402


def _ensure_qapp():
    if QApplication.instance() is None:
        QApplication([])


def test_parse_pairs_text_parses_arabic_pairs():
    result = parse_pairs_text('التكلفة:0.4, الوقت:0.3, الجودة: 0.3')
    assert result == {'التكلفة': 0.4, 'الوقت': 0.3, 'الجودة': 0.3}


def test_parse_pairs_text_rejects_malformed_and_empty():
    with pytest.raises(ValueError):
        parse_pairs_text('بدون نقطتين')
    with pytest.raises(ValueError):
        parse_pairs_text('   ')


def test_parse_pairs_text_validates_score_range():
    with pytest.raises(ValueError):
        parse_pairs_text('التكلفة:12', scores=True)
    assert parse_pairs_text('التكلفة:10', scores=True) == {'التكلفة': 10.0}


def test_format_ranking_renders_report_with_risks():
    text = format_ranking({'title': 'اختيار',
                           'method_ar': 'متوسط موزون',
                           'ranking': [{'name': 'أ', 'weighted_score': 7.5,
                                        'risk_assessment_available': True, 'risks': ['خطر1']},
                                       {'name': 'ب', 'weighted_score': 5.0,
                                        'risk_assessment_available': False, 'risks': []}],
                           'leader': 'أ'})
    assert 'مُحاكي القرار — اختيار' in text
    assert '1. أ: 7.5 — مخاطر: خطر1' in text
    assert '2. ب: 5.0 — لم تتوفر مراجعة مخاطر لهذا البديل' in text
    assert 'الأفضل حاليًا: أ (القرار النهائي للمالك)' in text


def test_panel_full_flow_with_real_scenario_lab(tmp_path):
    _ensure_qapp()
    lab = ScenarioLab(tmp_path)
    try:
        panel = build_decision_simulator_panel(None, lab)
        assert 'لا قرارات' in panel.decisions_list.item(0).text()
        panel.title_box.setText('اختيار جهاز')
        panel.criteria_box.setText('التكلفة:0.5, الجودة:0.5')
        panel.create_decision()
        assert panel.decisions_list.count() == 1
        assert bool(panel._selected_decision_id())
        panel.scenario_box.setText('الخيار الأول')
        panel.scores_box.setText('التكلفة:8, الجودة:6')
        panel.notes_box.setText('خيار اقتصادي')
        panel.add_scenario()
        assert 'أُضيف السيناريو' in panel.status_label.text()
        panel.evaluate_selected()
        text = panel.report_view.toPlainText()
        assert 'الخيار الأول' in text and 'الأفضل حاليًا' in text
        assert 'القرار النهائي للمالك' in text
        # مدخل شاذ يظهر خطأ صادقًا دون تعطيل اللوحة
        panel.criteria_box.setText('بدون نقطتين')
        panel.create_decision()
        assert 'تعذر إنشاء القرار' in panel.status_label.text()
    finally:
        pass


def test_panel_requires_selection_for_scenario_and_evaluate(tmp_path):
    _ensure_qapp()
    lab = ScenarioLab(tmp_path)
    panel = build_decision_simulator_panel(None, lab)
    panel.scenario_box.setText('سيناريو بلا قرار')
    panel.scores_box.setText('التكلفة:5')
    panel.add_scenario()
    assert 'اختر قرارًا' in panel.status_label.text()
    panel.evaluate_selected()
    assert 'اختر قرارًا' in panel.status_label.text()


def test_panel_failsafe_when_lab_raises():
    _ensure_qapp()

    class _BrokenLab:
        def list_decisions(self):
            raise RuntimeError("closed")

    panel = build_decision_simulator_panel(None, _BrokenLab())
    assert 'تعذر جلب القرارات' in panel.status_label.text()


def test_main_py_wires_opener_and_page3_button():
    source = (ROOT / 'main.py').read_text(encoding='utf-8')
    assert 'def _open_decision_simulator_dialog(parent=None) -> int:' in source
    assert 'from decision_simulator_panel import open_decision_simulator_dialog' in source
    assert 'open_decision_simulator_dialog(parent, SCENARIO_LAB)' in source
    assert "_open_decision_simulator_dialog(dialog)" in source


def test_chat_agent_tools_already_use_the_same_lab():
    """الربط الحي بالمحادثة قائم عبر agent_tools على نفس الخدمة."""
    source = (ROOT / "modules" / "services" / "agent_tools.py").read_text(encoding="utf-8")
    assert 'SCENARIO_LAB' in source
    assert 'decision_simulator_evaluate' in source
