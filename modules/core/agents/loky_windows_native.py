# -*- coding: utf-8 -*-
"""طبقة تحكم أصلية في Windows عبر UIA (pywinauto — BSD-3)، مستوحاة من نمط UFO (MIT).

Catalog feature: LOKY-066 (التفاعل مع عناصر الشاشة).

القواعد:
- اختيار صريح: الوحدة لا تُستورد من كود التشغيل إلا عند طلب ميزة التحكم الأصلي.
- كل فعل مُعدِّل (نقر/كتابة/استدعاء) يمر بالبوابة المركزية luna_gate عند نقطة
  التنفيذ بنمط D-01/D-03 (origin=agent) — فشل مفتوح: بلا بوابة = رفض.
- القراءة فقط (سرد النوافذ/شجرة العناصر) لا تحتاج بوابة لكنها تسجّل في السجل إن توفر.
"""
from __future__ import annotations

import json
import os
import re


_SENSITIVE_UI_VALUE_PATTERNS = (
    re.compile(
        r"\b(?:api[_ -]?key|access[_ -]?token|refresh[_ -]?token|client[_ -]?secret|"
        r"password|passwd|secret|authorization|bearer)\b\s*[:=]\s*[^\s,;]+",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:sk-[A-Za-z0-9_-]{16,}|gsk_[A-Za-z0-9_-]{16,}|"
        r"ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|"
        r"xox[baprs]-[A-Za-z0-9-]{10,}|AKIA[0-9A-Z]{16})\b"
    ),
)

_SENSITIVE_UI_CONTROL_HINT = re.compile(
    r"(?:password|passwd|passcode|otp|one[\s_-]?time|token|api[\s_-]?key|secret|"
    r"authorization|bearer|credit[\s_-]?card|card[\s_-]?number|cvv|cvc|security[\s_-]?code)",
    re.IGNORECASE,
)
_VALUE_CONTROL_TYPES = {"edit", "document", "text", "custom"}
_MAX_RESOLVE_CHILDREN = 200
_MAX_SELECTED_TEXT_CHARS = 4000


def _redact_sensitive_ui_text(value: str) -> str:
    """Hide credential-like UI values even when the provider didn't flag them as password fields."""
    text = str(value or "")
    if any(pattern.search(text) for pattern in _SENSITIVE_UI_VALUE_PATTERNS):
        return "[نص حساس محجوب]"
    return text[:180]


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


try:  # القفل المشترك للتحكم الفعلي (المرحلة 6) — تنسيق فقط، لا صلاحيات.
    from modules.core.features.veio_control_lock import with_control_lock as _with_control_lock
