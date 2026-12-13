/**
 * Real conversion of the pinned Aria Photorealistic GLB into a VEIO LUNA
 * candidate. Every step preserves authored deformation data:
 *
 * - the rig root is renamed to the TalkingHead-expected "Armature";
 * - missing Oculus visemes are retargeted from the model's real phoneme
 *   shapes (target slots sharing the source accessor — no fabricated deltas);
 * - zero-delta dead targets are removed (they carry no deformation data);
 * - opaque color/roughness textures are recompressed and oversized textures
 *   are downscaled so the candidate fits VEIO's 10 MiB runtime budget.
 */
import { parseGlb, makeGlb } from "./sparsify-morph-targets.mjs";

const ARIA_ROOT_NODE = "Human.rig";
const TALKINGHEAD_ROOT_NODE = "Armature";

// Missing Oculus visemes retargeted from the model's real phoneme-named
// shapes. Each entry adds a target slot sharing the source accessor, so the
// phoneme target itself stays intact.
export const ARIA_VISEME_RETARGETS = Object.freeze([
  { viseme: "viseme_DD", source: "d_t_n_19", basis: "d/t/n cluster shape" },
  { viseme: "viseme_nn", source: "d_t_n_19", basis: "d/t/n cluster shape (shared)" },
  { viseme: "viseme_SS", source: "s_z_15", basis: "s/z cluster shape" },
  { viseme: "viseme_CH", source: "sh_ch_jh_zh_16", basis: "sh/ch/j/zh cluster shape" },
  { viseme: "viseme_RR", source: "r_13", basis: "r shape" }
]);

// viseme_sil is the contract's allowed neutral target and tongueOut is kept
// as authored truth on tongue-less models; any other zero-delta target is
// dead data (MakeHuman corrective combos, duplicate sil shapes) and is
// removed only after measuring that it truly carries no deformation.
const KEEP_NEUTRAL_TARGETS = new Set(["viseme_sil", "tongueOut"]);

function targetNames(document, meshIndex = 0) {
  return document.meshes?.[meshIndex]?.extras?.targetNames ?? [];
}

function accessorMaxAbsDelta(document, binary, accessorIndex) {
  const accessor = document.accessors?.[accessorIndex];
  if (!accessor || accessor.type !== "VEC3" || accessor.componentType !== 5126) return null;
  if (accessor.sparse) {
    // Sparse morph targets carry only their non-zero deltas; the untouched
    // vertices are zero by definition of the sparsified representation.
    const values = accessor.sparse.values;
    const view = document.bufferViews?.[values.bufferView];
    if (!view) return null;
    const base = view.byteOffset ?? 0;
    let maxAbs = 0;
    for (let i = 0; i < accessor.sparse.count; i += 1) {
      for (let c = 0; c < 3; c += 1) {
        const value = binary.readFloatLE(base + i * 12 + c * 4);
        if (!Number.isFinite(value)) return null;
        maxAbs = Math.max(maxAbs, Math.abs(value));
      }
    }
    return maxAbs;
  }
  const view = document.bufferViews?.[accessor.bufferView];
  if (!view) return null;
  const base = view.byteOffset ?? 0;
  const offset = accessor.byteOffset ?? 0;
  let maxAbs = 0;
  for (let i = 0; i < accessor.count; i += 1) {
    const start = base + offset + i * 12;
    for (let c = 0; c < 3; c += 1) {
      const value = binary.readFloatLE(start + c * 4);
      if (!Number.isFinite(value)) return null;
      maxAbs = Math.max(maxAbs, Math.abs(value));
    }
  }
  return maxAbs;
}

function renameRigRoot(document, audit) {
  const roots = document.scenes?.[document.scene ?? 0]?.nodes ?? [];
  const rootIndex = roots.find(index => document.nodes[index]?.name === ARIA_ROOT_NODE);
  if (rootIndex === undefined) {
    throw new Error("Expected a scene root node '" + ARIA_ROOT_NODE + "' in the Aria GLB.");
  }
  document.nodes[rootIndex].name = TALKINGHEAD_ROOT_NODE;
  audit.armatureRename = { from: ARIA_ROOT_NODE, to: TALKINGHEAD_ROOT_NODE, nodeIndex: rootIndex };
}

