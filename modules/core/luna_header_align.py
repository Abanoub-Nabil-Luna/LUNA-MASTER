"""luna_header_align — محاذاة الترويسة.

مطابقة ترويستين بأسماء متشابهة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def normalize_header(name):
        "يوحّد اسم عمود (صغير بلا مسافات زائدة)."
        return "_".join(str(name).lower().split())


def header_mapping(source, target):
        "خريطة مطابقة ترويسة بمصدر بهدف (بالاسم الموحد)."
        normalized_target = {normalize_header(name): name for name in target}
        mapping = {}
        for name in source:
                matched = normalized_target.get(normalize_header(name))
                if matched is not None:
                        mapping[name] = matched
        return mapping


def unmatched_columns(source, target):
        "أعمدة المصدر بلا مقابل."
        mapping = header_mapping(source, target)
        return [name for name in source if name not in mapping]


def reorder_to_match(records, target_header):
        "يعيد ترتيب مفاتيح السجلات حسب ترويسة هدف."
        out = []
        for record in records:
            row = {name: record.get(name) for name in target_header}
            out.append(row)
        return out


def header_case_conflicts(source):
        "أسماء تختلف بالحالة فقط."
        lowered = {}
        conflicts = set()
        for name in source:
                key = str(name).lower()
                if key in lowered and lowered[key] != name:
                        conflicts.add(key)
                lowered[key] = name
        return sorted(conflicts)


__all__ = [
        "normalize_header", "header_mapping", "unmatched_columns",
        "reorder_to_match", "header_case_conflicts",
]
