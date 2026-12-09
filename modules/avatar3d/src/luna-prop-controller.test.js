import { describe, expect, it, vi } from "vitest";
import * as THREE from "three";
import { LunaPropController } from "./luna-prop-controller.js";

function createHead({ withRight = true, withLeft = true } = {}) {
  const armature = new THREE.Group();
  const right = withRight ? new THREE.Bone() : null;
  const left = withLeft ? new THREE.Bone() : null;
  if (right) {
    right.name = "RightHand";
    armature.add(right);
  }
  if (left) {
    left.name = "LeftHand";
    armature.add(left);
  }
  return { head: { armature }, right, left };
}

describe("LunaPropController", () => {
  it("attaches only allow-listed, locally-created props to the humanoid hand bone", () => {
    const { head, right } = createHead();
    const controller = new LunaPropController(head);
    const result = controller.attach("phone");

    expect(result.ok).toBe(true);
    expect(controller.active.name).toBe("phone");
    expect(controller.active.object.userData.veioProp).toBe("phone");
    expect(controller.active.object.parent).toBe(right);
    expect(controller.attach("../../remote.glb").ok).toBe(false);
    expect(controller.active.name).toBe("phone");
    controller.dispose();
    expect(right.children).toHaveLength(0);
  });

  it("supports the four lightweight object types without remote assets", () => {
    const { head } = createHead();
    const controller = new LunaPropController(head);
    for (const name of LunaPropController.availableProps) {
      const result = controller.attach(name);
      expect(result.ok).toBe(true);
      expect(controller.active.name).toBe(name);
      expect(controller.active.object.children.length).toBeGreaterThan(0);
    }
    controller.dispose();
  });

  it("replaces an existing prop and releases previous geometries and materials", () => {
    const { head, right } = createHead();
    const controller = new LunaPropController(head);
    controller.attach("phone");
    const previous = controller.active.object;
    const geometries = [];
    previous.traverse((child) => {
      if (child.geometry) {
        const dispose = vi.spyOn(child.geometry, "dispose");
        geometries.push(dispose);
      }
    });

    controller.attach("cup");
    expect(previous.parent).toBe(null);
    expect(geometries.length).toBeGreaterThan(0);
    expect(geometries.every((dispose) => dispose.mock.calls.length === 1)).toBe(true);
    expect(right.children).toHaveLength(1);
    controller.clear();
    expect(right.children).toHaveLength(0);
  });

  it("uses the left hand only when the preferred hand is unavailable", () => {
    const { head, left } = createHead({ withRight: false });
    const controller = new LunaPropController(head);
    expect(controller.attach("hologram").ok).toBe(true);
    expect(controller.active.hand).toBe("LeftHand");
    expect(controller.active.object.parent).toBe(left);
  });

  it("fails closed when the model or hand bone is unavailable", () => {
    const noModel = new LunaPropController(null);
    expect(noModel.attach("phone").ok).toBe(false);
    const { head } = createHead({ withRight: false, withLeft: false });
    expect(new LunaPropController(head).attach("cup").ok).toBe(false);
  });
});
