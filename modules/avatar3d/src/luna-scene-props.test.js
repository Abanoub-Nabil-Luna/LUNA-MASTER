import { describe, expect, it } from "vitest";
import * as THREE from "three";
import { LunaSceneProps } from "./luna-scene-props.js";

function makeHead() {
  const armature = new THREE.Group();
  const rightHand = new THREE.Bone();
  rightHand.name = "RightHand";
  const hips = new THREE.Bone();
  hips.name = "Hips";
  armature.add(rightHand, hips);
  return { armature, rightHand, hips };
}

describe("LunaSceneProps", () => {
  it("attaches a mug and phone to the same right-hand bone", () => {
    const head = makeHead();
    const props = new LunaSceneProps(head);

    expect(props.set("mug")).toBe(true);
    expect(props.kind).toBe("mug");
    expect(props.active.parent).toBe(head.rightHand);

    expect(props.set("phone")).toBe(true);
    expect(props.kind).toBe("phone");
    expect(props.active.parent).toBe(head.rightHand);
    props.dispose();
    expect(head.rightHand.children).toHaveLength(0);
  });

  it("places the virtual keyboard relative to the humanoid hips", () => {
    const head = makeHead();
    const props = new LunaSceneProps(head);
    expect(props.set("keyboard")).toBe(true);
    expect(props.active.parent).toBe(head.hips);
    props.clear();
    expect(head.hips.children).toHaveLength(0);
  });

  it("rejects unknown props and missing rig bones without leaving stale meshes", () => {
    const head = { armature: new THREE.Group() };
    const props = new LunaSceneProps(head);
    expect(props.set("cupcake")).toBe(false);
    expect(props.set("phone")).toBe(false);
    expect(props.active).toBe(null);
  });
});
