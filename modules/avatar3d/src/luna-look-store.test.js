import { describe, expect, it } from "vitest";
import { isLunaLookSlot, validateLunaLookFile } from "./luna-look-store.js";

describe("LUNA local look profile validation", () => {
  it("allows only the daily and formal profiles", () => {
    expect(isLunaLookSlot("daily")).toBe(true);
    expect(isLunaLookSlot("formal")).toBe(true);
    expect(isLunaLookSlot("../profile")).toBe(false);
  });

  it("requires a bounded GLB file before it is stored locally", () => {
    expect(validateLunaLookFile({ name: "formal.glb", size: 1024 })).toBe(true);
    expect(() => validateLunaLookFile({ name: "face.png", size: 1024 })).toThrow();
    expect(() => validateLunaLookFile({ name: "huge.glb", size: 21 * 1024 * 1024 })).toThrow();
  });
});
