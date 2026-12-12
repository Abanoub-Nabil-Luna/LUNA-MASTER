#!/usr/bin/env node
/**
 * Quantize LUNA GLB skin attributes from Float32 to the normalized integer
 * component types that the glTF 2.0 core spec allows for these attributes:
 * WEIGHTS_n to UNSIGNED_BYTE and TEXCOORD_n to UNSIGNED_SHORT. This keeps the
 * strict VEIO face contract untouched (POSITION and morph accessors are never
 * modified) while shrinking the model toward VEIO's 10 MiB runtime budget.
 *
 * Usage:
 *   node scripts/quantize-luna-skin-attributes.mjs input.glb output.glb
 */
import { readFile, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { inspectLunaGlb } from "../src/luna-glb-contract.js";

const GLB_MAGIC = 0x46546c67;
const JSON_CHUNK = 0x4e4f534a;
const BIN_CHUNK = 0x004e4942;
const MAX_MODEL_BYTES = 10 * 1024 * 1024;
const FLOAT = 5126;
const UNSIGNED_BYTE = 5121;
const UNSIGNED_SHORT = 5123;
const BOUNDS_EPSILON = 1e-4;

function parseGlb(input) {
  const bytes = Buffer.isBuffer(input) ? input : Buffer.from(input);
  if (bytes.length < 20 || bytes.readUInt32LE(0) !== GLB_MAGIC ||
      bytes.readUInt32LE(4) !== 2 || bytes.readUInt32LE(8) !== bytes.length) {
    throw new Error("Input is not a well-formed GLB 2.0 file.");
  }
  const chunks = [];
  let offset = 12;
  while (offset < bytes.length) {
    if (offset + 8 > bytes.length) throw new Error("Truncated GLB chunk header.");
    const length = bytes.readUInt32LE(offset);
    const type = bytes.readUInt32LE(offset + 4);
    offset += 8;
    if (length % 4 !== 0 || offset + length > bytes.length) {
      throw new Error("Invalid GLB chunk bounds or alignment.");
    }
    chunks.push({ type, data: bytes.subarray(offset, offset + length) });
    offset += length;
  }
  const jsonChunks = chunks.filter(chunk => chunk.type === JSON_CHUNK);
  const binChunks = chunks.filter(chunk => chunk.type === BIN_CHUNK);
  if (jsonChunks.length !== 1 || binChunks.length !== 1 || chunks[0]?.type !== JSON_CHUNK) {
    throw new Error("Expected one leading JSON chunk and one BIN chunk.");
  }
  const document = JSON.parse(jsonChunks[0].data.toString("utf8").replace(/[\u0000 ]+$/g, ""));
  if (!document || typeof document !== "object" || Array.isArray(document)) {
    throw new Error("Invalid glTF JSON document.");
  }
  const buffer = document.buffers?.[0];
  if (!buffer || buffer.uri || !Number.isInteger(buffer.byteLength) || buffer.byteLength <= 0 ||
      buffer.byteLength > binChunks[0].data.length || binChunks[0].data.length - buffer.byteLength > 3) {
    throw new Error("Expected one self-contained primary GLB buffer.");
  }
  return {
    document,
    binary: binChunks[0].data.subarray(0, buffer.byteLength),
    extraChunks: chunks.filter(chunk => chunk.type !== JSON_CHUNK && chunk.type !== BIN_CHUNK)
  };
}

function makeGlb(document, binary, extraChunks = []) {
  document.buffers[0].byteLength = binary.length;
  const json = Buffer.from(JSON.stringify(document), "utf8");
  const jsonLength = Math.ceil(json.length / 4) * 4;
  const jsonChunk = Buffer.alloc(jsonLength, 0x20);
  json.copy(jsonChunk);
  const binLength = Math.ceil(binary.length / 4) * 4;
  const binChunk = Buffer.alloc(binLength, 0);
  binary.copy(binChunk);
  const chunks = [
    { type: JSON_CHUNK, data: jsonChunk },
    { type: BIN_CHUNK, data: binChunk },
    ...extraChunks
  ];
  const totalLength = 12 + chunks.reduce((sum, chunk) => sum + 8 + chunk.data.length, 0);
  const output = Buffer.alloc(totalLength);
  output.writeUInt32LE(GLB_MAGIC, 0);
  output.writeUInt32LE(2, 4);
  output.writeUInt32LE(totalLength, 8);
  let offset = 12;
  for (const chunk of chunks) {
    output.writeUInt32LE(chunk.data.length, offset);
    output.writeUInt32LE(chunk.type, offset + 4);
    chunk.data.copy(output, offset + 8);
    offset += 8 + chunk.data.length;
  }
  return output;
}

function appendAligned(parts, cursor, bytes, alignment = 4) {
  const padding = (alignment - (cursor % alignment)) % alignment;
  if (padding) parts.push(Buffer.alloc(padding));
  const offset = cursor + padding;
  parts.push(bytes);
  return { offset, cursor: offset + bytes.length };
}

function compactBinaryBufferViews(document, binary) {
  const views = Array.isArray(document.bufferViews) ? document.bufferViews : [];
  const accessors = Array.isArray(document.accessors) ? document.accessors : [];
  const images = Array.isArray(document.images) ? document.images : [];
  const used = new Set();

  for (const accessor of accessors) {
    if (Number.isInteger(accessor?.bufferView)) used.add(accessor.bufferView);
    if (Number.isInteger(accessor?.sparse?.indices?.bufferView)) {
      used.add(accessor.sparse.indices.bufferView);
    }
    if (Number.isInteger(accessor?.sparse?.values?.bufferView)) {
      used.add(accessor.sparse.values.bufferView);
    }
  }
  for (const image of images) {
    if (Number.isInteger(image?.bufferView)) used.add(image.bufferView);
  }

  const remap = new Map();
  const compactViews = [];
  const parts = [];
  let cursor = 0;
  for (const oldIndex of [...used].sort((a, b) => a - b)) {
    const view = views[oldIndex];
    if (!view) throw new Error("A glTF object references missing bufferView " + oldIndex + ".");
    if ((view.buffer ?? 0) !== 0) {
      throw new Error("Only a single embedded GLB buffer is supported by the attribute quantizer.");
    }
    const offset = view.byteOffset ?? 0;
    const length = view.byteLength;
    if (!Number.isInteger(offset) || offset < 0 || !Number.isInteger(length) ||
        length <= 0 || offset + length > binary.length) {
      throw new Error("bufferView " + oldIndex + " has invalid byte bounds.");
    }
    const aligned = appendAligned(parts, cursor, binary.subarray(offset, offset + length), 4);
    cursor = aligned.cursor;
    const newIndex = compactViews.length;
    remap.set(oldIndex, newIndex);
    compactViews.push({ ...view, buffer: 0, byteOffset: aligned.offset });
  }

  const mapReference = (index, description) => {
    if (!Number.isInteger(index)) return index;
    const next = remap.get(index);
    if (!Number.isInteger(next)) {
      throw new Error("Could not remap " + description + " bufferView " + index + ".");
    }
    return next;
  };
  for (const accessor of accessors) {
    if (Number.isInteger(accessor?.bufferView)) {
      accessor.bufferView = mapReference(accessor.bufferView, "accessor");
    }
    if (Number.isInteger(accessor?.sparse?.indices?.bufferView)) {
      accessor.sparse.indices.bufferView = mapReference(
        accessor.sparse.indices.bufferView, "sparse indices"
      );
    }
    if (Number.isInteger(accessor?.sparse?.values?.bufferView)) {
      accessor.sparse.values.bufferView = mapReference(
        accessor.sparse.values.bufferView, "sparse values"
      );
    }
  }
  for (const image of images) {
    if (Number.isInteger(image?.bufferView)) {
      image.bufferView = mapReference(image.bufferView, "image");
    }
  }
  document.bufferViews = compactViews;
  return Buffer.concat(parts, cursor);
}

function readFloatVectors(document, binary, accessorIndex, componentCount) {
  const accessor = document.accessors?.[accessorIndex];
  if (!accessor || accessor.componentType !== FLOAT || accessor.sparse) {
    throw new Error("Accessor " + accessorIndex + " is not a dense Float32 accessor.");
  }
  const view = document.bufferViews?.[accessor.bufferView];
  if (!view || (view.buffer ?? 0) !== 0) {
    throw new Error("Accessor " + accessorIndex + " has no valid embedded bufferView.");
  }
  const elementSize = componentCount * 4;
  const stride = Number.isInteger(view.byteStride) && view.byteStride >= elementSize
    ? view.byteStride
    : elementSize;
  const base = (view.byteOffset ?? 0) + (accessor.byteOffset ?? 0);
  const end = base + (accessor.count - 1) * stride + elementSize;
  if (base < 0 || end > binary.length) {
    throw new Error("Accessor " + accessorIndex + " exceeds its bufferView bounds.");
  }
  const vectors = [];
  for (let i = 0; i < accessor.count; i += 1) {
    const start = base + i * stride;
    const vector = [];
    for (let c = 0; c < componentCount; c += 1) {
      const value = binary.readFloatLE(start + c * 4);
      if (!Number.isFinite(value)) {
        throw new Error("Accessor " + accessorIndex + " contains non-finite values.");
      }
      vector.push(value);
    }
    vectors.push(vector);
  }
  return vectors;
}

function quantizeWeights(vectors) {
  const bytes = Buffer.alloc(vectors.length * 4);
  let clamped = 0;
  for (let i = 0; i < vectors.length; i += 1) {
    const q = [];
    for (let c = 0; c < 4; c += 1) {
      let value = vectors[i][c];
      if (value < 0 || value > 1) {
        clamped += 1;
        value = Math.min(1, Math.max(0, value));
      }
      q.push(Math.round(value * 255));
    }
    const remainder = 255 - q.reduce((sum, value) => sum + value, 0);
    if (remainder !== 0) {
      let maxIndex = 0;
      for (let c = 1; c < 4; c += 1) {
        if (q[c] > q[maxIndex]) maxIndex = c;
      }
      q[maxIndex] = Math.min(255, Math.max(0, q[maxIndex] + remainder));
    }
    for (let c = 0; c < 4; c += 1) {
      bytes.writeUInt8(q[c], i * 4 + c);
    }
  }
  return { bytes, clamped };
}

function quantizeTexCoords(vectors, accessorIndex) {
  const bytes = Buffer.alloc(vectors.length * 4);
  let clamped = 0;
  for (let i = 0; i < vectors.length; i += 1) {
    for (let c = 0; c < 2; c += 1) {
      const value = vectors[i][c];
      if (value < -BOUNDS_EPSILON || value > 1 + BOUNDS_EPSILON) {
        throw new Error(
          "Accessor " + accessorIndex + " has TEXCOORD outside [0,1] (" + value + "); " +
          "tiled UVs cannot be quantized to UNSIGNED_SHORT without tiling support."
        );
      }
      if (value < 0 || value > 1) clamped += 1;
      const bounded = Math.min(1, Math.max(0, value));
      bytes.writeUInt16LE(Math.round(bounded * 65535), i * 4 + c * 2);
    }
  }
  return { bytes, clamped };
}

export function quantizeLunaSkinAttributes(input) {
  const parsed = parseGlb(input);
  const document = parsed.document;
  const bufferViews = document.bufferViews ?? (document.bufferViews = []);
  const parts = [parsed.binary];
  let cursor = parsed.binary.length;
  const report = {
    quantizedAttributeCount: 0,
    alreadyQuantizedCount: 0,
    clampedComponentCount: 0,
    totalBytesBefore: 0,
    totalBytesAfter: 0,
    attributes: []
  };

  const entries = [];
  for (let meshIndex = 0; meshIndex < (document.meshes ?? []).length; meshIndex += 1) {
    const mesh = document.meshes[meshIndex];
    for (let primitiveIndex = 0; primitiveIndex < (mesh?.primitives ?? []).length; primitiveIndex += 1) {
      const attributes = mesh.primitives[primitiveIndex]?.attributes ?? {};
      for (const [name, accessorIndex] of Object.entries(attributes)) {
        if (!name.startsWith("WEIGHTS_") && !name.startsWith("TEXCOORD_")) continue;
        entries.push({ meshIndex, primitiveIndex, name, accessorIndex });
      }
    }
  }

  for (const entry of entries) {
    const accessor = document.accessors?.[entry.accessorIndex];
    if (!accessor) throw new Error("Attribute " + entry.name + " references a missing accessor.");
    const isWeights = entry.name.startsWith("WEIGHTS_");
    const expectedType = isWeights ? "VEC4" : "VEC2";
    const targetComponentType = isWeights ? UNSIGNED_BYTE : UNSIGNED_SHORT;
    const bytesPerElement = isWeights ? 4 : 4;
    if (accessor.componentType !== FLOAT || accessor.type !== expectedType) {
      if (accessor.componentType === targetComponentType && accessor.normalized === true) {
        report.alreadyQuantizedCount += 1;
        continue;
      }
      throw new Error(
        "Attribute " + entry.name + " has unsupported layout (componentType " +
        accessor.componentType + ", type " + accessor.type + ")."
      );
    }
    if (Number.isInteger(accessor.byteOffset) && accessor.byteOffset !== 0) {
      throw new Error("Attribute " + entry.name + " uses an unsupported accessor byteOffset.");
    }

    const vectors = readFloatVectors(document, parsed.binary, entry.accessorIndex, expectedType === "VEC4" ? 4 : 2);
    const quantized = isWeights
      ? quantizeWeights(vectors)
      : quantizeTexCoords(vectors, entry.accessorIndex);
    report.clampedComponentCount += quantized.clamped;

    const bytesBefore = accessor.count * (expectedType === "VEC4" ? 16 : 8);
    const bytesAfter = accessor.count * bytesPerElement;
    const append = appendAligned(parts, cursor, quantized.bytes, 4);
    cursor = append.cursor;
    const viewIndex = bufferViews.length;
    bufferViews.push({ buffer: 0, byteOffset: append.offset, byteLength: quantized.bytes.length });

    accessor.componentType = targetComponentType;
    accessor.normalized = true;
    accessor.bufferView = viewIndex;
    delete accessor.byteOffset;
    delete accessor.min;
    delete accessor.max;

    report.quantizedAttributeCount += 1;
    report.totalBytesBefore += bytesBefore;
    report.totalBytesAfter += bytesAfter;
    report.attributes.push({
      mesh: entry.meshIndex,
      primitive: entry.primitiveIndex,
      attribute: entry.name,
      accessorIndex: entry.accessorIndex,
      from: "FLOAT " + expectedType,
      to: (isWeights ? "UNSIGNED_BYTE" : "UNSIGNED_SHORT") + " " + expectedType + " (normalized)",
      bytesBefore,
      bytesAfter
    });
  }

  const appendedBinary = Buffer.concat(parts, cursor);
  const binary = compactBinaryBufferViews(document, appendedBinary);
  const bytes = makeGlb(document, binary, parsed.extraChunks);
  report.inputBytes = input.length;
  report.outputBytes = bytes.length;
  report.outputMiB = Number((bytes.length / (1024 * 1024)).toFixed(2));
  report.savingsBytes = report.totalBytesBefore - report.totalBytesAfter;
  report.withinRuntimeBudget = bytes.length <= MAX_MODEL_BYTES;
  const validation = inspectLunaGlb(bytes);
  report.validation = { valid: validation.valid, issues: validation.issues };
  if (!validation.valid) {
    throw new Error("Quantized GLB failed VEIO contract:\n- " + validation.issues.join("\n- "));
  }
  if (!report.withinRuntimeBudget) {
    throw new Error(
      "Quantized GLB is " + report.outputMiB + " MiB and exceeds VEIO's 10 MiB budget."
    );
  }
  return { bytes, report };
}

async function main() {
  const [inputPath, outputPath] = process.argv.slice(2);
  if (!inputPath || !outputPath) {
    throw new Error("Usage: node scripts/quantize-luna-skin-attributes.mjs input.glb output.glb");
  }
  const input = await readFile(path.resolve(inputPath));
  const result = quantizeLunaSkinAttributes(input);
  const resolvedOutput = path.resolve(outputPath);
  await writeFile(resolvedOutput + ".quantize-report.json", JSON.stringify(result.report, null, 2), "utf8");
  await writeFile(resolvedOutput, result.bytes);
  console.log(JSON.stringify(result.report, null, 2));
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main().catch(error => {
    console.error("[VEIO attribute quantizer] " + (error?.stack ?? error?.message ?? String(error)));
    process.exitCode = 1;
  });
}
