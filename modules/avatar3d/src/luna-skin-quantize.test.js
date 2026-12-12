import { describe, expect, it } from "vitest";
import { quantizeLunaSkinAttributes } from "../scripts/quantize-luna-skin-attributes.mjs";
import { sparsifyMorphTargets } from "../scripts/sparsify-morph-targets.mjs";
import {
  inspectLunaGlb,
  LUNA_ARKIT_CHANNELS,
  LUNA_VISEME_CHANNELS,
  LUNA_REQUIRED_BONES
} from "./luna-glb-contract.js";

const FLOAT = 5126;
const UNSIGNED_BYTE = 5121;
const UNSIGNED_SHORT = 5123;

function makeSkinGlb({ uvOutOfRange = false, quantizeWeights = true, quantizeUv = true, vertexCount = 4096 } = {}) {
  const names = [...LUNA_ARKIT_CHANNELS, ...LUNA_VISEME_CHANNELS];
  const accessors = [];
  const bufferViews = [];
  const binaryParts = [];
  let cursor = 0;
  const pushView = (bytes) => {
    binaryParts.push(bytes);
    bufferViews.push({ buffer: 0, byteOffset: cursor, byteLength: bytes.length });
    cursor += bytes.length;
    return bufferViews.length - 1;
  };

  const basePosition = Buffer.alloc(12 * vertexCount);
  basePosition.writeFloatLE(0, 0);
  basePosition.writeFloatLE(0, 4);
  basePosition.writeFloatLE(0, 8);
  const positionView = pushView(basePosition);
  accessors.push({
    bufferView: positionView,
    componentType: FLOAT,
    count: 1,
    type: "VEC3",
    min: [0, 0, 0],
    max: [0, 0, 0]
  });
  const positionAccessor = 0;

  const uv = Buffer.alloc(8 * vertexCount);
  uv.writeFloatLE(0.25, 0);
  uv.writeFloatLE(uvOutOfRange ? 1.5 : 0.75, 4);
  const uvView = pushView(uv);
  accessors.push({ bufferView: uvView, componentType: FLOAT, count: 1, type: "VEC2" });
  const uvAccessor = 1;

  const joints = Buffer.alloc(4 * vertexCount);
  const jointsView = pushView(joints);
  accessors.push({ bufferView: jointsView, componentType: UNSIGNED_BYTE, count: 1, type: "VEC4" });
  const jointsAccessor = 2;

  const weights = Buffer.alloc(16 * vertexCount);
  weights.writeFloatLE(0.5, 0);
  weights.writeFloatLE(0.25, 4);
  weights.writeFloatLE(0.125, 8);
  weights.writeFloatLE(0.125, 12);
  const weightsView = pushView(weights);
  accessors.push({ bufferView: weightsView, componentType: FLOAT, count: 1, type: "VEC4" });
  const weightsAccessor = 3;

  const targets = names.map(name => {
    const delta = Buffer.alloc(12 * vertexCount);
    delta.writeFloatLE(name === "viseme_sil" ? 0 : 0.01, 0);
    const view = pushView(delta);
    accessors.push({ bufferView: view, componentType: FLOAT, count: 1, type: "VEC3" });
    return { POSITION: accessors.length - 1 };
  });

  const binary = Buffer.concat(binaryParts);
  const nodes = [{ name: "Armature", children: [] }];
  for (const boneName of LUNA_REQUIRED_BONES) {
    nodes.push({ name: boneName });
    nodes[0].children.push(nodes.length - 1);
  }
  nodes.push({ name: "Face", mesh: 0, skin: 0 });
  const skinJoints = LUNA_REQUIRED_BONES.map(boneName => nodes.findIndex(node => node.name === boneName));
  const document = {
    asset: { version: "2.0", generator: "LUNA skin quantize contract test" },
    scene: 0,
    scenes: [{ nodes: [0] }],
    nodes,
    skins: [{ joints: skinJoints, skeleton: 0 }],
    buffers: [{ byteLength: binary.length }],
    bufferViews,
    accessors,
    meshes: [{
      name: "LUNA_Body",
      extras: { targetNames: names },
      primitives: [{
        attributes: {
          POSITION: positionAccessor,
          TEXCOORD_0: quantizeUv ? uvAccessor : undefined,
          JOINTS_0: jointsAccessor,
          WEIGHTS_0: quantizeWeights ? weightsAccessor : undefined
        },
        targets
      }]
    }]
  };
  if (!quantizeUv) delete document.meshes[0].primitives[0].attributes.TEXCOORD_0;
  if (!quantizeWeights) delete document.meshes[0].primitives[0].attributes.WEIGHTS_0;

  const source = Buffer.from(JSON.stringify(document), "utf8");
  const jsonLength = Math.ceil(source.length / 4) * 4;
  const jsonChunk = Buffer.alloc(jsonLength, 0x20);
  source.copy(jsonChunk);
  const totalLength = 12 + 8 + jsonLength + 8 + binary.length;
  const output = Buffer.alloc(totalLength);
  output.writeUInt32LE(0x46546c67, 0);
  output.writeUInt32LE(2, 4);
  output.writeUInt32LE(totalLength, 8);
  output.writeUInt32LE(jsonLength, 12);
  output.writeUInt32LE(0x4e4f534a, 16);
  jsonChunk.copy(output, 20);
  output.writeUInt32LE(binary.length, 20 + jsonLength);
  output.writeUInt32LE(0x004e4942, 24 + jsonLength);
  binary.copy(output, 28 + jsonLength);
  return output;
}

