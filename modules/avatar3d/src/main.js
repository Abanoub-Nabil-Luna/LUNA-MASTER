import { TalkingHead } from "../vendor/talkinghead/modules/talkinghead.mjs";
import { MotionEngine } from "../vendor/motion-engine/src/index.js";
import { applyBehaviorEyeFrame } from "./behavior-bridge.js";
import { buildLunaFacsCatalog } from "./luna-expression-catalog.js";
import { buildLunaGestureCatalog } from "./luna-gesture-catalog.js";
import { VirtualPropController } from "./virtual-props.js";
import { createDefaultVirtualPropCalibration } from "./virtual-prop-calibration.js";
import lunaModelUrl from "../assets/LUNA.glb?url";
import "./style.css";

const shell = document.getElementById("avatar-shell");
const mount = document.getElementById("avatar-canvas");
const modelInput = document.getElementById("model-file");
const loadButton = document.getElementById("load-model");
const resetButton = document.getElementById("reset-view");
const statusNode = document.getElementById("model-status");
const stateNode = document.getElementById("state-indicator");
const moodNode = document.getElementById("mood-readout");
const noticeNode = document.getElementById("notice");
const viewButtons = [...document.querySelectorAll("[data-avatar-view]")];

let head = null;
let motion = null;
let virtualProps = null;
let webglAvailable = false;
let modelReady = false;
let modelLoading = false;
let modelLoadError = "";
let loadedFileUrl = null;
let pendingState = null;
let lastDecisionSignature = "";
let activeVisemes = new Set();
let activeBehaviorEyeMorphs = new Set();
let currentView = "upper";
let currentAvatarState = "ready";
let noticeTimer = 0;
let screenFocusUntil = 0;
let lastSpeechGestureAt = -10;

const PROP_CALIBRATION_STORAGE_KEY = "veio.luna.virtual-prop-calibration.v1";

function readSavedPropCalibration() {
  try {
    const raw = window.localStorage.getItem(PROP_CALIBRATION_STORAGE_KEY);
    return raw ? JSON.parse(raw) : createDefaultVirtualPropCalibration();
  } catch {
    // file:// WebEngine profiles may disable storage; safe defaults still work.
    return createDefaultVirtualPropCalibration();
  }
}

function persistPropCalibration(calibration) {
  try {
    window.localStorage.setItem(PROP_CALIBRATION_STORAGE_KEY, JSON.stringify(calibration));
    return true;
  } catch {
    // Calibration remains active for this renderer session even without storage.
    return false;
  }
}

function showNotice(message) {
  noticeNode.textContent = String(message || "");
  noticeNode.classList.add("visible");
  window.clearTimeout(noticeTimer);
  noticeTimer = window.setTimeout(() => noticeNode.classList.remove("visible"), 4800);
}

function setModelStatus(message) {
  statusNode.textContent = String(message || "");
}

function setStateLabel(state, emotion) {
  const labels = {
    ready: "ONLINE",
    listening: "LISTENING",
    thinking: "THINKING",
    speaking: "SPEAKING",
    error: "ATTENTION",
    offline: "OFFLINE"
  };
  stateNode.textContent = labels[state] || "ONLINE";
  moodNode.textContent = String(emotion || "NEUTRAL").toUpperCase();
}

function setView(view) {
  if (!["full", "mid", "upper", "head"].includes(view)) return;
  currentView = view;
  for (const button of viewButtons) {
    button.classList.toggle("selected", button.dataset.avatarView === view);
    button.setAttribute("aria-pressed", String(button.dataset.avatarView === view));
  }
  if (head && head.armature) head.setView(view);
}

function applyDecision(decision) {
  if (!motion || !decision || !decision.answers) return;
  const signature = decision.sequence === undefined
    ? JSON.stringify(decision.answers)
    : String(decision.sequence);
  if (signature === lastDecisionSignature) return;
  lastDecisionSignature = signature;

  const speaker = decision.speaker === "user" ? "user" : "avatar";
  // MotionEngine 2.3.2 owns FACS validation, confidence thresholds,
  // head/hand channels, gesture cooldowns and neutral relaxation.
  motion.director.apply(decision.answers, speaker);
  motion.director.scheduleRelax();
}

