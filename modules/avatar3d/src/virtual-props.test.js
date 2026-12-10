import * as THREE from "three";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { VirtualPropController } from "./virtual-props.js";
import { createDefaultVirtualPropCalibration } from "./virtual-prop-calibration.js";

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

describe("VirtualPropController", () => {
  let head;
  let controller;

  beforeEach(() => {
    head = makeHead();
    controller = new VirtualPropController(head);
  });

  it.each(["phone", "tablet", "cup", "stylus"])("builds and attaches a procedural %s prop", (id) => {
    const status = controller.show(id, "right");
    const hand = head.armature.getObjectByName("RightHand");
    const attached = hand.children.find((node) => node.name === "VEIO_PROP_" + id.toUpperCase());

    expect(status).toEqual({ active: true, prop: id, hand: "right", ikApplied: true });
    expect(attached).toBeTruthy();
    expect(attached.children.length).toBeGreaterThan(0);
    expect(controller.status).toEqual(status);
    expect(head.playGesture).toHaveBeenCalledWith("ok", 0, true, 650);
    expect(status.ikApplied).toBe(true);
  });

  it("uses TalkingHead's existing IK chain and mirrored hand limits", () => {
    controller.show("phone", "left");

    const [config, target, relative, duration] = head.ikSolve.mock.calls[0];
    expect(config.root).toBe("LeftShoulder");
    expect(config.effector).toBe("LeftHandMiddle1");
    expect(config.links.map((entry) => entry.link)).toEqual([
      "LeftHand", "LeftForeArm", "LeftArm",
    ]);
    expect(target).toBeInstanceOf(THREE.Vector3);
    expect(relative).toBe(true);
    expect(duration).toBe(650);
    expect(head.playGesture).toHaveBeenCalledWith("ok", 0, false, 650);
  });

  it("replaces the active prop and disposes old geometry", () => {
    controller.show("phone", "right");
    const first = controller.active.object;
    const geometries = [];
    const materials = (first.userData.veioMaterials || []).map((material) =>
      vi.spyOn(material, "dispose"),
    );
    first.traverse((node) => {
      if (node.isMesh) geometries.push(vi.spyOn(node.geometry, "dispose"));
    });

    controller.show("cup", "left");

    expect(first.parent).toBeNull();
    expect(geometries.length).toBeGreaterThan(0);
    expect(geometries.every((spy) => spy.mock.calls.length === 1)).toBe(true);
    expect(materials.length).toBeGreaterThan(0);
    expect(materials.every((spy) => spy.mock.calls.length === 1)).toBe(true);
    expect(controller.status).toEqual({ active: true, prop: "cup", hand: "left", ikApplied: true });
    expect(head.stopGesture).toHaveBeenCalled();
  });

  it("clears the active prop and relaxes the built-in gesture", () => {
    controller.show("tablet", "right");
    const object = controller.active.object;

    expect(controller.clear()).toBe(true);
    expect(object.parent).toBeNull();
    expect(controller.status).toEqual({ active: false, prop: null, hand: null, ikApplied: false });
    expect(head.stopGesture).toHaveBeenCalledWith(650);
  });

  it("rejects unknown prop names and invalid hand values", () => {
    expect(() => controller.show("laptop", "right")).toThrow("Unsupported virtual prop");
    expect(() => controller.show("phone", "both")).toThrow("Hand must be");
  });

  it("fails clearly when the selected hand bone is absent", () => {
    const incomplete = makeHead();
    incomplete.armature.remove(incomplete.armature.getObjectByName("RightShoulder"));
    const instance = new VirtualPropController(incomplete);

    expect(() => instance.show("phone", "right")).toThrow("RightHand bone");
  });


  it("rolls back the attached prop and gesture when IK fails", () => {
    head.ikSolve.mockImplementation(() => {
      throw new Error("IK failed");
    });

    expect(() => controller.show("phone", "right")).toThrow("IK failed");
    expect(controller.status).toEqual({
      active: false, prop: null, hand: null, ikApplied: false,
    });
    expect(head.armature.getObjectByName("RightHand").children).toHaveLength(1);
    expect(head.stopGesture).toHaveBeenCalled();
  });


  it("applies per-prop and per-hand calibrated transforms and IK targets", () => {
    const calibration = createDefaultVirtualPropCalibration();
    calibration.props.phone.right = {
      position: [0.1, 0.02, -0.03],
      rotation: [0.1, 0.2, 0.3],
      target: [-0.4, -0.25, 0.1],
    };
    controller = new VirtualPropController(head, { calibration });

    controller.show("phone", "right");

    expect(controller.active.object.position.toArray()).toEqual([0.1, 0.02, -0.03]);
    expect(controller.active.object.rotation.toArray().slice(0, 3)).toEqual([0.1, 0.2, 0.3]);
    expect(head.ikSolve.mock.calls[0][1].toArray()).toEqual([-0.4, -0.25, 0.1]);
  });

  it("updates the active prop when a calibration profile changes", () => {
    controller.show("phone", "right");
    const calibration = controller.getCalibration();
    calibration.props.phone.right.position = [0.11, 0.03, -0.02];
    calibration.props.phone.right.target = [-0.36, -0.24, 0.12];

    const saved = controller.setCalibration(calibration);

    expect(controller.active.object.position.toArray()).toEqual([0.11, 0.03, -0.02]);
    expect(head.ikSolve.mock.calls.at(-1)[1].toArray()).toEqual([-0.36, -0.24, 0.12]);
    expect(saved.props.phone.right.position).toEqual([0.11, 0.03, -0.02]);
  });

  it("rolls back calibration and prop transforms if recalibrated IK fails", () => {
    controller.show("phone", "right");
    const original = controller.getCalibration();
    const changed = controller.getCalibration();
    changed.props.phone.right.position = [0.2, 0.1, 0.05];
    head.ikSolve.mockImplementationOnce(() => {
      throw new Error("calibrated IK failed");
    });

    expect(() => controller.setCalibration(changed)).toThrow("calibrated IK failed");
    expect(controller.getCalibration()).toEqual(original);
    expect(controller.active.object.position.toArray()).toEqual(original.props.phone.right.position);
  });

  it("is safe to clear or dispose more than once", () => {
    controller.show("stylus", "right");
    expect(controller.clear()).toBe(true);
    expect(controller.clear()).toBe(false);
    expect(() => controller.dispose()).not.toThrow();
    expect(controller.head).toBeNull();
  });
});
