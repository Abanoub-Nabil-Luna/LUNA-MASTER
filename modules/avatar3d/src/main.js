import { TalkingHead } from "../vendor/talkinghead/modules/talkinghead.mjs";
import { MotionEngine } from "../vendor/motion-engine/src/index.js";
import { applyBehaviorEyeFrame } from "./behavior-bridge.js";
import { buildLunaFacsCatalog } from "./luna-expression-catalog.js";
import { buildLunaGestureCatalog } from "./luna-gesture-catalog.js";
import { LunaIdleMotion } from "./luna-idle-motion.js";
import { LunaSceneProps } from "./luna-scene-props.js";
import {
  getActiveLunaLookSlot,
  getLunaLook,
  isLunaLookSlot,
  saveLunaLook,
  setActiveLunaLookSlot,
  validateLunaLookFile
} from "./luna-look-store.js";
import lunaModelUrl from "../assets/LUNA.glb?url";
import "./style.css";

const shell = document.getElementById("avatar-shell");
const mount = document.getElementById("avatar-canvas");
const modelInput = document.getElementById("model-file");
const loadButton = document.getElementById("load-model");
const resetButton = document.getElementById("reset-view");
const lookSlotNode = document.getElementById("look-slot");
const saveLookButton = document.getElementById("save-look");
const scenePropNode = document.getElementById("scene-prop");
const setScenePropButton = document.getElementById("set-scene-prop");
const statusNode = document.getElementById("model-status");
const stateNode = document.getElementById("state-indicator");
const moodNode = document.getElementById("mood-readout");
const noticeNode = document.getElementById("notice");
const viewButtons = [...document.querySelectorAll("[data-avatar-view]")];

let head = null;
let motion = null;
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
let sceneProps = null;
let pendingLookFile = null;
let activeLookSlot = "daily";
let latestBehaviorFrame = {};
let screenFocusUntil = 0;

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

