"""LOKY answer-quality checks and reproducible, lightweight benchmarks.

The local checker reports risk indicators; it is not a fact oracle. An optional
second-provider review is enabled only when explicitly configured to a different
provider, avoiding silent disclosure of the conversation to another vendor.
"""
from __future__ import annotations

import json
import os
import re
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Callable


class AnswerQualityChecker:
    def __init__(self, project_dir: str | Path):
        self.path = Path(project_dir).resolve() / "quality_reports.json"

    def inspect(self, question: str, answer: str, *, source_grounded: bool = False,
                extra_issues: list[dict[str, str]] | None = None,
                estimated_confidence: int | None = None,
                verification: dict[str, Any] | None = None,
                persist: bool = True) -> dict[str, Any]:
        answer = str(answer or "")
        issues: list[dict[str, str]] = []
        if not answer.strip():
            issues.append({"level": "error", "code": "empty_answer", "message": "الرد فارغ."})
        if re.search(r"\b(?:TODO|FIXME|INSERT_API_KEY|YOUR_API_KEY)\b", answer, re.I):
            issues.append({"level": "warning", "code": "placeholder", "message": "الرد يحتوي نصًا نائبًا أو عنصرًا غير مكتمل."})
        if source_grounded and not re.search(r"\[S:[^\]]+\]", answer):
            issues.append({"level": "warning", "code": "missing_source_citation", "message": "الرد عن المصادر لا يحتوي إحالة ظاهرة لمصدر."})
        if len(answer) > 18000:
            issues.append({"level": "info", "code": "very_long", "message": "الرد طويل؛ راجع اكتماله وملاءمته للسؤال."})
        if re.search(r"(?:أكيد 100%|مضمون تمامًا|لا يمكن أن أخطئ|guaranteed 100%)", answer, re.I):
            issues.append({"level": "warning", "code": "overconfidence", "message": "صياغة يقينية مطلقة؛ يفضّل توضيح حدود الثقة."})
        # Flag likely arithmetic inconsistencies only when a simple multiplication is explicit.
        math_match = re.search(r"(-?\d+)\s*[×x*]\s*(-?\d+)\s*(?:=|يساوي)\s*(-?\d+)", answer)
        if math_match:
            a, b, c = map(int, math_match.groups())
            if a * b != c:
                issues.append({"level": "error", "code": "arithmetic_mismatch", "message": f"نتيجة الضرب المذكورة ({c}) لا تساوي حاصل الضرب ({a*b})."})
        for item in (extra_issues or []):
            if not isinstance(item, dict):
                continue
            level = str(item.get("level") or "warning").lower()
            message = str(item.get("message") or "").strip()
            if message:
                issues.append({
                    "level": level if level in ("error", "warning", "info") else "warning",
                    "code": str(item.get("code") or "additional_review")[:80],
                    "message": message[:1000],
                })
        result = {"id": uuid.uuid4().hex[:12], "question": str(question)[:2000],
                  "answer_excerpt": answer[:1200], "issues": issues,
                  "status": "needs_review" if any(x["level"] in ("error", "warning") for x in issues) else "no_local_flags",
                  "note": "الفحص المحلي ومراجعة النموذج مؤشرات مساعدة وليسا إثباتًا مطلقًا لصحة الحقائق.",
                  "estimated_confidence": estimated_confidence,
                  "verification": verification or {},
                  "created_at": datetime.now().astimezone().isoformat(timespec="seconds")}
        if persist:
            try:
                rows = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else []
                if not isinstance(rows, list): rows = []
            except Exception:
                rows = []
            rows.append(result)
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(rows[-500:], ensure_ascii=False, indent=2), encoding="utf-8")
            tmp.replace(self.path)
        return result


