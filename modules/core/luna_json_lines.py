"""luna_json_lines — قراءة وكتابة NDJSON (سطر JSON لكل سجل).

تحليل متسامح مع تخطي الأسطر التالفة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import json as _json


def dumps(records):
    "يسلسل سجلات إلى NDJSON."
    out = []
    for record in records:
        out.append(_json.dumps(record, ensure_ascii=False, separators=(",", ":")))
    return "\n".join(out) + ("\n" if out else "")


def parse_line(line):
    "يحلل سطرًا واحدًا."
    return _json.loads(str(line or "").strip())


def loads(text, skip_errors=True):
    "يحلل NDJSON؛ يرجع (سجلات، أخطاء)."
    records = []
    errors = []
    for index, line in enumerate(str(text or "").splitlines()):
        stripped = line.strip()
        if not stripped:
            continue
        try:
            records.append(_json.loads(stripped))
        except _json.JSONDecodeError as exc:
            if not skip_errors:
                raise ValueError("bad JSON at line " + str(index + 1) + ": " + str(exc))
            errors.append({"line": index + 1, "error": str(exc)})
    return records, errors


def loads_strict(text):
    "يحلل ويرفع عند أول خطأ."
    records, _errors = loads(text, skip_errors=False)
    return records


def filter_records(text, predicate):
    "يرجع السجلات المطابقة لشرط."
    records, _errors = loads(text)
    return [r for r in records if predicate(r)]


def project(records, keys, keep_missing=False):
    "يقصّ حقولًا محددة."
    out = []
    for record in records:
        if not isinstance(record, dict):
            out.append(record)
            continue
        projected = {}
        for key in keys:
            if key in record:
                projected[key] = record[key]
            elif keep_missing:
                projected[key] = None
        out.append(projected)
    return out


def merge_streams(*texts):
    "يدمج عدة NDJSON في سلسلة واحدة مرتبة بالسجلات."
    all_records = []
    for text in texts:
        records, _errors = loads(text)
        all_records.extend(records)
    return dumps(all_records)


def count_records(text):
    "عدد السجلات الصالحة."
    records, _errors = loads(text)
    return len(records)


def is_valid(text):
    "هل كل الأسطر JSON صالح؟"
    _records, errors = loads(text)
    return not errors


def extract_field(text, key, default=None):
    "يستخرج قيمة حقل من كل سجل."
    records, _errors = loads(text)
    return [r.get(key, default) if isinstance(r, dict) else default for r in records]


def chunk_records(records, size):
    "يقسم السجلات إلى ملفات NDJSON جزئية."
    size = int(size)
    if size < 1:
        raise ValueError("size must be >= 1")
    records = list(records)
    return [dumps(records[i:i + size]) for i in range(0, len(records), size)]


__all__ = [
    "dumps", "parse_line", "loads", "loads_strict", "filter_records",
    "project", "merge_streams", "count_records", "is_valid",
    "extract_field", "chunk_records",
]
