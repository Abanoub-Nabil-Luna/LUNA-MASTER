import * as THREE from "three";

const PALETTE = {
  ink: 0x0a1726,
  cyan: 0x63dff0,
  metal: 0x91aeb8,
  ceramic: 0xe4edf0,
  coffee: 0x563421,
  glass: 0x28495e
};

function material(color, roughness = 0.58, metalness = 0.04) {
  return new THREE.MeshStandardMaterial({ color, roughness, metalness });
}

function addMesh(group, geometry, meshMaterial, position = [0, 0, 0], rotation = [0, 0, 0]) {
  const mesh = new THREE.Mesh(geometry, meshMaterial);
  mesh.position.set(...position);
  mesh.rotation.set(...rotation);
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  group.add(mesh);
  return mesh;
}

/**
 * Tiny Three.js props built locally and parented to the existing humanoid rig.
 * No external model, texture, service, or asset download is required.
 */
export class LunaSceneProps {
  constructor(head) {
    this.head = head;
    this.active = null;
    this.kind = "none";
  }

  _bone(name) {
    return this.head?.armature?.getObjectByName?.(name) || null;
  }

  _mug() {
    const group = new THREE.Group();
    const ceramic = material(PALETTE.ceramic, 0.28);
    const dark = material(PALETTE.ink, 0.4);
    const coffee = material(PALETTE.coffee, 0.2);
    addMesh(group, new THREE.CylinderGeometry(0.031, 0.036, 0.078, 18), ceramic);
    addMesh(group, new THREE.TorusGeometry(0.024, 0.005, 8, 20), ceramic, [0.035, 0.004, 0], [Math.PI / 2, 0, 0]);
    addMesh(group, new THREE.CylinderGeometry(0.028, 0.028, 0.002, 18), dark, [0, 0.040, 0]);
    addMesh(group, new THREE.CylinderGeometry(0.025, 0.025, 0.0015, 18), coffee, [0, 0.041, 0]);
    group.position.set(0.006, 0.026, 0.043);
    group.rotation.set(0.95, 0.05, 0.08);
    group.scale.setScalar(0.92);
    return group;
  }

  _phone() {
    const group = new THREE.Group();
    const frame = material(PALETTE.ink, 0.28, 0.34);
    const screen = new THREE.MeshStandardMaterial({
      color: PALETTE.glass,
      roughness: 0.18,
      metalness: 0.18,
      emissive: 0x0a2338,
      emissiveIntensity: 0.38
    });
    addMesh(group, new THREE.BoxGeometry(0.052, 0.105, 0.008), frame);
    addMesh(group, new THREE.BoxGeometry(0.045, 0.091, 0.0015), screen, [0, 0, 0.0048]);
    addMesh(group, new THREE.SphereGeometry(0.0024, 8, 8), material(PALETTE.cyan), [0, -0.048, 0.0058]);
    group.position.set(0.004, 0.028, 0.046);
    group.rotation.set(1.12, 0.08, 0.04);
    group.scale.setScalar(0.90);
    return group;
  }

  _keyboard() {
    const group = new THREE.Group();
    const board = material(PALETTE.ink, 0.45, 0.16);
    const key = material(0x66808f, 0.5, 0.12);
    const accent = material(PALETTE.cyan, 0.35, 0.1);
    addMesh(group, new THREE.BoxGeometry(0.32, 0.014, 0.115), board, [0, 0, 0]);
    for (let row = 0; row < 3; row += 1) {
      for (let column = 0; column < 10; column += 1) {
        const isSpace = row === 2 && column >= 3 && column <= 6;
        if (row === 2 && column > 6) continue;
        const width = isSpace ? 0.092 : 0.019;
        const x = isSpace ? 0 : -0.135 + column * 0.03;
        const z = -0.035 + row * 0.031;
        addMesh(group, new THREE.BoxGeometry(width, 0.004, 0.021), isSpace ? accent : key, [x, 0.009, z]);
      }
    }
    group.position.set(0, -0.235, 0.30);
    group.rotation.set(-0.18, 0, 0);
    return group;
  }

  set(kind = "none") {
    this.clear();
    const selected = String(kind || "none").toLowerCase();
    if (selected === "none") return true;

    const attached = {
      mug: { bone: "RightHand", create: () => this._mug() },
      phone: { bone: "RightHand", create: () => this._phone() },
      keyboard: { bone: "Hips", create: () => this._keyboard() }
    }[selected];
    if (!attached) return false;

    const bone = this._bone(attached.bone);
    if (!bone) return false;
    this.active = attached.create();
    this.kind = selected;
    bone.add(this.active);
    return true;
  }

  clear() {
    if (this.active) {
      this.active.removeFromParent();
      this.active.traverse((node) => {
        if (node.geometry) node.geometry.dispose();
        if (node.material) {
          const materials = Array.isArray(node.material) ? node.material : [node.material];
          for (const item of materials) item.dispose();
        }
      });
    }
    this.active = null;
    this.kind = "none";
  }

  dispose() {
    this.clear();
    this.head = null;
  }
}
