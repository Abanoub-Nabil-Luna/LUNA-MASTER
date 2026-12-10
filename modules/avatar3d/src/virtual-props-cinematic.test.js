import * as THREE from "three";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { VirtualNotificationLayer } from "./virtual-notifications.js";
import { VirtualPropController } from "./virtual-props.js";
import { createDefaultVirtualPropCalibration, normalizeVirtualPropCalibration } from "./virtual-prop-calibration.js";

function makeRig() {
  const armature = new THREE.Group();
  const names = ["Left", "Right"];
  for (const prefix of names) {
    const shoulder = new THREE.Bone();
    shoulder.name = prefix + "Shoulder";
    const arm = new THREE.Bone();
    arm.name = prefix + "Arm";
    const forearm = new THREE.Bone();
    forearm.name = prefix + "ForeArm";
    const hand = new THREE.Bone();
    hand.name = prefix + "Hand";
    const middle = new THREE.Bone();
    middle.name = prefix + "HandMiddle1";
    armature.add(shoulder);
    shoulder.add(arm);
    arm.add(forearm);
    forearm.add(hand);
    hand.add(middle);
  }
  armature.updateMatrixWorld(true);
  return armature;
}

function makeHead() {
  return {
    armature: makeRig(),
    avatarHeight: 1.7,
    ikSolve: vi.fn(),
    playGesture: vi.fn(),
    stopGesture: vi.fn(),
  };
}

describe("cinematic virtual props (laser pointer and presentation card)", () => {
  let head;
  let controller;

  beforeEach(() => {
    head = makeHead();
    controller = new VirtualPropController(head);
  });

  it("extends the calibration catalog with laser and card profiles", () => {
    const calibration = createDefaultVirtualPropCalibration();
    expect(Object.keys(calibration.props)).toEqual(["phone", "tablet", "cup", "stylus", "laser", "card"]);
    expect(normalizeVirtualPropCalibration({ props: { laser: { right: { position: [9, 9, 9] } } } }).props.laser.right.position)
      .toEqual([0.25, 0.25, 0.25]);
  });

  it.each(["laser", "card"])("builds and attaches a procedural %s prop", (id) => {
    const status = controller.show(id, "right");
    const hand = head.armature.getObjectByName("RightHand");
    const attached = hand.children.find((node) => node.name === "VEIO_PROP_" + id.toUpperCase());

    expect(status).toEqual({ active: true, prop: id, hand: "right", ikApplied: true });
    expect(attached).toBeTruthy();
    expect(attached.children.length).toBeGreaterThan(0);
  });

  it("gives the laser pointer an emissive beam child", () => {
    controller.show("laser", "right");
    const beam = controller.active.object.children.find((node) => node.name === "laser-beam");
    expect(beam).toBeTruthy();
    expect(beam.material.emissive.getHex()).toBe(0xff2331);
  });

  it("transfers the active prop to the other hand and re-solves the mirrored IK chain", () => {
    controller.show("card", "right");
    head.ikSolve.mockClear();

    const status = controller.transfer();

    expect(status).toEqual({ active: true, prop: "card", hand: "left", ikApplied: true });
    expect(head.ikSolve.mock.calls[0][0].root).toBe("LeftShoulder");
    expect(head.ikSolve.mock.calls[0][0].effector).toBe("LeftHandMiddle1");
    expect(head.armature.getObjectByName("RightHand").children.filter((node) => node.name.startsWith("VEIO_PROP_")))
      .toHaveLength(0);
  });

  it("moves the prop to an explicitly requested hand", () => {
    controller.show("stylus", "left");
    const status = controller.transfer("right");
    expect(status.hand).toBe("right");
  });

  it("rejects an unknown target hand without touching the active prop", () => {
    controller.show("cup", "right");
    expect(() => controller.transfer("both")).toThrow("Hand must be");
    expect(controller.status.hand).toBe("right");
  });

  it("returns the inactive status when nothing is held", () => {
    expect(controller.transfer()).toEqual({ active: false, prop: null, hand: null, ikApplied: false });
  });

  it("restores the original hand when the transferred grip fails, then rethrows", () => {
    controller.show("phone", "right");
    head.ikSolve.mockImplementation(() => {
      throw new Error("transfer IK failed");
    });

    expect(() => controller.transfer()).toThrow("transfer IK failed");
    expect(controller.status).toEqual({ active: false, prop: null, hand: null, ikApplied: false });
    expect(head.armature.getObjectByName("RightHand").children.filter((node) => node.name.startsWith("VEIO_PROP_")))
      .toHaveLength(0);
    expect(head.armature.getObjectByName("LeftHand").children.filter((node) => node.name.startsWith("VEIO_PROP_")))
      .toHaveLength(0);
  });
});

