import { describe, expect, it, vi } from "vitest";
import { ARKIT_EYE_CHANNELS, applyBehaviorEyeFrame } from "./behavior-bridge.js";

describe("applyBehaviorEyeFrame", () => {
  it("forwards blink and saccade channels without touching expression or lip-sync morphs", () => {
    const setValue = vi.fn();
    const head = { armature: {}, setValue };
    const active = applyBehaviorEyeFrame(
      head,
      {
        arkit_blendshapes: {
          eyeBlinkLeft: 0.75,
          eyeBlinkRight: 0.5,
          eyeLookOutLeft: 0.2,
          mouthSmileLeft: 0.9,
          viseme_aa: 1
        }
      }
    );

    expect(ARKIT_EYE_CHANNELS).toHaveLength(10);
    expect(setValue.mock.calls).toEqual([
      ["eyeBlinkLeft", 0.75, 0],
      ["eyeBlinkRight", 0.5, 0],
      ["eyeLookOutLeft", 0.2, 0]
    ]);
    expect([...active]).toEqual(["eyeBlinkLeft", "eyeBlinkRight", "eyeLookOutLeft"]);
  });

  it("resets a previously active eye morph when the next frame omits it", () => {
    const setValue = vi.fn();
    const head = { armature: {}, setValue };
    const previous = new Set(["eyeBlinkLeft", "eyeLookInRight"]);

    const active = applyBehaviorEyeFrame(
      head,
      { arkit_blendshapes: { eyeBlinkLeft: 0.4, eyeLookOutRight: 0.3 } },
      previous
    );

    expect(setValue.mock.calls).toEqual([
      ["eyeBlinkLeft", 0.4, 0],
      ["eyeLookInRight", 0, 0],
      ["eyeLookOutRight", 0.3, 0]
    ]);
    expect([...active]).toEqual(["eyeBlinkLeft", "eyeLookOutRight"]);
  });

  it("clamps invalid values and safely ignores frames before a model is loaded", () => {
    const setValue = vi.fn();
    const head = { armature: {}, setValue };
    const active = applyBehaviorEyeFrame(
      head,
      { arkit_blendshapes: { eyeBlinkLeft: 4, eyeLookUpRight: "not-a-number" } }
    );

    expect(setValue.mock.calls).toEqual([["eyeBlinkLeft", 1, 0]]);
    const unchanged = applyBehaviorEyeFrame(null, {}, active);
    expect(unchanged).toBe(active);
  });
  it("keeps blinks active while explicit screen focus owns eye direction", () => {
    const setValue = vi.fn();
    const head = { armature: {}, setValue };
    const previous = new Set(["eyeBlinkLeft", "eyeLookInRight"]);
    const active = applyBehaviorEyeFrame(
      head,
      {
        arkit_blendshapes: {
          eyeBlinkLeft: 0.65,
          eyeBlinkRight: 0.2,
          eyeLookOutLeft: 0.85,
          eyeLookUpRight: 0.4
        }
      },
      previous,
      { skipGaze: true }
    );

    expect(setValue.mock.calls).toEqual([
      ["eyeBlinkLeft", 0.65, 0],
      ["eyeLookInRight", 0, 0],
      ["eyeBlinkRight", 0.2, 0]
    ]);
    expect([...active]).toEqual(["eyeBlinkLeft", "eyeBlinkRight"]);
  });

});