function readGlbJson(bytes) {
  const jsonLength = bytes.readUInt32LE(12);
  return JSON.parse(bytes.subarray(20, 20 + jsonLength).toString("utf8").replace(/[\0 ]+$/g, "").trim());
}

describe("LUNA skin attribute quantizer", () => {
  it("quantizes float32 weights and texcoords while keeping the strict GLB contract valid", () => {
    const input = makeSkinGlb();
    const result = quantizeLunaSkinAttributes(input);
    expect(result.report.quantizedAttributeCount).toBe(2);
    expect(result.report.savingsBytes).toBeGreaterThan(0);
    expect(result.bytes.length).toBeLessThan(input.length);

    const document = readGlbJson(result.bytes);
    const attributes = document.meshes[0].primitives[0].attributes;
    const weights = document.accessors[attributes.WEIGHTS_0];
    expect(weights.componentType).toBe(UNSIGNED_BYTE);
    expect(weights.normalized).toBe(true);
    const uv = document.accessors[attributes.TEXCOORD_0];
    expect(uv.componentType).toBe(UNSIGNED_SHORT);
    expect(uv.normalized).toBe(true);

    const jsonLength = result.bytes.readUInt32LE(12);
    const binStart = 20 + jsonLength + 8;
    const weightView = document.bufferViews[weights.bufferView];
    const sum = [0, 1, 2, 3]
      .map(c => result.bytes[binStart + weightView.byteOffset + c])
      .reduce((a, b) => a + b, 0);
    expect(sum).toBe(255);

    const validated = inspectLunaGlb(result.bytes);
    expect(validated.valid).toBe(true);
    expect(validated.facial.arkitPresent).toBe(52);
    expect(validated.facial.visemesPresent).toBe(15);
  });

  it("rejects tiled UVs instead of silently wrapping them", () => {
    const input = makeSkinGlb({ uvOutOfRange: true });
    expect(() => quantizeLunaSkinAttributes(input)).toThrow(/outside \[0,1\]/);
  });

  it("is idempotent for already-quantized attributes", () => {
    const once = quantizeLunaSkinAttributes(makeSkinGlb());
    const twice = quantizeLunaSkinAttributes(once.bytes);
    expect(twice.report.alreadyQuantizedCount).toBe(2);
    expect(twice.report.quantizedAttributeCount).toBe(0);
    expect(twice.bytes.length).toBe(once.bytes.length);
    expect(inspectLunaGlb(twice.bytes).valid).toBe(true);
  });

  it("sparsifier passes through Blender's already-sparse morph accessors unchanged", () => {
    const dense = makeSkinGlb({ quantizeWeights: false, quantizeUv: false });
    const first = sparsifyMorphTargets(dense);
    expect(first.report.convertedAccessorCount).toBe(66);
    const second = sparsifyMorphTargets(first.bytes);
    expect(second.report.convertedAccessorCount).toBe(0);
    expect(second.report.alreadySparseCount).toBe(67);
    expect(second.bytes.length).toBe(first.bytes.length);
    expect(inspectLunaGlb(second.bytes).valid).toBe(true);
  });
});
