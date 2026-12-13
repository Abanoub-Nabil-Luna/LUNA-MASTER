from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "modules" / "core"
if str(CORE) not in sys.path:
    sys.path.insert(0, str(CORE))

import pytest  # noqa: E402

from luna_avatar_identity import (  # noqa: E402
    IDENTITY_SLOTS,
    AvatarIdentityManager,
    validate_manifest,
)


def sample_manifest() -> dict:
    """Minimal valid manifest: baseline look only, final assets still pending."""
    return {
        "version": 1,
        "slots": {
            "model": [
                {
                    "id": "rocketbox-baseline",
                    "label_ar": "الأساس التقني (Rocketbox)",
                    "source": "Microsoft Rocketbox (licensed copy)",
                    "license": "Microsoft Rocketbox License",
                    "asset_path": "modules/avatar3d/assets/LUNA.glb",
                },
                {
                    "id": "luna-final",
                    "label_ar": "الهوية النهائية (بانتظار الأصول)",
                    "source": "TBD",
                    "license": "TBD",
                    "asset_path": None,
                    "shapekeys": ["ARKit.MouthSmileLeft"],
                    "bones": ["HairRoot"],
                },
            ],
            "hair": [
                {
                    "id": "baseline-hair",
                    "label_ar": "شعر الأساس",
                    "source": "bundled with baseline model",
                    "license": "same as model",
                }
            ],
            "outfit": [
                {
                    "id": "baseline-outfit",
                    "label_ar": "ملابس الأساس",
                    "source": "bundled with baseline model",
                    "license": "same as model",
                }
            ],
            "accessory": [
                {
                    "id": "none",
                    "label_ar": "بدون إكسسوار",
                    "source": "n/a",
                    "license": "n/a",
                }
            ],
        },
    }


def test_slots_contract_covers_full_customization_surface():
    assert IDENTITY_SLOTS == ("model", "hair", "outfit", "accessory")


def test_valid_manifest_produces_no_errors():
    assert validate_manifest(sample_manifest()) == []


def test_validate_rejects_variants_without_provenance():
    manifest = sample_manifest()
    manifest["slots"]["outfit"][0].pop("license")
    errors = validate_manifest(manifest)
    assert any("provenance" in error for error in errors)


def test_validate_requires_every_slot_and_flags_duplicates():
    manifest = sample_manifest()
    manifest["slots"]["accessory"] = []
    errors = validate_manifest(manifest)
    assert any("'accessory'" in error for error in errors)

    manifest = sample_manifest()
    manifest["slots"]["hair"].append(dict(manifest["slots"]["hair"][0]))
    errors = validate_manifest(manifest)
    assert any("duplicate" in error for error in errors)

    assert validate_manifest({"version": 1}) != []
    assert validate_manifest(None) != []


def test_manager_rejects_invalid_manifest():
    with pytest.raises(ValueError):
        AvatarIdentityManager({"version": 1})


def test_default_look_is_first_variant_of_every_slot():
    manager = AvatarIdentityManager(sample_manifest())
    look = manager.active_look()
    assert look == {
        "model": "rocketbox-baseline",
        "hair": "baseline-hair",
        "outfit": "baseline-outfit",
        "accessory": "none",
    }


def test_set_variant_switches_atomically_and_reverts():
    manager = AvatarIdentityManager(sample_manifest())
    look = manager.set_variant("model", "luna-final")
    assert look["model"] == "luna-final"
    assert manager.variant("model", "luna-final").provenance()["license"] == "TBD"

    restored = manager.revert()
    assert restored is not None and restored["model"] == "rocketbox-baseline"
    assert manager.revert() is None  # nothing left to undo


def test_unknown_variant_or_slot_changes_nothing():
    manager = AvatarIdentityManager(sample_manifest())
    with pytest.raises(KeyError):
        manager.set_variant("model", "cyber-wig")
    with pytest.raises(KeyError):
        manager.set_variant("vehicle", "luna-final")
    assert manager.active_look()["model"] == "rocketbox-baseline"


def test_missing_rig_requirements_reports_unavailable_hints():
    manager = AvatarIdentityManager(sample_manifest())
    manager.set_variant("model", "luna-final")
    missing = manager.missing_rig_requirements(
        available_shapekeys=[], available_bones=[]
    )
    assert any("ARKit.MouthSmileLeft" in entry for entry in missing)
    assert any("HairRoot" in entry for entry in missing)
    assert manager.missing_rig_requirements(
        available_shapekeys=["ARKit.MouthSmileLeft"], available_bones=["HairRoot"]
    ) == []


def test_save_and_load_round_trip(tmp_path):
    path = tmp_path / "identity.json"
    manager = AvatarIdentityManager(sample_manifest(), persist_path=path)
    manager.set_variant("model", "luna-final")
    assert manager.save() is True

    second = AvatarIdentityManager(sample_manifest(), persist_path=path)
    assert second.load() is True
    assert second.active_look()["model"] == "luna-final"
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["version"] == 1


def test_load_ignores_foreign_or_corrupt_files(tmp_path):
    path = tmp_path / "identity.json"
    path.write_text("{ broken", encoding="utf-8")
    manager = AvatarIdentityManager(sample_manifest(), persist_path=path)
    assert manager.load() is False
    assert manager.active_look()["model"] == "rocketbox-baseline"

    path.write_text(json.dumps({"version": 99, "active": {"model": "luna-final"}}), encoding="utf-8")
    manager = AvatarIdentityManager(sample_manifest(), persist_path=path)
    assert manager.load() is False


def test_bundled_manifest_loads_through_factory():
    from luna_avatar_identity import load_identity_manager

    manager = load_identity_manager()
    look = manager.active_look()
    assert look["model"] == "rocketbox-baseline"
    aria = manager.variant("model", "aria-photorealistic")
    assert "UNRESOLVED" in aria.license


def test_factory_is_fail_closed_on_invalid_manifest(tmp_path):
    from luna_avatar_identity import load_identity_manager

    bad = tmp_path / "bad_manifest.json"
    bad.write_text(json.dumps({"version": 1, "slots": {}}), encoding="utf-8")
    with pytest.raises(ValueError):
        load_identity_manager(bad)


def test_persona_profile_accepts_factory_look(tmp_path):
    from luna_persona_profile import from_components, save
    from luna_avatar_identity import load_identity_manager

    manager = load_identity_manager()
    profile = from_components(active_look=manager.active_look())
    path = tmp_path / "persona.json"
    assert save(profile, path) is True
    reloaded_look = manager.active_look()
    assert profile.identity_look == reloaded_look
