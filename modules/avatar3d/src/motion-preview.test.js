import { describe, expect, it, vi } from "vitest";
import {
  getMotionPreviewCatalog,
  playMotionPreview,
  resetMotionPreview,
} from "./motion-preview.js";

function fakeEngine() {
  return {
    face: {
      names: ["neutral", "happy", "smirk_left"],
      facs: {
        expressions: {
          neutral: { description: "Return to neutral." },
          happy: { description: "A friendly smile." },
          smirk_left: { description: "A left-sided smirk." },
          _metadata: { description: "Must not appear in the UI." },
          hidden: { description: "" },
        },
      },
      play: vi.fn((name) => ["neutral", "happy", "smirk_left"].includes(name)),
      reset: vi.fn(),
    },
    body: {
      gestures: {
        head: {
          nod: { description: "A nod." },
          shake: { description: "A head shake." },
          private: { description: "" },
        },
        hands: {
          wave: { description: "A wave." },
          explain: { description: "An explanatory gesture." },
        },
      },
      play: vi.fn(() => Promise.resolve(true)),
      stop: vi.fn(),
    },
  };
}

describe("MotionEngine avatar preview", () => {
  it("builds preview options from the active upstream catalogs only", () => {
    const catalog = getMotionPreviewCatalog(fakeEngine());

    expect(catalog.expressions).toEqual(["happy", "neutral", "smirk_left"]);
    expect(catalog.head).toEqual(["nod", "shake"]);
    expect(catalog.hands).toEqual(["explain", "wave"]);
  });

  it("plays a validated expression and simultaneous head/hand gestures", () => {
    const engine = fakeEngine();
    const result = playMotionPreview(engine, {
      expression: "smirk_left",
      head: "nod",
      hands: "wave",
      mirror: true,
    });

    expect(result).toEqual({
      ok: true,
      applied: { expression: true, head: true, hands: true },
      errors: [],
    });
    expect(engine.face.play).toHaveBeenCalledWith("smirk_left");
    expect(engine.body.play).toHaveBeenNthCalledWith(1, "nod");
    expect(engine.body.play).toHaveBeenNthCalledWith(2, "wave", { mirror: true });
  });

  it("rejects names outside the active catalogs without invoking the engine", () => {
    const engine = fakeEngine();
    const result = playMotionPreview(engine, {
      expression: "javascript:alert(1)",
      head: "not-a-real-gesture",
      hands: "unknown",
    });

    expect(result.ok).toBe(false);
    expect(result.errors).toEqual([
      "unknown_expression",
      "unknown_head_gesture",
      "unknown_hand_gesture",
    ]);
    expect(engine.face.play).not.toHaveBeenCalled();
    expect(engine.body.play).not.toHaveBeenCalled();
  });

  it("stops both gesture channels and returns the face to neutral", () => {
    const engine = fakeEngine();

    expect(resetMotionPreview(engine)).toBe(true);
    expect(engine.body.stop).toHaveBeenCalledTimes(1);
    expect(engine.face.reset).toHaveBeenCalledTimes(1);
    expect(engine.face.play).toHaveBeenCalledWith("neutral");
  });

  it("handles a renderer that is not ready yet", () => {
    expect(getMotionPreviewCatalog(null)).toEqual({
      expressions: [],
      head: [],
      hands: [],
    });
    expect(playMotionPreview(null, { expression: "happy" })).toEqual({
      ok: false,
      reason: "avatar_not_ready",
      applied: {},
    });
    expect(resetMotionPreview(null)).toBe(false);
  });
});
