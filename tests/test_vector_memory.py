# -*- coding: utf-8 -*-
"""الذاكرة المتجهية: بوابة البيئة الصارمة قبل أي استيراد أو تحميل نموذج."""
import pytest

from modules.core.loky_vector_memory import VectorMemoryIndex, is_available


def test_index_requires_local_model_path(monkeypatch, tmp_path):
    monkeypatch.delenv('LOKY_VECTOR_EMBED_MODEL_PATH', raising=False)
    with pytest.raises(Exception, match='LOKY_VECTOR_EMBED_MODEL_PATH'):
        VectorMemoryIndex(str(tmp_path / 'mem.sqlite'))


def test_is_available_returns_tuple():
    ok, reason = is_available()
    assert isinstance(ok, bool)
    assert isinstance(reason, str)
    assert ok or reason
