# -*- coding: utf-8 -*-
"""تقييم جودة البحث (Eval) على أسئلة مرجعية — مقاييس Recall@5 وMRR ودقة الاستشهاد.

المجموعة المرجعية اصطناعية ثابتة (مصادر متعددة المواد بمعرفة مسبقة بالجواب
الصحيح)، والقياس على كود البحث الحقيقي (SearchIndex عبر StudySuite) — ليست
Mock: نفس مسار `search_sources` الذي يستخدمه التطبيق.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modules" / "study"))

from loky_study_suite import StudySuite  # noqa: E402

CORPUS = {
    "فيزياء": ("[صفحة 1]\nقانون نيوتن الثاني: القوة تساوي الكتلة في التسارع. "
               "وحدة القوة النيوتن. \n[صفحة 2]\nالطاقة الحركية تساوي نصف الكتلة في مربع السرعة. "
               "وحدة الطاقة الجول. \n[صفحة 3]\nقانون أوم: فرق الجهد يساوي شدة التيار في المقاومة. "
               "وحدة المقاومة الأوم."),
    "أحياء": ("[صفحة 1]\nالميتوكوندريا مصنع الطاقة في الخلية وتنتج ATP بالتنفس الخلوي. "
              "\n[صفحة 2]\nالتمثيل الضوئي يحول ضوء الشمس إلى غذاء في البلاستيدات الخضراء "
              "باستخدام ثاني أكسيد الكربون والماء. \n[صفحة 3]\nالحمض النووي DNA يحمل "
              "التعليمات الوراثية في النواة."),
    "تاريخ": ("[صفحة 1]\nثورة 23 يوليو 1952 أنهت الملكية في مصر وألغت الألقاب. "
              "\n[صفحة 2]\nفتح مصر على يد عمرو بن العاص سنة 641 ميلادية. "
              "\n[صفحة 3]\nقناة السويس وطنيت في 26 يوليو 1956."),
    "كيمياء": ("[صفحة 1]\nالجدول الدوري يرتب العناصر حسب عددها الذري. "
               "\n[صفحة 2]\nالحمض يمنح بروتون والقاعدة تستقبل بروتون حسب نظرية برونستد. "
               "\n[صفحة 3]\nتفاعل الأكسدة فقد إلكترونات والاختزال كسب إلكترونات."),
}

# (السؤال، المادة الصحيحة، الكلمة الدالة المتوقعة في أعلى النتائج)
REFERENCE_SET = [
    ("ما وحدة قياس القوة؟", "فيزياء", "النيوتن"),
    ("كيف تحسب الطاقة الحركية؟", "فيزياء", "الطاقه"),
    ("ماذا يقول قانون أوم؟", "فيزياء", "الجهد"),
    ("ما وظيفة الميتوكوندريا؟", "أحياء", "الطاقه"),
    ("كيف يحدث التمثيل الضوئي؟", "أحياء", "البلاستيدات"),
    ("أين يُحفظ الحمض النووي؟", "أحياء", "النواة"),
    ("متى وثرت قناة السويس؟", "تاريخ", "السويس"),
    ("ماذا حدث سنة 1952 في مصر؟", "تاريخ", "الملكيه"),
    ("كيف يرتب الجدول الدوري العناصر؟", "كيمياء", "الذري"),
    ("ما الفرق بين الأكسدة والاختزال؟", "كيمياء", "الاختزال"),
    ("نظرية برونستد للحمض والقاعدة", "كيمياء", "برونستد"),
    ("من فتح مصر ومتى؟", "تاريخ", "عمرو"),
]


def _build_suite(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    ids = {}
    for subject, text in CORPUS.items():
        ids[subject] = suite.import_source(subject, text, subject=subject)["id"]
    return suite, ids


def test_search_eval_recall5_mrr_and_citation_accuracy(tmp_path):
    suite, ids = _build_suite(tmp_path)
    hits_at_5 = 0
    reciprocal_rank_sum = 0.0
    top1_correct = 0
    for question, gold_subject, _ in REFERENCE_SET:
        hits = suite.search_sources(question, limit=5)
        gold_id = ids[gold_subject]
        ranks = [i + 1 for i, h in enumerate(hits) if h["source_id"] == gold_id]
        if ranks:
            hits_at_5 += 1
            reciprocal_rank_sum += 1.0 / ranks[0]
        if ranks and ranks[0] == 1:
            top1_correct += 1
    n = len(REFERENCE_SET)
    recall5 = hits_at_5 / n
    mrr = reciprocal_rank_sum / n
    citation_acc = top1_correct / n
    assert recall5 >= 0.9, f"Recall@5 = {recall5:.2f} أقل من الحد المقبول"
    assert mrr >= 0.8, f"MRR = {mrr:.2f} أقل من الحد المقبول"
    assert citation_acc >= 0.75, f"دقة الاستشهاد top-1 = {citation_acc:.2f} أقل من الحد"


def test_search_eval_tolates_typos_and_diacritics(tmp_path):
    suite, ids = _build_suite(tmp_path)
    typo_cases = [
        ("ما وظيفه الميتوكندريا؟", "أحياء"),
        ("قانون نيوتن الثانى والتسرع", "فيزياء"),
        ("الجدول الدورى وترتيب العناصر", "كيمياء"),
    ]
    for question, gold_subject in typo_cases:
        hits = suite.search_sources(question, limit=5)
        assert any(h["source_id"] == ids[gold_subject] for h in hits), \
            f"خطأ إملائي/تشكيل أفقد السؤال جوابه: {question}"


def test_search_eval_no_answer_when_corpus_empty(tmp_path):
    suite, _ = _build_suite(tmp_path)
    assert suite.search_sources("سؤال عن موضوع لا وجود له في المكتبة مثل الشعر الأندلسي") == []
