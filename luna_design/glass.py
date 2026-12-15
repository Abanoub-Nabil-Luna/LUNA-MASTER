"""Frosted Glass backdrop for VEIO — real blur on Windows with safe fallback.

Strategy:
  * Windows 11 (build >= 22000): DWM system backdrop DWMSBT_TRANSIENTWINDOW
    (acrylic — the strongest visible blur) + frame extended into the client
    area + immersive dark mode synced with the active theme.
  * Windows 10 (build >= 10240): SetWindowCompositionAttribute with
    AccentState = ACRYLICBLURBEHIND (4), falling back to BLURBEHIND (3).
  * Anything else: safe no-op ("simulate" resolves to no native effect).

Environment escape hatch: VEIO_GLASS=0 disables glass entirely,
VEIO_GLASS=simulate forces the non-native path. LUNA_GLASS remains a legacy alias. Every native call is wrapped
so a failure never breaks application start-up.
"""
from __future__ import annotations

import ctypes
import os
import sys

DWMWA_USE_IMMERSIVE_DARK_MODE = 20
DWMWA_SYSTEMBACKDROP_TYPE = 38
DWMSBT_TRANSIENTWINDOW = 3

WCA_ACCENT_POLICY = 19
ACCENT_ENABLE_BLURBEHIND = 3
ACCENT_ENABLE_ACRYLICBLURBEHIND = 4

WIN11_BUILD = 22000
WIN10_BUILD = 10240

_TINT_LIGHT = '#f1f4f3'
_TINT_DARK = '#0f1312'


def windows_build() -> int:
    """Windows build number, or 0 on non-Windows platforms."""
    if sys.platform != 'win32':
        return 0
    try:
        return int(sys.getwindowsversion().build)
    except Exception:
        return 0


def resolve_backdrop(win_build: int, env_value: str | None = None) -> str:
    """Pure decision: which glass mode applies for this machine.

    Returns one of: 'acrylic', 'blur_behind', 'simulate', 'off'.
    """
    value = env_value if env_value is not None else os.environ.get('VEIO_GLASS', os.environ.get('LUNA_GLASS'))
    if value is not None:
        token = str(value).strip().lower()
        if token in ('0', 'off', 'false', 'no'):
            return 'off'
        if token in ('simulate', 'sim'):
            return 'simulate'
    if win_build >= WIN11_BUILD:
        return 'acrylic'
    if win_build >= WIN10_BUILD:
        return 'blur_behind'
    return 'simulate'


def tint_argb(hex_color: str, alpha: int) -> int:
    """Pure helper: '#rrggbb' + alpha -> ABGR uint32 (Windows GradientColor)."""
    token = str(hex_color).strip().lstrip('#')
    if len(token) != 6:
        token = 'ffffff'
    try:
        red = int(token[0:2], 16)
        green = int(token[2:4], 16)
        blue = int(token[4:6], 16)
    except ValueError:
        red = green = blue = 0xFF
    alpha = max(0, min(255, int(alpha)))
    return (blue << 16) | (green << 8) | red | (alpha << 24)


class _AccentPolicy(ctypes.Structure):
    _fields_ = [
        ('AccentState', ctypes.c_uint),
        ('AccentFlags', ctypes.c_uint),
        ('GradientColor', ctypes.c_uint),
        ('AnimationId', ctypes.c_uint),
    ]


class _WindowCompositionAttributeData(ctypes.Structure):
    _fields_ = [
        ('Attribute', ctypes.c_int),
        ('Data', ctypes.POINTER(_AccentPolicy)),
        ('SizeOfData', ctypes.c_size_t),
    ]


def _dwm_backdrop(hwnd: int, dark: bool) -> bool:
    dwm = ctypes.windll.dwmapi
    backdrop = ctypes.c_int(DWMSBT_TRANSIENTWINDOW)
    if dwm.DwmSetWindowAttribute(ctypes.c_void_p(hwnd), DWMWA_SYSTEMBACKDROP_TYPE,
                                 ctypes.byref(backdrop), ctypes.sizeof(backdrop)) != 0:
        return False
    dark_mode = ctypes.c_int(1 if dark else 0)
    dwm.DwmSetWindowAttribute(ctypes.c_void_p(hwnd), DWMWA_USE_IMMERSIVE_DARK_MODE,
                              ctypes.byref(dark_mode), ctypes.sizeof(dark_mode))
    margins = ctypes.c_int(-1)
    dwm.DwmExtendFrameIntoClientArea(ctypes.c_void_p(hwnd), ctypes.byref(margins))
    return True


def _composition_blur(hwnd: int, dark: bool, bg_hex: str) -> bool:
    user32 = ctypes.windll.user32
    tint = tint_argb(bg_hex, 115 if dark else 130)
    for state in (ACCENT_ENABLE_ACRYLICBLURBEHIND, ACCENT_ENABLE_BLURBEHIND):
        policy = _AccentPolicy(AccentState=state, AccentFlags=2, GradientColor=tint)
        data = _WindowCompositionAttributeData(
            Attribute=WCA_ACCENT_POLICY,
            Data=ctypes.pointer(policy),
            SizeOfData=ctypes.sizeof(_AccentPolicy),
        )
        if user32.SetWindowCompositionAttribute(ctypes.c_void_p(hwnd),
                                                ctypes.byref(data)):
            return True
    return False



