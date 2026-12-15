# -*- coding: utf-8 -*-
"""التخزين الذري لملفات JSON مع رفض المسارات المُعاد توجيهها.

القراءة تحفظ نسخة من JSON التالف فقط؛ أخطاء الصلاحيات/الإدخال لا تُعامل كتلف
ولا تؤدي إلى إعادة تسمية الملف الأصلي. الكتابة ذرية وتُسلسل مع القراءة.
"""
from __future__ import annotations

import json
import os
import tempfile
import threading
import time
from datetime import datetime
from pathlib import Path

from modules.foundation.path_safety import has_reparse_component, path_lock

JSON_SAVE_LOCK = threading.RLock()


def _reject_linked_path(path: Path) -> None:
    if has_reparse_component(path):
        raise OSError(f"Refusing redirected JSON storage path: {path}")


def load_json(path, default):
    """قراءة JSON؛ تُسلسل عبر العمليات ولا تتبع الروابط أو نقاط إعادة التوجيه."""
    source = Path(path)
    with JSON_SAVE_LOCK:
        try:
            with path_lock(source):
                _reject_linked_path(source)
                with source.open('r', encoding='utf-8') as stream:
                    return json.load(stream)
        except FileNotFoundError:
            return default
        except (json.JSONDecodeError, UnicodeDecodeError):
            # احتفظ بنسخة فقط عندما يكون المحتوى نفسه تالفًا بالفعل.
            try:
                with path_lock(source):
                    _reject_linked_path(source)
                    if source.exists():
                        stamp = datetime.now().strftime('%Y%m%d-%H%M%S')
                        backup = source.with_name(
                            f'{source.name}.corrupt-{stamp}-{time.time_ns()}'
                        )
                        source.replace(backup)
            except OSError:
                pass
            return default
        except OSError:
            return default
        except Exception:
            return default


def save_json(path, data):
    """حفظ ذري، بقفل بين العمليات ورفض أي مسار معاد توجيهه."""
    target = Path(path)
    temp_path = None
    with JSON_SAVE_LOCK:
        with path_lock(target):
            _reject_linked_path(target)
            target.parent.mkdir(parents=True, exist_ok=True)
            _reject_linked_path(target)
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
                        _reject_linked_path(target)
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