function retargetVisemes(document, binary, audit) {
  const mesh = document.meshes[0];
  const names = mesh.extras.targetNames;
  const primitive = mesh.primitives[0];
  const auditEntries = [];
  for (const { viseme, source, basis } of ARIA_VISEME_RETARGETS) {
    if (names.includes(viseme)) {
      auditEntries.push({ viseme, action: "already-present", source });
      continue;
    }
    const sourceIndex = names.indexOf(source);
    if (sourceIndex === -1) {
      throw new Error("Aria viseme retarget source '" + source + "' is missing from the face mesh targets.");
    }
    const sourceAccessor = primitive.targets[sourceIndex]?.POSITION;
    const maxAbs = accessorMaxAbsDelta(document, binary, sourceAccessor);
    if (maxAbs === null || maxAbs <= 0) {
      throw new Error("Aria viseme retarget source '" + source + "' has no real deformation data.");
    }
    names.push(viseme);
    primitive.targets.push({ POSITION: sourceAccessor });
    auditEntries.push({
      viseme,
      action: "retargeted",
      source,
      basis,
      sharedAccessor: sourceAccessor,
      sourceMaxAbsDelta: maxAbs
    });
  }
  audit.visemeRetargets = auditEntries;
}

function removeDeadTargets(document, binary, audit) {
  const mesh = document.meshes[0];
  const names = mesh.extras.targetNames;
  const primitive = mesh.primitives[0];
  const keepNames = [];
  const keepTargets = [];
  const keepWeights = Array.isArray(primitive.weights) ? [] : undefined;
  const removed = [];
  for (let i = 0; i < names.length; i += 1) {
    const name = names[i];
    if (KEEP_NEUTRAL_TARGETS.has(name)) {
      keepNames.push(name);
      keepTargets.push(primitive.targets[i]);
      if (keepWeights) keepWeights.push(primitive.weights?.[i] ?? 0);
      continue;
    }
    const maxAbs = accessorMaxAbsDelta(document, binary, primitive.targets[i]?.POSITION);
    if (maxAbs === null) {
      throw new Error("Could not measure deformation data of target '" + name + "'.");
    }
    if (maxAbs > 0) {
      keepNames.push(name);
      keepTargets.push(primitive.targets[i]);
      if (keepWeights) keepWeights.push(primitive.weights?.[i] ?? 0);
      continue;
    }
    removed.push({ name, accessorIndex: primitive.targets[i]?.POSITION ?? null, maxAbsDelta: 0 });
  }
  mesh.extras.targetNames = keepNames;
  primitive.targets = keepTargets;
  if (keepWeights) primitive.weights = keepWeights;
  audit.removedDeadTargets = removed;
}

function inspectTongueOut(document, binary, audit) {
  const names = targetNames(document);
  const index = names.indexOf("tongueOut");
  if (index === -1) {
    audit.tongueOut = { present: false };
    return;
  }
  const accessorIndex = document.meshes[0].primitives[0].targets[index]?.POSITION;
  const maxAbs = accessorMaxAbsDelta(document, binary, accessorIndex);
  const hasTongueGeometry = (document.meshes ?? []).some(mesh =>
    /tongue/i.test(String(mesh?.name ?? ""))
  );
  audit.tongueOut = {
    present: true,
    hasDeformationData: maxAbs === null ? null : maxAbs > 0,
    hasTongueGeometry
  };
}

