# -*- coding: utf-8 -*-
"""طبقة ربط المظهر luna_avatar_look: حفظ ذري fail-closed وربط صادق بالمرشح المحلي."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "modules" / "core"
if str(CORE) not in sys.path:
    sys.path.insert(0, str(CORE))

from luna_avatar_look import (  # noqa: E402
    apply_persona_look,
    aria_candidate_path,
    persona_look,
    persona_profile_path,
)
from luna_persona_profile import from_components, save as save_profile  # noqa: E402


def test_absent_persona_profile_gets_a_default_profile_with_the_look(tmp_path):
    assert persona_look(tmp_path) == {}
    assert apply_persona_look(tmp_path, {"model": "aria-photorealistic"}) is True
    look = persona_look(tmp_path)
    assert look["model"] == "aria-photorealistic"


def test_applying_a_look_preserves_name_voice_and_memory_grants(tmp_path):
    profile = from_components(
        name="لونا",
        voice_speaker="Yasmin",
        persona_state={"humor": 70},
        memory_grants=("preferences", "corrections"),
        retention={"preferences": "until_deleted"},
    )
    path = persona_profile_path(tmp_path)
    assert save_profile(profile, path) is True
    assert apply_persona_look(tmp_path, {"model": "rocketbox-baseline"}) is True
    raw = json.loads(path.read_text(encoding="utf-8"))
    assert raw["name"] == "لونا"
    assert raw["voice_speaker"] == "Yasmin"
    assert raw["persona_sliders"]["humor"] == 70
    assert raw["memory_grants"] == ["corrections", "preferences"]
    assert raw["identity_look"] == {"model": "rocketbox-baseline"}
    assert raw["retention"]["preferences"] == "until_deleted"


def test_corrupt_persona_profile_is_never_overwritten(tmp_path):
    path = persona_profile_path(tmp_path)
    path.parent.mkdir(parents=True)
    path.write_text("{ broken json", encoding="utf-8")
    before = path.read_bytes()
    assert apply_persona_look(tmp_path, {"model": "rocketbox-baseline"}) is False
    assert path.read_bytes() == before
    assert persona_look(tmp_path) == {}


def test_local_aria_candidate_path_only_when_prepared(tmp_path):
    assert aria_candidate_path(tmp_path) is None
    candidate = tmp_path / "modules" / "avatar3d" / "assets"
    candidate.mkdir(parents=True)
    (candidate / "LUNA_ARIA_CANDIDATE.glb").write_bytes(b"glTF")
    assert aria_candidate_path(tmp_path) == candidate / "LUNA_ARIA_CANDIDATE.glb"
