"""اختبارات luna_case_fold — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_case_fold import (
        contains_folded,
        equal_folded,
        fold_arabic,
        fold_key,
        fold_list,
        fold_text,
        starts_with_folded,
)


def test_fold_arabic_diacritics():
        assert fold_arabic("\u0645\u064f\u062d\u064e\u0645\u064e\u0651\u062f") == "\u0645\u062d\u0645\u062f"


def test_fold_arabic_alef():
        assert fold_arabic("\u0623\u062d\u0645\u062f \u0625\u0645\u0627\u0645 \u0622\u062f\u0645") == "\u0627\u062d\u0645\u062f \u0627\u0645\u0627\u0645 \u0627\u062f\u0645"


def test_fold_arabic_taa():
        assert fold_arabic("\u0645\u062f\u0631\u0633\u0629") == "\u0645\u062f\u0631\u0633\u0647"
        assert fold_arabic("\u0639\u0644\u0649") == "\u0639\u0644\u064a"


def test_fold_text_english():
        assert fold_text("HeLLo") == "hello"


def test_equal_folded():
        assert equal_folded("\u0623\u062d\u0645\u062f", "\u0627\u062d\u0645\u062f") is True
        assert equal_folded("Ahmed", "ahmed") is True
        assert equal_folded("ali", "omar") is False


def test_fold_list_dedup():
        assert fold_list(["Ahmed", "ahmed", "OMAR"]) == ["ahmed", "omar"]


def test_fold_key():
        assert fold_key("  A  B  ") == "a b"


def test_starts_with_folded():
        assert starts_with_folded("\u0623\u062d\u0645\u062f \u0639\u0644\u064a", "\u0627\u062d\u0645") is True
        assert starts_with_folded("Hello", "he") is True


def test_contains_folded():
        assert contains_folded("\u0645\u062f\u0631\u0633\u0629 \u0627\u0644\u0623\u0645\u0644", "\u0627\u0645\u0644") is True
        assert contains_folded("Hello World", "worl") is True
