# -*- coding: utf-8 -*-
"""اختبارات LOKY-082 — تفكيك الأوامر المركبة."""
from __future__ import annotations
import sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import loky_compound_commands as lcc  # noqa: E402


def test_feature_identity():
    assert "LOKY-082" in (lcc.__doc__ or "")


def test_splits_on_arabic_connectors():
    assert lcc.split_compound("افتح المحرر ثم شغّل الموسيقى") == ["افتح المحرر", "شغّل الموسيقى"]
    assert lcc.split_compound("افتح كروم و احسب 2+2") == ["افتح كروم", "احسب 2+2"]
    assert lcc.split_compound("سجل الملاحظة بعدين اقفل") == ["سجل الملاحظة", "اقفل"]


def test_quotes_protected():
    out = lcc.split_compound("ابحث عن 'الحرب والسلام' ثم افتحه")
    assert out == ["ابحث عن 'الحرب والسلام'", "افتحه"]


def test_no_connector_single_command():
    assert lcc.split_compound("افتح الكاميرا") == ["افتح الكاميرا"]


def test_empty_and_garbage_are_honest():
    assert lcc.split_compound("") == []
    assert lcc.split_compound("   و   ") == []
