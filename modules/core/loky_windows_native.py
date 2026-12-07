# -*- coding: utf-8 -*-
"""طبقة تحكم أصلية في Windows عبر UIA (pywinauto — BSD-3)، مستوحاة من نمط UFO (MIT).

القواعد:
- اختيار صريح: الوحدة لا تُستورد من كود التشغيل إلا عند طلب ميزة التحكم الأصلي.
- كل فعل مُعدِّل (نقر/كتابة/استدعاء) يمر بالبوابة المركزية luna_gate عند نقطة
  التنفيذ بنمط D-01/D-03 (origin=agent) — فشل مفتوح: بلا بوابة = رفض.
- القراءة فقط (سرد النوافذ/شجرة العناصر) لا تحتاج بوابة لكنها تسجّل في السجل إن توفر.
"""
from __future__ import annotations

import os


class WindowsNativeError(RuntimeError):
    """خطأ في طبقة التحكم الأصلية."""


def is_available() -> tuple[bool, str]:
    """هل pywinauto متاح ونعمل على Windows؟"""
    if os.name != 'nt':
        return False, 'التحكم الأصلي متاح على Windows فقط.'
    try:
        import pywinauto  # noqa: F401
    except ImportError:
        return False, 'pywinauto غير مثبت (requirements-optional.txt).'
    return True, ''


def _audit(event: str, data: dict) -> None:
    """سجل تدقيق محلي إن تقرر متاح — لا يرفع أي شيء للشبكة."""
    try:
        import lok_audit  # type: ignore
        lok_audit.audit(event, data)
    except Exception:
        pass


def _require_gate(permission: str, description: str) -> None:
    """بوابة مركزية فشل مفتوح: أي فشل في الاستدعاء = رفض التنفيذ."""
    try:
        import luna_gate
    except Exception as exc:
        raise WindowsNativeError(f'البوابة المركزية غير متاحة: {type(exc).__name__}') from exc
    try:
        from modules.foundation.permissions import PermissionDenied
    except Exception:
        class PermissionDenied(RuntimeError):  # type: ignore
            pass
    try:
        luna_gate.require(permission, description, origin='agent')
    except PermissionDenied as gate_error:
        # فشل مفتوح: أي رفض من البوابة يتحول لرفض صريح من هذه الطبقة.
        raise WindowsNativeError(f'DENIED by central permissions: {gate_error}') from gate_error


def list_windows() -> list[dict]:
    """سرد نوافذ سطح المكتب المرئية (قراءة فقط)."""
    ok, reason = is_available()
    if not ok:
        raise WindowsNativeError(reason)
    try:
        from pywinauto import Desktop
        wins = Desktop(backend='uia').windows()
        out = []
        for w in wins:
            try:
                out.append({
                    'title': str(w.window_text() or ''),
                    'control_type': str(getattr(w.element_info, 'control_type', '') or ''),
                    'handle': int(getattr(w, 'handle', 0) or 0),
                })
            except Exception:
                continue
        _audit('windows_native_list', {'count': len(out)})
        return out
    except WindowsNativeError:
        raise
    except Exception as exc:
        raise WindowsNativeError(f'تعذر سرد النوافذ: {type(exc).__name__}') from exc


class WindowsNativeControl:
    """جسر محدود إلى نافذة واحدة عبر UIA. المسارات قوائم من (نوع/عنوان) متتالية."""

    def __init__(self, window_title_substring: str):
        ok, reason = is_available()
        if not ok:
            raise WindowsNativeError(reason)
        self._title = str(window_title_substring or '').strip()
        if not self._title:
            raise ValueError('عنوان النافذة مطلوب.')
        self._win = None

    def _window(self):
        if self._win is not None:
            return self._win
        from pywinauto import Desktop
        best = None
        for w in Desktop(backend='uia').windows():
            try:
                if self._title.casefold() in str(w.window_text() or '').casefold():
                    best = w
                    break
            except Exception:
                continue
        if best is None:
            raise WindowsNativeError(f'لا توجد نافذة مطابقة: {self._title}')
        self._win = best
        return best

    def _resolve(self, steps: list):
        node = self._window()
        trail: list[str] = [self._title]
        for step in steps or []:
            if not isinstance(step, dict):
                raise WindowsNativeError('كل خطوة مسار يجب أن تكون dict فيها title و/أو control_type.')
            want_title = str(step.get('title', '')).casefold()
            want_type = str(step.get('control_type', '')).casefold()
            children = list(node.children())
            match = None
            for ch in children:
                try:
                    ch_title = str(ch.window_text() or '').casefold()
                    ch_type = str(getattr(ch.element_info, 'control_type', '') or '').casefold()
                except Exception:
                    continue
                if (not want_title or want_title in ch_title) and (not want_type or want_type == ch_type):
                    match = ch
                    trail.append(f'{ch_type}:{ch_title}')
                    break
            if match is None:
                raise WindowsNativeError('لم يُعثر على عنصر في المسار: ' + ' > '.join(trail))
            node = match
        return node, ' > '.join(trail)

    def walk(self, max_depth: int = 4) -> dict:
        """شجرة عناصر النافذة للقراءة — بلا بوابة، مع تسجيل."""
        node = self._window()

        def rec(w, depth):
            try:
                info = {
                    'title': str(w.window_text() or ''),
                    'control_type': str(getattr(w.element_info, 'control_type', '') or ''),
                }
            except Exception:
                return {}
            if depth < max(1, int(max_depth)):
                try:
                    info['children'] = [rec(c, depth + 1) for c in list(w.children())[:40]]
                except Exception:
                    info['children'] = []
            return info

        tree = rec(node, 1)
        _audit('windows_native_walk', {'window': self._title})
        return tree

    def invoke(self, steps: list) -> str:
        """استدعاء عنصر (نقر افتراضي عبر UIA) — عبر البوابة المركزية."""
        node, trail = self._resolve(steps)
        _require_gate('app_control', f'UIA invoke: {trail}')
        try:
            node.invoke()
        except Exception:
            try:
                node.click_input()
            except Exception as exc:
                raise WindowsNativeError(f'تعذر الاستدعاء: {type(exc).__name__}') from exc
        _audit('windows_native_invoke', {'path': trail})
        return f'invoked: {trail}'

    def set_text(self, steps: list, text: str) -> str:
        """كتابة نص في عنصر تحرير — عبر البوابة المركزية."""
        node, trail = self._resolve(steps)
        _require_gate('app_control', f'UIA set_text: {trail}')
        try:
            node.set_edit_text(str(text or ''))
        except Exception as exc:
            raise WindowsNativeError(f'تعذر كتابة النص: {type(exc).__name__}') from exc
        _audit('windows_native_set_text', {'path': trail, 'chars': len(str(text or ''))})
        return f'set_text: {trail}'
