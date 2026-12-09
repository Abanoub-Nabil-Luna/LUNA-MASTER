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
    expect(facs.expressions.skeptical_smile_right.aus.AU2_R).toBeGreaterThan(
      facs.expressions.skeptical_smile_right.aus.AU2_L || 0
    );

    // Match MotionEngine's per-avatar AU limits and its prohibited combinations.
    for (const [name, expression] of Object.entries(facs.expressions)) {
      const levels = {};
      for (const [key, weight] of Object.entries(expression.aus || {})) {
        const au = key.replace(/_[LR]$/, "");
        levels[au] = Math.max(levels[au] || 0, weight);
      }
      for (const [au, level] of Object.entries(levels)) {
        const limit = facs.au_limits?.[au];
        if (!limit) continue;
        const maximum = expression.kind === "beat" ? (limit.beatMax ?? limit.max) : limit.max;
        expect(level, name + " exceeds the calibrated " + au + " limit").toBeLessThanOrEqual(maximum);
      }
      for (const rule of facs.avoid || []) {
        const forbidden = Object.entries(rule.aus).every(([au, max]) => (levels[au] || 0) > max);
        expect(forbidden, name + " violates " + rule.note).toBe(false);
      }
    }
  });

  it("keeps calibrated upstream gestures and adds conversational combinations", () => {
    const gestures = buildLunaGestureCatalog();
    for (const name of ["wave", "shrug", "facepalm", "hand_on_heart", "think"]) {
      expect(gestures.hands[name]).toBeDefined();
    }
    for (const name of LUNA_EXTRA_GESTURES) {
      expect(gestures.hands[name]).toBeDefined();
      expect(gestures.hands[name].description.length).toBeGreaterThan(10);
      expect(gestures.hands[name].vs.gesture).toHaveLength(gestures.hands[name].dt.length);
    }
    expect(gestures.poses.typing_rest).toBeDefined();
    expect(gestures.poses.phone_grip).toBeDefined();
  });
});
