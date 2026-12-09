/**
 * Low-amplitude secondary motion for a standing humanoid.
 *
 * MotionEngine already owns authored head/hand gestures. This layer adds only
 * slow hips/spine/shoulder settling and breath-weighted posture offsets so the
 * character does not look frozen between gestures. It deliberately avoids
 * arm/hand bones to prevent conflicts with the gesture catalog.
 */
export class LunaIdleMotion {
  constructor(adapter, motion = null, seed = 0x51a7) {
    this.adapter = adapter;
    this.motion = motion;
    this._lastEmphasisAt = -Infinity;
    this._lastHandEmphasisAt = -Infinity;
    this.time = 0;
    this._seed = seed >>> 0;
    this._wait = 4.5;
    this._elapsed = 0;
    this._duration = 1.8;
    this._side = 1;
    this._amplitude = 0;
    this._targetAmplitude = 0;
    this._blend = 0;
    this._disposed = false;
  }

  _random() {
    // Small deterministic xorshift generator; no external dependency.
    let x = this._seed || 0x9e3779b9;
    x ^= x << 13;
    x ^= x >>> 17;
    x ^= x << 5;
    this._seed = x >>> 0;
    return this._seed / 0xffffffff;
  }

  _resetOffsets() {
    for (const bone of ["Hips", "Spine", "Spine1", "Spine2", "LeftShoulder", "RightShoulder"]) {
      this.adapter?.setBoneOffset?.(bone, 0, 0, 0);
    }
  }

  update(dtMs, frame = {}, activeGestures = {}) {
    if (this._disposed || !this.adapter) return;
    const dt = Math.max(0, Math.min(0.08, Number(dtMs) / 1000 || 0));
    this.time += dt;

    const state = String(frame.state || "ready");
    const body = frame.body_motion || {};
    const gestureActive = Boolean(activeGestures?.head || activeGestures?.hands);
    const stateGain = {
      ready: 1.0,
      listening: 0.58,
      thinking: 0.72,
      speaking: 0.42,
      error: 0.0,
      offline: 0.0
    }[state] ?? 0.5;
    const speechPause = Math.max(0, Math.min(1, Number(body.speech_pause || 0)));
    const speechMotionGain = state === "speaking" ? 1 - 0.34 * speechPause : 1;
    const motionGain = gestureActive ? 0.18 : stateGain * speechMotionGain;
    this._blend += (motionGain - this._blend) * (1 - Math.exp(-dt * 2.4));

    this._wait -= dt;
    if (this._wait <= 0 && this._elapsed <= 0) {
      this._side *= -1;
      this._elapsed = 0.0001;
      this._duration = 1.4 + this._random() * 1.4;
      this._amplitude = 0.45 + this._random() * 0.55;
      this._targetAmplitude = (0.018 + this._random() * 0.012) * this._side;
      this._wait = 5.0 + this._random() * 8.0;
    }

    let settle = 0;
    if (this._elapsed > 0) {
      this._elapsed += dt;
      const p = Math.min(1, this._elapsed / this._duration);
      settle = Math.sin(Math.PI * p) ** 0.8;
      if (p >= 1) this._elapsed = 0;
    }

    const breath = Math.max(0, Math.min(1, Number(body.breath ?? 0.5)));
    const breathWave = (breath - 0.5) * 2;
    const sway = Number(body.shoulder_sway || 0);
    const lean = Number(body.lean || 0);
    const speechEnergy = Math.max(0, Math.min(1, Number(body.speech_energy || 0)));
    const speechEmphasis = Math.max(0, Math.min(1, Number(body.speech_emphasis || 0)));
    const speechPace = Math.max(0.65, Math.min(1.5, Number(body.speech_pace || 1)));

    // Use the provider-timed emphasis peak for occasional small gestures.
    // Head and hands are separate MotionEngine channels; existing gestures win.
    if (this.motion && state === "speaking" && speechEmphasis >= 0.68 && this.time - this._lastEmphasisAt > 1.9) {
      if (!this.motion.body.current.head) {
        void this.motion.body.play("nod");
        this._lastEmphasisAt = this.time;
      }
      if (!this.motion.body.current.hands && speechEnergy >= 0.62 && this.time - this._lastHandEmphasisAt > 4.8) {
        void this.motion.body.play("soft_emphasis");
        this._lastHandEmphasisAt = this.time;
      }
    }
    const paceScale = 0.82 + speechPace * 0.18;
    const shift = this._targetAmplitude * settle * this._amplitude * this._blend * paceScale;
    const breathOffset = breathWave * (0.006 + speechEnergy * 0.0025)
      * (1 - 0.24 * speechPause) * this._blend;
    const gestureBounce = Number(body.gesture_body_bounce || 0) * 0.08
      + speechEnergy * 0.0012 * (1 - 0.8 * speechPause)
      * Math.sin(this.time * 2.6 * speechPace) * this._blend;

    // Hips slowly transfer weight. Spine/shoulders counterbalance so the torso
    // remains upright; tiny breath movement is layered over the same base pose.
    this.adapter.setBoneOffset("Hips", lean * 0.16, shift * 0.18, shift);
    this.adapter.setBoneOffset("Spine", -lean * 0.10, -shift * 0.10, -shift * 0.34);
    this.adapter.setBoneOffset("Spine1", breathOffset + gestureBounce, 0, -shift * 0.28);
    this.adapter.setBoneOffset("Spine2", -breathOffset * 0.75, 0, sway * 0.28 - shift * 0.12);
    this.adapter.setBoneOffset("LeftShoulder", 0, -sway * 0.14, sway * 0.12);
    this.adapter.setBoneOffset("RightShoulder", 0, sway * 0.14, -sway * 0.12);
  }

  dispose() {
    if (this._disposed) return;
    this._disposed = true;
    this._resetOffsets();
    this.adapter = null;
    this.motion = null;
  }
}