class IndependentReviewer:
    """Optional second-provider critic; only active after explicit env setup."""
    def __init__(self, router_factory: Callable[[str], Any] | None = None, active_provider: str = ""):
        self.provider = os.getenv("LOKY_VERIFIER_PROVIDER", "").strip().lower()
        self.active_provider = str(active_provider or "").strip().lower()
        self.router_factory = router_factory

    @property
    def available(self) -> bool:
        return bool(self.provider and self.provider != self.active_provider and self.router_factory)

    def review(self, question: str, answer: str) -> str:
        if not self.available:
            return "المراجع المستقل غير مهيأ. عيّن LOKY_VERIFIER_PROVIDER إلى مزود مختلف، وأضف مفتاحه، إذا كنت تريد مراجعة خارجية منفصلة."
        router = self.router_factory(self.provider)
        return router.complete([
            {"role": "system", "content": "أنت مدقق مستقل. لا تعِد كتابة الإجابة. حدد الأخطاء المحتملة، والادعاءات غير المسندة، وما يلزم التحقق منه. لا تعتبر نفسك مصدرًا للحقيقة."},
            {"role": "user", "content": f"السؤال:\n{question[:5000]}\n\nالإجابة المراد مراجعتها:\n{answer[:10000]}\n\nأخرج تقريرًا قصيرًا بالعربية."}
        ], temperature=0.1, max_tokens=1200, purpose="verification")


BENCHMARKS = [
    {"id": "ar_egyptian", "category": "Arabic", "prompt": "اشرح الفرق بين الفاعل والمفعول به بمثال مصري بسيط.", "checks": ["فاعل", "مفعول"]},
    {"id": "math", "category": "Math", "prompt": "احسب 17 × 19 واكتب خطوات قصيرة. النتيجة يجب أن تكون 323.", "checks": ["323"]},
    {"id": "structured", "category": "Structured Output", "prompt": "أخرج JSON صالحًا فقط فيه المفاتيح name وage وlanguage والقيم: LOKY و17 وArabic.", "checks": ["{", "}", "\"name\"", "\"age\"", "\"language\""]},
    {"id": "reasoning", "category": "Reasoning", "prompt": "لدى سارة 3 صناديق، في كل صندوق 4 كتب، وأعطت صديقها كتابين. كم كتابًا بقي؟ وضح الحساب.", "checks": ["10"]},
    {"id": "translation", "category": "Translation", "prompt": "ترجم إلى الإنجليزية: أحتاج إلى مراجعة الدرس قبل الامتحان.", "checks": ["review", "lesson"]},
    {"id": "coding", "category": "Coding", "prompt": "اكتب دالة Python تجمع قائمة أرقام وتتعامل مع القائمة الفارغة.", "checks": ["def ", "return", "sum"]},
]


class EvaluationLab:
    def __init__(self, project_dir: str | Path):
        self.root = Path(project_dir).resolve()
        self.path = self.root / "evaluation_results.json"

    def run(self, llm: Callable[..., str], model_name: str = "unknown", categories: list[str] | None = None) -> dict[str, Any]:
        selected = [x for x in BENCHMARKS if not categories or x["category"] in categories]
        results = []
        for case in selected:
            start = time.perf_counter()
            error = ""
            output = ""
            try:
                output = str(llm([
                    {"role": "system", "content": "أجب بدقة وباختصار وباللغة التي يطلبها المستخدم."},
                    {"role": "user", "content": case["prompt"]}
                ], purpose="evaluation", max_tokens=500))
            except Exception as exc:
                error = f"{type(exc).__name__}: {str(exc)[:300]}"
            latency = round(time.perf_counter() - start, 3)
            normalized = output.casefold()
            matches = sum(1 for item in case["checks"] if item.casefold() in normalized)
            passed = not error and matches == len(case["checks"])
            results.append({"id": case["id"], "category": case["category"], "latency_seconds": latency,
                            "passed": passed, "matched_checks": matches, "total_checks": len(case["checks"]),
                            "output": output[:1400], "error": error})
        report = {"id": uuid.uuid4().hex[:12], "model": model_name,
                  "passed": sum(x["passed"] for x in results), "total": len(results),
                  "pass_rate": round(100 * sum(x["passed"] for x in results) / max(1, len(results)), 1),
                  "results": results, "limitations": "اختبارات دخان صغيرة وليست معيارًا أكاديميًا مستقلًا أو مقارنة شاملة للنماذج.",
                  "created_at": datetime.now().astimezone().isoformat(timespec="seconds")}
        try:
            old = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else []
            if not isinstance(old, list): old = []
        except Exception:
            old = []
        old.append(report)
        self.path.write_text(json.dumps(old[-100:], ensure_ascii=False, indent=2), encoding="utf-8")
        return report
