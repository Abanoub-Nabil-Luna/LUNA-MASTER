#!/usr/bin/env node
/**
 * Convert dense Float32 VEC3 morph POSITION accessors into legal glTF sparse
 * accessors. This preserves deformation values while shrinking ARKit plus
 * derived Oculus targets for VEIO's 10 MiB runtime budget.
 *
 * Usage:
 *   node scripts/sparsify-morph-targets.mjs input.glb output.glb
 */
import { readFile, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { inspectLunaGlb } from "../src/luna-glb-contract.js";

const GLB_MAGIC = 0x46546c67;
const JSON_CHUNK = 0x4e4f534a;
const BIN_CHUNK = 0x004e4942;
const MAX_MODEL_BYTES = 10 * 1024 * 1024;
const DEFAULT_EPSILON = 1e-9;

export function parseGlb(input) {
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

export function makeGlb(document, binary, extraChunks = []) {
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

function readDenseMorph(document, binary, accessorIndex, epsilon) {
  const accessor = document.accessors?.[accessorIndex];
  if (!accessor || accessor.type !== "VEC3" || accessor.componentType !== 5126 ||
      !Number.isInteger(accessor.count) || accessor.count <= 0 || accessor.sparse) {
    throw new Error("Morph accessor " + accessorIndex + " must be dense Float32 VEC3 before optimization.");
  }
  const view = document.bufferViews?.[accessor.bufferView];
  if (!view || (view.buffer ?? 0) !== 0 || !Number.isInteger(view.byteLength) || view.byteLength <= 0) {
    throw new Error("Morph accessor " + accessorIndex + " has no valid bufferView.");
  }
  const viewOffset = view.byteOffset ?? 0;
  const accessorOffset = accessor.byteOffset ?? 0;
  const stride = view.byteStride ?? 12;
  if (![viewOffset, accessorOffset, stride].every(Number.isInteger) ||
      viewOffset < 0 || accessorOffset < 0 || stride < 12 || stride % 4 !== 0 ||
      viewOffset % 4 !== 0 || accessorOffset % 4 !== 0) {
    throw new Error("Morph accessor " + accessorIndex + " has unsupported alignment or stride.");
  }
  const relativeEnd = accessorOffset + (accessor.count - 1) * stride + 12;
  if (relativeEnd > view.byteLength || viewOffset + view.byteLength > binary.length) {
    throw new Error("Morph accessor " + accessorIndex + " exceeds its declared bufferView.");
  }
  const indices = [];
  const values = [];
  const originalBytes = accessor.count * 12;
  for (let i = 0; i < accessor.count; i += 1) {
    const start = viewOffset + accessorOffset + i * stride;
    const x = binary.readFloatLE(start);
    const y = binary.readFloatLE(start + 4);
    const z = binary.readFloatLE(start + 8);
    if (![x, y, z].every(Number.isFinite)) {
      throw new Error("Morph accessor " + accessorIndex + " contains non-finite values.");
    }
    if (Math.max(Math.abs(x), Math.abs(y), Math.abs(z)) > epsilon) {
      indices.push(i);
      values.push(x, y, z);
    }
  }
  return { accessor, indices, values, originalBytes };
}

export function appendAligned(parts, cursor, bytes, alignment = 4) {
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
      throw new Error("Only a single embedded GLB buffer is supported by the morph optimizer.");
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

export function sparsifyMorphTargets(input, { epsilon = DEFAULT_EPSILON } = {}) {
  if (!(epsilon >= 0) || !Number.isFinite(epsilon)) {
    throw new TypeError("epsilon must be a finite non-negative number.");
  }
  const parsed = parseGlb(input);
  const document = parsed.document;
  const bufferViews = document.bufferViews ?? (document.bufferViews = []);
  const processed = new Set();
  const parts = [parsed.binary];
  let cursor = parsed.binary.length;
  const report = {
    targetCount: 0,
    convertedAccessorCount: 0,
    alreadySparseCount: 0,
    neutralTargetCount: 0,
    totalDenseBytesRead: 0,
    totalSparseBytesWritten: 0,
    affectedVertexCount: 0,
    targets: []
  };

  for (let meshIndex = 0; meshIndex < (document.meshes ?? []).length; meshIndex += 1) {
    const mesh = document.meshes[meshIndex];
    const names = Array.isArray(mesh?.extras?.targetNames) ? mesh.extras.targetNames : [];
    for (let primitiveIndex = 0; primitiveIndex < (mesh?.primitives ?? []).length; primitiveIndex += 1) {
      const targets = mesh.primitives[primitiveIndex]?.targets ?? [];
      for (let targetIndex = 0; targetIndex < targets.length; targetIndex += 1) {
        const target = targets[targetIndex];
        if (!Number.isInteger(target?.POSITION)) {
          throw new Error("Morph target " + meshIndex + "/" + primitiveIndex + "/" + targetIndex + " has no POSITION accessor.");
        }
        report.targetCount += 1;
        const accessorIndex = target.POSITION;
        if (processed.has(accessorIndex)) continue;
        const targetName = names[targetIndex] || ("mesh" + meshIndex + ".primitive" + primitiveIndex + ".target" + targetIndex);
        const accessorForCheck = document.accessors?.[accessorIndex];
        if (accessorForCheck?.sparse || !Number.isInteger(accessorForCheck?.bufferView)) {
          report.alreadySparseCount = (report.alreadySparseCount ?? 0) + 1;
          report.targets.push({ name: targetName, alreadySparse: true });
          processed.add(accessorIndex);
          continue;
        }
        const extracted = readDenseMorph(document, parsed.binary, accessorIndex, epsilon);
        report.totalDenseBytesRead += extracted.originalBytes;
        const accessor = extracted.accessor;

        delete accessor.bufferView;
        delete accessor.byteOffset;
        delete accessor.min;
        delete accessor.max;

        if (extracted.indices.length === 0) {
          if (targetName !== "viseme_sil") {
            throw new Error("Morph '" + targetName + "' has no non-zero POSITION deltas; refusing to turn it into a placeholder.");
          }
          delete accessor.sparse;
          report.neutralTargetCount += 1;
          report.targets.push({ name: targetName, nonzeroVertices: 0, sparseBytes: 0 });
          processed.add(accessorIndex);
          continue;
        }

        let indexComponentType = 5125;
        let indexBytes = 4;
        if (accessor.count <= 256) {
          indexComponentType = 5121;
          indexBytes = 1;
        } else if (accessor.count <= 65536) {
          indexComponentType = 5123;
          indexBytes = 2;
        }
        const indicesBuffer = Buffer.alloc(extracted.indices.length * indexBytes);
        for (let i = 0; i < extracted.indices.length; i += 1) {
          const offset = i * indexBytes;
          if (indexComponentType === 5121) indicesBuffer.writeUInt8(extracted.indices[i], offset);
          else if (indexComponentType === 5123) indicesBuffer.writeUInt16LE(extracted.indices[i], offset);
          else indicesBuffer.writeUInt32LE(extracted.indices[i], offset);
        }
        const valuesBuffer = Buffer.alloc(extracted.values.length * 4);
        for (let i = 0; i < extracted.values.length; i += 1) {
          valuesBuffer.writeFloatLE(extracted.values[i], i * 4);
        }

        const indexAppend = appendAligned(parts, cursor, indicesBuffer, Math.min(indexBytes, 4));
        cursor = indexAppend.cursor;
        const indexViewIndex = bufferViews.length;
        bufferViews.push({
          buffer: 0,
          byteOffset: indexAppend.offset,
          byteLength: indicesBuffer.length
        });

        const valueAppend = appendAligned(parts, cursor, valuesBuffer, 4);
        cursor = valueAppend.cursor;
        const valueViewIndex = bufferViews.length;
        bufferViews.push({
          buffer: 0,
          byteOffset: valueAppend.offset,
          byteLength: valuesBuffer.length
        });

        accessor.sparse = {
          count: extracted.indices.length,
          indices: { bufferView: indexViewIndex, componentType: indexComponentType },
          values: { bufferView: valueViewIndex }
        };
        const sparseBytes = indicesBuffer.length + valuesBuffer.length;
        report.convertedAccessorCount += 1;
        report.totalSparseBytesWritten += sparseBytes;
        report.affectedVertexCount += extracted.indices.length;
        report.targets.push({
          name: targetName,
          nonzeroVertices: extracted.indices.length,
          sparseBytes
        });
        processed.add(accessorIndex);
      }
    }
  }

  if (report.convertedAccessorCount === 0 && report.neutralTargetCount === 0) {
    report.inputBytes = input.length;
    report.outputBytes = input.length;
    report.outputMiB = Number((input.length / (1024 * 1024)).toFixed(2));
    report.savingsBytes = 0;
    report.withinRuntimeBudget = input.length <= MAX_MODEL_BYTES;
    const passThroughValidation = inspectLunaGlb(input);
    report.validation = { valid: passThroughValidation.valid, issues: passThroughValidation.issues };
    return { bytes: input, report };
  }

  const appendedBinary = Buffer.concat(parts, cursor);
  const binary = compactBinaryBufferViews(document, appendedBinary);
  const bytes = makeGlb(document, binary, parsed.extraChunks);
  report.inputBytes = input.length;
  report.outputBytes = bytes.length;
  report.outputMiB = Number((bytes.length / (1024 * 1024)).toFixed(2));
  report.savingsBytes = report.totalDenseBytesRead - report.totalSparseBytesWritten;
  report.withinRuntimeBudget = bytes.length <= MAX_MODEL_BYTES;
  const validation = inspectLunaGlb(bytes);
  report.validation = { valid: validation.valid, issues: validation.issues };
  if (!validation.valid) {
    throw new Error("Optimized GLB failed VEIO contract:\n- " + validation.issues.join("\n- "));
  }
  if (!report.withinRuntimeBudget) {
    throw new Error("Optimized GLB is " + report.outputMiB + " MiB and exceeds VEIO's 10 MiB budget.");
  }
  return { bytes, report };
}

async function main() {
  const [inputPath, outputPath] = process.argv.slice(2);
  if (!inputPath || !outputPath) {
    throw new Error("Usage: node scripts/sparsify-morph-targets.mjs input.glb output.glb");
  }
  const input = await readFile(path.resolve(inputPath));
  const result = sparsifyMorphTargets(input);
  const resolvedOutput = path.resolve(outputPath);
  await writeFile(resolvedOutput + ".sparsify-report.json", JSON.stringify(result.report, null, 2), "utf8");
  await writeFile(resolvedOutput, result.bytes);
  console.log(JSON.stringify(result.report, null, 2));
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main().catch(error => {
    console.error("[VEIO morph sparsifier] " + (error?.stack ?? error?.message ?? String(error)));
    process.exitCode = 1;
  });
}
