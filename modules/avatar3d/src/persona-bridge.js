/**
 * Pure presentation-only adapter for the user's explicit TARS-style persona.
 * Does not infer emotions, change text, or affect permissions.
 */
export function normalizePersonaProfile(profile = {}) {
  if (!profile || typeof profile !== "object" || Array.isArray(profile)) return null;
  const normalized = {};
  for (const channel of ["expression", "head", "hands"]) {
    const value = Number(profile[channel] ?? 1);
    if (!Number.isFinite(value)) return null;
    normalized[channel] = Math.max(0.65, Math.min(1.2, value));
  }
  return normalized;
}

export function applyPersonaProfileToDecision(answers, profile) {
  if (!answers || typeof answers !== "object" || Array.isArray(answers)) return {};
  const multipliers = normalizePersonaProfile(profile);
  if (!multipliers) return { ...answers };
  const styled = {};
  for (const channel of ["expression", "head", "hands"]) {
    const cue = answers[channel];
    if (!cue || typeof cue !== "object" || Array.isArray(cue)) continue;
    styled[channel] = {
      ...cue,
      confidence: Math.max(
        0,
        Math.min(1, (Number(cue.confidence) || 0) * multipliers[channel])
      )
    };
  }
  return styled;
}
