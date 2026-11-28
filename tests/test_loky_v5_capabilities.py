from pathlib import Path
from loky_v5_capabilities import LOKYV5CapabilityRegistry

def test_catalog_has_exact_100_capabilities():
    registry = LOKYV5CapabilityRegistry(Path(__file__).resolve().parents[1])
    assert len(registry.capabilities) == 100
    assert [x["number"] for x in registry.capabilities] == list(range(1, 101))

def test_read_only_catalog_commands():
    registry = LOKYV5CapabilityRegistry(Path(__file__).resolve().parents[1])
    assert "100 قدرة" in registry.handle_command("اعرض قدرات LOKY V5 الـ100")
    assert "100 قدرة" in registry.handle_command("اعرض قدرات LOKY V5 الـ80")
    assert "الإغلاق الطارئ" in registry.handle_command("حالة القدرة 80")
    assert registry.handle_command("حالة القدرة 101").startswith("رقم القدرة غير موجود")
