# -*- coding: utf-8 -*-
"""اختبارات طبقة الرسوم النصية — نظام #16 (توزيعات/مقارنات مجموعات).

التحليل نفسه (correlations/distribution/group_compare) موجود مسبقًا في
luna_data_analysis.py؛ هذا الملف يغطي طبقة العرض النصية المضافة فوقه:
render_bars/distribution_chart/group_compare_chart.

الاختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "modules" / "core"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from modules.core.integrations.luna_data_analysis import (  # noqa: E402
    DataAnalysisError,
    LunaDataAnalyzer,
)


def _write_csv(tmp_path, name, header, rows):
    path = tmp_path / name
    lines = [",".join(header)]
    lines.extend(",".join(str(value) for value in row) for row in rows)
    path.write_text('\n'.join(lines), encoding='utf-8')
    return path


@pytest.fixture()
def analyzer(tmp_path):
    return LunaDataAnalyzer(tmp_path)


def test_distribution_chart_renders_bin_bars(analyzer, tmp_path):
    path = _write_csv(tmp_path, 'sales.csv', ['value'],
                      [(i,) for i in range(1, 13)])
    chart = analyzer.distribution_chart(path, 'value', bins=6)
    assert chart['source'] == 'distribution'
    assert 'خصوصية' in chart['privacy'] or chart['privacy'].strip() != ''
    bars = [line for line in chart['chart'].splitlines() if line.strip()]
    assert len(bars) == 6
    assert all('#' in line or '(صفر)' in line for line in bars)


def test_group_compare_chart_ranks_group_means(analyzer, tmp_path):
    rows = [('أ', 10), ('أ', 12), ('أ', 11), ('ب', 2), ('ب', 3), ('ب', 1)]
    path = _write_csv(tmp_path, 'groups.csv', ['group', 'score'], rows)
    chart = analyzer.group_compare_chart(path, 'group', 'score')
    assert chart['source'] == 'group_compare'
    assert 'أ' in chart['chart'] and 'ب' in chart['chart']
    lines = chart["chart"].splitlines()
    assert len(lines) == 2
    bar_a = next(line for line in lines if 'أ' in line)
    bar_b = next(line for line in lines if 'ب' in line)
    assert bar_a.count('#') > bar_b.count('#')


def test_render_bars_handles_negative_and_zero(analyzer):
    art = analyzer.render_bars([('up', 10), ('down', -5), ('flat', 0)])
    lines = art.splitlines()
    assert '-' in next(line for line in lines if 'down' in line)
    assert '(صفر)' in next(line for line in lines if 'flat' in line)
    with pytest.raises(DataAnalysisError):
        analyzer.render_bars([])


def test_charts_refuse_missing_column(analyzer, tmp_path):
    path = _write_csv(tmp_path, 'tiny.csv', ['a'], [(1,), (2,), (3,)])
    with pytest.raises(DataAnalysisError):
        analyzer.distribution_chart(path, 'ghost')
    with pytest.raises(DataAnalysisError):
        analyzer.group_compare_chart(path, 'ghost', 'a')