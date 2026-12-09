import * as THREE from "three";

const MATERIALS = Object.freeze({
  frame: new THREE.MeshStandardMaterial({
    color: 0x132d43,
    metalness: 0.78,
    roughness: 0.28
  }),
  screen: new THREE.MeshStandardMaterial({
    color: 0x071825,
    emissive: 0x1a8eb8,
    emissiveIntensity: 0.75,
    metalness: 0.18,
    roughness: 0.28
  }),
  glass: new THREE.MeshStandardMaterial({
    color: 0x75eaff,
    emissive: 0x27caff,
    emissiveIntensity: 0.9,
    transparent: true,
    opacity: 0.58,
    roughness: 0.12,
    metalness: 0.2
  }),
  ceramic: new THREE.MeshStandardMaterial({
    color: 0xe7f4f8,
    roughness: 0.34,
    metalness: 0.08
  }),
  accent: new THREE.MeshStandardMaterial({
    color: 0x3bd8ff,
    emissive: 0x159bc2,
    emissiveIntensity: 1.05,
    metalness: 0.48,
    roughness: 0.25
  })
});

function mesh(geometry, material, name) {
  const item = new THREE.Mesh(geometry, material);
  item.name = name;
  item.castShadow = true;
  item.receiveShadow = true;
  return item;
}

function makePhone() {
  const group = new THREE.Group();
  group.name = "LUNA_PROP_PHONE";
  const body = mesh(new THREE.BoxGeometry(0.068, 0.135, 0.009), MATERIALS.frame, "PhoneBody");
  group.add(body);
  const screen = mesh(new THREE.BoxGeometry(0.061, 0.124, 0.0018), MATERIALS.screen, "PhoneScreen");
  screen.position.z = 0.0054;
  group.add(screen);
  const camera = mesh(new THREE.SphereGeometry(0.0025, 8, 6), MATERIALS.accent, "PhoneCamera");
  camera.position.set(0, 0.059, 0.0067);
  group.add(camera);
  group.userData.veioProp = "phone";
  return group;
}

function makeTablet() {
  const group = new THREE.Group();
  group.name = "LUNA_PROP_TABLET";
  const body = mesh(new THREE.BoxGeometry(0.145, 0.215, 0.012), MATERIALS.frame, "TabletBody");
  group.add(body);
  const screen = mesh(new THREE.BoxGeometry(0.132, 0.198, 0.0018), MATERIALS.screen, "TabletScreen");
  screen.position.z = 0.007;
  group.add(screen);
  const status = mesh(new THREE.BoxGeometry(0.025, 0.002, 0.001), MATERIALS.accent, "TabletStatus");
  status.position.set(0, -0.085, 0.0085);
  group.add(status);
  group.userData.veioProp = "tablet";
  return group;
}

function makeCup() {
  const group = new THREE.Group();
  group.name = "LUNA_PROP_CUP";
  const cup = mesh(new THREE.CylinderGeometry(0.034, 0.028, 0.085, 18), MATERIALS.ceramic, "CupBody");
  group.add(cup);
  const handle = mesh(new THREE.TorusGeometry(0.027, 0.006, 8, 18), MATERIALS.ceramic, "CupHandle");
  handle.position.x = 0.033;
  group.add(handle);
  const drink = mesh(new THREE.CylinderGeometry(0.028, 0.028, 0.003, 18), MATERIALS.frame, "CupDrink");
  drink.position.y = 0.039;
  group.add(drink);
  group.userData.veioProp = "cup";
  return group;
}

function makeHologram() {
  const group = new THREE.Group();
  group.name = "LUNA_PROP_HOLOGRAM";
  const core = mesh(new THREE.IcosahedronGeometry(0.036, 1), MATERIALS.glass, "HologramCore");
  group.add(core);
  const ringA = mesh(new THREE.TorusGeometry(0.075, 0.0022, 6, 42), MATERIALS.accent, "HologramRingA");
  ringA.rotation.x = Math.PI / 2.3;
  group.add(ringA);
  const ringB = mesh(new THREE.TorusGeometry(0.058, 0.0018, 6, 42), MATERIALS.glass, "HologramRingB");
  ringB.rotation.y = Math.PI / 2.5;
  group.add(ringB);
  group.userData.veioProp = "hologram";
  return group;
}

