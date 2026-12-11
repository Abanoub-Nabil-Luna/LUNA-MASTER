import { describe, expect, it, vi } from "vitest";
import { AilisPersonaAdapter } from "./ailis-persona-adapter.js";

describe("AilisPersonaAdapter", () => {
  it("normalizes VEIO task states and maps them into AILIS role states", () => {
    const adapter = new AilisPersonaAdapter();
    const result = adapter.applyPayload({
      status: "needs_approval",
      display_text: "محتاج موافقتك قبل المتابعة",
    });
    expect(result.surface.taskState).toBe("waiting_approval");
    expect(result.roleState.state).toBe("waiting_approval");
  });

  it("adds a conservative Arabic emotion hint only when the payload has none", () => {
    const adapter = new AilisPersonaAdapter();
    const result = adapter.applyPayload({ display_text: "أنا مبسوط إننا خلصنا" });
    expect(result.surface.emotion).toBe("happy");
    const explicit = adapter.applyPayload({
      display_text: "أنا مبسوط",
      personaSurface: { emotion: "sad" },
    });
    expect(explicit.surface.emotion).toBe("sad");
  });

  it("detects Arabic emotion words with Unicode-aware boundaries", () => {
    const adapter = new AilisPersonaAdapter();
    expect(adapter.applyPayload({ display_text: "أنا زعلان منك" }).surface.emotion).toBe("sad");
    expect(adapter.applyPayload({ display_text: "أنا غضبان" }).surface.emotion).toBe("angry");
    expect(adapter.applyPayload({ display_text: "أنا متفاجئ" }).surface.emotion).toBe("surprised");
  });

  it("forwards expression and scene data through renderer-neutral callbacks", () => {
    const applyExpressionMix = vi.fn();
    const applySceneMood = vi.fn();
    const adapter = new AilisPersonaAdapter({ applyExpressionMix, applySceneMood });
    const result = adapter.applyPayload({
      personaSurface: {
        emotion: "happy",
        taskState: "speaking",
        gestureIntent: "greeting",
        intensity: 0.7,
      },
      display_text: "أهلا",
    });
    expect(applyExpressionMix).toHaveBeenCalledOnce();
    expect(applySceneMood).toHaveBeenCalledOnce();
    expect(result.expressionMix).toBeTruthy();
    expect(result.sceneMood.state).toBe("speaking");
  });

  it("does not try to play a motion when there is no gesture intent", () => {
    const playMotion = vi.fn();
    const adapter = new AilisPersonaAdapter({ playMotion });
    adapter.applySurface({ emotion: "relaxed", taskState: "idle", gestureIntent: "none" });
    expect(playMotion).not.toHaveBeenCalled();
  });
});
