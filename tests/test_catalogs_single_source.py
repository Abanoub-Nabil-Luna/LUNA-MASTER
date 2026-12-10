# -*- coding: utf-8 -*-
"""حارس توحيد الكتالوجات: UNIFIED_226 هو المصدر الوحيد لحصر عناصر VEIO.

يفرض: تطابق أعداد الخريطة الموحدة مع الكتالوجات المشتقة، بقاء كتالوج
V5-100 الذي يقرأه المحرك، وبقاء اللقطة القديمة V5-80 في الأرشيف فقط.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAT = ROOT / 'data' / 'catalogs'


def _load(rel):
    return json.loads((CAT / rel).read_text(encoding='utf-8'))


def test_unified_map_is_self_consistent():
    unified = _load('LOKY_UNIFIED_226_MAP_AR.json')
    counts = unified.get('counts', {})
    items = unified.get('items', [])
    assert counts.get('total') == len(items)
    assert len({item.get('id') for item in items}) == len(items)


def test_unified_map_matches_derived_catalogs():
    unified = _load('LOKY_UNIFIED_226_MAP_AR.json').get('counts', {})
    manifest = _load('LOKY_ARCHITECTURE_MANIFEST_AR.json')
    status = _load('CAPABILITY_STATUS_AR.json')
    assert unified.get('catalog') == len(manifest.get('features', []))
    assert unified.get('capabilities') == len(status.get('features', []))


def test_v5_engine_catalog_unchanged():
    caps = _load('LOKY_V5_CAPABILITIES_100.json')
    assert len(caps.get('capabilities', [])) == 100


def test_old_v5_snapshot_removed_everywhere():
    # لقطة V5-80 أُزيلت بالكامل (تنظيف ef786a24) — الحارس يمنع رجوعها لأي مكان.
    assert not (CAT / 'LOKY_V5_CAPABILITIES_80.json').exists()
    assert not (CAT / 'archive' / 'LOKY_V5_CAPABILITIES_80.json').exists()


def test_no_code_reference_to_archived_snapshot():
    engine = (ROOT / 'modules' / 'core' / 'loky_v5_capabilities.py').read_text(encoding='utf-8')
    assert 'LOKY_V5_CAPABILITIES_80' not in engine
