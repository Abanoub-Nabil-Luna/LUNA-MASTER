"""luna_json_merge — دمج مستندات JSON بسياسات.

استبدال أو عمق أو تجاهل. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def json_merge(base, patch, policy="deep"):
        "يدمج رقعة في أساس بسياسة معينة."
        if policy not in ("deep", "replace", "keep"):
                raise ValueError("policy must be deep, replace or keep")
        if policy == "replace":
                return dict(patch) if isinstance(patch, dict) else patch
        if policy == "keep":
                out = dict(patch)
                out.update(base)
                return out
        if isinstance(base, dict) and isinstance(patch, dict):
                out = dict(base)
                for key, value in patch.items():
                        if key in out:
                                out[key] = json_merge(out[key], value, policy)
                        else:
                                out[key] = value
                return out
        return patch


def merge_documents(docs, policy="deep"):
        "يدمج قائمة مستندات بالترتيب."
        result = None
        for doc in docs:
                result = doc if result is None else json_merge(result, doc, policy)
        return result


def conflicts_between(a, b):
        "مفاتيح الع level الأول بقيم مختلفة."
        if not isinstance(a, dict) or not isinstance(b, dict):
                return []
        return sorted(k for k in a if k in b and a[k] != b[k])


def patch_report(base, patch):
        "تقرير ما سيغير: إضافة/تعديل."
        report = {"added": [], "updated": []}
        for key, value in patch.items():
                if key in base:
                        if base[key] != value:
                                report["updated"].append(key)
                else:
                        report["added"].append(key)
        report["added"].sort()
        report["updated"].sort()
        return report


__all__ = ["json_merge", "merge_documents", "conflicts_between", "patch_report"]