const OCULUS_TO_MORPH = {
  PP: "viseme_PP",
  FF: "viseme_FF",
  TH: "viseme_TH",
  DD: "viseme_DD",
  KK: "viseme_kk",
  CH: "viseme_CH",
  SS: "viseme_SS",
  NN: "viseme_nn",
  RR: "viseme_RR",
  AA: "viseme_aa",
  E: "viseme_E",
  I: "viseme_I",
  O: "viseme_O",
  U: "viseme_U"
};

const VRM_TO_MORPH = {
  aa: "viseme_aa",
  ee: "viseme_E",
  ih: "viseme_I",
  oh: "viseme_O",
  ou: "viseme_U"
};

function applyVisemes(frame) {
  if (!head || !head.armature || !frame) return;
  const target = new Map();
  for (const [name, value] of Object.entries(frame.oculus_visemes || {})) {
    const morph = OCULUS_TO_MORPH[String(name).toUpperCase()];
    if (morph) target.set(morph, Math.max(0, Math.min(1, Number(value) || 0)));
  }
  if (!target.size) {
    for (const [name, morph] of Object.entries(VRM_TO_MORPH)) {
      const value = Number(frame.vrm_expressions?.[name] || 0);
      if (value > 0.001) target.set(morph, Math.max(0, Math.min(1, value)));
    }
  }

  for (const morph of activeVisemes) {
    if (!target.has(morph)) head.setValue(morph, 0, 0);
  }
  for (const [morph, value] of target) {
    head.setValue(morph, value, 0);
  }
  activeVisemes = new Set(target.keys());
}

function applySpeechEmphasis(frame) {
  if (!motion || frame?.state !== "speaking") return false;
  const body = frame.body_motion || {};
  const energy = Math.max(0, Math.min(1, Number(body.speech_energy) || 0));
  const emphasis = Math.max(0, Math.min(1, Number(body.speech_emphasis) || 0));
  const pause = Math.max(0, Math.min(1, Number(body.speech_pause) || 0));
  const pace = Math.max(0.65, Math.min(1.5, Number(body.speech_pace) || 1));
  if (emphasis < 0.72 || energy < 0.48 || pause >= 0.45) return false;
  const now = Number(frame.time) || 0;
  const cooldown = 2.35 / Math.max(0.8, Math.min(1.3, pace));
  if (now - lastSpeechGestureAt < cooldown) return false;
  const action = energy >= 0.62
    ? { hands: { choice: "soft_emphasis", confidence: 0.92 } }
    : { head: { choice: "nod_small", confidence: 0.86 } };
  const applied = motion.director.apply(action, "avatar").some((item) => item.applied);
  if (applied) lastSpeechGestureAt = now;
  return applied;
}

function applyState(payload) {
  if (!payload || typeof payload !== "object") return;
  pendingState = payload;
  const frame = payload.frame || {};
  currentAvatarState = payload.state || frame.state || "ready";
  setStateLabel(currentAvatarState, frame.emotion);

  if (!head || !head.armature || !motion) return;
  applyDecision(payload.decision
    ? { ...payload.decision, sequence: payload.decision_id }
    : null);

  applyVisemes(frame);
  applySpeechEmphasis(frame);
  activeBehaviorEyeMorphs = applyBehaviorEyeFrame(
    head,
    frame,
    activeBehaviorEyeMorphs,
    { skipGaze: Date.now() < screenFocusUntil }
  );
}

function createMotionEngine(avatarHead) {
  const engine = new MotionEngine(avatarHead, {
    face: {
      facs: buildLunaFacsCatalog(),
      fade: 460,
      sustain: 0.76,
      speechMouth: 0.22,
      speechSmile: 0.42
    },
    body: {
      gestures: buildLunaGestureCatalog(),
      fadeIn: 620,
      fadeOut: 900,
      cutFade: 120,
      settle: 760
    },
    director: {
      minConfidence: { expression: 0.28, head: 0.42, hands: 0.50 },
      cooldown: { head: 1900, hands: 3000 },
      relaxAfter: 4200
    }
  });
  // VEIO plays audio in Qt, so expose its real state to MotionEngine's Director.
  engine.director.busy = () => currentAvatarState === "speaking";
  engine.director.talking = () => currentAvatarState === "speaking";
  return engine;
}

