from __future__ import annotations

import re
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core"))

from luna_avatar_interaction_contract import (
    TALKINGHEAD_GESTURES, VRM_GESTURE_REACTIONS, gestures_for_renderer,
)


def test_talkinghead_gesture_contract_matches_the_javascript_bridge_catalog():
    bridge = (ROOT / "modules" / "avatar3d" / "src" / "human-motion-bridge.js").read_text(encoding="utf-8")
    start = bridge.index("const FRAME_GESTURES = Object.freeze({")
    end = bridge.index("});", start)
    names = re.findall(r"^  ([a-z_]+):", bridge[start:end], flags=re.MULTILINE)
    assert set(names) == set(TALKINGHEAD_GESTURES)
    assert len(names) == len(TALKINGHEAD_GESTURES)


def test_talkinghead_only_advertises_gestures_with_a_real_motionengine_mapping():
    names = gestures_for_renderer("talkinghead", ("jump", "dance"))
    assert names == TALKINGHEAD_GESTURES
    assert "jump" not in names
    assert "dance" not in names
    assert "hand_raise" in names
    assert "wait" in names


def test_qt_fallback_keeps_its_native_gesture_catalog():
    qt = ("wave", "nod", "jump", "dance")
    assert gestures_for_renderer("qt", qt) == qt


def test_vrm_exposes_only_existing_context_reaction_clips():
    assert gestures_for_renderer("vrm", ("jump", "dance")) == tuple(VRM_GESTURE_REACTIONS)
    assert VRM_GESTURE_REACTIONS == {
        "wave": "greeting",
        "nod": "acknowledge",
        "think": "thinking",
        "tilt": "curious",
    }
    vrm_viewer = (ROOT / "tools" / "luna-vrm-viewer" / "src" / "main.js").read_text(encoding="utf-8")
    assert 'reaction === "greeting"' in vrm_viewer
    for reaction in ("acknowledge", "thinking", "curious"):
        assert reaction in vrm_viewer


def test_loading_and_unknown_renderers_do_not_claim_manual_gesture_support():
    assert gestures_for_renderer("loading", ("wave", "nod")) == ()
    assert gestures_for_renderer("unknown", ("wave",)) == ()
