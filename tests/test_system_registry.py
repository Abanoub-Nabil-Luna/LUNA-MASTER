from loky_system_registry import SYSTEMS, get_system, list_systems, summary, status_text


def test_catalog_contains_sixty_unique_systems():
    assert len(SYSTEMS) == 60
    assert len({x["id"] for x in SYSTEMS}) == 60
    assert summary()["total"] == 60


def test_new_systems_are_registered_without_false_implementation_claims():
    for name in ("Life OS", "Social Intelligence", "Creative Intelligence", "LOKY Reality Engine"):
        item = get_system(name)
        assert item is not None
        assert item["implementation_state"] == "specification_only"
        assert item["runtime_connected"] is False
        assert item["verified"] is False


def test_arabic_lookup_and_status_are_available():
    item = get_system("نظام إدارة الحياة")
    assert item and item["id"] == "life_os"
    text = status_text("Life OS")
    assert "مواصفة مسجلة فقط" in text
    assert "لم يتم توصيل" in text


def test_summary_does_not_claim_runtime_completion():
    result = summary()
    assert result["specification_only"] == 60
    assert result["runtime_connected"] == 0
    assert result["verified"] == 0
