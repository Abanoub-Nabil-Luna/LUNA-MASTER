"""Catalog feature: LOKY-061 (التعلم من تصحيحات المستخدم).

ذاكرة تصحيحات: كل تصحيح من المستخدم يُخزَّن كزوج (أصلي → مصحح)، وعند
ظهور نص قريب (تشابه difflib فوق العتبة) يُقترح التصحيح المحفوظ — بلا
شبكة ولا تدريب، وقابل للتفريغ في قاعدة الذاكرة.
"""
from __future__ import annotations

import difflib

FEATURE_ID = "LOKY-061"
FEATURE_NAME = "التعلم من تصحيحات المستخدم"
_MAX_SIMILARITY = 0.98  # لا تشابه نصي يُعامل كيقين مطلق؛ العتبات الأعلى تعني "لا تصحيح تلقائي"


class CorrectionLearner:
    """أقرب تصحيح محفوظ بحد تشابه صريح — بلا مطابقة خبيثة صامتة."""

    def __init__(self, threshold: float = 0.75):
        self.threshold = float(threshold)
        self._pairs: list = []

    def add_correction(self, original, corrected) -> dict:
        original = str(original or "").strip()
        corrected = str(corrected or "").strip()
        if not original or not corrected or original == corrected:
            return {"status": "error_invalid_pair"}
        self._pairs.append({"original": original, "corrected": corrected})
        return {"status": "ok", "count": len(self._pairs)}

    def find_correction(self, text) -> dict:
        text = str(text or "").strip()
        if not text:
            return {"status": "no_match"}
        best = None
        best_score = 0.0
        for pair in self._pairs:
            score = min(difflib.SequenceMatcher(None, text.lower(), pair["original"].lower()).ratio(), _MAX_SIMILARITY)
            if score > best_score:
                best, best_score = pair, score
        if best is None or best_score < self.threshold:
            return {"status": "no_match"}
        return {
            "status": "ok",
            "corrected": best["corrected"],
            "score": round(best_score, 3),
            "matched_original": best["original"],
        }

    def stats(self) -> dict:
        return {"pairs": len(self._pairs), "threshold": self.threshold}


__all__ = ["FEATURE_ID", "FEATURE_NAME", "CorrectionLearner"]
