/**
 * Forward VEIO's renderer-neutral eye behavior into TalkingHead.
 *
 * MotionEngine owns facial expressions and gestures. These channels are kept
 * separate because VEIO's behavior simulation supplies independent blink and
 * saccade timing that the upstream expression catalog does not schedule.
 */
export const ARKIT_EYE_CHANNELS = Object.freeze([
  "eyeBlinkLeft",
  "eyeBlinkRight",
  "eyeLookInLeft",
  "eyeLookOutLeft",
  "eyeLookUpLeft",
  "eyeLookDownLeft",
  "eyeLookInRight",
  "eyeLookOutRight",
  "eyeLookUpRight",
  "eyeLookDownRight"
]);

/**
 * Apply one VEIO behavior frame to TalkingHead's ARKit eye morph targets.
 *
 * @param {object|null} head TalkingHead instance after showAvatar().
 * @param {object|null} frame Renderer-neutral frame from LunaAvatarBehaviorEngine.
 * @param {Set<string>} previouslyActive Channels written in the previous frame.
 * @param {{skipGaze?: boolean}} [options] Temporarily leave eye direction to TalkingHead lookAt().
 * @returns {Set<string>} Channels active in this frame.
 */
export function applyBehaviorEyeFrame(head, frame, previouslyActive = new Set(), options = {}) {
  if (!head?.armature || !frame || typeof frame !== "object") {
    return previouslyActive;
  }

  const source = frame.arkit_blendshapes;
  const targets = source && typeof source === "object" ? source : {};
  const active = new Set();

  const skipGaze = options?.skipGaze === true;
  for (const morph of ARKIT_EYE_CHANNELS) {
    if (skipGaze && morph.startsWith("eyeLook")) {
      // Release any gaze morph written before the explicit screen focus, then
      // leave eye direction exclusively to TalkingHead.lookAt() until it ends.
      if (previouslyActive.has(morph)) head.setValue(morph, 0, 0);
      continue;
    }
    const parsed = Number(targets[morph] ?? 0);
    const value = Number.isFinite(parsed) ? Math.max(0, Math.min(1, parsed)) : 0;

    if (value > 0.001) active.add(morph);
    if (previouslyActive.has(morph) || value > 0.001) {
      // TalkingHead safely ignores morph targets not present on the selected GLB.
      head.setValue(morph, value, 0);
    }
  }

  return active;
}