describe("VirtualNotificationLayer", () => {
  function fakeTextureFactory() {
    return { dispose: vi.fn(), isTexture: true };
  }

  function makeLayer(options = {}) {
    const parent = new THREE.Group();
    const layer = new VirtualNotificationLayer(parent, { createTexture: fakeTextureFactory, ...options });
    return { parent, layer };
  }

  it("requires a THREE.Object3D parent", () => {
    expect(() => new VirtualNotificationLayer(null)).toThrow("Object3D parent");
  });

  it("stacks panels newest-first under the armature-side group", () => {
    const { parent, layer } = makeLayer();
    layer.notify({ title: "أول", body: "نص", tone: "online", ttlMs: 0 }, 1000);
    layer.notify({ title: "ثانٍ", body: "نص", tone: "warning", ttlMs: 0 }, 1100);

    expect(layer.size).toBe(2);
    expect(parent.children.some((node) => node.name === "VEIO_SIDE_NOTIFICATIONS")).toBe(true);
    const step = layer.options.height + layer.options.gap;
    expect(layer.items[0].object.position.y).toBe(0);
    expect(layer.items[1].object.position.y).toBeCloseTo(-step, 6);
    expect(layer.items[0].id).toBe(2);
    layer.dispose();
  });

  it("caps the number of visible panels and disposes the oldest", () => {
    const { layer } = makeLayer({ maxVisible: 2 });
    const first = layer.notify({ title: "1", ttlMs: 0 }, 0);
    const second = layer.notify({ title: "2", ttlMs: 0 }, 0);
    const oldest = layer.items[1];
    expect(oldest.id).toBe(first.id);
    const geometries = [];
    oldest.object.traverse((node) => {
      if (node.isMesh) geometries.push(vi.spyOn(node.geometry, "dispose"));
    });

    const third = layer.notify({ title: "3", ttlMs: 0 }, 0);

    expect(layer.size).toBe(2);
    expect(layer.items.map((item) => item.id)).toEqual([third.id, second.id]);
    expect(geometries.length).toBeGreaterThan(0);
    expect(geometries.every((spy) => spy.mock.calls.length === 1)).toBe(true);
    layer.dispose();
  });

  it("keeps sticky panels (ttl 0) through update and removes timed ones deterministically", () => {
    const { layer } = makeLayer();
    const sticky = layer.notify({ title: "دائم", ttlMs: 0 }, 0);
    const timed = layer.notify({ title: "مؤقت", ttlMs: 5000 }, 1000);

    expect(layer.update(5000)).toBe(0);
    expect(layer.update(5999)).toBe(0);
    expect(layer.update(6000)).toBe(1);
    expect(layer.size).toBe(1);
    expect(layer.items[0].id).toBe(sticky.id);
    expect(layer.remove(timed.id)).toBe(false);
    expect(layer.remove(sticky.id)).toBe(true);
    expect(layer.size).toBe(0);
    layer.dispose();
  });

  it("disposes panel textures and detaches the group on dispose", () => {
    const { parent, layer } = makeLayer();
    const factory = vi.fn(fakeTextureFactory);
    layer.options.createTexture = factory;
    layer.notify({ title: "نص", body: "حالة", tone: "danger", ttlMs: 0 }, 0);

    const group = parent.children.find((node) => node.name === "VEIO_SIDE_NOTIFICATIONS");
    expect(group).toBeTruthy();
    expect(factory).toHaveBeenCalledTimes(1);
    const textures = [];
    group.traverse((node) => {
      if (node.isMesh && node.material.map) textures.push(vi.spyOn(node.material.map, "dispose"));
    });
    expect(textures.length).toBeGreaterThan(0);

    layer.dispose();
    expect(textures.every((spy) => spy.mock.calls.length === 1)).toBe(true);
    expect(group.parent).toBeNull();
    expect(layer.parent).toBeNull();
  });

  it("still builds a visible plate when no texture can be created", () => {
    const { layer } = makeLayer({ createTexture: () => null });
    layer.notify({ title: "بدون نص", ttlMs: 0 }, 0);
    const panel = layer.items[0].object;
    expect(panel.children.some((node) => node.name === "notification-backdrop")).toBe(true);
    expect(panel.children.some((node) => node.name === "notification-text")).toBe(false);
    layer.dispose();
  });
});