function relayoutBinary(document, binary, overrides = new Map()) {
  const views = Array.isArray(document.bufferViews) ? document.bufferViews : [];
  const used = new Set();
  for (const accessor of document.accessors ?? []) {
    if (Number.isInteger(accessor?.bufferView)) used.add(accessor.bufferView);
    if (Number.isInteger(accessor?.sparse?.indices?.bufferView)) used.add(accessor.sparse.indices.bufferView);
    if (Number.isInteger(accessor?.sparse?.values?.bufferView)) used.add(accessor.sparse.values.bufferView);
  }
  for (const image of document.images ?? []) {
    if (Number.isInteger(image?.bufferView)) used.add(image.bufferView);
  }
  for (const index of [...used].sort((a, b) => a - b)) {
    const view = views[index];
    if (!view || (view.buffer ?? 0) !== 0) {
      throw new Error("bufferView " + index + " is missing or not stored in the primary GLB buffer.");
    }
  }
  const remap = new Map();
  const compactViews = [];
  const parts = [];
  let cursor = 0;
  for (const oldIndex of [...used].sort((a, b) => a - b)) {
    const view = views[oldIndex];
    const bytes = overrides.get(oldIndex) ?? (() => {
      const offset = view.byteOffset ?? 0;
      return binary.subarray(offset, offset + view.byteLength);
    })();
    const padding = (4 - (cursor % 4)) % 4;
    if (padding) parts.push(Buffer.alloc(padding));
    cursor += padding;
    parts.push(bytes);
    remap.set(oldIndex, compactViews.length);
    compactViews.push({ ...view, buffer: 0, byteOffset: cursor, byteLength: bytes.length });
    cursor += bytes.length;
  }
  const remapAccessor = accessor => {
    if (!accessor) return;
    if (Number.isInteger(accessor.bufferView)) accessor.bufferView = remap.get(accessor.bufferView);
    if (Number.isInteger(accessor.sparse?.indices?.bufferView)) {
      accessor.sparse.indices.bufferView = remap.get(accessor.sparse.indices.bufferView);
    }
    if (Number.isInteger(accessor.sparse?.values?.bufferView)) {
      accessor.sparse.values.bufferView = remap.get(accessor.sparse.values.bufferView);
    }
  };
  for (const accessor of document.accessors ?? []) remapAccessor(accessor);
  for (const image of document.images ?? []) {
    if (Number.isInteger(image?.bufferView)) image.bufferView = remap.get(image.bufferView);
  }
  document.bufferViews = compactViews;
  return Buffer.concat(parts, cursor);
}

// three.js removed morphNormals in r150: only POSITION morph deltas are
// consumed at runtime, so NORMAL/other target keys are dead weight for VEIO.
// Dropping them preserves every POSITION deformation the renderer can use.
function dropMorphNormalDeltas(document, audit) {
  let removed = 0;
  for (const mesh of document.meshes ?? []) {
    for (const primitive of mesh.primitives ?? []) {
      for (const target of primitive.targets ?? []) {
        for (const key of Object.keys(target)) {
          if (key === "POSITION") continue;
          delete target[key];
          removed += 1;
        }
      }
    }
  }
  audit.morphNormalDeltaKeysRemoved = removed;
}

function removeOrphanAccessors(document, audit) {
  // Dead morph targets leave their accessors and bufferViews referenced but
  // unusable; garbage-collect them so the binary relayout can drop the bytes.
  const referenced = new Set();
  const mark = index => { if (Number.isInteger(index)) referenced.add(index); };
  for (const mesh of document.meshes ?? []) {
    for (const primitive of mesh.primitives ?? []) {
      Object.values(primitive.attributes ?? {}).forEach(mark);
      mark(primitive.indices);
      for (const target of primitive.targets ?? []) Object.values(target).forEach(mark);
    }
  }
  for (const animation of document.animations ?? []) {
    for (const sampler of animation.samplers ?? []) {
      mark(sampler.input);
      mark(sampler.output);
    }
  }
  for (const skin of document.skins ?? []) mark(skin.inverseBindMatrices);
  const remap = new Map();
  const kept = [];
  (document.accessors ?? []).forEach((accessor, index) => {
    if (referenced.has(index)) {
      remap.set(index, kept.length);
      kept.push(accessor);
    }
  });
  audit.removedOrphanAccessors = (document.accessors?.length ?? 0) - kept.length;
  document.accessors = kept;
  const remapIndex = index => (Number.isInteger(index) ? remap.get(index) : index);
  for (const mesh of document.meshes ?? []) {
    for (const primitive of mesh.primitives ?? []) {
      for (const key of Object.keys(primitive.attributes ?? {})) {
        primitive.attributes[key] = remapIndex(primitive.attributes[key]);
      }
      if (Number.isInteger(primitive.indices)) primitive.indices = remapIndex(primitive.indices);
      for (const target of primitive.targets ?? []) {
        for (const key of Object.keys(target)) target[key] = remapIndex(target[key]);
      }
    }
  }
  for (const animation of document.animations ?? []) {
    for (const sampler of animation.samplers ?? []) {
      sampler.input = remapIndex(sampler.input);
      sampler.output = remapIndex(sampler.output);
    }
  }
  for (const skin of document.skins ?? []) {
    if (Number.isInteger(skin.inverseBindMatrices)) skin.inverseBindMatrices = remapIndex(skin.inverseBindMatrices);
  }
}

