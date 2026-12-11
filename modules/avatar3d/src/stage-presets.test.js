import { describe, expect, it } from "vitest";
import { AVATAR_STAGE_PRESETS, getAvatarStagePreset, normalizeAvatarStage } from "./stage-presets.js";

describe("avatar stage presets", () => {
  it("provides lightweight local visual presets", () => {
    expect(Object.keys(AVATAR_STAGE_PRESETS)).toEqual(["frost", "studio", "warm", "transparent"]);
  });

  it("normalizes unknown and missing values to the existing Frost look", () => {
    expect(normalizeAvatarStage("unknown")).toBe("frost");
    expect(normalizeAvatarStage("")).toBe("frost");
    expect(normalizeAvatarStage(null)).toBe("frost");
  });

  it("returns a stable preset descriptor", () => {
    expect(getAvatarStagePreset("WARM")).toEqual({ id: "warm", label: "دافئ" });
  });
});