const BUILDERS = Object.freeze({
  phone: makePhone,
  tablet: makeTablet,
  cup: makeCup,
  hologram: makeHologram
});

const DEFAULT_TRANSFORMS = Object.freeze({
  phone: { x: 0.0, y: -0.012, z: 0.045, rx: 0.12, ry: 0.0, rz: 0.1 },
  tablet: { x: 0.0, y: -0.018, z: 0.048, rx: 0.16, ry: 0.0, rz: 0.04 },
  cup: { x: 0.0, y: -0.026, z: 0.044, rx: 0.0, ry: 0.0, rz: -0.08 },
  hologram: { x: 0.0, y: -0.015, z: 0.05, rx: 0.0, ry: 0.0, rz: 0.0 }
});

/**
 * Small local prop attachment layer for TalkingHead's existing humanoid hand bones.
 *
 * It creates only simple Three.js primitives and never downloads a model or asset.
 * The right hand is preferred; left hand is used only when the right hand is absent.
 * Positioning is intentionally isolated in DEFAULT_TRANSFORMS so it can be calibrated
 * against the final LUNA rig without forking TalkingHead or adding an IK dependency.
 */
export class LunaPropController {
  constructor(head, { onChange = null, side = "RightHand" } = {}) {
    this.head = head || null;
    this.onChange = typeof onChange === "function" ? onChange : null;
    this.side = side === "LeftHand" ? "LeftHand" : "RightHand";
    this.active = null;
  }

  static get availableProps() {
    return Object.keys(BUILDERS);
  }

  attach(name, options = {}) {
    const key = String(name || "").trim().toLowerCase();
    const build = BUILDERS[key];
    if (!build) return this._emit(false, "unknown", "العنصر الافتراضي غير معروف.");

    const armature = this.head?.armature;
    if (!armature || typeof armature.getObjectByName !== "function") {
      return this._emit(false, key, "حمّل شخصية 3D متوافقة أولًا.");
    }

    const preferred = options.side === "LeftHand" ? "LeftHand" : this.side;
    const hand = armature.getObjectByName(preferred)
      || armature.getObjectByName(preferred === "RightHand" ? "LeftHand" : "RightHand");
    if (!hand || typeof hand.add !== "function") {
      return this._emit(false, key, "الشخصية الحالية لا تحتوي على عظمة يد متوافقة.");
    }

    this.clear({ notify: false });
    const object = build();
    const transform = { ...DEFAULT_TRANSFORMS[key], ...(options.transform || {}) };
    const values = [transform.x, transform.y, transform.z, transform.rx, transform.ry, transform.rz];
    if (!values.every((value) => Number.isFinite(Number(value)))) {
      this._disposeObject(object);
      return this._emit(false, key, "موضع العنصر غير صالح.");
    }

    object.position.set(Number(transform.x), Number(transform.y), Number(transform.z));
    object.rotation.set(Number(transform.rx), Number(transform.ry), Number(transform.rz));
    hand.add(object);
    this.active = { name: key, object, hand: preferred, bone: hand };
    return this._emit(true, key, "تم ربط العنصر باليد.");
  }

  clear({ notify = true } = {}) {
    if (!this.active) return notify ? this._emit(true, "", "لا يوجد عنصر ممسوك.") : true;
    const { object, name } = this.active;
    if (object.parent) object.parent.remove(object);
    this._disposeObject(object);
    this.active = null;
    if (notify) this._emit(true, "", "تم ترك العنصر.");
    return true;
  }

  setHead(head) {
    this.clear({ notify: false });
    this.head = head || null;
  }

  dispose() {
    this.clear({ notify: false });
    this.head = null;
    this.onChange = null;
  }

  _disposeObject(root) {
    root.traverse((child) => {
      if (child.geometry && typeof child.geometry.dispose === "function") {
        child.geometry.dispose();
      }
      const materials = Array.isArray(child.material)
        ? child.material
        : child.material ? [child.material] : [];
      for (const material of materials) {
        if (material && typeof material.dispose === "function") material.dispose();
      }
    });
  }

  _emit(ok, name, message) {
    const result = { ok: Boolean(ok), name: String(name || ""), message: String(message || "") };
    try {
      this.onChange?.(result);
    } catch {
      // UI notification failures must not break avatar rendering.
    }
    return result;
  }
}

export { DEFAULT_TRANSFORMS as LUNA_PROP_DEFAULT_TRANSFORMS };
