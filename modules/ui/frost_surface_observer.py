"""FrostSurfaceObserver — تعميم سطح Frost/الزجاج المصنفر على كل النوافذ العليا.

main.py يطبّق خلفية الزجاج (glass_background_qss) على النافذة الرئيسية فقط عند
البدء وعند تبديل الثيم؛ الحوارات ونوافذ الأدوات التي تُنشأ لاحقًا ترث QSS
التطبيقي (WINDOW_QSS) لكن دون سطح الزجاج، فتبدو مسطّحة بجوار النافذة الرئيسية.

هذا المراقب يتبع نفس نمط مراقب لغة الواجهة (InterfaceLanguageManager):
مرشّح أحداث على مستوى التطبيق — عند أول ظهور (QEvent.Show) لأي نافذة عليا
ليست النافذة الرئيسية يطلب backdrop من خلفية الزجاج، وعند توفر وضع حي يطبّق
نفس خلفية الزجاج التي تحصل عليها النافذة الرئيسية، ويحدّثها مع refresh().

عقد الأمان: أي خطأ من الخلفية يُبتلع ولا يُعاد المحاولة لنفس النافذة، والنوافذ
ذات التنسيق الخاص والقوائم/التلميحات تُتجاهل تمامًا.

الاتجاه (RTL/إنجليزي) وأحجام الشاشات: يديرهما InterfaceLanguageManager و
WINDOW_QSS على مستوى التطبيق؛ هذا المراقب لا يغيّر اتجاهًا ولا هندسة، وقبول
RTL/أحجام الشاشات يبقى اختبار جهاز على Windows موثقًا في تقرير التدقيق.
"""
from __future__ import annotations

import weakref

from PySide6.QtCore import QEvent, QObject
from PySide6.QtWidgets import QWidget

_APPLIED_PROPERTY = "frost_surface_applied"
_SKIP_CLASS_NAMES = ("QMenu", "QTipLabel")


class FrostSurfaceObserver(QObject):
    """يطبّق سطح الزجاج الخاص بالنافذة الرئيسية على كل نافذة عليا تظهر لاحقًا."""

    def __init__(self, app, main_window, ui, glass):
        super().__init__(app)
        self._app = app
        self._main_window = main_window
        self._ui = ui
        self._glass = glass
        self._tracked = []  # (weakref, mode) — لا ملكية؛ النوافذ قد تُهلك في أي وقت
        app.installEventFilter(self)

    # -- مرشّح أحداث Qt ---------------------------------------------------
    def eventFilter(self, obj, event):
        if event.type() == QEvent.Show:
            try:
                self._on_show(obj)
            except Exception:
                # عقد الأمان: خلل في الخلفية لا يتعطّل له التطبيق أبدًا
                pass
        return False

    # -- داخلية -------------------------------------------------------------
    def _is_dark(self) -> bool:
        try:
            return self._ui.theme_name() not in self._ui.LIGHT_THEMES
        except Exception:
            return False

    def _on_show(self, obj):
        if not isinstance(obj, QWidget) or not obj.isWindow():
            return
        if self._main_window is not None and obj is self._main_window:
            return  # النافذة الرئيسية يديرها main.py مباشرة
        if obj.metaObject().className() in _SKIP_CLASS_NAMES:
            return  # القوائم والتلميحات تُنمّط عبر menu_qss
        if obj.property(_APPLIED_PROPERTY):
            return
        if obj.styleSheet():
            # احترام التنسيق المخصص — لا نستبدل stylesheet نافذة تعتنى بنفسها
            obj.setProperty(_APPLIED_PROPERTY, "custom")
            return
        try:
            mode = self._apply_glass(obj)
        except Exception:
            # فشل الخلفية لا يجب أن يُعاد مع كل ظهور — علِّم وتوقف
            obj.setProperty(_APPLIED_PROPERTY, "unavailable")
            return
        if mode:
            obj.setProperty(_APPLIED_PROPERTY, True)
            self._tracked.append((weakref.ref(obj), mode))
        else:
            # لا وضع زجاج متاح (VEIO_GLASS=0 أو نظام غير مدعوم) — علِّم حتى لا
            # نُعيد المحاولة مع كل ظهور
            obj.setProperty(_APPLIED_PROPERTY, "unavailable")

    def _apply_glass(self, widget):
        """يطبّق الزجاج ويعيد اسم الوضع، أو None عند عدم التوفر."""
        dark = self._is_dark()
        bg = self._ui.palette().get("bg", "#000000")
        mode = self._glass.apply(widget, dark, bg)
        if not mode:
            return None
        widget.setStyleSheet(self._glass.glass_background_qss(mode, bg, dark))
        return mode

    # -- واجهة عامة -----------------------------------------------------------
    def tracked_count(self) -> int:
        """عدد النوافذ الحيّة المزوّدة بالسطح الزجاجي حاليًا."""
        return sum(1 for ref, _mode in self._tracked if ref() is not None)

    def refresh(self):
        """إعادة مزامنة الزجاج بعد تبديل الثيم — كما تفعل main.py للنافذة الرئيسية."""
        dark = self._is_dark()
        bg = self._ui.palette().get("bg", "#000000")
        alive = []
        for ref, mode in self._tracked:
            widget = ref()
            if widget is None:
                continue
            alive.append((ref, mode))
            try:
                self._glass.refresh(widget, dark, bg)
                widget.setStyleSheet(self._glass.glass_background_qss(mode, bg, dark))
            except Exception:
                pass
        self._tracked = alive
