import { describe, expect, it } from "vitest";
import {
  normalizePersonaProfile,
  applyPersonaProfileToDecision
} from "./persona-bridge.js";

describe("persona presentation adapter", () => {
  it("clamps every explicit visual multiplier to its safe range", () => {
    expect(normalizePersonaProfile({
      expression: 4,
      head: 0,
      hands: 1.1
    })).toEqual({
      expression: 1.2,
      head: 0.65,
      hands: 1.1
    });
  });

  it("scales only confidence and preserves the actual selected reaction", () => {
    const answers = {
      expression: { choice: "happy", confidence: 0.7 },
      head: { choice: "nod_small", confidence: 0.8 },
      hands: { choice: "soft_emphasis", confidence: 0.5 }
    };
    const styled = applyPersonaProfileToDecision(answers, {
      expression: 1.2,
      head: 0.9,
      hands: 0.8
    });
    expect(styled.expression.choice).toBe("happy");
    expect(styled.expression.confidence).toBeCloseTo(0.84);
    expect(styled.head.choice).toBe("nod_small");
    expect(styled.head.confidence).toBeCloseTo(0.72);
    expect(styled.hands.choice).toBe("soft_emphasis");
    expect(styled.hands.confidence).toBeCloseTo(0.4);
    expect(answers.expression.confidence).toBe(0.7);
  });

  it("does not create missing emotion or gesture channels", () => {
    expect(applyPersonaProfileToDecision(
      { expression: { choice: "neutral", confidence: 0.2 } },
      { expression: 1.1, head: 1, hands: 1 }
    )).toEqual({
      expression: { choice: "neutral", confidence: 0.22 }
    });
  });

  it("fails closed to original cues when the profile is invalid", () => {
    const answers = { head: { choice: "tilt", confidence: 0.5 } };
    expect(applyPersonaProfileToDecision(answers, { expression: NaN, head: 1, hands: 1 }))
      .toEqual(answers);
    expect(normalizePersonaProfile(null)).toBe(null);
  });

  it("rejects malformed answer payloads without inventing cues", () => {
    expect(applyPersonaProfileToDecision(null, { expression: 1, head: 1, hands: 1 }))
      .toEqual({});
    expect(applyPersonaProfileToDecision([], { expression: 1, head: 1, hands: 1 }))
      .toEqual({});
  });
});
