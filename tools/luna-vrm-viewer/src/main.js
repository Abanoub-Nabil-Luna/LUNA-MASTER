import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { VRMLoaderPlugin, VRMUtils } from "@pixiv/three-vrm";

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
  let headNode = null;
  let chestNode = null;
  let headRest = null;
  let chestRest = null;
  let latestFrame = null;
  let lastRenderTime = 0;
  let lastModelUrl = "";
  let disposed = false;
  let active = true;

  const MAX_FPS = 24;
  const FRAME_INTERVAL = 1000 / MAX_FPS;
  const clamp = (value, low = 0, high = 1) =>
    Math.max(low, Math.min(high, Number.isFinite(Number(value)) ? Number(value) : 0));

  function setStatus(message, isError = false) {
    statusNode.textContent = String(message || "");
    statusNode.classList.toggle("error", Boolean(isError));
    statusNode.hidden = !message;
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

  function fitModel(vrm) {
    const bounds = new THREE.Box3().setFromObject(vrm.scene);
    const size = bounds.getSize(new THREE.Vector3());
    const center = bounds.getCenter(new THREE.Vector3());
    const height = Math.max(size.y, 1.0);

    // Keep feet on the lower edge of the holographic stage and center the body.
    vrm.scene.position.set(-center.x, -bounds.min.y, -center.z);
    camera.position.set(0, height * 0.52, height * 2.05);
    camera.lookAt(0, height * 0.52, 0);
    camera.near = Math.max(0.01, height / 200);
    camera.far = Math.max(30, height * 20);
    camera.updateProjectionMatrix();
  }

  function disposeCurrentModel() {
    if (!currentVrm) return;
    scene.remove(currentVrm.scene);
    currentVrm = null;
    headNode = null;
    chestNode = null;
    headRest = null;
    chestRest = null;
  }

  function loadModel(url) {
    if (!initRenderer()) return false;
    const modelUrl = String(url || "");
    if (!modelUrl.startsWith("file:///")) {
      setStatus("يسمح عارض LUNA بتحميل ملفات VRM المحلية فقط.", true);
      return false;
    }
    lastModelUrl = modelUrl;
    updateLoading(0);
    setStatus("جارٍ تجهيز الشخصية…");

    const loader = new GLTFLoader();
    loader.register((parser) => new VRMLoaderPlugin(parser));
    loader.load(
      modelUrl,
      (gltf) => {
        if (disposed || modelUrl !== lastModelUrl) return;
        const vrm = gltf.userData?.vrm;
        if (!vrm) {
          updateLoading(null);
          setStatus("الملف لا يحتوي على نموذج VRM يمكن عرضه.", true);
          return;
        }

        try {
          // These optimizations are applied once after import, not every frame.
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

        headNode = currentVrm.humanoid?.getNormalizedBoneNode("head") || null;
        chestNode =
          currentVrm.humanoid?.getNormalizedBoneNode("upperChest") ||
          currentVrm.humanoid?.getNormalizedBoneNode("chest") ||
          currentVrm.humanoid?.getNormalizedBoneNode("spine") ||
          null;
        headRest = headNode ? headNode.quaternion.clone() : null;
        chestRest = chestNode ? chestNode.quaternion.clone() : null;
        if (currentVrm.lookAt) {
          currentVrm.lookAt.target = lookTarget;
          currentVrm.lookAt.autoUpdate = true;
        }

        scene.add(currentVrm.scene);
        fitModel(currentVrm);
        updateLoading(null);
        setStatus("LUNA جاهزة");
      },
      (progress) => {
        if (progress.total > 0) {
          updateLoading(progress.loaded / progress.total);
        }
      },
      (error) => {
        updateLoading(null);
        setStatus("تعذر تحميل نموذج VRM: " + (error?.message || "ملف غير مدعوم"), true);
      },
    );
    return true;
  }

  function setFrame(frame) {
    latestFrame = frame && typeof frame === "object" ? frame : null;
  }

  function applyFrame(frame, elapsed) {
    if (!currentVrm || !frame) return;

    const expressions = currentVrm.expressionManager;
    if (expressions) {
      expressions.resetValues();
      const preset = frame.vrm_expressions || {};
      const custom = frame.custom_expressions || {};
      for (const [name, value] of Object.entries(preset)) {
        if (expressions.getExpression(name)) {
          expressions.setValue(name, clamp(value));
        }
      }
      for (const [name, value] of Object.entries(custom)) {
        if (expressions.getExpression(name)) {
          expressions.setValue(name, clamp(value));
        }
      }
    }

    const gaze = frame.look_at || {};
    if (lookTarget) {
      lookTarget.position.set(
        clamp(gaze.x, -1, 1) * 0.48,
        1.42 - clamp(gaze.y, -1, 1) * 0.34,
        3.0,
      );
    }

    const head = frame.head_rotation || {};
    if (headNode && headRest) {
      const rotation = new THREE.Euler(
        THREE.MathUtils.degToRad(clamp(head.pitch, -9, 9)),
        THREE.MathUtils.degToRad(clamp(head.yaw, -12, 12)),
        THREE.MathUtils.degToRad(clamp(head.roll, -8, 8)),
        "XYZ",
      );
      const offset = new THREE.Quaternion().setFromEuler(rotation);
      headNode.quaternion.copy(headRest).multiply(offset);
    }

    const body = frame.body_motion || {};
    if (chestNode && chestRest) {
      const breath = (clamp(body.breath) - 0.5) * 0.014;
      const lean = clamp(body.lean, -0.15, 0.15) * 0.12;
      const rotation = new THREE.Euler(breath + lean, 0, 0, "XYZ");
      chestNode.quaternion
        .copy(chestRest)
        .multiply(new THREE.Quaternion().setFromEuler(rotation));
    }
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
      applyFrame(latestFrame, now / 1000);
      currentVrm.update(delta);
      renderer.render(scene, camera);
    } else if (renderer && scene && camera) {
      renderer.render(scene, camera);
    }
  }

  const api = {
    loadModel,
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