function initializeTalkingHead() {
  try {
    head = new TalkingHead(mount, {
      modelPixelRatio: 0.9,
      modelFPS: 24,
      cameraView: currentView,
      cameraRotateEnable: true,
      cameraPanEnable: false,
      cameraZoomEnable: true,
      dracoEnabled: false,
      avatarMute: true,
      avatarIdleEyeContact: 0.58,
      avatarIdleHeadMove: 0.32,
      avatarSpeakingEyeContact: 0.5,
      avatarSpeakingHeadMove: 0.35
    });
    webglAvailable = true;
    setModelStatus("TALKINGHEAD v1.7.0 · PREPARING LUNA");
  } catch (error) {
    console.error("TalkingHead WebGL initialization failed:", error);
    webglAvailable = false;
    setModelStatus("WEBGL UNAVAILABLE");
    showNotice("تعذر تشغيل محرك 3D على هذا الجهاز. سيظل أفاتار Qt الاحتياطي متاحًا.");
  }
}

async function loadModelUrl(nextUrl, fileName, ownsObjectUrl = false) {
  if (!head || !webglAvailable) {
    modelReady = false;
    modelLoading = false;
    modelLoadError = "WebGL is unavailable.";
    if (ownsObjectUrl) URL.revokeObjectURL(nextUrl);
    showNotice("عارض 3D غير متاح حاليًا؛ استخدم أفاتار Qt الاحتياطي.");
    return;
  }
  if (!String(fileName || "").toLowerCase().endsWith(".glb")) {
    modelReady = false;
    modelLoading = false;
    modelLoadError = "TalkingHead requires a GLB file.";
    if (ownsObjectUrl) URL.revokeObjectURL(nextUrl);
    showNotice("TalkingHead يحتاج ملف GLB كاملًا.");
    return;
  }

  const previousModelReady = modelReady;
  modelLoading = true;
  if (!previousModelReady) modelReady = false;
  modelLoadError = "";
  setModelStatus("LOADING · " + fileName.toUpperCase().slice(0, 22));
  showNotice("جارٍ تحميل الشخصية محليًا. الملف لا يُرفع إلى أي خادم.");
  if (virtualProps) {
    virtualProps.dispose();
    virtualProps = null;
  }
  if (motion) {
    motion.dispose();
    motion = null;
  }
  try {
    await head.showAvatar({
      url: nextUrl,
      body: "F",
      avatarMood: "neutral",
      lipsyncLang: "en"
    });

    if (loadedFileUrl) URL.revokeObjectURL(loadedFileUrl);
    loadedFileUrl = ownsObjectUrl ? nextUrl : null;
    lastDecisionSignature = "";
    activeVisemes.clear();
    activeBehaviorEyeMorphs = new Set();
    motion = createMotionEngine(head);
    virtualProps = new VirtualPropController(head, { calibration: readSavedPropCalibration() });
    motion.face.play("neutral");
    head.setView(currentView);
    head.makeEyeContact(700);
    modelReady = true;
    modelLoading = false;
    modelLoadError = "";
    setModelStatus("LUNA MODEL READY · " + fileName.toUpperCase().slice(0, 18));
    showNotice("تم تحميل الهيكل ثلاثي الأبعاد. تعبيرات FACS وحركات الرأس واليدين جاهزة.");
    if (pendingState) applyState(pendingState);
  } catch (error) {
    console.error("TalkingHead model load failed:", error);
    modelReady = false;
    modelLoading = false;
    modelLoadError = String(error?.message || "GLB model failed to load");
    if (ownsObjectUrl) URL.revokeObjectURL(nextUrl);
    if (head?.armature && !motion) {
      try { motion = createMotionEngine(head); } catch { motion = null; }
    }
    setModelStatus("MODEL LOAD FAILED");
    showNotice("الملف لا يطابق هيكل TalkingHead المطلوب: " + (error?.message || "GLB غير متوافق"));
  }
}

