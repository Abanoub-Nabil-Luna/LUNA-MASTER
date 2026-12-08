import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { VRMLoaderPlugin, VRMUtils } from "@pixiv/three-vrm";
import { createMixerForVrm } from "./aiembodied/animations/index.ts";
import { IdleAnimationScheduler } from "./aiembodied/animations/idle-scheduler.ts";
import { JointLimits } from "./aiembodied/joint-limits.ts";
import { PoseBlend } from "./aiembodied/pose-blend.ts";

(() => {
  "use strict";

  const canvasHost = document.getElementById("avatar-canvas");
  const statusNode = document.getElementById("avatar-status");
  const loadingNode = document.getElementById("avatar-loading");

  let renderer = null;
  let scene = null;
  let camera = null;
  let currentVrm = null;
  let lookTarget = null;
  let rawHeadNode = null;
  let chestNode = null;
  let leftShoulderNode = null;
  let rightShoulderNode = null;
  let mixer = null;
  let idleScheduler = null;
  let jointLimits = null;
  let latestFrame = null;
  let activeGesture = null;
  let lastReaction = "";
  const poseBlend = new PoseBlend();
  let lastRenderTime = 0;
  let loadGeneration = 0;
  let disposed = false;
  let active = true;

  const MAX_FPS = 24;
  const FRAME_INTERVAL = 1000 / MAX_FPS;
  const clamp = (value, low = 0, high = 1) =>
    Math.max(low, Math.min(high, Number.isFinite(Number(value)) ? Number(value) : 0));

  function setStatus(message, isError = false) {
    const text = String(message || "");
    statusNode.textContent = text;
    statusNode.classList.toggle("error", Boolean(isError));
    statusNode.hidden = !message;
    // QWebEngine forwards this local title to Qt so WebGL/model failures can
    // automatically switch VEIO back to the lightweight renderer.
    document.title = "VEIO-LUNA-AVATAR:" + (isError ? "error:" : "status:") + text;
  }

  function updateLoading(progress) {
    if (!loadingNode) return;
    if (progress === null || progress === undefined) {
      loadingNode.hidden = true;
      return;
    }
    loadingNode.hidden = false;
    const percentage = clamp(progress * 100, 0, 100);
    loadingNode.textContent = percentage > 0
      ? "تحميل شخصية LUNA · " + Math.round(percentage) + "%"
      : "جارٍ تحميل شخصية LUNA…";
  }

  function initRenderer() {
    if (renderer) return true;
    try {
      renderer = new THREE.WebGLRenderer({
        alpha: true,
        antialias: false,
        depth: true,
        stencil: false,
        powerPreference: "low-power",
        preserveDrawingBuffer: false,
      });
      renderer.setPixelRatio(1);
      renderer.setClearColor(0x000000, 0);
      renderer.outputColorSpace = THREE.SRGBColorSpace;
      renderer.toneMapping = THREE.ACESFilmicToneMapping;
      renderer.toneMappingExposure = 1.08;
      renderer.shadowMap.enabled = false;
      renderer.domElement.setAttribute("aria-label", "LUNA 3D avatar");
      canvasHost.appendChild(renderer.domElement);

      scene = new THREE.Scene();
      camera = new THREE.PerspectiveCamera(30, 1, 0.01, 100);
      camera.position.set(0, 1.45, 3.6);

      const hemisphere = new THREE.HemisphereLight(0xc8efff, 0x122337, 1.15);
      scene.add(hemisphere);

      const keyLight = new THREE.DirectionalLight(0xe2f7ff, 1.7);
      keyLight.position.set(-1.8, 2.8, 3.2);
      scene.add(keyLight);

      const rimLight = new THREE.DirectionalLight(0x62cfff, 1.0);
      rimLight.position.set(2.4, 1.8, -2.0);
      scene.add(rimLight);

      lookTarget = new THREE.Object3D();
      lookTarget.position.set(0, 1.4, 3.0);
      scene.add(lookTarget);

      renderer.domElement.addEventListener("webglcontextlost", (event) => {
        event.preventDefault();
        setStatus("فقد عارض 3D اتصال الرسوميات. ارجع للأفاتار الخفيف ثم أعد المحاولة.", true);
      });
      renderer.domElement.addEventListener("webglcontextrestored", () => {
        setStatus("تم استرجاع اتصال الرسوميات.");
      });

      resize();
      window.addEventListener("resize", resize, { passive: true });
      return true;
    } catch (error) {
      setStatus("تعذر تهيئة WebGL على هذا الجهاز: " + (error?.message || error), true);
      return false;
    }
  }

  function resize() {
    if (!renderer || !camera) return;
    const width = Math.max(1, canvasHost.clientWidth);
    const height = Math.max(1, canvasHost.clientHeight);
    renderer.setSize(width, height, false);
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
  }

  function multiplyQuaternion(base, delta) {
    return base.clone().multiply(new THREE.Quaternion().setFromEuler(delta));
  }

  function quaternionValues(quaternion) {
    return [quaternion.x, quaternion.y, quaternion.z, quaternion.w];
  }

  function createGreetingWaveClip(vrm) {
    const humanoid = vrm.humanoid;
    if (!humanoid) return null;
    const upperArm = humanoid.getNormalizedBoneNode("rightUpperArm");
    const lowerArm = humanoid.getNormalizedBoneNode("rightLowerArm");
    const hand = humanoid.getNormalizedBoneNode("rightHand");
    if (!upperArm || !lowerArm) return null;

    // Adapted from AIEmbodied's VRM wave rig. VRM 0 and VRM 1 have different
    // normalized arm bases, so the raised pose is authored per spec version.
    const times = [0, 0.35, 0.7, 1.05, 1.4];
    const upperRest = upperArm.quaternion.clone();
    const lowerRest = lowerArm.quaternion.clone();
    const handRest = hand?.quaternion.clone() ?? null;
    const isVrm1 = vrm.meta?.metaVersion === "1";
    const upperRaised = isVrm1
      ? new THREE.Quaternion().setFromEuler(new THREE.Euler(0, 0, -1.1))
      : multiplyQuaternion(upperRest, new THREE.Euler(-0.9, 0.25, 0));
    const lowerRaised = isVrm1
      ? new THREE.Quaternion().setFromEuler(new THREE.Euler(0, 0, -1.2))
      : multiplyQuaternion(lowerRest, new THREE.Euler(-0.7, 0.15, 0));
    const handRaised = handRest ? multiplyQuaternion(handRest, new THREE.Euler(0, 0.4, 0)) : null;
    const upperOut = multiplyQuaternion(upperRaised, new THREE.Euler(0.2, 0, 0.3));
    const upperIn = multiplyQuaternion(upperRaised, new THREE.Euler(-0.2, 0, -0.3));
    const lowerOut = multiplyQuaternion(lowerRaised, new THREE.Euler(0.35, 0, 0.2));
    const lowerIn = multiplyQuaternion(lowerRaised, new THREE.Euler(-0.35, 0, -0.2));
    const handOut = handRaised ? multiplyQuaternion(handRaised, new THREE.Euler(0, 0.25, 0.15)) : null;
    const handIn = handRaised ? multiplyQuaternion(handRaised, new THREE.Euler(0, -0.25, -0.15)) : null;

    const tracks = [
      new THREE.QuaternionKeyframeTrack(
        upperArm.name + ".quaternion", times,
        [upperRest, upperRaised, upperOut, upperIn, upperRest].flatMap(quaternionValues),
      ),
      new THREE.QuaternionKeyframeTrack(
        lowerArm.name + ".quaternion", times,
        [lowerRest, lowerRaised, lowerOut, lowerIn, lowerRest].flatMap(quaternionValues),
      ),
    ];
    if (hand && handRest && handRaised && handOut && handIn) {
      tracks.push(new THREE.QuaternionKeyframeTrack(
        hand.name + ".quaternion", times,
        [handRest, handRaised, handOut, handIn, handRest].flatMap(quaternionValues),
      ));
    }
    return new THREE.AnimationClip("luna_greeting_wave", times[times.length - 1], tracks);
  }

  function createContextReactionClip(vrm, reaction) {
    const humanoid = vrm.humanoid;
    const leftShoulder = humanoid?.getNormalizedBoneNode("leftShoulder");
    const rightShoulder = humanoid?.getNormalizedBoneNode("rightShoulder");
    const chest = humanoid?.getNormalizedBoneNode("upperChest")
      || humanoid?.getNormalizedBoneNode("chest")
      || humanoid?.getNormalizedBoneNode("spine");

    // Head pose and facial expression remain owned by LunaAvatarBehaviorEngine.
    // This clip only adds complementary shoulder/chest body language.
    const profiles = {
      acknowledge: { chestPitch: 0.012, chestRoll: 0.0, shoulder: 0.0, hold: 0.22 },
      encourage: { chestPitch: -0.012, chestRoll: 0.0, shoulder: 0.010, hold: 0.18 },
      curious: { chestPitch: -0.014, chestRoll: -0.012, shoulder: 0.0, hold: 0.34 },
      thinking: { chestPitch: -0.022, chestRoll: 0.008, shoulder: 0.0, hold: 0.46 },
      listen: { chestPitch: 0.010, chestRoll: 0.008, shoulder: 0.0, hold: 0.24 },
      concerned: { chestPitch: 0.020, chestRoll: 0.018, shoulder: 0.022, hold: 0.38 },
      apologetic: { chestPitch: 0.025, chestRoll: -0.012, shoulder: 0.014, hold: 0.28 },
      amused: { chestPitch: -0.006, chestRoll: -0.012, shoulder: 0.012, hold: 0.3 },
      surprised: { chestPitch: -0.016, chestRoll: 0.0, shoulder: 0.0, hold: 0.12 },
    };
    const profile = profiles[reaction];
    if (!profile || (!chest && !leftShoulder && !rightShoulder)) return null;

    // Subtle variation preserves naturalness without making gestures exaggerated.
    const variation = 0.92 + Math.random() * 0.16;
    const tempo = 0.92 + Math.random() * 0.16;
    const scale = (value) => value * variation;
    const times = [0, 0.18 * tempo, (0.18 + profile.hold) * tempo,
      (0.82 + profile.hold) * tempo, (1.08 + profile.hold) * tempo];
    const makeTrack = (node, poses) => {
      if (!node) return null;
      const rest = node.quaternion.clone();
      const values = poses.map(([pitch, yaw, roll]) =>
        rest.clone().multiply(new THREE.Quaternion().setFromEuler(
          new THREE.Euler(scale(pitch), scale(yaw), scale(roll))
        ))
      ).flatMap(quaternionValues);
      return new THREE.QuaternionKeyframeTrack(node.name + ".quaternion", times, values);
    };

    const tracks = [];
    if (chest) {
      const chestTrack = makeTrack(chest, [
        [0, 0, 0],
        [profile.chestPitch, 0, profile.chestRoll],
        [profile.chestPitch * 0.82, 0, profile.chestRoll],
        [profile.chestPitch * 0.18, 0, profile.chestRoll * 0.2],
        [0, 0, 0],
      ]);
      if (chestTrack) tracks.push(chestTrack);
    }
    if (profile.shoulder > 0) {
      const leftTrack = makeTrack(leftShoulder, [
        [0, 0, 0], [0, 0, scale(profile.shoulder)], [0, 0, scale(profile.shoulder)],
        [0, 0, 0], [0, 0, 0],
      ]);
      const rightTrack = makeTrack(rightShoulder, [
        [0, 0, 0], [0, 0, scale(-profile.shoulder)], [0, 0, scale(-profile.shoulder)],
        [0, 0, 0], [0, 0, 0],
      ]);
      if (leftTrack) tracks.push(leftTrack);
      if (rightTrack) tracks.push(rightTrack);
    }

    return tracks.length
      ? new THREE.AnimationClip("luna_" + reaction, times[times.length - 1], tracks)
      : null;
  }

  function gesturePoseBones() {
    if (!currentVrm?.humanoid) return [];
    return [
      "spine", "chest", "upperChest",
      "leftShoulder", "rightShoulder", "rightUpperArm", "rightLowerArm", "rightHand",
    ].map((name) => currentVrm.humanoid.getNormalizedBoneNode(name)).filter(Boolean);
  }

  function stopActiveGesture(blendOut = true) {
    if (!activeGesture || !mixer) return;
    const previous = activeGesture;
    activeGesture = null;
    mixer.removeEventListener("finished", previous.onFinished);
    if (blendOut) poseBlend.capture(gesturePoseBones(), 0.24);
    const previousClip = previous.action.getClip();
    previous.action.stop();
    mixer.uncacheAction(previousClip, currentVrm?.scene);
  }

  function playReactionGesture(reaction) {
    if (!mixer || !idleScheduler || !currentVrm) return;
    const clip = reaction === "greeting"
      ? createGreetingWaveClip(currentVrm)
      : createContextReactionClip(currentVrm, reaction);
    if (!clip) return;

    stopActiveGesture(true);
    const action = mixer.clipAction(clip);
    const onFinished = (event) => {
      if (event.action !== action || activeGesture?.action !== action) return;
      mixer.removeEventListener("finished", onFinished);
      poseBlend.capture(gesturePoseBones(), 0.34);
      action.stop();
      mixer.uncacheAction(clip, currentVrm?.scene);
      activeGesture = null;
    };
    activeGesture = { action, onFinished };
    action.reset();
    action.enabled = true;
    action.setLoop(THREE.LoopOnce, 1);
    action.setEffectiveWeight(1);
    action.setEffectiveTimeScale(1);
    action.clampWhenFinished = true;
    action.fadeIn(0.22);
    mixer.addEventListener("finished", onFinished);
    action.play();
  }

  // Renderable-bounds and outlier handling adapted from AIEmbodied's MIT-licensed
  // vrm-avatar-helpers.ts. It avoids letting stray meshes frame the entire avatar.
  function computeRenderableBounds(root) {
    const box = new THREE.Box3();
    let hasBounds = false;
    root.updateWorldMatrix(true, true);
    root.traverse((object) => {
      if ((!object.isMesh && !object.isSkinnedMesh) || !object.visible) return;
      const geometry = object.geometry;
      if (!geometry) return;
      if (!geometry.boundingBox) geometry.computeBoundingBox();
      if (!geometry.boundingBox) return;
      const worldBox = geometry.boundingBox.clone().applyMatrix4(object.matrixWorld);
      if (!hasBounds) {
        box.copy(worldBox);
        hasBounds = true;
      } else {
        box.union(worldBox);
      }
    });
    if (!hasBounds || box.isEmpty()) return null;
    const size = box.getSize(new THREE.Vector3());
    const center = box.getCenter(new THREE.Vector3());
    return { box, size, center };
  }

  function suppressOutlierMeshes(root, maximumDimension) {
    let hidden = 0;
    const worldBox = new THREE.Box3();
    const size = new THREE.Vector3();
    root.updateWorldMatrix(true, true);
    root.traverse((object) => {
      if (!object.isMesh && !object.isSkinnedMesh) return;
      worldBox.setFromObject(object);
      if (worldBox.isEmpty()) return;
      worldBox.getSize(size);
      if (Math.max(size.x, size.y, size.z) > maximumDimension) {
        object.visible = false;
        hidden += 1;
        console.warn("LUNA avatar: hidden oversized mesh", object.name);
      }
    });
    return hidden;
  }

  function normalizeVrmScene(vrm, targetHeight = 1.6) {
    const maximumDimension = targetHeight * 6;
    const hiddenMeshes = suppressOutlierMeshes(vrm.scene, maximumDimension);
    let bounds = computeRenderableBounds(vrm.scene);
    if (!bounds || !Number.isFinite(bounds.size.y) || bounds.size.y <= 0) {
      throw new Error("نموذج LUNA لا يحتوي على جسم ثلاثي الأبعاد قابل للعرض.");
    }
    const scale = Math.max(0.1, Math.min(5.0, targetHeight / bounds.size.y));
    vrm.scene.scale.setScalar(scale);
    vrm.scene.updateWorldMatrix(true, true);
    bounds = computeRenderableBounds(vrm.scene);
    if (!bounds) throw new Error("تعذر حساب أبعاد نموذج LUNA بعد ضبط الحجم.");
    vrm.scene.position.x -= bounds.center.x;
    vrm.scene.position.y -= bounds.box.min.y;
    vrm.scene.position.z -= bounds.center.z;
    vrm.scene.updateWorldMatrix(true, true);
    vrm.scene.userData.veioAvatarHeight = targetHeight;
    return { bounds: computeRenderableBounds(vrm.scene), hiddenMeshes };
  }

  function fitModel(vrm) {
    const normalized = normalizeVrmScene(vrm, 1.6);
    const bounds = normalized.bounds;
    if (!bounds) throw new Error("تعذر تحديد أبعاد شخصية LUNA.");
    const { size, center } = bounds;
    const maximumDimension = Math.max(size.x, size.y, size.z);
    const distance = (maximumDimension * 1.28) / (2 * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)));
    camera.position.set(center.x, center.y + size.y * 0.12, center.z + distance);
    camera.near = Math.max(0.01, distance / 100);
    camera.far = Math.max(30, distance * 10);
    camera.updateProjectionMatrix();
    camera.lookAt(center);
    if (lookTarget) lookTarget.position.set(0, size.y * 0.62, size.y * 1.9);
    return normalized;
  }

  function disposeCurrentModel() {
    if (activeGesture && mixer) {
      mixer.removeEventListener("finished", activeGesture.onFinished);
      activeGesture.action.stop();
      activeGesture.releaseIdle?.();
      activeGesture = null;
    }
    idleScheduler?.dispose();
    idleScheduler = null;
    if (mixer) {
      mixer.stopAllAction();
      if (currentVrm) mixer.uncacheRoot(currentVrm.scene);
    }
    mixer = null;
    jointLimits = null;
    poseBlend.cancel();
    if (!currentVrm) return;
    scene.remove(currentVrm.scene);
    // Release geometries, materials and textures when changing the user's model.
    try { VRMUtils.deepDispose(currentVrm.scene); }
    catch (error) { console.warn("LUNA avatar resource cleanup skipped:", error); }
    currentVrm = null;
    rawHeadNode = null;
    chestNode = null;
    leftShoulderNode = null;
    rightShoulderNode = null;
    lastReaction = "";
  }

  function loadModel(url, requestedGeneration) {
    if (!initRenderer()) return false;
    const modelUrl = String(url || "");
    if (!modelUrl.startsWith("file:///")) {
      setStatus("يسمح عارض LUNA بتحميل ملفات VRM المحلية فقط.", true);
      return false;
    }
    const generation = Number.isSafeInteger(Number(requestedGeneration))
      ? Number(requestedGeneration)
      : loadGeneration + 1;
    loadGeneration = Math.max(loadGeneration + 1, generation);
    const isCurrentLoad = () => !disposed && loadGeneration === generation;
    updateLoading(0);
    setStatus("جارٍ تجهيز الشخصية…");

    const loader = new GLTFLoader();
    loader.register((parser) => new VRMLoaderPlugin(parser));
    loader.load(
      modelUrl,
      (gltf) => {
        if (!isCurrentLoad()) {
          // A newer import superseded this asynchronous load. Release its GPU
          // resources instead of leaving an unmounted model in WebGL memory.
          try { VRMUtils.deepDispose(gltf.scene); }
          catch (error) { console.warn("LUNA stale model cleanup skipped:", error); }
          return;
        }
        const vrm = gltf.userData?.vrm;
        if (!vrm) {
          try { VRMUtils.deepDispose(gltf.scene); } catch { /* best-effort cleanup */ }
          updateLoading(null);
          setStatus("الملف لا يحتوي على نموذج VRM يمكن عرضه.", true);
          return;
        }

        if (!vrm.humanoid) {
          try { VRMUtils.deepDispose(gltf.scene); } catch { /* best-effort cleanup */ }
          updateLoading(null);
          setStatus("نموذج LUNA لا يحتوي على هيكل بشري قابل للتحريك.", true);
          return;
        }

        try {
          try {
            // Official three-vrm optimization plus the legacy VRM 0.x orientation fix.
            if (vrm.meta?.metaVersion === "0") VRMUtils.rotateVRM0?.(vrm);
            VRMUtils.removeUnnecessaryVertices(gltf.scene);
            VRMUtils.combineSkeletons(gltf.scene);
            VRMUtils.combineMorphs(vrm);
          } catch (error) {
            // Keep the model usable if an optional optimization is unsupported.
            console.warn("LUNA avatar optimization skipped:", error);
          }

          disposeCurrentModel();
          currentVrm = vrm;
          currentVrm.scene.traverse((object) => {
            if (object.isMesh) object.frustumCulled = false;
          });

          rawHeadNode = currentVrm.humanoid?.getRawBoneNode("head") || null;
          chestNode =
            currentVrm.humanoid?.getNormalizedBoneNode("upperChest") ||
            currentVrm.humanoid?.getNormalizedBoneNode("chest") ||
            currentVrm.humanoid?.getNormalizedBoneNode("spine") ||
            null;
          leftShoulderNode = currentVrm.humanoid?.getNormalizedBoneNode("leftShoulder") || null;
          rightShoulderNode = currentVrm.humanoid?.getNormalizedBoneNode("rightShoulder") || null;
          if (currentVrm.lookAt) {
            currentVrm.lookAt.target = lookTarget;
            currentVrm.lookAt.autoUpdate = true;
          }

          scene.add(currentVrm.scene);
          fitModel(currentVrm);
          mixer = createMixerForVrm(currentVrm);
          idleScheduler = new IdleAnimationScheduler({
            mixer,
            vrm: currentVrm,
            config: {
              enableBreathing: true,
              // Natural, irregular head micro-movement comes from the behavior engine.
              // Avoid a fixed repeating head loop that would look robotic.
              enableMicroMovement: false,
              enableBlink: false,
              additionalClips: [],
            },
            options: {
              breathingWeight: 0.38,
              headMovementWeight: 0.18,
              blinkWeight: 0,
              blinkInterval: [3.0, 5.8],
            },
          });
          jointLimits = new JointLimits(currentVrm.humanoid, currentVrm.meta?.metaVersion === "0");
          lastReaction = "";
          updateLoading(null);
          setStatus("LUNA جاهزة");
        } catch (error) {
          // A rig can pass structural validation yet still lack usable render bounds
          // or a runtime component. Fall back cleanly and release partially created state.
          if (currentVrm === vrm) {
            disposeCurrentModel();
          } else {
            try { VRMUtils.deepDispose(gltf.scene); }
            catch (cleanupError) { console.warn("LUNA failed model cleanup skipped:", cleanupError); }
          }
          updateLoading(null);
          setStatus("تعذر تجهيز نموذج LUNA: " + (error?.message || error), true);
        }
      },
      (progress) => {
        if (!isCurrentLoad()) return;
        if (progress.total > 0) {
          updateLoading(progress.loaded / progress.total);
        }
      },
      (error) => {
        if (!isCurrentLoad()) return;
        updateLoading(null);
        setStatus("تعذر تحميل نموذج VRM: " + (error?.message || "ملف غير مدعوم"), true);
      },
    );
    return true;
  }

  let pendingHeadRotation = { pitch: 0, yaw: 0, roll: 0 };

  function clearModel() {
    // Invalidate callbacks from an in-flight loader before releasing the current rig.
    loadGeneration += 1;
    disposeCurrentModel();
    latestFrame = null;
    pendingHeadRotation = { pitch: 0, yaw: 0, roll: 0 };
    updateLoading(null);
    setStatus("تمت إزالة نموذج LUNA من الذاكرة.");
    return true;
  }

  function setFrame(frame) {
    latestFrame = frame && typeof frame === "object" ? frame : null;
  }


  function applyFrame(frame) {
    if (!currentVrm || !frame) return;

    const expressions = currentVrm.expressionManager;
    if (expressions) {
      expressions.resetValues();
      const preset = frame.vrm_expressions || {};
      const custom = frame.custom_expressions || {};
      const hasCombinedBlink = Boolean(expressions.getExpression("blink"));
      const hasVrmLookAt = Boolean(currentVrm.lookAt);
      const aliases = {
        curious: expressions.getExpression("surprised") ? "surprised" : "relaxed",
        concerned: "sad",
        focused: "relaxed",
      };
      for (const [name, value] of Object.entries(preset)) {
        // Prefer the combined VRM blink expression when present. Applying it
        // together with both side-specific expressions can close the eyelids twice.
        if (hasCombinedBlink && (name === "blinkLeft" || name === "blinkRight")) continue;
        // The VRM LookAt rig owns eye direction when present; don't also drive
        // the same eyes through lookLeft/lookRight/lookUp/lookDown expressions.
        if (hasVrmLookAt && ["lookLeft", "lookRight", "lookUp", "lookDown"].includes(name)) continue;
        const target = expressions.getExpression(name)
          ? name
          : (aliases[name] && expressions.getExpression(aliases[name]) ? aliases[name] : null);
        if (target) expressions.setValue(target, Math.max(expressions.getValue(target) || 0, clamp(value)));
      }
      for (const [name, value] of Object.entries(custom)) {
        const target = expressions.getExpression(name)
          ? name
          : (aliases[name] && expressions.getExpression(aliases[name]) ? aliases[name] : null);
        if (target) expressions.setValue(target, Math.max(expressions.getValue(target) || 0, clamp(value)));
      }

      // Preserve detailed ARKit coefficients when the imported model exposes
      // matching custom VRM expressions. Standard VRM presets remain the fallback.
      const arkit = frame.arkit_blendshapes || {};
      for (const [name, value] of Object.entries(arkit)) {
        if (hasVrmLookAt && name.startsWith("eyeLook")) continue;
        if (hasCombinedBlink && (name === "eyeBlinkLeft" || name === "eyeBlinkRight")) continue;
        if (expressions.getExpression(name)) {
          expressions.setValue(name, Math.max(expressions.getValue(name) || 0, clamp(value)));
        }
      }

      const smile = Math.max(
        clamp(arkit.mouthSmileLeft),
        clamp(arkit.mouthSmileRight),
      );
      const frown = Math.max(
        clamp(arkit.mouthFrownLeft),
        clamp(arkit.mouthFrownRight),
      );
      const jaw = clamp(arkit.jawOpen);
      if (smile > 0 && expressions.getExpression("happy")) {
        expressions.setValue("happy", Math.max(expressions.getValue("happy") || 0, smile * 0.42));
      }
      if (frown > 0 && expressions.getExpression("sad")) {
        expressions.setValue("sad", Math.max(expressions.getValue("sad") || 0, frown * 0.34));
      }
      if (jaw > 0 && expressions.getExpression("aa")) {
        expressions.setValue("aa", Math.max(expressions.getValue("aa") || 0, jaw * 0.62));
      }
    }

    const gaze = frame.look_at || {};
    const head = frame.head_rotation || {};
    if (lookTarget && currentVrm.humanoid) {
      const height = currentVrm.scene.userData.veioAvatarHeight || 1.6;
      // VRM LookAt controls the eyes/eye expressions. Head orientation is a
      // separate layer applied to the raw head bone after VRM.update().
      lookTarget.position.set(
        clamp(gaze.x, -1, 1) * height * 0.32,
        height * (0.62 - clamp(gaze.y, -1, 1) * 0.22),
        height * 1.9,
      );
    }
    pendingHeadRotation = {
      pitch: THREE.MathUtils.degToRad(clamp(head.pitch, -9, 9)),
      yaw: THREE.MathUtils.degToRad(clamp(head.yaw, -12, 12)),
      roll: THREE.MathUtils.degToRad(clamp(head.roll, -8, 8)),
    };

    const body = frame.body_motion || {};
    if (chestNode) {
      // Breathing is provided by the layered idle scheduler; only apply task-specific lean here.
      const lean = clamp(body.lean, -0.15, 0.15) * 0.12;
      chestNode.quaternion.multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(lean, 0, 0, "XYZ")));
    }
    const shoulderSway = clamp(body.shoulder_sway, -0.025, 0.025);
    const shoulderRotation = (value) => new THREE.Quaternion().setFromEuler(
      new THREE.Euler(0, 0, value, "XYZ")
    );
    if (leftShoulderNode) leftShoulderNode.quaternion.multiply(shoulderRotation(shoulderSway));
    if (rightShoulderNode) rightShoulderNode.quaternion.multiply(shoulderRotation(-shoulderSway));

    const reaction = String(frame.reaction || "");
    if (reaction && reaction !== lastReaction) playReactionGesture(reaction);
    lastReaction = reaction;
  }

  function animate(now) {
    if (disposed || !active) return;
    requestAnimationFrame(animate);
    if (now - lastRenderTime < FRAME_INTERVAL) return;

    const delta = lastRenderTime > 0
      ? Math.min(0.05, (now - lastRenderTime) / 1000)
      : 1 / MAX_FPS;
    lastRenderTime = now;

    if (currentVrm) {
      jointLimits?.restore();
      mixer?.update(delta);
      idleScheduler?.update(delta);
      applyFrame(latestFrame);
      poseBlend.apply(delta);
      jointLimits?.apply();
      currentVrm.update(delta);
      // VRM.update maps normalized bones and applies eye LookAt. Add the
      // independent human head turn to the raw head bone after those systems.
      if (rawHeadNode) {
        rawHeadNode.quaternion.multiply(
          new THREE.Quaternion().setFromEuler(new THREE.Euler(
            pendingHeadRotation.pitch,
            pendingHeadRotation.yaw,
            pendingHeadRotation.roll,
            "XYZ",
          ))
        );
      }
      renderer.render(scene, camera);
    } else if (renderer && scene && camera) {
      renderer.render(scene, camera);
    }
  }

  const api = {
    loadModel,
    clearModel,
    setFrame,
    setActive(enabled) {
      const wasActive = active;
      active = Boolean(enabled);
      if (active && !wasActive) {
        lastRenderTime = 0;
        requestAnimationFrame(animate);
      }
    },
    getStatus: () => ({
      loaded: Boolean(currentVrm),
      model: currentVrm?.meta?.name || "",
      webgl: Boolean(renderer),
    }),
  };

  window.veioLunaAvatar = api;
  if (initRenderer()) {
    setStatus("استورد نموذج VRM لشخصية LUNA لبدء العرض ثلاثي الأبعاد.");
    requestAnimationFrame(animate);
  }
})();
