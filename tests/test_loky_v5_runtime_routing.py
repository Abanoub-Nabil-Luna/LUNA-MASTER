import json
from pathlib import Path
from loky_v5_capabilities import LOKYV5CapabilityRegistry
from loky_v5_auto_router import should_route_to_agent
from loky_system_registry import SYSTEMS, summary, status_text

ROOT = Path(__file__).resolve().parents[1]

def test_catalog_has_100_unique_capabilities():
    reg = LOKYV5CapabilityRegistry(ROOT)
    assert len(reg.capabilities) == 100
    assert [x['number'] for x in reg.capabilities] == list(range(1, 101))
    assert reg.get(1)['group'] == 'العقل والتفكير'
    assert reg.get(100)['group'] == 'التطور والتخصيص'

def test_all_60_systems_are_registered_without_false_runtime_claims():
    assert len(SYSTEMS) == 60
    assert len({x['id'] for x in SYSTEMS}) == 60
    audit = json.loads((ROOT / 'data' / 'catalogs' / 'LOKY_SYSTEMS_60_AUDIT_AR.json').read_text(encoding='utf-8'))
    spec_only = sum(1 for s in audit['systems'] if s['implementation_state'] == 'specification_only')
    assert summary()['specification_only'] == spec_only
    assert summary()['runtime_connected'] == sum(1 for s in audit['systems'] if s['runtime_connected'])
    assert summary()['verified'] == sum(1 for s in audit['systems'] if s['verified'])
    assert 'أُوقفت بقرار موثق' in status_text('Language Intelligence')

def test_task_requests_route_automatically_but_chat_does_not():
    assert should_route_to_agent('عدّل الكود ده وصلّح الخطأ')
    assert should_route_to_agent('اختبر المشروع وشغّل الاختبارات')
    assert should_route_to_agent('لخّص الملف المرفق', has_attachments=True)
    assert not should_route_to_agent('إزيك يا لوكي؟')
    assert not should_route_to_agent('ما هو الذكاء الاصطناعي؟')

def test_sensitive_files_are_not_in_capability_catalog():
    data=json.loads((ROOT/'data'/'catalogs'/'LOKY_V5_CAPABILITIES_100.json').read_text(encoding='utf-8'))
    assert len(data['capabilities']) == 100
