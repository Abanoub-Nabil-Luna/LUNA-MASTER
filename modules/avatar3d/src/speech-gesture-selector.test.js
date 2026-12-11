import { describe, expect, it } from "vitest";
import { chooseSpeechGesture } from "./speech-gesture-selector.js";

describe("speech gesture selector", () => {
  it("does not animate on weak, paused or low-emphasis syllables", () => {
    expect(chooseSpeechGesture({ energy: 0.3, emphasis: 0.9 })).toBeNull();
    expect(chooseSpeechGesture({ energy: 0.8, emphasis: 0.5 })).toBeNull();
    expect(chooseSpeechGesture({ energy: 0.8, emphasis: 0.9, pause: 0.6 })).toBeNull();
  });

  it("uses head motion when speech is gentle and the screen gaze is free", () => {
    expect(chooseSpeechGesture({ energy: 0.55, emphasis: 0.8, pause: 0.1 })).toEqual({
      channel: "head",
      name: "nod_small",
      confidence: 0.86,
    });
  });

  it("keeps the head still during screen focus and uses a hand emphasis instead", () => {
    expect(chooseSpeechGesture({
      energy: 0.55, emphasis: 0.8, headMotionBlocked: true,
    })).toEqual({
      channel: "hands",
      name: "soft_emphasis",
      confidence: 0.84,
    });
  });

  it("selects expressive hand gestures based on intensity and timing", () => {
    expect(chooseSpeechGesture({ energy: 0.9, emphasis: 0.95 }).name).toBe("explain");
    expect(chooseSpeechGesture({ energy: 0.7, emphasis: 0.9, pause: 0.3 }).name).toBe("open_palms");
    expect(chooseSpeechGesture({ energy: 0.7, emphasis: 0.95, pace: 1.3 }).name).toBe("point");
  });

  it("varies gestures instead of repeating the previous one", () => {
    const result = chooseSpeechGesture({
      energy: 0.9, emphasis: 0.95, previousName: "explain",
    });
    expect(result.name).toBe("present");
  });
});
