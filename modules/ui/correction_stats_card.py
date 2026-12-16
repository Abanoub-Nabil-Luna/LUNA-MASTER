"""بطاقة إحصاءات تعلّم التصحيحات للنظام #10 (evolution_personalization).

تعرض — داخل صفحة «القدرات الإضافية» البصرية على Windows — إحصاء
ExtraHub.correction_stats() القادم من CorrectionLearner: عدد أزواج
التصحيح المحفوظة مقابل الحد الأقصى، عتبة الثقة، عدد أزواج الأسرار
المرفوضة (refused_secrets)، وحالة الربط بالذاكرة الدلالية المشروعة
الوحيدة التي يملكها المستخدم. عرض فقط: لا يكتب في أي ذاكرة ولا يلمس أسرارًا.
"""
from __future__ import annotations

from typing import Any

from PySide6.QtWidgets import QLabel

UNAVAILABLE_TEXT = 'إحصاءات التصحيح غير متاحة حاليًا.'


def format_correction_stats(stats: dict[str, Any]) -> str:
    """يرجع سطرًا عربيًا واحدًا يلخّص قاموس correction_stats."""
    pairs = int(stats.get('pairs', 0))
    max_pairs = int(stats.get('max_pairs', 0))
    refused = int(stats.get('refused_secrets', 0))
    threshold = float(stats.get('threshold', 0.0))
    bound_text = 'نعم' if bool(stats.get('memory_bound', False)) else 'لا'
    return ('تعلّم التصحيحات — المحفوظ: ' + str(pairs) + ' / ' + str(max_pairs)
            + ' · عتبة الثقة: ' + ('%.2f' % threshold)
            + ' · أسرار مرفوضة: ' + str(refused)
            + ' · مرتبط بالذاكرة المشروعة: ' + bound_text)


class CorrectionStatsLabel(QLabel):
    """ملصق قابل للتحديث يعرض إحصاء متعلّم التصحيح عبر ExtraHub."""

    def __init__(self, hub: Any = None, parent: Any = None) -> None:
        super().__init__(parent)
        self.setObjectName('correctionStatsLabel')
        self.setWordWrap(True)
        self._hub = hub
        self.refresh_from(hub)

    def refresh_from(self, hub: Any = None) -> None:
        """يعيد القراءة من المركز؛ أي فشل يظهر كنص «غير متاحة» دون تعطيل الصفحة."""
        target = hub if hub is not None else self._hub
        if target is None:
            self.setText(UNAVAILABLE_TEXT)
            return
        try:
            self.setText(format_correction_stats(target.correction_stats()))
        except Exception:
            self.setText(UNAVAILABLE_TEXT)


def build_correction_stats_label(hub: Any) -> CorrectionStatsLabel:
    """نقطة الربط المستخدمة من main.py داخل open_extra_center."""
    return CorrectionStatsLabel(hub)


def _run() -> int:
    """فحص ذاتي offscreen بهبّ وهمي: صياغة، ملصق سليم، وملصق فاشل."""
    import os

    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    from PySide6.QtWidgets import QApplication

    class _FakeHub:
        def __init__(self, stats: dict[str, Any], fail: bool = False) -> None:
            self._stats = dict(stats)
            self._fail = fail

        def correction_stats(self) -> dict[str, Any]:
            if self._fail:
                raise RuntimeError('correction learner unavailable')
            return dict(self._stats)

    stats = {'pairs': 7, 'threshold': 0.8, 'refused_secrets': 2,
             'max_pairs': 2000, 'memory_bound': True}
    expected = ('تعلّم التصحيحات — المحفوظ: 7 / 2000 · عتبة الثقة: 0.80'
                ' · أسرار مرفوضة: 2 · مرتبط بالذاكرة المشروعة: نعم')
    app = QApplication.instance() or QApplication([])
    ok = format_correction_stats(stats) == expected
    label = build_correction_stats_label(_FakeHub(stats))
    ok = ok and label.objectName() == 'correctionStatsLabel'
    ok = ok and label.text() == expected
    empty = build_correction_stats_label(_FakeHub({}, fail=True))
    ok = ok and empty.text() == UNAVAILABLE_TEXT
    none_label = build_correction_stats_label(None)
    ok = ok and none_label.text() == UNAVAILABLE_TEXT
    app.processEvents()
    print('CORRECTION_STATS_CARD_OK' if ok else 'CORRECTION_STATS_CARD_FAIL')
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(_run())