def apply_widget_blur(widget, dark: bool = False, bg_hex: str | None = None,
                      alpha: int = 132) -> str:
    """Apply an independent Windows blur/acrylic accent to a native child widget.

    Unlike QGraphicsBlurEffect, this blurs the pixels behind the widget, not its
    child text and controls. It is a safe no-op off Windows or when glass is
    disabled. Windows AccentPolicy is a compatibility API and may be disabled
    by future Windows builds, so callers must keep their normal QSS fallback.
    """
    mode = resolve_backdrop(windows_build())
    if mode in ('off', 'simulate') or sys.platform != 'win32':
        return ''
    try:
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QWidget
        if not isinstance(widget, QWidget):
            return ''
        widget.setAttribute(Qt.WA_NativeWindow, True)
        widget.setAttribute(Qt.WA_TranslucentBackground, True)
        hwnd = int(widget.winId())
        if not hwnd:
            widget.setAttribute(Qt.WA_TranslucentBackground, False)
            return ''
        tint = tint_argb(bg_hex or (_TINT_DARK if dark else _TINT_LIGHT), alpha)
        user32 = ctypes.windll.user32
        states = (ACCENT_ENABLE_ACRYLICBLURBEHIND, ACCENT_ENABLE_BLURBEHIND)
        for state in states:
            policy = _AccentPolicy(AccentState=state, AccentFlags=2,
                                   GradientColor=tint)
            data = _WindowCompositionAttributeData(
                Attribute=WCA_ACCENT_POLICY,
                Data=ctypes.pointer(policy),
                SizeOfData=ctypes.sizeof(_AccentPolicy),
            )
            if user32.SetWindowCompositionAttribute(ctypes.c_void_p(hwnd),
                                                    ctypes.byref(data)):
                return 'acrylic' if state == ACCENT_ENABLE_ACRYLICBLURBEHIND else 'blur_behind'
        widget.setAttribute(Qt.WA_TranslucentBackground, False)
        return ''
    except Exception:
        try:
            from PySide6.QtCore import Qt
            widget.setAttribute(Qt.WA_TranslucentBackground, False)
        except Exception:
            pass
        return ''


def clear_widget_blur(widget) -> bool:
    """Remove the independent accent from a child widget when supported."""
    if sys.platform != 'win32':
        return False
    try:
        from PySide6.QtCore import Qt
        hwnd = int(widget.winId())
        policy = _AccentPolicy(AccentState=0, AccentFlags=0,
                               GradientColor=0, AnimationId=0)
        data = _WindowCompositionAttributeData(
            Attribute=WCA_ACCENT_POLICY,
            Data=ctypes.pointer(policy),
            SizeOfData=ctypes.sizeof(_AccentPolicy),
        )
        ok = bool(ctypes.windll.user32.SetWindowCompositionAttribute(
            ctypes.c_void_p(hwnd), ctypes.byref(data)))
        widget.setAttribute(Qt.WA_TranslucentBackground, False)
        return ok
    except Exception:
        return False


def apply(window, dark: bool = False, bg_hex: str | None = None) -> str:
    """Apply frosted glass to a top-level widget. Returns the mode applied ('' = none).

    Must be called before the window is shown. Never raises.
    """
    mode = resolve_backdrop(windows_build())
    if mode in ('off', 'simulate'):
        return ''
    if sys.platform != 'win32':
        return ''
    try:
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QWidget
        if not isinstance(window, QWidget):
            return ''
        window.setAttribute(Qt.WA_TranslucentBackground, True)
        hwnd = int(window.winId())
        if not hwnd:
            window.setAttribute(Qt.WA_TranslucentBackground, False)
            return ''
        if mode == 'acrylic':
            applied = _dwm_backdrop(hwnd, dark)
        else:
            applied = _composition_blur(hwnd, dark, bg_hex or (_TINT_DARK if dark else _TINT_LIGHT))
        if not applied:
            window.setAttribute(Qt.WA_TranslucentBackground, False)
            return ''
        return mode
    except Exception:
        try:
            from PySide6.QtCore import Qt
            window.setAttribute(Qt.WA_TranslucentBackground, False)
        except Exception:
            pass
        return ''


def glass_background_qss(mode: str, bg_hex: str, dark: bool) -> str:
    """QSS override that lets the DWM blur show through the app background."""
    if mode not in ('acrylic', 'blur_behind'):
        return ''
    alpha = 200 if mode == 'acrylic' else 160
    if dark:
        alpha += 8
    token = str(bg_hex).strip().lstrip('#')
    if len(token) != 6:
        token = 'ffffff'
    red, green, blue = token[0:2], token[2:4], token[4:6]
    return f"#appWindow {{ background: rgba({int(red, 16)}, {int(green, 16)}, {int(blue, 16)}, {int(alpha)}); }}"


def refresh(window, dark: bool = False, bg_hex: str | None = None) -> bool:
    """Re-sync tint / immersive dark mode of an already-applied backdrop."""
    mode = resolve_backdrop(windows_build())
    if mode in ('off', 'simulate') or sys.platform != 'win32':
        return False
    try:
        hwnd = int(window.winId())
    except Exception:
        return False
    try:
        if mode == 'acrylic':
            return _dwm_backdrop(hwnd, dark)
        return _composition_blur(hwnd, dark, bg_hex or (_TINT_DARK if dark else _TINT_LIGHT))
    except Exception:
        return False
