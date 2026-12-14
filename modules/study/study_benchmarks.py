# -*- coding: utf-8 -*-
"""مقاييس معيارية حقيقية لمحركات الدراسة (قسم 15 من المواصفة: الاختيار بالقياس لا بالشهره).

لا رقم بلا مصدر: قياس محرك الإتقان (BKT) على طلاب محاكاة بإتقان حقيقي معروف
بعشوائية مثبتة البذرة، وقياس جودة البحث على مدقق مصطنع بعلاقة سؤال-مستند معلومة.
القياس كله على المحركات الحقيقية نفسها التي يستخدمها التطبيق — بلا نسخ متوازية.
"""
from __future__ import annotations

import random
import statistics
import time
from pathlib import Path
from typing import Any

from loky_search_index import SearchIndex
from study_bkt_engine import MIN_EVIDENCE, p_known_from_history

BENCH_SEED = 20260101
BENCH_ABILITIES = {"قوي": 0.90, "متوسط": 0.60, "ضعيف": 0.25}
BENCH_HISTORY_LEN = 12
BENCH_SHORT_LEN = MIN_EVIDENCE - 1
BENCH_STUDENTS_PER_GROUP = 40

SEARCH_DOC_COUNT = 14
SEARCH_DISTINCTIVE = ("زبدكل", "قرامبل", "شترمبل", "نهدوس", "طليقم", "عبرنق", "فاخرم",
                      "صيروق", "قلمور", "كندوب", "لهجون", "مطراق", "نحورب", "سجدوم",
                      "شلمبر", "طبرمق", "نقدوس", "فحلوب", "صمغار", "قشلون", "كبرند",
                      "لهقوم", "مصروك", "نجلمب", "زفقان", "طوربل", "عسقود", "غلمير",
                      "بلقوش", "دحرمق")
SEARCH_FILLER = ("يتناول هذا الجزء من المادة شرحًا عامًا للمفاهيم الأساسية التي ينبغي "
                 "على الطالب فهمها جيدًا قبل الانتقال إلى التطبيقات العملية في الدروس "
                 "القادمة، مع أمثلة توضيحية وحل تدريجي للتمارين المطلوبة في نهاية كل فصل. ")


def bkt_benchmark(*, seed: int = BENCH_SEED, students_per_group: int = BENCH_STUDENTS_PER_GROUP,
                  history_len: int = BENCH_HISTORY_LEN) -> dict[str, Any]:
    """قياس دقة BKT: طلاب بإتقان حقيقي معروف — هل يميز المحرك بينهم وبأي انحياز؟

    يعيد متوسط تقدير كل مجموعة وفجوة القوي/الضعيف ومعامل المعايرة (متوسط
    |التقدير − الحقيقة|) ونسبة الرفض الصادق للسجلات القصيرة — بلا ادعاء دقة بلا دليل.
    """
    rng = random.Random(seed)
    group_means: dict[str, float] = {}
    errors: list[float] = []
    for label, ability in BENCH_ABILITIES.items():
        estimates = []
        for _ in range(students_per_group):
            flags = [rng.random() < ability for _ in range(history_len)]
            estimate = p_known_from_history(flags)
            if estimate is not None:
                estimates.append(estimate)
                errors.append(abs(estimate - ability))
        group_means[label] = round(statistics.fmean(estimates), 4) if estimates else None
    short_flags = [rng.random() < BENCH_ABILITIES["متوسط"] for _ in range(BENCH_SHORT_LEN)]
    short_none = p_known_from_history(short_flags) is None
    strong, weak = group_means.get("قوي"), group_means.get("ضعيف")
    gap = round(strong - weak, 4) if (strong is not None and weak is not None) else None
    return {"history_len": history_len, "students_per_group": students_per_group,
            "group_means": group_means, "strong_weak_gap": gap,
            "calibration_mae": round(statistics.fmean(errors), 4) if errors else None,
            "short_history_refused": short_none,
            "min_evidence": MIN_EVIDENCE, "seed": seed}


def search_benchmark(db_path: str | Path, *, seed: int = BENCH_SEED,
                     doc_count: int = SEARCH_DOC_COUNT, limit: int = 5) -> dict[str, Any]:
    """قياس جودة البحث الهجين على مدقق مصطنع بعلاقة سؤال-مستند معلومة.

    كل مستند يحمل كلمة مميزة وحيدة وسؤال القياس هو البحث بكلمتها — Recall@5
    وMRR وزمن الاستجابة على الفهرس الحقيقي (FTS5 + الضبابي + العبارة الحرفية).
    """
    distinctive = list(SEARCH_DISTINCTIVE)[:doc_count]
    if len(distinctive) < doc_count:
        raise ValueError("عدد الكلمات المميزة الثابتة لا يكفي لحجم المدقق المطلوب.")
    index = SearchIndex(Path(db_path))
    if not index.available:
        raise RuntimeError(f"فهرس البحث غير متاح في هذه البيئة: {index.last_error}")
    try:
        rng = random.Random(seed)
        for i, token in enumerate(distinctive):
            filler = " ".join(SEARCH_FILLER for _ in range(2))
            noise = " ".join(rng.choice(distinctive[:i] + distinctive[i + 1:]) for _ in range(1))
            text = f"{filler}المصطلح المحوري في هذا المستند هو {token} ويُعرَّف بالتفصيل. {noise}"
            chunks = [{"chunk": "1", "page": 1, "text": text},
                      {"chunk": "2", "page": 1, "text": f"خلاصة المستند: {token} أساس الفهم، {filler}"}]
            index.index_source(f"bench_{i}", chunks, content_hash=f"bench{i}")
        hits_at_k = 0
        reciprocal_ranks: list[float] = []
        latencies: list[float] = []
        for i, token in enumerate(distinctive):
            started = time.perf_counter()
            rows = index.search(f"{token} أساس الفهم", limit=limit)
            latencies.append((time.perf_counter() - started) * 1000.0)
            found = [r for r, row in enumerate(rows) if str(row.get("source_id", "")) == f"bench_{i}"]
            if found:
                hits_at_k += 1
                reciprocal_ranks.append(1.0 / (found[0] + 1))
            else:
                reciprocal_ranks.append(0.0)
        total = len(distinctive)
        return {"docs": total, "queries": total, "recall_at_5": round(hits_at_k / total, 4),
                "mrr": round(statistics.fmean(reciprocal_ranks), 4),
                "latency_ms_avg": round(statistics.fmean(latencies), 2) if latencies else None,
                "latency_ms_max": round(max(latencies), 2) if latencies else None,
                "seed": seed}
    finally:
        index.close()
