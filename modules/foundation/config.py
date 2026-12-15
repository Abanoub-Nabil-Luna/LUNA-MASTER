# -*- coding: utf-8 -*-
"""تحقق الإعدادات — مخطط مبسّط (schema) بلا مكتبات خارجية.

مخطط الحقل: {'type': 'str|int|float|bool|list|dict', 'required': bool,
'default': Any, 'choices': tuple|list, 'min': num, 'max': num}

`validate_config` يرجع (نظيف, أخطاء): النظيف يحمل القيم الافتراضية للحقول
الناقصة الاختيارية، والأخطاء قائمة نصوص واضحة. يُستخدم من ModuleManifest
.config_schema ومن ملفات الإعدادات المستقبلية.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

_TYPES = {
    'str': str, 'int': int, 'float': (int, float), 'bool': bool,
    'list': list, 'dict': dict,
}


def validate_config(schema: dict, config: dict | None) -> tuple:
    """يرجع (clean_config, errors) — لا يرفع استثناءات لأخطاء المستخدم."""
    if config is None:
        config = {}
    elif not isinstance(config, dict):
        return {}, [f'config: expected object, got {type(config).__name__}']

    clean: dict = {}
    errors: list = []
    for key, rule in (schema or {}).items():
        rule = rule or {}
        expected = _TYPES.get(rule.get('type', 'str'), str)
        if key not in config or config[key] is None:
            if rule.get('required'):
                errors.append(f'{key}: required')
            elif 'default' in rule:
                clean[key] = rule['default']
            continue
        value = config[key]
        if rule.get('type') in ('int', 'float') and isinstance(value, bool):
            errors.append(f'{key}: expected {rule.get("type")}, got bool')
            continue
        if not isinstance(value, expected):
            errors.append(f'{key}: expected {rule.get("type", "str")}, got {type(value).__name__}')
            continue
        if rule.get('type') == 'int' and isinstance(value, int):
            value = int(value)
        choices = rule.get('choices')
        if choices and value not in choices:
            errors.append(f'{key}: {value!r} not in choices {list(choices)}')
            continue
        if isinstance(value, float) and not math.isfinite(value):
            errors.append(f'{key}: expected a finite number')
            continue
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            if 'min' in rule and value < rule['min']:
                errors.append(f'{key}: {value} < min {rule["min"]}')
                continue
            if 'max' in rule and value > rule['max']:
                errors.append(f'{key}: {value} > max {rule["max"]}')
                continue
        clean[key] = value
    # مفاتيح زائدة لا تنتمي للمخطط تُعلَم لا تُحذف صامتة
    for key in config:
        if key not in (schema or {}):
            errors.append(f'{key}: unknown key (not in schema)')
    return clean, errors


def load_validated_config(path: str | Path, schema: dict) -> tuple:
    """يحمّل JSON من ملف ويتحقق — (clean, errors)؛ ملف مفقود = قيم افتراضية فقط."""
    path = Path(path)
    config = {}
    if path.exists():
        try:
            config = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError) as exc:
            empty, errors = validate_config(schema, {})
            errors.append(f'file error: {exc}')
            return empty, errors
        if not isinstance(config, dict):
            empty, errors = validate_config(schema, {})
            errors.append(
                f'file error: expected JSON object, got {type(config).__name__}'
            )
            return empty, errors
    return validate_config(schema, config)
