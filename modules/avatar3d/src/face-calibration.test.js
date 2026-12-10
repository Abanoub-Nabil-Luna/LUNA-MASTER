import { describe, expect, it } from "vitest";
import { buildLunaFacsCatalog } from "./luna-expression-catalog.js";
import {
  FACE_MORPH_CHANNELS,
  applyFaceCalibrationToCatalog,
  clampFaceMorphValue,
  createDefaultFaceCalibrationProfile,
  inspectFaceCalibrationRig,
  normalizeFaceCalibrationProfile,
  validateCalibratedFacs,
} from "./face-calibration.js";

describe("LUNA face calibration", () => {
  it("covers the complete 52-channel ARKit face surface without duplicates", () => {
    expect(FACE_MORPH_CHANNELS).toHaveLength(52);
    expect(new Set(FACE_MORPH_CHANNELS.map((item) => item.name)).size).toBe(52);
  });

  it("clamps temporary channel previews to conservative per-morph limits", () => {
    expect(clampFaceMorphValue("eyeBlinkLeft", 2)).toBe(1);
    expect(clampFaceMorphValue("jawOpen", 1)).toBe(0.45);
    expect(clampFaceMorphValue("mouthPucker", 0.8)).toBe(0.2);
    expect(clampFaceMorphValue("tongueOut", -1)).toBe(0);
    expect(clampFaceMorphValue("not-a-morph", 0.5)).toBeNull();
    expect(clampFaceMorphValue("jawOpen", Number.NaN)).toBe(0);
  });

  it("normalizes profiles and ignores unknown, non-finite or out-of-range entries", () => {
    const profile = normalizeFaceCalibrationProfile({
      version: 1,
      expressionScales: {
        happy: 0.6,
        surprise: 4,
        sad: -1,
        made_up: 0.1,
        angry: "not-a-number",
      },
    }, "luna-model-a");
    expect(profile).toEqual({
      version: 1,
      modelKey: "luna-model-a",
      expressionScales: { happy: 0.6, surprise: 1, sad: 0 },
    });
    expect(normalizeFaceCalibrationProfile({ version: 99 })).toEqual(
      createDefaultFaceCalibrationProfile("luna-default")
    );
  });

  it("attenuates only the selected expression without mutating the source catalog", () => {
    const source = buildLunaFacsCatalog();
    const before = JSON.stringify(source);
    const adjusted = applyFaceCalibrationToCatalog(source, {
      version: 1,
      expressionScales: { happy: 0.5, surprise: 0.25 },
    });
    expect(adjusted.expressions.happy.aus.AU12).toBeCloseTo(source.expressions.happy.aus.AU12 * 0.5);
    expect(adjusted.expressions.sad.aus.AU15).toBe(source.expressions.sad.aus.AU15);
    expect(adjusted.expressions.surprise.envelope).toEqual(source.expressions.surprise.envelope);
    expect(JSON.stringify(source)).toBe(before);
  });

  it("keeps every adjusted expression within existing AU limits and avoid rules", () => {
    const source = buildLunaFacsCatalog();
    const allSoft = Object.fromEntries(
      Object.keys(source.expressions).map((name) => [name, name === "neutral" ? 1 : 0.7])
    );
    const adjusted = applyFaceCalibrationToCatalog(source, {
      version: 1,
      expressionScales: allSoft,
    });
    expect(validateCalibratedFacs(adjusted)).toEqual([]);
  });

  it("reports missing morph channels for a model instead of assuming they exist", () => {
    const motion = {
      face: {
        facs: {
          expressions: {
            happy: { aus: { AU12: 0.3 } },
          },
          au_map: { AU12: { mouthSmileLeft: 1, mouthSmileRight: 1 } },
        },
      },
    };
    const report = inspectFaceCalibrationRig({
      mtAvatar: { mouthSmileLeft: {}, eyeBlinkLeft: {} },
    }, motion);
    expect(report.requiredMorphCount).toBe(2);
    expect(report.missingExpressionMorphs).toEqual(["mouthSmileRight"]);
    expect(report.availableChannelCount).toBe(1);
    expect(report.missingChannels).toContain("mouthSmileRight");
  });
});