function imageRoleMap(document) {
  const roles = {};
  for (const material of document.materials ?? []) {
    const pbr = material.pbrMetallicRoughness ?? {};
    if (pbr.baseColorTexture) roles[pbr.baseColorTexture.index] = { role: "baseColor", alpha: material.alphaMode !== undefined && material.alphaMode !== "OPAQUE" };
    if (pbr.metallicRoughnessTexture) roles[pbr.metallicRoughnessTexture.index] = { role: "metallicRoughness", alpha: false };
    if (material.normalTexture) roles[material.normalTexture.index] = { role: "normal", alpha: false };
    if (material.emissiveTexture) roles[material.emissiveTexture.index] = { role: "emissive", alpha: false };
    if (material.occlusionTexture) roles[material.occlusionTexture.index] = { role: "occlusion", alpha: false };
  }
  return roles;
}

async function transcodeImage(bytes, role, sharp, auditEntry) {
  const pipeline = sharp(bytes, { failOn: "none" });
  const meta = await pipeline.metadata();
  const maxDimension = 1024;
  const resized = meta.width > maxDimension || meta.height > maxDimension
    ? pipeline.resize({ width: maxDimension, height: maxDimension, fit: "inside" })
    : pipeline;
  if (role === "normal") {
    const png = await resized.png({ compressionLevel: 9 }).toBuffer({ resolveWithObject: true });
    const after = { mimeType: "image/png", bytes: png.data.length, width: png.info.width, height: png.info.height };
    auditEntry.after = after;
    return { mimeType: "image/png", data: png.data, after };
  }
  const jpeg = await resized.jpeg({ quality: 85, chromaSubsampling: "4:2:0" }).toBuffer({ resolveWithObject: true });
  const after = { mimeType: "image/jpeg", bytes: jpeg.data.length, width: jpeg.info.width, height: jpeg.info.height };
  auditEntry.after = after;
  return { mimeType: "image/jpeg", data: jpeg.data, after };
}

export async function collectTextureOverrides(document, binary, sharp, audit) {
  const roles = imageRoleMap(document);
  const overrides = new Map();
  const entries = [];
  for (const [imageIndex, image] of (document.images ?? []).entries()) {
    if (!Number.isInteger(image?.bufferView)) continue;
    const view = document.bufferViews[image.bufferView];
    const raw = binary.subarray(view.byteOffset ?? 0, (view.byteOffset ?? 0) + view.byteLength);
    const before = {
      index: imageIndex,
      mimeType: image.mimeType,
      bytes: view.byteLength,
      textureRole: roles[imageIndex]?.role ?? "unused",
      preservesAlpha: roles[imageIndex]?.alpha ?? false
    };
    let result;
    if (before.preservesAlpha) {
      const resized = await sharp(raw, { failOn: "none" })
        .resize({ width: 1024, height: 1024, fit: "inside" })
        .png({ compressionLevel: 9, palette: true })
        .toBuffer({ resolveWithObject: true });
      result = {
        mimeType: "image/png",
        data: resized.data,
        after: { mimeType: "image/png", bytes: resized.data.length, width: resized.info.width, height: resized.info.height }
      };
    } else {
      result = await transcodeImage(raw, before.textureRole, sharp, before);
    }
    if (result.data.length >= before.bytes) {
      // Never let a re-encode grow the asset; keep the authored bytes instead.
      result = { mimeType: before.mimeType, data: raw, after: { mimeType: before.mimeType, bytes: before.bytes, keptOriginal: true } };
    }
    entries.push({ ...before, after: result.after });
    image.mimeType = result.mimeType;
    overrides.set(image.bufferView, result.data);
  }
  audit.textures = {
    beforeTotalBytes: entries.reduce((sum, entry) => sum + entry.bytes, 0),
    afterTotalBytes: entries.reduce((sum, entry) => sum + entry.after.bytes, 0),
    entries
  };
  return overrides;
}

export async function buildAriaAvatar(input, sharp) {
  const parsed = parseGlb(input);
  const document = parsed.document;
  const audit = {};
  renameRigRoot(document, audit);
  retargetVisemes(document, parsed.binary, audit);
  removeDeadTargets(document, parsed.binary, audit);
  inspectTongueOut(document, parsed.binary, audit);
  dropMorphNormalDeltas(document, audit);
  removeOrphanAccessors(document, audit);
  const textureOverrides = await collectTextureOverrides(document, parsed.binary, sharp, audit);
  const binary = relayoutBinary(document, parsed.binary, textureOverrides);
  const bytes = makeGlb(document, binary, parsed.extraChunks);
  return { bytes, audit };
}
