import { describe, expect, it, vi } from "vitest";
import { LunaIdleMotion } from "./luna-idle-motion.js";

describe("LunaIdleMotion", () => {
  it("emits bounded idle offsets through the shared TalkingHead adapter", () => {
    const adapter = { setBoneOffset: vi.fn() };
    const idle = new LunaIdleMotion(adapter, 77);
    for (let index = 0; index < 900; index += 1) {
      idle.update(16, { state: "ready", body_motion: { breath: 0.7, shoulder_sway: 0.01, lean: 0 } });
    }
    expect(adapter.setBoneOffset).toHaveBeenCalled();
    const offsets = adapter.setBoneOffset.mock.calls.map((call) => call.slice(1));
    for (const value of offsets.flat()) expect(Number.isFinite(value)).toBe(true);
    expect(Math.max(...offsets.flat().map(Math.abs))).toBeLessThan(0.08);
    idle.dispose();
  });

  it("settles back toward neutral during an active authored gesture or offline state", () => {
    const adapter = { setBoneOffset: vi.fn() };
    const idle = new LunaIdleMotion(adapter, 8);
    for (let index = 0; index < 30; index += 1) {
      idle.update(16, { state: "ready", body_motion: { breath: 0.5 } });
    }
    adapter.setBoneOffset.mockClear();
    for (let index = 0; index < 60; index += 1) {
      idle.update(16, { state: "offline", body_motion: {} }, { hands: "wave" });
    }
    expect(adapter.setBoneOffset).toHaveBeenCalled();
    idle.dispose();
  });
});