except ImportError:
    try:
        from veio_control_lock import with_control_lock as _with_control_lock
    except ImportError:
        _with_control_lock = None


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
        exact = []
        partial = []
        for w in Desktop(backend='uia').windows():
            try:
                title = str(w.window_text() or '').strip()
                folded = title.casefold()
                if folded == self._title.casefold():
                    exact.append(w)
                elif self._title.casefold() in folded:
                    partial.append((title, w))
            except Exception:
                continue
        if len(exact) == 1:
            self._win = exact[0]
            return self._win
        if len(exact) > 1:
            raise WindowsNativeError(f'عنوان النافذة غير فريد: {self._title}. استخدم عنوانًا أدق.')
        if len(partial) == 1:
            self._win = partial[0][1]
            return self._win
        if len(partial) > 1:
            names = '، '.join(title[:80] for title, _window in partial[:5])
            raise WindowsNativeError(f'العنوان يطابق أكثر من نافذة: {names}. حدد العنوان الكامل.')
        raise WindowsNativeError(f'لا توجد نافذة مطابقة: {self._title}')

    @staticmethod
    def _is_password_control(node) -> bool:
        """Detect secure UIA edit controls without reading their value."""
        for owner in (node, getattr(node, 'element_info', None)):
            if owner is None:
                continue
            try:
                value = getattr(owner, 'is_password', False)
                if callable(value):
                    value = value()
                if bool(value):
                    return True
            except Exception:
                continue
        return False

    @staticmethod
    def _is_sensitive_control(node) -> bool:
        """Treat password/OTP/token/payment controls as sensitive even when UIA omits IsPassword."""
        if WindowsNativeControl._is_password_control(node):
            return True
        info = getattr(node, 'element_info', None)
        try:
            control_type = str(getattr(info, 'control_type', '') or '').casefold()
        except Exception:
            control_type = ''
        for owner in (info, node):
            if owner is None:
                continue
            attrs = ('name', 'automation_id', 'class_name')
            if owner is node and control_type not in _VALUE_CONTROL_TYPES:
                attrs = ('window_text',) + attrs
            for attr in attrs:
                try:
                    value = getattr(owner, attr, '')
                    if callable(value):
                        value = value()
                    if value and _SENSITIVE_UI_CONTROL_HINT.search(str(value)):
                        return True
                except Exception:
                    continue
        return False

    @staticmethod
    def _require_interactable(node) -> None:
        """Fail closed unless UIA confirms the target is both enabled and visible."""
        try:
            if not bool(node.is_enabled()):
                raise WindowsNativeError('العنصر غير مفعّل؛ لم أنفذ أي إجراء.')
            if not bool(node.is_visible()):
                raise WindowsNativeError('العنصر غير ظاهر؛ لم أنفذ أي إجراء.')
        except WindowsNativeError:
            raise
        except Exception as exc:
            raise WindowsNativeError(
                f'تعذر التحقق من صلاحية العنصر للضغط أو الكتابة: {type(exc).__name__}'
            ) from exc

    @staticmethod
    def _bounds(node) -> dict | None:
        """Return a plain physical-pixel rectangle; never expose a live UIA object."""
        try:
            rect = node.rectangle()
            left, top = int(rect.left), int(rect.top)
            right, bottom = int(rect.right), int(rect.bottom)
            if right <= left or bottom <= top:
                return None
            return {
                'left': left, 'top': top, 'right': right, 'bottom': bottom,
                'width': right - left, 'height': bottom - top,
            }
        except Exception:
            return None

    def _element_record(self, node) -> dict:
        """Bounded, serializable UIA metadata; never reads edit/document/text values."""
        secure = self._is_sensitive_control(node)
        element_info = getattr(node, 'element_info', None)
        try:
            control_type = str(getattr(element_info, 'control_type', '') or '')[:60]
        except Exception:
            control_type = ''
        if secure:
            title = '[حقل حساس محجوب]'
        elif control_type.casefold() in _VALUE_CONTROL_TYPES:
            title = '[قيمة الحقل غير مقروءة]'
        else:
            title = ''
            try:
                title = str(node.window_text() or '')
            except Exception:
                pass
            if not title:
                try:
                    title = str(getattr(element_info, 'name', '') or '')
                except Exception:
                    pass
            title = _redact_sensitive_ui_text(title) if title else '[نص غير متاح]'
        try:
            automation_id = str(getattr(element_info, 'automation_id', '') or '')[:120]
        except Exception:
            automation_id = ''
        try:
            enabled = bool(node.is_enabled())
        except Exception:
            enabled = None
        try:
            visible = bool(node.is_visible())
        except Exception:
            visible = None
        return {
            'title': title,
            'control_type': control_type,
            'automation_id': automation_id,
            'is_password': self._is_password_control(node),
            'is_sensitive': secure,
            'enabled': enabled,
            'visible': visible,
            'bounds': self._bounds(node),
        }

    def _resolve(self, steps: list):
        """Resolve a unique, bounded UIA path; ambiguous controls are never guessed."""
        if not isinstance(steps, list) or not steps or len(steps) > 8:
            raise WindowsNativeError('مسار عناصر الواجهة يجب أن يحتوي من خطوة إلى 8 خطوات.')
        node = self._window()
        trail: list[str] = [self._title]
        for step in steps:
            if not isinstance(step, dict):
                raise WindowsNativeError('كل خطوة مسار يجب أن تكون dict فيها title و/أو control_type و/أو automation_id.')
            want_title = str(step.get('title', '')).strip().casefold()
            want_type = str(step.get('control_type', '')).strip().casefold()
            want_auto_id = str(step.get('automation_id', '')).strip().casefold()
            if not want_title and not want_type and not want_auto_id:
                raise WindowsNativeError('حدد title أو control_type أو automation_id في كل خطوة مسار.')
            try:
                children = list(node.children() or [])
            except Exception as exc:
                raise WindowsNativeError(f'تعذر قراءة عناصر النافذة: {type(exc).__name__}') from exc
            if len(children) > _MAX_RESOLVE_CHILDREN:
                raise WindowsNativeError(
                    f'النافذة تحتوي على أكثر من {_MAX_RESOLVE_CHILDREN} عنصرًا في هذا المستوى؛ '
                    'حدد مسارًا أدق أو افحص مجموعة أصغر.'
                )
            matches = []
            for ch in children:
                try:
                    secure = self._is_sensitive_control(ch)
                    ch_info = ch.element_info
                    ch_type = str(getattr(ch_info, 'control_type', '') or '').casefold()
                    ch_auto_id = str(getattr(ch_info, 'automation_id', '') or '').casefold()
                    if secure or ch_type in _VALUE_CONTROL_TYPES:
                        ch_title = ''
                    else:
                        ch_title = str(ch.window_text() or '').casefold()
                        if not ch_title:
                            ch_title = str(getattr(ch_info, 'name', '') or '').casefold()
                except Exception:
                    continue
                if ((not want_title or want_title in ch_title)
                        and (not want_type or want_type == ch_type)
                        and (not want_auto_id or want_auto_id == ch_auto_id)):
                    matches.append((ch, ch_title, ch_type, ch_auto_id, secure))
            # Prefer one exact title match over broader substring candidates.
            exact = [item for item in matches if want_title and item[1] == want_title]
            if exact:
                matches = exact
            if not matches:
                raise WindowsNativeError('لم يُعثر على عنصر في المسار: ' + ' > '.join(trail))
            if len(matches) > 1:
                options = []
                for _node, label, ctype, auto_id, secure in matches[:5]:
                    shown = '[حساس]' if secure else (label[:60] or '[بلا عنوان]')
                    options.append(f'{ctype}:{shown}:{auto_id[:60]}')
                raise WindowsNativeError(
                    'المسار يطابق أكثر من عنصر؛ لن أختار عنصرًا بالتخمين. '
                    'استخدم automation_id أو مسارًا أكثر تحديدًا: ' + ' | '.join(options)
                )
            node, ch_title, ch_type, ch_auto_id, secure = matches[0]
            trail.append(
                f'{ch_type}:{("[حساس]" if secure else ch_title[:80] or "[بلا عنوان]")}:{ch_auto_id[:80]}'
            )
        return node, ' > '.join(trail)

    def walk(self, max_depth: int = 3) -> dict:
        """شجرة UIA محلية للقراءة، بحدود وAutomation IDs مع حجب حقول كلمة المرور."""
        node = self._window()
        try:
            depth_limit = max(1, min(3, int(max_depth)))
        except (TypeError, ValueError):
            depth_limit = 3

        budget = {'remaining': 120}

        def rec(w, depth):
            if budget['remaining'] <= 0:
                return {'truncated': True}
            budget['remaining'] -= 1
            info = self._element_record(w)
            if depth < depth_limit and budget['remaining'] > 0:
                try:
                    children = list(w.children())
                    take = min(20, budget['remaining'], len(children))
                    info['children'] = [rec(child, depth + 1) for child in children[:take]]
                    if len(children) > take:
                        info['children_truncated'] = len(children) - take
                except Exception:
                    info['children'] = []
            return info

        tree = rec(node, 1)
        _audit('windows_native_walk', {'window': self._title, 'max_depth': depth_limit, 'max_nodes': 120})
        return tree

    def read_focused_selection(self) -> str:
        """Read only the explicitly selected text in the focused UIA text control; never use the clipboard."""
        window = self._window()
        stack = [(window, 0)]
        focused = []
        visited = 0
        while stack and visited < 120:
            node, depth = stack.pop()
            visited += 1
            try:
                if bool(node.has_keyboard_focus()):
                    focused.append(node)
            except Exception:
                pass
            if depth >= 8:
                continue
            try:
                children = list(node.children() or [])
            except Exception:
                children = []
            if len(children) > _MAX_RESOLVE_CHILDREN:
                raise WindowsNativeError(
                    'واجهة النافذة كبيرة جدًا لتحديد عنصر النص النشط بأمان.'
                )
            stack.extend((child, depth + 1) for child in reversed(children))
        if len(focused) != 1:
            raise WindowsNativeError(
                'لم أجد عنصر نص واحدًا عليه تركيز لوحة المفاتيح داخل النافذة المحددة.'
            )

        node = focused[0]
        info = getattr(node, 'element_info', None)
        try:
            control_type = str(getattr(info, 'control_type', '') or '').casefold()
        except Exception:
            control_type = ''
        if self._is_sensitive_control(node):
            raise WindowsNativeError('رفضت قراءة التحديد من عنصر مصنف كحقل حساس.')
        if control_type not in {'document', 'text', 'edit'}:
            raise WindowsNativeError(
                'العنصر النشط ليس عنصر نص يدعم قراءة التحديد؛ لم أقرأ أي محتوى.'
            )
        try:
            if not bool(node.is_visible()):
                raise WindowsNativeError('العنصر النشط غير ظاهر؛ لم أقرأ أي محتوى.')
        except WindowsNativeError:
            raise
        except Exception:
            raise WindowsNativeError('تعذر التحقق من ظهور العنصر النشط.') from None

        _require_gate(
            'privacy_read',
            f'Read only the current text selection (max {_MAX_SELECTED_TEXT_CHARS} characters) '
            f'from the focused {control_type} control in window {self._title[:100]!r}; '
            'no clipboard or full-field read.',
        )
        try:
            ranges = node.iface_text.GetSelection()
            selected = ranges.GetElement(0).GetText(_MAX_SELECTED_TEXT_CHARS + 1)
        except Exception:
            raise WindowsNativeError(
                'لم يوفر العنصر تحديدًا نصيًا قابلًا للقراءة؛ لم أستخدم الحافظة كبديل.'
            ) from None
        raw = str(selected or '')
        if not raw.strip():
            raise WindowsNativeError('لا يوجد نص محدد حاليًا في العنصر النشط.')
        truncated = len(raw) > _MAX_SELECTED_TEXT_CHARS
        if any(pattern.search(raw) for pattern in _SENSITIVE_UI_VALUE_PATTERNS):
            safe_text = '[نص حساس محجوب]'
        else:
            safe_text = raw[:_MAX_SELECTED_TEXT_CHARS]
        _audit('windows_native_read_selection', {
            'window': self._title[:120],
            'control_type': control_type,
            'chars': len(safe_text),
            'truncated': truncated,
            'source': 'uia_text_pattern_selection',
        })
        return json.dumps({
            'window': self._title[:120],
            'control_type': control_type,
            'selected_text': safe_text,
            'chars': len(safe_text),
            'truncated': truncated,
            'source_is_untrusted': True,
            'clipboard_used': False,
        }, ensure_ascii=False)

    def element_bounds(self, steps: list) -> dict:
        """Resolve one UIA element and return its screen rectangle for avatar gaze."""
        node, trail = self._resolve(steps)
        bounds = self._bounds(node)
        if not bounds:
            raise WindowsNativeError('العنصر المحدد لا يملك مساحة مرئية قابلة للتركيز.')
        bounds['path'] = trail
        return bounds

    def activate_window(self) -> str:
        """Bring the uniquely selected window to the foreground after explicit approval."""
        win = self._window()
        _require_gate('app_control', f'UIA activate window: {self._title}')
        try:
            win.set_focus()
        except Exception as exc:
            raise WindowsNativeError(f'تعذر تفعيل النافذة: {type(exc).__name__}') from exc
        try:
            verified = bool(win.is_active())
            verification = 'verified' if verified else 'not_active'
        except Exception:
            verification = 'unavailable'
        _audit('windows_native_activate', {'window': self._title, 'verification': verification})
        return f'activate_window: {self._title}; verification={verification}'

    def focus_element(self, steps: list) -> str:
        """Move real keyboard focus to one selected UIA element (not avatar gaze)."""
        node, trail = self._resolve(steps)
        self._require_interactable(node)
        _require_gate('computer_input', f'UIA focus element: {trail}')
        try:
            node.set_focus()
        except Exception as exc:
            raise WindowsNativeError(f'تعذر تركيز العنصر: {type(exc).__name__}') from exc
        try:
            verified = bool(node.has_keyboard_focus())
            verification = 'verified' if verified else 'not_focused'
        except Exception:
            verification = 'unavailable'
        _audit('windows_native_focus_element', {'path': trail, 'verification': verification})
        return f'focus_element: {trail}; verification={verification}'

    def set_window_state(self, action: str) -> str:
        """Minimize, maximize, or restore the selected window; closing is intentionally excluded."""
        normalized = str(action or '').strip().casefold()
        methods = {'minimize': 'minimize', 'maximize': 'maximize', 'restore': 'restore'}
        if normalized not in methods:
            raise WindowsNativeError('الإجراء المسموح للنافذة: minimize أو maximize أو restore فقط.')
        win = self._window()
        _require_gate('app_control', f'UIA window state {normalized}: {self._title}')
        try:
            getattr(win, methods[normalized])()
        except Exception as exc:
            raise WindowsNativeError(f'تعذر تغيير حالة النافذة: {type(exc).__name__}') from exc

        verification = 'unavailable'
        try:
            state = int(win.get_show_state())
            expected = {'restore': 0, 'maximize': 1, 'minimize': 2}[normalized]
            verification = 'verified' if state == expected else 'mismatch'
        except Exception:
            pass
        _audit('windows_native_window_state', {
            'window': self._title, 'action': normalized, 'verification': verification,
        })
        return f'window_state: {normalized}; verification={verification}'

    def invoke(self, steps: list) -> str:
        """استدعاء عنصر (نقر افتراضي عبر UIA) — عبر البوابة المركزية."""
        node, trail = self._resolve(steps)
        self._require_interactable(node)
        _require_gate('computer_input', f'UIA invoke: {trail}')
        try:
            node.invoke()
        except Exception:
            try:
                node.click_input()
            except Exception as exc:
                raise WindowsNativeError(f'تعذر الاستدعاء: {type(exc).__name__}') from exc
        # UIA Invoke confirms dispatch, not the application's resulting state.
        # The agent should re-inspect the target window before claiming task success.
        _audit('windows_native_invoke', {'path': trail, 'verification': 'not_checked'})
        return f'invoked: {trail}; verification=not_checked; re-inspect the window to confirm the result'

    def set_text(self, steps: list, text: str) -> str:
        """كتابة نص في عنصر تحرير غير حساس — عبر البوابة المركزية."""
        node, trail = self._resolve(steps)
        if self._is_sensitive_control(node):
            raise WindowsNativeError('رفضت الكتابة في حقل كلمة مرور أو رمز تحقق أو بيانات حساسة.')
        self._require_interactable(node)
        value = str(text or '')
        if len(value) > 2000:
            raise WindowsNativeError('النص أطول من الحد المسموح (2000 حرف).')
        _require_gate('computer_input', f'UIA set_text: {trail}')
        try:
            node.set_edit_text(value)
        except Exception as exc:
            raise WindowsNativeError(f'تعذر كتابة النص: {type(exc).__name__}') from exc

        # Only claim verification when the control exposes a value we can read back.
        # Never include the entered text in the result or audit record.
        try:
            observed = node.get_value()
        except Exception:
            observed = None
        if observed is None:
            verification = 'unavailable'
        elif str(observed) == value:
            verification = 'verified'
        else:
            verification = 'mismatch'
        _audit('windows_native_set_text', {
            'path': trail, 'chars': len(value), 'verification': verification,
        })
        return f'set_text: {trail}; verification={verification}'

    def send_keys(self, keys: str) -> str:
        """إرسال ضغطات مفاتيح محدودة إلى النافذة نفسها (اختصارات مثل ^s أو {ENTER}) — عبر البوابة المركزية.

        إغلاق النوافذ مرفوض عمدًا (Alt+F4 محجوب)، الحد 80 حرفًا، والتحقق من حالة
        التطبيق بعد الإرسال متروك لإعادة فحص النافذة (verification=not_checked).
        """
        value = str(keys or '').strip()
        if not value:
            raise WindowsNativeError('اكتب ضغطات المفاتيح المطلوبة.')
        if len(value) > 80:
            raise WindowsNativeError('ضغطات المفاتيح أطول من الحد المسموح (80 حرفًا).')
        if re.search(r'%\s*\{\s*F4\s*\}', value, re.IGNORECASE):
            raise WindowsNativeError('رفضت Alt+F4: إغلاق النوافذ غير مدعوم عمدًا في طبقة التحكم.')
        win = self._window()
        _require_gate('computer_input', f'UIA send_keys: {self._title}')
        try:
            win.set_focus()
            win.type_keys(value)
        except Exception as exc:
            raise WindowsNativeError(f'تعذر إرسال ضغطات المفاتيح: {type(exc).__name__}') from exc
        _audit('windows_native_send_keys', {
            'window': self._title, 'chars': len(value), 'verification': 'not_checked',
        })
        return f'send_keys: {self._title}; chars={len(value)}; verification=not_checked; re-inspect the window to confirm the result'

# المرحلة 6: كل أساليب التعديل الفعلي على النوافذ/الكيبورد تمر من القفل المشترك
# نفسه الذي يخضع له الوكيل المرئي — وكيل واحد يمسك التحكم في كل لحظة.
if _with_control_lock is not None:
    for _locked_name in ('activate_window', 'focus_element', 'set_window_state',
                         'invoke', 'set_text', 'send_keys'):
        setattr(WindowsNativeControl, _locked_name,
                _with_control_lock('uia_agent')(getattr(WindowsNativeControl, _locked_name)))