async function loadModelFile(file) {
  if (!file || !String(file.name || "").toLowerCase().endsWith(".glb")) {
    showNotice("TalkingHead يحتاج ملف GLB كاملًا.");
    return;
  }
  const nextUrl = URL.createObjectURL(file);
  return loadModelUrl(nextUrl, file.name, true);
}

function lookAtScreen(x, y, duration = 850) {
  if (!modelReady || !head || !head.armature) return false;
  const px = Number(x), py = Number(y);
  const ms = Math.max(100, Math.min(2500, Number(duration) || 850));
  if (!Number.isFinite(px) || !Number.isFinite(py)) return false;
  screenFocusUntil = Date.now() + ms;
  head.lookAt(px, py, ms);
  return true;
}

function showVirtualProp(prop, hand = "right") {
  if (!modelReady || !virtualProps) return { active: false, error: "avatar_not_ready" };
  try {
    return virtualProps.show(prop, hand);
  } catch (error) {
    showNotice("تعذر إظهار الغرض الافتراضي: " + (error?.message || "خطأ غير معروف"));
    return { active: false, error: String(error?.message || "virtual_prop_error") };
  }
}

function clearVirtualProp() {
  if (!virtualProps) return false;
  return virtualProps.clear();
}

function resetView() {
  if (!head || !head.armature) return;
  setView("upper");
  head.makeEyeContact(500);
  showNotice("تمت إعادة ضبط زاوية الشخصية.");
}

loadButton.addEventListener("click", () => modelInput.click());
modelInput.addEventListener("change", (event) => {
  const file = event.target.files?.[0];
  if (file) loadModelFile(file);
  modelInput.value = "";
});
resetButton.addEventListener("click", resetView);
for (const button of viewButtons) {
  button.addEventListener("click", () => setView(button.dataset.avatarView));
}

window.addEventListener("dragover", (event) => event.preventDefault());
window.addEventListener("drop", (event) => {
  event.preventDefault();
  const file = event.dataTransfer?.files?.[0];
  if (file) loadModelFile(file);
});

window.VEIOAvatar = {
  applyState,
  loadModelFile,
  lookAtScreen,
  resetView,
  showVirtualProp,
  clearVirtualProp,
  getVirtualPropStatus() {
    return virtualProps ? virtualProps.status : { active: false, prop: null, hand: null };
  },
  getVirtualPropCalibration() {
    return virtualProps ? virtualProps.getCalibration() : null;
  },
  setVirtualPropCalibration(calibration) {
    if (!virtualProps) return null;
    const normalized = virtualProps.setCalibration(calibration);
    persistPropCalibration(normalized);
    return normalized;
  },
  resetVirtualPropCalibration() {
    if (!virtualProps) return null;
    const normalized = virtualProps.setCalibration(createDefaultVirtualPropCalibration());
    persistPropCalibration(normalized);
    return normalized;
  },
  getStatus() {
    return {
      webgl: webglAvailable,
      loaded: modelReady,
      loading: modelLoading,
      modelError: modelLoadError,
      mode: modelReady ? "talkinghead" : "waiting-for-glb",
      talkingHeadVersion: "v1.7.0",
      motionEngineVersion: "2.3.2",
      virtualProps: virtualProps ? virtualProps.status : { active: false, prop: null, hand: null }
    };
  },
  dispose() {
    if (virtualProps) virtualProps.dispose();
    if (motion) motion.dispose();
    if (head) head.dispose();
    motion = null;
    head = null;
    if (loadedFileUrl) URL.revokeObjectURL(loadedFileUrl);
    loadedFileUrl = null;
  }
};

initializeTalkingHead();
if (webglAvailable) {
  // Vite inlines the GLB as a data URL, keeping the packaged file:// page offline.
  void loadModelUrl(lunaModelUrl, "LUNA.glb");
}

window.addEventListener("beforeunload", () => {
  window.VEIOAvatar.dispose();
});
