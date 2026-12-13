import { describe, expect, it } from "vitest";
import { buildAriaAvatar, ARIA_VISEME_RETARGETS } from "../scripts/aria-build.mjs";
import {
  inspectLunaGlb,
  LUNA_ARKIT_CHANNELS,
  LUNA_VISEME_CHANNELS,
  LUNA_REQUIRED_BONES,
  LUNA_BREATHING_SUPPORT_BONES
} from "./luna-glb-contract.js";

// A tiny Aria-shaped GLB: one "Human.rig" scene root, one skinned face mesh
// carrying the ARKit channels, the ten real visemes, the phoneme shapes used
// for retargeting, and two dead zero-delta targets. Mixes dense and base-less
// sparse morph accessors like the real source.
function makeAriaLikeGlb({ vertexCount = 4 } = {}) {
  const accessors = [];
  const bufferViews = [];
  const binaryParts = [];
  let cursor = 0;

  const pushView = bytes => {
    const padding = (4 - (cursor % 4)) % 4;
    if (padding) { binaryParts.push(Buffer.alloc(padding)); cursor += padding; }
    bufferViews.push({ buffer: 0, byteOffset: cursor, byteLength: bytes.length });
    binaryParts.push(bytes);
    cursor += bytes.length;
    return bufferViews.length - 1;
  };

  const vec3 = values => {
    const bytes = Buffer.alloc(values.length * 12);
    values.forEach((value, index) => bytes.writeFloatLE(value, index * 12));
    return bytes;
  };
  const uint16 = values => {
    const bytes = Buffer.alloc(values.length * 2);
    values.forEach((value, index) => bytes.writeUInt16LE(value, index * 2));
    return bytes;
  };

  const basePositions = [];
  for (let i = 0; i < vertexCount; i += 1) basePositions.push(i * 0.01, 0, 0);
  const positionAccessor = accessors.push({
    bufferView: pushView(vec3(basePositions)),
    componentType: 5126,
    count: vertexCount,
    type: "VEC3"
  }) - 1;

  const names = [];
  const targets = [];
  const addMorph = (name, { deltas = null, sparse = false, withNormal = false } = {}) => {
    names.push(name);
    let position;
    if (deltas && sparse) {
      const nonZero = deltas.some(value => Math.abs(value) > 1e-9);
      if (nonZero) {
        const values = [];
        const indices = [];
        for (let v = 0; v < vertexCount; v += 1) {
          const triple = [deltas[v * 3], deltas[v * 3 + 1], deltas[v * 3 + 2]];
          if (triple.some(value => Math.abs(value) > 1e-9)) {
            indices.push(v);
            values.push(...triple);
          }
        }
        position = accessors.push({
          count: vertexCount,
          componentType: 5126,
          type: "VEC3",
          sparse: {
            count: indices.length,
            indices: { bufferView: pushView(uint16(indices)), componentType: 5123 },
            values: { bufferView: pushView(vec3(values)) }
          }
        }) - 1;
      } else {
        position = accessors.push({
          count: vertexCount,
          componentType: 5126,
          type: "VEC3",
          sparse: {
            count: 1,
            indices: { bufferView: pushView(uint16([0])), componentType: 5123 },
            values: { bufferView: pushView(vec3([0, 0, 0])) }
          }
        }) - 1;
      }
    } else if (deltas) {
      position = accessors.push({
        bufferView: pushView(vec3(deltas)),
        componentType: 5126,
        count: vertexCount,
        type: "VEC3"
      }) - 1;
    } else {
      position = accessors.push({ componentType: 5126, count: vertexCount, type: "VEC3" }) - 1;
    }
    const target = { POSITION: position };
    if (withNormal) {
      target.NORMAL = accessors.push({
        bufferView: pushView(vec3(new Array(vertexCount * 3).fill(0.5))),
        componentType: 5126,
        count: vertexCount,
        type: "VEC3"
      }) - 1;
    }
    targets.push(target);
  };
  const zeroDeltas = () => new Array(vertexCount * 3).fill(0);

  for (const [index, channel] of LUNA_ARKIT_CHANNELS.entries()) {
    const deltas = zeroDeltas();
    if (channel !== "tongueOut") deltas[0] = 0.02;
    addMorph(channel, { deltas, sparse: index % 3 === 1, withNormal: index < 3 });
  }
  const realVisemes = LUNA_VISEME_CHANNELS.filter(
    name => !ARIA_VISEME_RETARGETS.some(entry => entry.viseme === name)
  );
  for (const name of realVisemes) {
    const deltas = zeroDeltas();
    if (name !== "viseme_sil") deltas[1] = 0.02;
    addMorph(name, { deltas });
  }
  for (const entry of ARIA_VISEME_RETARGETS) {
    const deltas = zeroDeltas();
    deltas[2] = 0.02;
    addMorph(entry.source, { deltas });
  }
  addMorph("sil_00", { deltas: zeroDeltas() });
  addMorph("$md-universal-$fe-$yn-$av$mu-$av$wg", { deltas: zeroDeltas(), sparse: true });

  const boneNames = [...new Set([...LUNA_REQUIRED_BONES, ...LUNA_BREATHING_SUPPORT_BONES])];
  const nodes = [{ name: "Human.rig", children: [] }];
  for (const bone of boneNames) {
    nodes.push({ name: bone });
    nodes[0].children.push(nodes.length - 1);
  }
  nodes.push({ name: "Human", mesh: 0, skin: 0 });
  nodes[0].children.push(nodes.length - 1);
  const joints = boneNames.map(name => nodes.findIndex(node => node.name === name));

  const document = {
    asset: { version: "2.0", generator: "aria-build test" },
    scene: 0,
    scenes: [{ nodes: [0] }],
    nodes,
    skins: [{ joints }],
    buffers: [{ byteLength: 0 }],
    bufferViews,
    accessors,
    meshes: [{
      name: "Human",
      extras: { targetNames: names },
      primitives: [{ attributes: { POSITION: positionAccessor }, targets }]
    }]
  };
  const binary = Buffer.concat(binaryParts);
  document.buffers[0].byteLength = binary.length;

  const json = Buffer.from(JSON.stringify(document), "utf8");
  const jsonLength = Math.ceil(json.length / 4) * 4;
  const jsonChunk = Buffer.alloc(jsonLength, 0x20);
  json.copy(jsonChunk);
  const binLength = Math.ceil(binary.length / 4) * 4;
  const binChunk = Buffer.alloc(binLength, 0);
  binary.copy(binChunk);
  const total = 12 + 8 + jsonLength + 8 + binLength;
  const output = Buffer.alloc(total);
  output.writeUInt32LE(0x46546c67, 0);
  output.writeUInt32LE(2, 4);
  output.writeUInt32LE(total, 8);
  output.writeUInt32LE(jsonLength, 12);
  output.writeUInt32LE(0x4e4f534a, 16);
  jsonChunk.copy(output, 20);
  output.writeUInt32LE(binLength, 20 + jsonLength);
  output.writeUInt32LE(0x004e4942, 24 + jsonLength);
  binChunk.copy(output, 28 + jsonLength);
  return output;
}

