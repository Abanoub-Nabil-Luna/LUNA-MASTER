# -*- coding: utf-8 -*-
"""اختبار الخصوصية المحلية الآلي (المواصفة قسم 13.15: اختبار الخصوصية على جميع مسارات الدراسة).

تدقيق دائم يقيس بالكود نفسه: مكونات الدراسة التعليمية كلها بلا أي بدائية شبكة —
الاتصال الوحيد في ملفين مستدعيين بأمر المستخدم صراحةً (توليد الصور، قناة المزامنة
بين جهازين مربوطين). أي ملف جديد في مسار الدراسة يضيف شبكة بصمت → الاختبار يفشل.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

STUDY_DIR = Path(__file__).resolve().parents[1] / "modules" / "study"

NETWORK_PATTERNS = (
    r"\bimport\s+socket\b", r"\bfrom\s+socket\b",
    r"\bimport\s+requests\b", r"\bfrom\s+requests\b",
    r"\bimport\s+urllib\.request\b", r"\bfrom\s+urllib\.request\b",
    r"\bimport\s+http\.client\b", r"\bfrom\s+http\.client\b",
    r"\burllib\.request\.urlopen\b",
)

# الملفان المستدعيان بأمر المستخدم صراحةً فقط:
# - loky_media_study_tools: توليد صور بأمر صريح («ارسم ...»)
# - study_sync_link: مزامنة بنداء صريح بين جهازين مربوطين بصلاحية
EXPLICIT_USER_ACTION_FILES = {"loky_media_study_tools.py", "study_sync_link.py"}


def _module_files():
    return sorted(p for p in STUDY_DIR.glob("*.py") if p.name != "__init__.py")


def test_learning_engines_have_zero_network_primitives():
    offenders = []
    for path in _module_files():
        if path.name in EXPLICIT_USER_ACTION_FILES:
            continue
        source = path.read_text(encoding="utf-8")
        for pattern in NETWORK_PATTERNS:
            if re.search(pattern, source):
                offenders.append((path.name, pattern))
    assert not offenders, f"محركات الدراسة بلا أي اتصال شبكة — اتصال جديد في: {offenders}"


def test_network_usage_is_limited_to_documented_user_invoked_files():
    found = {path.name for path in _module_files()
             if any(re.search(p, path.read_text(encoding="utf-8")) for p in NETWORK_PATTERNS)}
    unexpected = found - EXPLICIT_USER_ACTION_FILES
    assert not unexpected, f"شبكة خارج الملفين الموثقين: {unexpected}"
    assert EXPLICIT_USER_ACTION_FILES == found, \
        f"الملفات الموثقة تغيرت — حدّث قائمة الاختبار: {found}"


def test_image_generation_and_sync_are_opt_in_not_automatic():
    tools = (STUDY_DIR / "loky_media_study_tools.py").read_text(encoding="utf-8")
    link = (STUDY_DIR / "study_sync_link.py").read_text(encoding="utf-8")
    assert "pollinations.ai" in tools, "توليد الصور عبر مزود موثق"
    sync_doc = link[:2000]
    assert "صريح" in sync_doc or "explicit" in sync_doc.lower() or "نداء" in sync_doc, \
        "قناة المزامنة موثقة كنداء صريح لا مزامنة تلقائية"
    for line in link.splitlines():
        if "auto" in line.lower() and "sync" in line.lower() and "def " not in line:
            raise AssertionError(f"أثر مزامنة تلقائية: {line.strip()}")


def test_engines_run_offline_with_no_model(tmp_path):
    """الوظائف التعليمية الأساسية تعمل بلا نموذج وبلا شبكة (llm=None) — محليًا بالكامل."""
    sys.path.insert(0, str(STUDY_DIR))
    from loky_study_suite import StudySuite  # noqa: E402

    suite = StudySuite(tmp_path, llm=None)
    src = suite.import_source("أحياء", "الخلية هي وحدة البناء الأساسية. النواة تحفظ المادة الوراثية. "
                                 "الميتوكوندريا مسؤولة عن التنفس الخلوي وإنتاج الطاقة. الغشاء ينظم المرور. " * 4, subject="أحياء")
    assert suite.generate_quiz(src["id"], count=3)["questions"]
    assert suite.generate_flashcards(src["id"], count=3)
    assert suite.summarize(src["id"], style="مذاكرة")
    assert suite.search_sources("النواة")
    assert suite.create_unified_snapshot()["rows"] > 0
