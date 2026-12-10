import { describe, expect, it } from "vitest";
import {
  configureLunaNaturalMotionOwnership,
  clearLunaScreenFocus,
  LUNA_OWNED_TALKINGHEAD_ANIMATIONS
} from "./natural-motion-ownership.js";

describe("configureLunaNaturalMotionOwnership", () => {
  it("removes duplicate blink, gaze, breathing and head tracks from every mood", () => {
    const head = {
      animMoods: {
        neutral: {
          baseline: {
            eyeBlinkLeft: 0.7,
            eyeBlinkRight: 0.7,
            eyesLookDown: 0.1,
            eyeSquintLeft: 0.2
          },
          anims: [
            { name: "breathing" },
            { name: "pose" },
            { name: "head" },
            { name: "eyes" },
            { name: "blink" },
            { name: "mouth" },
            { name: "misc" }
          ]
        },
        happy: {
          baseline: { eyeBlinkLeft: 0.3, mouthSmile: 0.5 },
          anims: [
            { name: "breathing" },
            { name: "pose" },
            { name: "eyes" },
            { name: "blink" }
          ]
        }
      },
      animQueue: [
        { template: { name: "blink" } },
        { template: { name: "breathing" } },
        { template: { name: "lookat" } }
      ]
    };

    const result = configureLunaNaturalMotionOwnership(head);

    expect(result.ok).toBe(true);
    expect(result.removedByMood).toEqual({ neutral: 4, happy: 3 });
    expect(result.removedQueued).toBe(2);
    expect(head.animMoods.neutral.anims.map((item) => item.name))
      .toEqual(["pose", "mouth", "misc"]);
    expect(head.animMoods.happy.anims.map((item) => item.name))
      .toEqual(["pose"]);
    expect(head.animMoods.neutral.baseline).toEqual({ eyeSquintLeft: 0.2 });
    expect(head.animMoods.happy.baseline).toEqual({ mouthSmile: 0.5 });
    expect(head.animQueue.map((item) => item.template.name)).toEqual(["lookat"]);
    expect(LUNA_OWNED_TALKINGHEAD_ANIMATIONS).toEqual([
      "breathing", "head", "eyes", "blink"
    ]);
  });

  it("cancels a queued screen lookAt and releases only its gaze channels", () => {
    const setValue = vi.fn();
    const head = {
      armature: {},
      mtAvatar: {
        bodyRotateX: { value: 0, system: 0.2 },
        bodyRotateY: { value: 0, system: 0.3 },
        eyesRotateX: { value: 0, system: 0.1 },
        eyesRotateY: { value: 0, system: 0.1 },
        chestInhale: { value: 0.5, system: 0.5 }
      },
      setValue,
      animQueue: [
        { template: { name: "lookat" } },
        { template: { name: "blink" } },
        { template: { name: "pose" } }
      ]
    };

    const result = clearLunaScreenFocus(head);

    expect(result).toEqual({ ok: true, removed: 1 });
    expect(head.animQueue.map((item) => item.template.name)).toEqual(["blink", "pose"]);
    expect(setValue.mock.calls).toEqual([
      ["bodyRotateX", null, 0],
      ["bodyRotateY", null, 0],
      ["eyesRotateX", null, 0],
      ["eyesRotateY", null, 0]
    ]);
    expect(setValue).not.toHaveBeenCalledWith("chestInhale", null, 0);
  });

  it("fails safely when the pinned TalkingHead mood contract is unavailable", () => {
    expect(configureLunaNaturalMotionOwnership(null)).toMatchObject({
      ok: false,
      reason: "talkinghead_moods_unavailable"
    });
    expect(configureLunaNaturalMotionOwnership({ animMoods: null })).toMatchObject({
      ok: false,
      reason: "talkinghead_moods_unavailable"
    });
  });
});