const sharp = (await import("sharp")).default;

describe("Aria candidate conversion", () => {
  it("renames the rig root to the TalkingHead armature and retargets the missing visemes from real phoneme shapes", async () => {
    const { bytes, audit } = await buildAriaAvatar(makeAriaLikeGlb(), sharp);
    const report = inspectLunaGlb(bytes);
    expect(audit.armatureRename).toEqual({ from: "Human.rig", to: "Armature", nodeIndex: 0 });
    expect(report.skeleton.armatureIsSceneRoot).toBe(true);
    const retargeted = audit.visemeRetargets.filter(entry => entry.action === "retargeted");
    expect(retargeted.map(entry => entry.viseme)).toEqual(
      ARIA_VISEME_RETARGETS.map(entry => entry.viseme)
    );
    for (const entry of retargeted) {
      expect(entry.sourceMaxAbsDelta).toBeGreaterThan(0);
    }
    expect(report.facial.arkitPresent).toBe(52);
    expect(report.facial.visemesPresent).toBe(15);
    expect(report.valid).toBe(true);
  });

  it("removes only genuinely dead targets, including sparse zero-delta ones, and keeps authored neutral channels", async () => {
    const { bytes, audit } = await buildAriaAvatar(makeAriaLikeGlb(), sharp);
    expect(audit.removedDeadTargets.map(entry => entry.name).sort()).toEqual([
      "$md-universal-$fe-$yn-$av$mu-$av$wg",
      "sil_00"
    ]);
    const report = inspectLunaGlb(bytes);
    expect(report.facial.bestFacePrimitive.nonDeforming).toEqual([]);
    expect(report.facial.bestFacePrimitive.tongueOutWithoutTongueGeometry).toBe(true);
    expect(report.warnings.some(warning => warning.includes("tongue geometry"))).toBe(true);
    expect(report.valid).toBe(true);
  });

  it("drops morph normal-delta keys and garbage-collects their orphan accessors", async () => {
    const { bytes, audit } = await buildAriaAvatar(makeAriaLikeGlb(), sharp);
    expect(audit.morphNormalDeltaKeysRemoved).toBe(3);
    expect(audit.removedOrphanAccessors).toBe(5);
    const report = inspectLunaGlb(bytes);
    expect(report.valid).toBe(true);
  });
});
