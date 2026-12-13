# -*- coding: utf-8 -*-
"""التخزين الذري لملفات JSON — منتقاة حرفيًا من main.py (المرحلة 4، دفعة D3).

load_json وsave_json وJSON_SAVE_LOCK كما كانت في main حرفيًا: قراءة متسامحة
تحفظ نسخة من الملف التالف قبل الرجوع للافتراضي، وحفظ ذري بملف مؤقت فريد مع
إعادة محاولة على PermissionError (Windows يقفل الملفات أحيانًا).

وحدة نقية بلا ربط (bind): لا تعتمد إلا على المكتبة القياسية، فتُستورد مباشرة
ويمكن استدعاؤها على مستوى الوحدة في main كما كان (MEMORY وPROFILE قبل أي ربط).
"""
from __future__ import annotations

import json
import os
import tempfile
import threading
import time
from datetime import datetime
from pathlib import Path


def load_json(path, default):
    """قراءة JSON؛ لو الملف تالف نحفظ نسخة منه قبل الرجوع للقيمة الافتراضية
    حتى لا يُكتب فوقه ملف فارغ ونفقد الذاكرة أو سجل المحادثات."""
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return default
    except Exception:
        try:
            source = Path(path)
            if source.exists():
                stamp = datetime.now().strftime('%Y%m%d-%H%M%S')
                source.replace(source.with_name(f'{source.name}.corrupt-{stamp}'))
        except OSError:
            pass
        return default


JSON_SAVE_LOCK = threading.RLock()

def save_json(path, data):
    """حفظ JSON ذريًا بملف مؤقت فريد لتجنب تعارض عمليات الحفظ."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    temp_path = None
    with JSON_SAVE_LOCK:
        try:
            fd, temp_name = tempfile.mkstemp(
                prefix=f'.{target.stem}_', suffix=target.suffix + '.tmp',
                dir=str(target.parent)
            )
            temp_path = Path(temp_name)
            with os.fdopen(fd, 'w', encoding='utf-8', newline='') as file:
                json.dump(data, file, ensure_ascii=False, indent=2)
                file.flush()
                os.fsync(file.fileno())
            last_error = None
            for attempt in range(4):
                try:
                    os.replace(str(temp_path), str(target))
                    temp_path = None
                    return
                except PermissionError as error:
                    last_error = error
                    if attempt < 3:
                        time.sleep(0.15 * (attempt + 1))
            if last_error is not None:
                raise last_error
        finally:
            if temp_path is not None:
                try:
                    temp_path.unlink(missing_ok=True)
                except OSError:
                    pass
