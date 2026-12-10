import { describe, expect, it } from "vitest";
import {
  configureLunaNaturalMotionOwnership,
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
