"""luna_detox_myths — خرافات الديتوكس.

فحص ادعاءات منتجات الديتوكس. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

CLAIMS_DB = {
    "flush_toxins": {"verdict": "myth", "evidence": "none"},
    "boost_metabolism": {"verdict": "myth", "evidence": "weak"},
    "cure_disease": {"verdict": "myth", "evidence": "none"},
    "hydration": {"verdict": "true", "evidence": "strong"},
    "fullness": {"verdict": "true", "evidence": "moderate"},
}

BODY_ORGANS = ["liver", "kidneys", "lungs", "skin"]


def verdict(claim):
        "حكم الادعاء."
        if claim not in CLAIMS_DB:
                raise KeyError("unknown claim")
        return CLAIMS_DB[claim]["verdict"]


def is_myth(claim):
        "هل ادعاء خارافي؟"
        return verdict(claim) == "myth"


def natural_detox_organs():
        "أعضاء التخلص الطبيعية."
        return sorted(BODY_ORGANS)


def claim_report(claims):
        "تقرير ادعاءات."
        if not isinstance(claims, list) or not claims:
                raise ValueError("claims must be non-empty list")
        report = {"myths": [], "facts": []}
        for claim in claims:
                if is_myth(claim):
                        report["myths"].append(claim)
                else:
                        report["facts"].append(claim)
        return report


def safety_score(claims):
        "درجة أمان المنتج حسب ادعاءاته."
        report = claim_report(claims)
        total = len(report["myths"]) + len(report["facts"])
        if total == 0:
                raise ValueError("no claims")
        return round(len(report["facts"]) / total * 100.0, 1)


__all__ = [
    "CLAIMS_DB", "BODY_ORGANS", "verdict",
    "is_myth", "natural_detox_organs", "claim_report", "safety_score",
]
