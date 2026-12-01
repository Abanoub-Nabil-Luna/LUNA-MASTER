"""Reusable Qt building blocks for LUNA screens (requires PySide6).

Every page in the application is assembled from these helpers so that spacing,
elevation, headers, cards and motion stay identical everywhere:

    build_page()      page shell: title block + optional actions + scrolling body
    build_card()      glass card with title / hint, returns (card, layout)
    StatusPill        small coloured status label (ok / warn / danger / idle)
    EmptyState        icon + title + description placeholder
    elevate()         token-based drop shadow that follows theme changes
    install_page_transitions()  short fade between pages of a QStackedWidget
"""
import os
import weakref
from collections import namedtuple

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QFrame, QGraphicsDropShadowEffect, QGraphicsOpacityEffect, QHBoxLayout,
    QLabel, QScrollArea, QVBoxLayout, QWidget,
)

from . import runtime, tokens

PageParts = namedtuple('PageParts', 'page canvas header actions body')

_ELEVATED = weakref.WeakKeyDictionary()


# ---------------------------------------------------------------- helpers --
def repolish(widget):
    """Re-evaluate the style sheet after a dynamic property changed."""
    style = widget.style()
    style.unpolish(widget)
    style.polish(widget)
    widget.update()


def set_prop(widget, name, value):
    widget.setProperty(name, value)
    repolish(widget)


def label(text='', object_name=None, *, role=None, wrap=False, align=None):
    """QLabel factory using style-sheet roles instead of inline styles."""
    lab = QLabel(text)
    if object_name:
        lab.setObjectName(object_name)
    if role:
        lab.setProperty('role', role)
    if wrap:
        lab.setWordWrap(True)
    if align is not None:
        lab.setAlignment(align)
    return lab


def section_title(text):
    return label(text, 'sectionTitle')


# -------------------------------------------------------------- elevation --
def _shadow_color(level_alpha):
    pal = runtime.palette()
    r, g, b = pal.get('shadow_rgb', (0, 0, 0))
    alpha = int(max(0, min(255, level_alpha * pal.get('shadow_boost', 1.0))))
    return QColor(r, g, b, alpha)


def elevate(widget, level=2, *, blur=None, offset_y=None, alpha=None):
    """Attach a soft shadow from the elevation scale (0 removes it)."""
    if level <= 0 and blur is None:
        widget.setGraphicsEffect(None)
        _ELEVATED.pop(widget, None)
        return None
    t_blur, t_off, t_alpha = tokens.ELEVATION.get(level, tokens.ELEVATION[2])
    effect = QGraphicsDropShadowEffect(widget)
    effect.setBlurRadius(blur if blur is not None else t_blur)
    effect.setOffset(0, offset_y if offset_y is not None else t_off)
    base_alpha = alpha if alpha is not None else t_alpha
    effect.setColor(_shadow_color(base_alpha))
    widget.setGraphicsEffect(effect)
    _ELEVATED[widget] = base_alpha
    return effect


def refresh_elevations():
    """Re-colour every registered shadow after a theme switch."""
    for widget, base_alpha in list(_ELEVATED.items()):
        try:
            effect = widget.graphicsEffect()
            if isinstance(effect, QGraphicsDropShadowEffect):
                effect.setColor(_shadow_color(base_alpha))
        except RuntimeError:  # the C++ widget is already gone
            _ELEVATED.pop(widget, None)


# ----------------------------------------------------------------- motion --
def motion_enabled():
    return os.environ.get('LUNA_REDUCE_MOTION', '').strip().lower() not in ('1', 'true', 'yes')


def fade_in(widget, duration=None):
    """Fade a widget in. Skipped when it already has a graphics effect."""
    if widget is None or not motion_enabled() or widget.graphicsEffect() is not None:
        return None
    effect = QGraphicsOpacityEffect(widget)
    effect.setOpacity(0.0)
    widget.setGraphicsEffect(effect)
    anim = QPropertyAnimation(effect, b'opacity', widget)
    anim.setDuration(duration or tokens.MOTION['base'])
    anim.setStartValue(0.0)
    anim.setEndValue(1.0)
    anim.setEasingCurve(QEasingCurve(getattr(QEasingCurve.Type, tokens.EASING['standard'])))

    def _done():
        try:
            if widget.graphicsEffect() is effect:
                widget.setGraphicsEffect(None)
        except RuntimeError:
            pass

    anim.finished.connect(_done)
    anim.start(QPropertyAnimation.DeletionPolicy.DeleteWhenStopped)
    return anim