function applyState(payload) {
  if (!payload || typeof payload !== "object") return;
  pendingState = payload;
  const frame = payload.frame || {};
  latestBehaviorFrame = frame;
  currentAvatarState = payload.state || frame.state || "ready";
  setStateLabel(currentAvatarState, frame.emotion);

  if (!head || !head.armature || !motion) return;
  applyDecision(payload.decision
    ? { ...payload.decision, sequence: payload.decision_id }
    : null);

  applyVisemes(frame);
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

  // Secondary posture movement runs after MotionEngine's authored head/hand
  // animation and touches only hips/spine/shoulders to avoid gesture conflicts.
  engine.lunaIdleMotion = new LunaIdleMotion(engine.adapter, engine);
  engine.lunaIdleCleanup = engine.adapter.onFrame((dt) => {
    engine.lunaIdleMotion.update(dt, latestBehaviorFrame, engine.body.current);
  });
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

async function loadModelUrl(nextUrl, fileName, ownsObjectUrl = false, options = {}) {
  if (!head || !webglAvailable) {
    modelReady = false;
    modelLoading = false;
    modelLoadError = "WebGL is unavailable.";
    if (ownsObjectUrl) URL.revokeObjectURL(nextUrl);
    showNotice("عارض 3D غير متاح حاليًا؛ استخدم أفاتار Qt الاحتياطي.");
    return false;
  }
  if (!String(fileName || "").toLowerCase().endsWith(".glb")) {
    modelReady = false;
    modelLoading = false;
    modelLoadError = "TalkingHead requires a GLB file.";
    if (ownsObjectUrl) URL.revokeObjectURL(nextUrl);
    showNotice("TalkingHead يحتاج ملف GLB كاملًا.");
    return false;
  }

  const previousModelReady = modelReady;
  modelLoading = true;
  if (!previousModelReady) modelReady = false;
  modelLoadError = "";
  screenFocusUntil = 0;
  setModelStatus("LOADING · " + fileName.toUpperCase().slice(0, 22));
  showNotice("جارٍ تحميل الشخصية محليًا. الملف لا يُرفع إلى أي خادم.");
  if (sceneProps) {
    sceneProps.dispose();
    sceneProps = null;
  }
  if (motion) {
    motion.lunaIdleCleanup?.();
    motion.lunaIdleMotion?.dispose();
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

    const requiredBones = ["Hips", "Head", "LeftEye", "RightEye", "LeftHand", "RightHand"];
    const missingBones = requiredBones.filter((name) => !head.armature?.getObjectByName(name));
    if (missingBones.length) {
      throw new Error("هيكل الشخصية لا يحتوي على العظام المطلوبة: " + missingBones.join(", "));
    }

    if (loadedFileUrl) URL.revokeObjectURL(loadedFileUrl);
    loadedFileUrl = ownsObjectUrl ? nextUrl : null;
    lastDecisionSignature = "";
    activeVisemes.clear();
    activeBehaviorEyeMorphs = new Set();
    latestBehaviorFrame = {};
    motion = createMotionEngine(head);
    sceneProps = new LunaSceneProps(head);
    motion.face.play("neutral");
    head.setView(currentView);
    head.makeEyeContact(700);
    modelReady = true;
    modelLoading = false;
    modelLoadError = "";
    setModelStatus("LUNA MODEL READY · " + fileName.toUpperCase().slice(0, 18));
    showNotice("تم تحميل الشخصية. تعبيرات الوجه، الإيماءات، الوقفة الطبيعية والعناصر الافتراضية جاهزة.");
    if (pendingState) applyState(pendingState);
    if (options.restoreProfileAfter) {
      void restoreSavedLookProfile();
    }
    return true;
  } catch (error) {
    console.error("TalkingHead model load failed:", error);
    modelReady = false;
    modelLoading = false;
    modelLoadError = String(error?.message || "GLB model failed to load");
    if (ownsObjectUrl) URL.revokeObjectURL(nextUrl);
    if (pendingLookFile && String(pendingLookFile.name) === String(fileName)) {
      pendingLookFile = null;
    }
    if (head?.armature && !motion) {
      try {
        motion = createMotionEngine(head);
        sceneProps = new LunaSceneProps(head);
      } catch {
        motion = null;
        sceneProps = null;
      }
    }
    setModelStatus("MODEL LOAD FAILED");
    showNotice("الملف لا يطابق هيكل TalkingHead المطلوب: " + (error?.message || "GLB غير متوافق"));
    return false;
  }
}

async function validateGlbHeader(file) {
  validateLunaLookFile(file);
  const header = await file.slice(0, 12).arrayBuffer();
  if (header.byteLength !== 12) throw new Error("ملف GLB غير مكتمل.");
  const bytes = new Uint8Array(header);
  if (bytes[0] !== 0x67 || bytes[1] !== 0x6c || bytes[2] !== 0x54 || bytes[3] !== 0x46) {
    throw new Error("ملف الشخصية ليس GLB صالحًا.");
  }
  const view = new DataView(header);
  if (view.getUint32(4, true) !== 2 || view.getUint32(8, true) !== file.size) {
    throw new Error("إصدار GLB أو طوله غير صالح.");
  }
  return true;
}

async function loadModelFile(file) {
  pendingLookFile = null;
  try {
    await validateGlbHeader(file);
  } catch (error) {
    showNotice(error.message || "ملف الشخصية غير صالح.");
    return false;
  }
  const nextUrl = URL.createObjectURL(file);
  const loaded = await loadModelUrl(nextUrl, file.name, true);
  pendingLookFile = loaded ? file : null;
  return Boolean(loaded);
}

async function loadLookProfile(slot, notify = true) {
  if (!isLunaLookSlot(slot)) return false;
  activeLookSlot = slot;
  if (lookSlotNode) lookSlotNode.value = slot;
  await setActiveLunaLookSlot(slot);
  const record = await getLunaLook(slot);
  if (!record?.blob) {
    pendingLookFile = null;
    if (notify) showNotice("لا يوجد مظهر محفوظ في هذا الاختيار بعد. حمّل شخصية ثم اضغط «حفظ المظهر».");
    return false;
  }
  const url = URL.createObjectURL(record.blob);
  const name = record.name || (slot + ".glb");
  const loaded = await loadModelUrl(url, name, true, { skipProfileRestore: true });
  if (loaded) {
    try {
      pendingLookFile = new File([record.blob], name, { type: "model/gltf-binary" });
    } catch {
      pendingLookFile = null;
    }
  }
  return Boolean(loaded);
}

async function restoreSavedLookProfile() {
  try {
    const slot = await getActiveLunaLookSlot();
    activeLookSlot = slot;
    if (lookSlotNode) lookSlotNode.value = slot;
    const record = await getLunaLook(slot);
    if (!record?.blob) {
      pendingLookFile = null;
      return false;
    }
    const url = URL.createObjectURL(record.blob);
    const name = record.name || (slot + ".glb");
    const loaded = await loadModelUrl(url, name, true, { skipProfileRestore: true });
    if (loaded) {
      try {
        pendingLookFile = new File([record.blob], name, { type: "model/gltf-binary" });
      } catch {
        pendingLookFile = null;
      }
    }
    return Boolean(loaded);
  } catch (error) {
    // IndexedDB is a convenience layer. The bundled GLB must still work when
    // a host WebEngine profile disables persistent browser storage.
    console.warn("LUNA look storage is unavailable:", error);
    return false;
  }
}

async function saveCurrentLookProfile() {
  if (!pendingLookFile) {
    showNotice("حمّل ملف GLB أولًا، ثم احفظه كمظهر يومي أو رسمي.");
    return false;
  }
  const selectedSlot = String(lookSlotNode?.value || activeLookSlot);
  if (!isLunaLookSlot(selectedSlot)) {
    showNotice("اختيار المظهر غير صالح.");
    return false;
  }
  activeLookSlot = selectedSlot;
  try {
    await saveLunaLook(selectedSlot, pendingLookFile);
    showNotice("تم حفظ المظهر " + (selectedSlot === "daily" ? "اليومي" : "الرسمي") + " محليًا على هذا الجهاز.");
    return true;
  } catch (error) {
    showNotice(error.message || "تعذر حفظ المظهر محليًا.");
    return false;
  }
}

function setSceneProp(kind) {
  if (!modelReady || !motion || !sceneProps) {
    showNotice("العناصر الافتراضية تحتاج عارض LUNA ثلاثي الأبعاد جاهزًا.");
    return false;
  }
  const selected = String(kind || "none").toLowerCase();
  if (!sceneProps.set(selected)) {
    showNotice("تعذر وضع العنصر؛ تأكد أن الشخصية تحتوي على الهيكل البشري الكامل.");
    return false;
  }
  const gesture = { mug: "hold_mug", phone: "phone_hold", keyboard: "typing" }[selected];
  if (gesture) {
    void motion.body.play(gesture);
    showNotice(selected === "mug" ? "LUNA مسكت الكوب." : selected === "phone" ? "LUNA بقت ماسكة الهاتف." : "LUNA بدأت تكتب على لوحة المفاتيح.");
  } else {
    motion.body.stop("hands");
    showNotice("تمت إزالة العنصر الافتراضي.");
  }
  return true;
}

function playGesture(name) {
  if (!modelReady || !motion) return false;
  return Boolean(motion.body.play(String(name || "")));
}

async function saveLookProfile(slot) {
  if (!isLunaLookSlot(slot)) return false;
  activeLookSlot = slot;
  if (lookSlotNode) lookSlotNode.value = slot;
  return saveCurrentLookProfile();
}

function lookAtScreen(x, y, duration = 850) {
  if (!modelReady || !head || !head.armature) return false;
  const px = Number(x), py = Number(y), ms = Math.max(100, Math.min(2500, Number(duration) || 850));
  if (!Number.isFinite(px) || !Number.isFinite(py)) return false;
  screenFocusUntil = Date.now() + ms;
  head.lookAt(px, py, ms);
  return true;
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
  if (file) void loadModelFile(file);
  modelInput.value = "";
});
saveLookButton?.addEventListener("click", () => void saveCurrentLookProfile());
lookSlotNode?.addEventListener("change", (event) => {
  const slot = String(event.target.value || "daily");
  void loadLookProfile(slot);
});
setScenePropButton?.addEventListener("click", () => {
  setSceneProp(scenePropNode?.value || "none");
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
  loadLookProfile,
  saveLookProfile,
  setProp: setSceneProp,
  playGesture,
  lookAtScreen,
  resetView,
  getStatus() {
    return {
      webgl: webglAvailable,
      loaded: modelReady,
      loading: modelLoading,
      modelError: modelLoadError,
      props: sceneProps?.kind || "none",
      activeLookSlot,
      expressionCatalog: "MotionEngine FACS + LUNA asymmetric extras",
      gestureCatalog: "MotionEngine gestures + LUNA interaction gestures",
      mode: modelReady ? "talkinghead" : "waiting-for-glb",
      talkingHeadVersion: "v1.7.0",
      motionEngineVersion: "2.3.2"
    };
  },
  dispose() {
    if (sceneProps) sceneProps.dispose();
    if (motion) {
      motion.lunaIdleCleanup?.();
      motion.lunaIdleMotion?.dispose();
      motion.dispose();
    }
    if (head) head.dispose();
    motion = null;
    head = null;
    if (loadedFileUrl) URL.revokeObjectURL(loadedFileUrl);
    loadedFileUrl = null;
  }
};

initializeTalkingHead();
if (webglAvailable) {
  // The default model is bundled in the offline page. Only after it loads do we
  // restore the user's private Daily/Formal GLB profile from local IndexedDB.
  void loadModelUrl(lunaModelUrl, "LUNA.glb", false, { restoreProfileAfter: true });
}

window.addEventListener("beforeunload", () => {
  window.VEIOAvatar.dispose();
});
