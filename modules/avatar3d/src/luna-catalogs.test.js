import { describe, expect, it } from "vitest";
import { buildLunaFacsCatalog, LUNA_EXPRESSION_NAMES } from "./luna-expression-catalog.js";
import { buildLunaGestureCatalog, LUNA_EXTRA_GESTURES } from "./luna-gesture-catalog.js";

describe("LUNA expression and gesture extensions", () => {
  it("preserves upstream FACS recipes and adds asymmetric face poses", () => {
    const facs = buildLunaFacsCatalog();
    for (const name of ["happy", "surprise", "confused", "curious", "wink"]) {
      expect(facs.expressions[name]).toBeDefined();
    }
    for (const name of LUNA_EXPRESSION_NAMES) {
      expect(facs.expressions[name]).toBeDefined();
      expect(Object.keys(facs.expressions[name].aus || {}).length).toBeGreaterThan(0);
    }
    expect(facs.expressions.smirk_left.aus.AU12_L).toBeGreaterThan(facs.expressions.smirk_left.aus.AU12_R || 0);
    expect(facs.expressions.one_brow_left.kind).toBe("beat");
    expect(facs.expressions.one_brow_right.kind).toBe("beat");
  });

  it("keeps calibrated upstream gestures and adds conversational combinations", () => {
    const gestures = buildLunaGestureCatalog();
    for (const name of ["wave", "shrug", "facepalm", "hand_on_heart", "think"]) {
      expect(gestures.hands[name]).toBeDefined();
    }
    for (const name of LUNA_EXTRA_GESTURES) {
      expect(gestures.hands[name]).toBeDefined();
      expect(gestures.hands[name].description.length).toBeGreaterThan(10);
    }
    expect(gestures.poses.typing_rest).toBeDefined();
    expect(gestures.poses.phone_grip).toBeDefined();
  });
});