def install_page_transitions(stack):
    """Fade the newly shown page of a QStackedWidget (not on first show)."""
    stack.currentChanged.connect(lambda index: fade_in(stack.widget(index)))


# ------------------------------------------------------------ page shell --
def build_page(title, subtitle='', *, rtl=True, scroll=True, object_name='workspacePage'):
    """Create a consistent page: glass canvas, header (title + actions), body.

    Returns ``PageParts(page, canvas, header, actions, body)`` where
    ``actions`` is a QHBoxLayout at the header's trailing edge (put buttons
    there) and ``body`` is the vertical layout to fill with cards.
    """
    page = QWidget()
    page.setObjectName(object_name)
    if rtl:
        page.setLayoutDirection(Qt.RightToLeft)
    outer = QVBoxLayout(page)
    outer.setContentsMargins(2, 2, 2, 2)
    outer.setSpacing(0)
    canvas = QFrame()
    canvas.setObjectName('workspaceCanvas')
    pad = tokens.SIZE['page_pad']
    canvas_layout = QVBoxLayout(canvas)
    canvas_layout.setContentsMargins(pad, tokens.SPACE[6], pad, tokens.SPACE[6])
    canvas_layout.setSpacing(tokens.SPACE[4])

    header = QHBoxLayout()
    header.setSpacing(tokens.SPACE[3])
    heading = QVBoxLayout()
    heading.setSpacing(tokens.SPACE[1] + 1)
    title_label = label(title, 'workspaceTitle')
    heading.addWidget(title_label)
    if subtitle:
        heading.addWidget(label(subtitle, 'workspaceSubtitle', wrap=True))
    header.addLayout(heading, 1)
    actions = QHBoxLayout()
    actions.setSpacing(tokens.SPACE[2])
    header.addLayout(actions)
    canvas_layout.addLayout(header)

    if scroll:
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QFrame.NoFrame)
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        body = QWidget()
        body.setObjectName('transparentBody')
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(2, tokens.SPACE[2], 2, tokens.SPACE[2])
        body_layout.setSpacing(tokens.SPACE[3] + 2)
        body_layout.setAlignment(Qt.AlignTop)
        area.setWidget(body)
        canvas_layout.addWidget(area, 1)
    else:
        body_layout = QVBoxLayout()
        body_layout.setSpacing(tokens.SPACE[3] + 2)
        canvas_layout.addLayout(body_layout, 1)
    outer.addWidget(canvas, 1)
    elevate(canvas, 3)
    return PageParts(page, canvas, header, actions, body_layout)


def build_card(parent_layout, title='', hint='', *, level=2):
    """Glass card appended to ``parent_layout``; returns ``(card, layout)``."""
    card = QFrame()
    card.setObjectName('workspaceCard')
    layout = QVBoxLayout(card)
    layout.setContentsMargins(tokens.SPACE[5], tokens.SPACE[4] + 2, tokens.SPACE[5], tokens.SPACE[4] + 2)
    layout.setSpacing(tokens.SPACE[3] - 1)
    if title:
        layout.addWidget(label(title, 'workspaceCardTitle'))
    if hint:
        layout.addWidget(label(hint, 'workspaceCardHint', wrap=True))
    parent_layout.addWidget(card)
    if level:
        elevate(card, level)
    return card, layout


# ----------------------------------------------------------------- pieces --
class StatusPill(QLabel):
    """Compact status badge. States: ok, warn, danger, idle."""

    def __init__(self, text='', state='idle', parent=None):
        super().__init__(text, parent)
        self.setObjectName('cardState')
        self.setAlignment(Qt.AlignCenter)
        self.set_state(state)

    def set_state(self, state):
        # ``cardState[active="true"]`` is the green style; other states reuse
        # the neutral look and only differ in text.
        self.setProperty('active', state == 'ok')
        repolish(self)


class EmptyState(QWidget):
    """Centered icon + title + description used when a list has no items."""

    def __init__(self, icon='◌', title='', description='', parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, tokens.SPACE[7], 0, tokens.SPACE[7])
        layout.setSpacing(tokens.SPACE[2])
        icon_label = label(icon, 'cardIcon', align=Qt.AlignCenter)
        icon_label.setFixedSize(52, 52)
        layout.addWidget(icon_label, 0, Qt.AlignHCenter)
        layout.addWidget(label(title, 'workspaceCardTitle', align=Qt.AlignCenter))
        if description:
            layout.addWidget(label(description, 'workspaceCardHint', wrap=True, align=Qt.AlignCenter))
