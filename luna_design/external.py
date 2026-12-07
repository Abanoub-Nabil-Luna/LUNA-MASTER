# -*- coding: utf-8 -*-
"""ثيمات خارجية اختيارية بتراخيص مسموحة — إضافة لنظام luna_design وليست بديلًا عنه.

- material-dark / material-light: حزمة qt-material (BSD-3-Clause).
- darktheme-dark / darktheme-light: حزمة PySide6-DarkTheme (MIT) — qdarktheme.
- Frost الافتراضي وكل ثيمات luna_design تبقى كما هي ولم تُمس.
ملاحظة: PyQt-Fluent-Widgets مرفوض لأن ترخيصه GPLv3 وغير متوافق مع مشروع خاص.
"""
from __future__ import annotations

import os

EXTERNAL_THEMES = {
    'material-dark': ('qt_material', 'material_dark'),
    'material-light': ('qt_material', 'material_light'),
    'darktheme-dark': ('qdarktheme', 'dark'),
    'darktheme-light': ('qdarktheme', 'light'),
}


def is_external_theme(name: str) -> bool:
    return str(name or '').strip().lower() in EXTERNAL_THEMES


def apply_external(app, name: str) -> bool:
    """يطبق ثيمًا خارجيًا على QApplication الجاري — يرفع خطأ عربي واضح عند الفشل."""
    name = str(name or '').strip().lower()
    if name not in EXTERNAL_THEMES:
        raise ValueError(f'ثيم خارجي غير معروف: {name}. المتاح: {sorted(EXTERNAL_THEMES)}')
    module_name, arg = EXTERNAL_THEMES[name]
    try:
        if module_name == 'qt_material':
            import qt_material

            qt_material.apply_stylesheet(app, theme=arg)
        else:
            import qdarktheme

            qdarktheme.setup_theme(arg)
    except ImportError as exc:
        raise RuntimeError(
            f'الثيم {name} يحتاج حزمة اختيارية غير مثبتة ({module_name}). '
            'ثبّتها من requirements-optional.txt أولًا.'
        ) from exc
    except Exception as exc:
        raise RuntimeError(f'تعذر تطبيق الثيم {name}: {type(exc).__name__}') from exc
    os.environ['VEIO_EXTERNAL_THEME'] = name
    return True
