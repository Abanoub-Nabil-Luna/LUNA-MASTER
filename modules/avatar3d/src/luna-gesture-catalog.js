import BASE_GESTURES from "../vendor/motion-engine/src/gestures.json" with { type: "json" };

/**
 * Build on MotionEngine's calibrated humanoid poses and overlays. The base
 * gesture/pose definitions remain unmodified and traceable to the vendored MIT
 * project; VEIO adds small conversational combinations only.
 */
export function buildLunaGestureCatalog() {
  const extraPoses = {
    typing_rest: {
      "LeftShoulder.rotation": {"x": 1.48, "y": 0.14, "z": -1.52},
      "LeftArm.rotation": {"x": 0.92, "y": 0.30, "z": 0.72},
      "LeftForeArm.rotation": {"x": -0.62, "y": -0.08, "z": 1.76},
      "LeftHand.rotation": {"x": 0.52, "y": -0.18, "z": 0.08},
      "RightShoulder.rotation": {"x": 1.48, "y": -0.14, "z": 1.52},
      "RightArm.rotation": {"x": 0.92, "y": -0.30, "z": -0.72},
      "RightForeArm.rotation": {"x": -0.62, "y": 0.08, "z": -1.76},
      "RightHand.rotation": {"x": 0.52, "y": 0.18, "z": -0.08}
    },
    phone_grip: {
      "RightShoulder.rotation": {"x": 1.55, "y": -0.20, "z": 1.18},
      "RightArm.rotation": {"x": 0.88, "y": -0.24, "z": -0.58},
      "RightForeArm.rotation": {"x": -0.48, "y": 0.24, "z": -1.82},
      "RightHand.rotation": {"x": 0.48, "y": 0.20, "z": -0.24}
    }
  };

  const extraHands = {
    explain: {
      description: "A measured explanatory gesture: open the palms, then turn them slightly outward while laying out steps. Use for a real explanation, not every reply.",
      dt: [150, 700, 550, 650],
      rescale: [0, 1],
      vs: { gesture: [["palms_up", null, false, 650], ["palms_out", null, false, 520], ["palms_up", null, false, 420], null] },
      overlay: {
        bones: {
          "RightForeArm": {"freq": 2.2, "amp": [0.0, 0.035, 0.0], "phase": 0.0},
          "LeftForeArm": {"freq": 2.2, "amp": [0.0, -0.035, 0.0], "phase": 0.0}
        },
        delay: 650,
        duration: 1350
      }
    },
    present: {
      description: "Presenting a relevant item or area: extend one hand toward it, then relax into open palms. Use when directing attention to something visible.",
      dt: [180, 720, 480, 420],
      rescale: [0, 1],
      vs: { gesture: [["point_forward", null, true, 620], ["palms_out", null, false, 500], ["palms_out", null, false, 420], null] },
      overlay: {
        bones: {"RightForeArm": {"freq": 1.8, "amp": [0.04, 0.0, 0.025], "phase": 0.0}},
        delay: 620,
        duration: 1150
      }
    },
    soft_emphasis: {
      description: "A restrained one-hand emphasis beat while speaking a key point. It should be occasional and small.",
      dt: [130, 520, 420],
      rescale: [0, 1],
      vs: { gesture: [["hand_high", null, true, 480], ["palms_out", null, false, 360], null] }
    },
    phone_hold: {
      description: "Hold a phone in one hand and make a small thumb movement as if reading or replying. Only use while the phone prop is visible.",
      dt: [150, 1800, 450],
      rescale: [0, 1],
      vs: { gesture: [["phone_grip", null, false, 700], ["phone_grip", null, false, 900], null] },
      overlay: {
        bones: {"RightHand": {"freq": 3.2, "amp": [0.018, 0.012, 0.0], "phase": 0.7}},
        delay: 650,
        duration: 1500
      }
    },
    hold_mug: {
      description: "Bring one hand toward the chest to hold a small mug. Only use while the mug prop is visible.",
      dt: [180, 1900, 450],
      rescale: [0, 1],
      vs: { gesture: [["hand_on_chest", null, false, 650], ["hand_on_chest", null, false, 1000], null] }
    },
    typing: {
      description: "A short two-hand typing motion over a virtual keyboard. Only use while the keyboard prop is visible.",
      dt: [180, 1750, 400],
      rescale: [0, 1],
      vs: { gesture: [["typing_rest", null, false, 650], ["typing_rest", null, false, 900], null] },
      overlay: {
        bones: {
          "LeftHand": {"freq": 5.4, "amp": [0.03, 0.0, 0.015], "phase": 0.0},
          "RightHand": {"freq": 5.8, "amp": [0.03, 0.0, -0.015], "phase": 1.2},
          "LeftForeArm": {"freq": 5.4, "amp": [0.0, 0.015, 0.0], "phase": 0.0},
          "RightForeArm": {"freq": 5.8, "amp": [0.0, -0.015, 0.0], "phase": 1.2}
        },
        delay: 500,
        duration: 1650
      }
    }
  };

  return {
    ...BASE_GESTURES,
    head: { ...BASE_GESTURES.head },
    hands: { ...BASE_GESTURES.hands, ...extraHands },
    poses: { ...BASE_GESTURES.poses, ...extraPoses }
  };
}

export const LUNA_EXTRA_GESTURES = Object.freeze([
  "explain",
  "present",
  "soft_emphasis",
  "phone_hold",
  "hold_mug",
  "typing"
]);
