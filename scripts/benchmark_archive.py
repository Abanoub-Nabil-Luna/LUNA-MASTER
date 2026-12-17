# -*- coding: utf-8 -*-
"""قياس أداء الأرشيف الذكي — نظام #49 (digital_archive).

البند من سجل التدقيق: «قياس أداء قاعدة كبيرة وحد الذاكرة 10 ملايين حرف
وفallback الحرفي؛ لا يوجد بحث دلائل...». هذا السكربت يملأ الفجوة بقياس
قابل للتكرار عبر الواجهة العامة للمحرك (ArchiveIndex) فقط:

1) فهرسة دفعة مستندات صناعية عبر index_content مع توقيت كل مستند.
2) استرجاع get_indexed_content لعينة من المسارات.
3) بحث list_items بمؤشرات فريدة لكل مستند (الطبقة الداخلية تنتقل تلقائيًا
   إلى البحث الحرفي في SQLite عند تجاوز سقف الذاكرة MAX_MEMORY_SEARCH_CHARS
   = 10_000_000 حرف) — التقرير يعرض السقف وما إذا كانت الدفعة تجاوزته،
   فيُلاحظ فرق الزمن المرتبط بالـfallback عند التشغيل الفعلي.
4) لقطة stats() ختامية + تقرير جدولي + JSON اختياري.

الاستخدام على جهاز Windows (القياس الحقيقي متطلب الجهاز — المتبقي من البند):
    python scripts/benchmark_archive.py --docs 200 --doc-chars 25000
    python scripts/benchmark_archive.py --docs 600 --doc-chars 25000 --json bench.json

الاختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب):
    python -m pytest tests/test_archive_benchmark_s49.py -v
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import tempfile
from pathlib import Path
from time import perf_counter

_REPO_ROOT = Path(__file__).resolve().parents[1]
for _candidate in (str(_REPO_ROOT), str(_REPO_ROOT / "modules" / "core")):
    if _candidate not in sys.path:
        sys.path.insert(0, _candidate)


class BenchmarkConfigError(ValueError):
    """معاملات قياس غير صالحة."""


class BenchmarkRunError(RuntimeError):
    """فشل أثناء تشغيل القياس."""


_WORDS = [
    "خلية", "نباتية", "بلاستيدات", "جدار", "تقرير", "قياس",
    "أرشيف", "فهرسة", "بحث", "حرفي", "بيانات", "مؤشر",
]


def build_plan(docs: int, doc_chars: int, seed: int = 7) -> list:
    """خطة قياس حتمية: قائمة (اسم ملف، نص بطول doc_chars بالضبط) بمؤشر فريد."""
    if int(docs) < 1:
        raise BenchmarkConfigError("عدد المستندات يجب أن يكون 1 على الأقل.")
    if int(doc_chars) < 200:
        raise BenchmarkConfigError("طول المستند يجب أن يكون 200 حرف على الأقل لمعنى التوقيت.")
    rng = random.Random(int(seed))
    plan = []
    for number in range(int(docs)):
        probe = "مؤشر" + str(number) + "فريد"
        body = []
        length = len(probe) + 1
        while length < int(doc_chars):
            word = _WORDS[rng.randrange(len(_WORDS))]
            body.append(word)
            length += len(word) + 1
        text = (probe + " " + " ".join(body))[:int(doc_chars)]
        if len(text) < int(doc_chars):
            text = text.ljust(int(doc_chars), "ا")
        plan.append(("bench-doc-" + str(number).zfill(6) + ".txt", text))
    return plan


def summarize(durations: list) -> dict:
    """ملخص زمني صريح: عدد/إجمالي/متوسط/أدنى/أعلى — بلا ادعاء دقة زائدة."""
    if not durations:
        return {"count": 0}
    total = float(sum(durations))
    return {
        "count": len(durations),
        "total_s": round(total, 4),
        "avg_ms": round(total / len(durations) * 1000.0, 2),
        "min_ms": round(float(min(durations)) * 1000.0, 2),
        "max_ms": round(float(max(durations)) * 1000.0, 2),
    }


def run_benchmark(index, plan, work_dir, *, memory_limit=None, probe_count=5) -> dict:
    """يشغّل القياس على أي كائن ArchiveIndex متوافق (حقيقي أو مزيف للاختبارات)."""
    work = Path(work_dir)
    work.mkdir(parents=True, exist_ok=True)
    index_times = []
    warnings = []
    total_chars = 0
    paths = []
    for name, text in plan:
        stub = work / name
        if not stub.exists():
            stub.write_bytes(b"benchmark stub")
        started = perf_counter()
        try:
            result = index.index_content(stub, text)
        except Exception as exc:
            raise BenchmarkRunError("فشل الفهرسة عند " + name + ": " + type(exc).__name__) from exc
        index_times.append(perf_counter() - started)
        if isinstance(result, dict) and result.get("status") not in ("ok",):
            warnings.append(
                name + ": " + str(result.get("status", "غير معروف"))
            )
        total_chars += len(text)
        paths.append(stub)

    retrieval_times = []
    for path in paths[:max(1, min(int(probe_count), len(paths)))]:
        started = perf_counter()
        index.get_indexed_content(path)
        retrieval_times.append(perf_counter() - started)

    search_times = []
    hits = 0
    for _name, text in plan[:max(1, min(int(probe_count), len(plan)))]:
        probe = text.split(" ", 1)[0]
        started = perf_counter()
        rows = index.list_items(query=probe)
        search_times.append(perf_counter() - started)
        if isinstance(rows, (list, tuple)) and len(rows) > 0:
            hits += 1

    stats_snapshot = None
    stats_fn = getattr(index, "stats", None)
    if callable(stats_fn):
        try:
            stats_snapshot = stats_fn()
        except Exception as exc:
            stats_snapshot = {"error": type(exc).__name__}

    return {
        "documents": len(plan),
        "total_chars": total_chars,
        "memory_limit_chars": memory_limit,
        "exceeds_memory_limit": (
            memory_limit is not None and total_chars > int(memory_limit)
        ),
        "indexing": summarize(index_times),
        "retrieval": summarize(retrieval_times),
        "search": summarize(search_times),
        "search_hits": hits,
        "warnings": warnings,
        "stats": stats_snapshot,
    }


def format_report(result: dict) -> str:
    """تقرير جدولي عربي — أرقام القياس فقط بلا تفسيرات سببية."""
    lines = [
        "=== قياس أداء الأرشيف الذكي (LOKY-047) ===",
        "المستندات: " + str(result.get("documents", 0))
        + " | مجموع الأحرف: " + str(result.get("total_chars", 0)),
        "سقف ذاكرة البحث: " + str(result.get("memory_limit_chars", "غير معروف"))
        + " | الدفعة تتجاوز السقف: " + ("نعم (يُنتظر الرجوع للبحث الحرفي)" if result.get("exceeds_memory_limit") else "لا"),
        "الفهرسة: " + json.dumps(result.get("indexing", {}), ensure_ascii=False),
        "الاسترجاع: " + json.dumps(result.get("retrieval", {}), ensure_ascii=False),
        "البحث: " + json.dumps(result.get("search", {}), ensure_ascii=False)
        + " | مؤشرات مطابقة: " + str(result.get("search_hits", 0)),
    ]
    if result.get("warnings"):
        lines.append("تنبيهات: " + "؛ ".join(result["warnings"]))
    if result.get("stats") is not None:
        lines.append("stats: " + json.dumps(result["stats"], ensure_ascii=False))
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="قياس أداء الأرشيف الذكي — نظام #49.")
    parser.add_argument("--docs", type=int, default=200, help="عدد المستندات الصناعية")
    parser.add_argument("--doc-chars", type=int, default=25000, help="طول كل مستند بالأحرف")
    parser.add_argument("--seed", type=int, default=7, help="بذرة الحتمية")
    parser.add_argument("--probe-count", type=int, default=5, help="عدد عينات الاسترجاع والبحث")
    parser.add_argument("--json", dest="json_out", default="", help="ملف إخراج JSON اختياري")
    args = parser.parse_args(argv)

    plan = build_plan(args.docs, args.doc_chars, args.seed)
    import loky_archive_index as lai  # استيراد متأخر: يبقي الاختبارات خفيفة
    result = None
    with tempfile.TemporaryDirectory(prefix="veio-archive-bench-") as tmp:
        work = Path(tmp) / "docs"
        database = Path(tmp) / "bench.sqlite3"
        index = lai.ArchiveIndex(database)
        try:
            result = run_benchmark(
                index, plan, work,
                memory_limit=getattr(lai, "MAX_MEMORY_SEARCH_CHARS", None),
                probe_count=args.probe_count,
            )
        finally:
            index.close()

    print(format_report(result))
    if args.json_out:
        Path(args.json_out).write_text(
            json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print("حُفظ JSON في: " + str(Path(args.json_out).resolve()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
