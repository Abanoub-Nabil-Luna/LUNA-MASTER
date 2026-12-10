/**
 * Strict, read-only GLB contract inspection for the production LUNA character.
 *
 * A morph name alone is not sufficient: the corresponding glTF target must
 * contain non-zero deformation data. This catches neutral placeholder keys
 * emitted by some authoring pipelines.
 */

export const LUNA_ARKIT_CHANNELS = Object.freeze([
  "browDownLeft", "browDownRight", "browInnerUp", "browOuterUpLeft",
  "browOuterUpRight", "cheekPuff", "cheekSquintLeft", "cheekSquintRight",
  "eyeBlinkLeft", "eyeBlinkRight", "eyeLookDownLeft", "eyeLookDownRight",
  "eyeLookInLeft", "eyeLookInRight", "eyeLookOutLeft", "eyeLookOutRight",
  "eyeLookUpLeft", "eyeLookUpRight", "eyeSquintLeft", "eyeSquintRight",
  "eyeWideLeft", "eyeWideRight", "jawForward", "jawLeft", "jawOpen", "jawRight",
  "mouthClose", "mouthDimpleLeft", "mouthDimpleRight", "mouthFrownLeft",
  "mouthFrownRight", "mouthFunnel", "mouthLeft", "mouthLowerDownLeft",
  "mouthLowerDownRight", "mouthPressLeft", "mouthPressRight", "mouthPucker",
  "mouthRight", "mouthRollLower", "mouthRollUpper", "mouthShrugLower",
  "mouthShrugUpper", "mouthSmileLeft", "mouthSmileRight", "mouthStretchLeft",
  "mouthStretchRight", "mouthUpperUpLeft", "mouthUpperUpRight", "noseSneerLeft",
  "noseSneerRight", "tongueOut"
]);

export const LUNA_VISEME_CHANNELS = Object.freeze([
  "viseme_sil", "viseme_PP", "viseme_FF", "viseme_TH", "viseme_DD",
  "viseme_kk", "viseme_CH", "viseme_SS", "viseme_nn", "viseme_RR",
  "viseme_aa", "viseme_E", "viseme_I", "viseme_O", "viseme_U"
]);

export const LUNA_REQUIRED_BONES = Object.freeze([
  "Hips", "Spine", "Spine1", "Spine2", "Neck", "Head", "LeftEye", "RightEye",
  "LeftShoulder", "RightShoulder", "LeftArm", "RightArm", "LeftForeArm",
  "RightForeArm", "LeftHand", "RightHand", "LeftUpLeg", "RightUpLeg",
  "LeftLeg", "RightLeg", "LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase"
]);

// TalkingHead's custom chestInhale channel scales these rig bones; it is not
// a facial morph target that must be exported by the character authoring tool.
export const LUNA_BREATHING_SUPPORT_BONES = Object.freeze([
  "Spine1",
  "Neck",
  "LeftArm",
  "RightArm"
]);

const GLB_MAGIC = 0x46546c67;
const JSON_CHUNK = 0x4e4f534a;
const BIN_CHUNK = 0x004e4942;
const MAX_MODEL_BYTES = 10 * 1024 * 1024;
const MORPH_EPSILON = 1e-7;

const COMPONENT_INFO = {
  5120: { bytes: 1, read: (view, offset) => view.getInt8(offset) },
  5121: { bytes: 1, read: (view, offset) => view.getUint8(offset) },
  5122: { bytes: 2, read: (view, offset) => view.getInt16(offset, true) },
  5123: { bytes: 2, read: (view, offset) => view.getUint16(offset, true) },
  5125: { bytes: 4, read: (view, offset) => view.getUint32(offset, true) },
  5126: { bytes: 4, read: (view, offset) => view.getFloat32(offset, true) }
};

const TYPE_COMPONENTS = {
  SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4,
  MAT2: 4, MAT3: 9, MAT4: 16
};

function decodeDataUri(uri) {
  const match = /^data:([^,]*?),(.*)$/s.exec(uri || "");
  if (!match) return null;
  const metadata = match[1] || "";
  try {
    return /;base64/i.test(metadata)
      ? Buffer.from(match[2], "base64")
      : Buffer.from(decodeURIComponent(match[2]), "utf8");
  } catch {
    return null;
  }
}

function readGlbChunks(bytes) {
  if (bytes.length < 20) throw new Error("The file is too small to be a GLB 2.0 model.");
  if (bytes.readUInt32LE(0) !== GLB_MAGIC) throw new Error("The file magic is not glTF.");
  if (bytes.readUInt32LE(4) !== 2) throw new Error("Only binary glTF 2.0 is supported.");
  if (bytes.readUInt32LE(8) !== bytes.length) throw new Error("The GLB declared length does not match the file size.");

  const chunks = [];
  let offset = 12;
  while (offset < bytes.length) {
    if (offset + 8 > bytes.length) throw new Error("A GLB chunk header is truncated.");
    const length = bytes.readUInt32LE(offset);
    const type = bytes.readUInt32LE(offset + 4);
    offset += 8;
    if (length % 4 !== 0 || offset + length > bytes.length) {
      throw new Error("A GLB chunk has an invalid length or alignment.");
    }
    chunks.push({ type, data: bytes.subarray(offset, offset + length) });
    offset += length;
  }

  const jsonChunks = chunks.filter(chunk => chunk.type === JSON_CHUNK);
  if (jsonChunks.length !== 1) throw new Error("A GLB must contain exactly one JSON chunk.");
  const binChunks = chunks.filter(chunk => chunk.type === BIN_CHUNK);
  if (binChunks.length > 1) throw new Error("The model contains more than one BIN chunk.");

  if (chunks[0]?.type !== JSON_CHUNK) {
    throw new Error("The first GLB chunk must be the JSON chunk.");
  }
  const jsonText = jsonChunks[0].data.toString("utf8").replace(/[\u0000 ]+$/g, "");
  const document = JSON.parse(jsonText);
  if (!document || typeof document !== "object" || Array.isArray(document)) {
    throw new Error("The GLB JSON chunk must contain a glTF document object.");
  }
  return { document, binary: binChunks[0]?.data || null };
}

function getBufferBytes(document, binary, index = 0) {
  const buffer = document.buffers?.[index];
  if (!buffer) return null;
  if (!buffer.uri) return index === 0 ? binary : null;
  if (String(buffer.uri).startsWith("data:")) return decodeDataUri(buffer.uri);
  return null;
}

function getAccessorLayout(document, binary, accessorIndex) {
  const accessors = Array.isArray(document.accessors) ? document.accessors : [];
  const bufferViews = Array.isArray(document.bufferViews) ? document.bufferViews : [];
  const buffers = Array.isArray(document.buffers) ? document.buffers : [];
  const accessor = accessors[accessorIndex];
  if (!accessor || accessor.sparse || !Number.isInteger(accessor.count) || accessor.count <= 0) {
    return null;
  }

  const bufferView = bufferViews[accessor.bufferView];
  if (!bufferView || !Number.isInteger(bufferView.byteLength) || bufferView.byteLength <= 0) {
    return null;
  }

  const bufferIndex = Number.isInteger(bufferView.buffer) ? bufferView.buffer : 0;
  const buffer = buffers[bufferIndex];
  if (!buffer || !Number.isInteger(buffer.byteLength) || buffer.byteLength <= 0) return null;
  const bytes = getBufferBytes(document, binary, bufferIndex);
  if (!bytes || buffer.byteLength > bytes.length) return null;

  const component = COMPONENT_INFO[accessor.componentType];
  const components = TYPE_COMPONENTS[accessor.type];
  if (!component || !components) return null;

  const elementBytes = component.bytes * components;
  const stride = bufferView.byteStride === undefined ? elementBytes : bufferView.byteStride;
  if (!Number.isInteger(stride) || stride < elementBytes || stride % component.bytes !== 0) {
    return null;
  }

  const viewOffset = bufferView.byteOffset === undefined ? 0 : bufferView.byteOffset;
  const accessorOffset = accessor.byteOffset === undefined ? 0 : accessor.byteOffset;
  if (!Number.isInteger(viewOffset) || viewOffset < 0 ||
      !Number.isInteger(accessorOffset) || accessorOffset < 0 ||
      viewOffset % component.bytes !== 0 || accessorOffset % component.bytes !== 0) {
    return null;
  }

  const viewEnd = viewOffset + bufferView.byteLength;
  const relativeEnd = accessorOffset + (accessor.count - 1) * stride + elementBytes;
  const start = viewOffset + accessorOffset;
  const end = viewOffset + relativeEnd;
  if (viewEnd > buffer.byteLength || viewEnd > bytes.length ||
      relativeEnd > bufferView.byteLength || end > buffer.byteLength || end > bytes.length) {
    return null;
  }

  return { bytes, component, components, stride, start, count: accessor.count };
}

function accessorMaxAbs(document, binary, accessorIndex) {
  const layout = getAccessorLayout(document, binary, accessorIndex);
  if (!layout) return null;

  const view = new DataView(
    layout.bytes.buffer,
    layout.bytes.byteOffset,
    layout.bytes.byteLength
  );
  let maxAbs = 0;
  for (let i = 0; i < layout.count; i += 1) {
    const elementStart = layout.start + i * layout.stride;
    for (let c = 0; c < layout.components; c += 1) {
      const value = layout.component.read(view, elementStart + c * layout.component.bytes);
      if (!Number.isFinite(value)) return null;
      maxAbs = Math.max(maxAbs, Math.abs(value));
      if (maxAbs > MORPH_EPSILON) return maxAbs;
    }
  }
  return maxAbs;
}

function morphHasGeometryDelta(document, binary, target) {
  // A facial channel must move vertices. Normal-only deltas do not count as a
  // real facial deformation and must not let a neutral POSITION target pass.
  if (!target || !Number.isInteger(target.POSITION)) return null;
  const maxAbs = accessorMaxAbs(document, binary, target.POSITION);
  return maxAbs === null ? null : maxAbs > MORPH_EPSILON;
}

function inspectSkeleton(document) {
  const nodes = Array.isArray(document.nodes) ? document.nodes : [];
  const scenes = Array.isArray(document.scenes) ? document.scenes : [];
  const skins = Array.isArray(document.skins) ? document.skins : [];
  const nodeNames = new Set(nodes.map(node => node?.name).filter(Boolean));
  const missingNodes = LUNA_REQUIRED_BONES.filter(name => !nodeNames.has(name));
  const missingBreathingBones = LUNA_BREATHING_SUPPORT_BONES.filter(name => !nodeNames.has(name));
  const armatureIndex = nodes.findIndex(node => node?.name === "Armature");
  const activeSceneIndex = Number.isInteger(document.scene) ? document.scene : 0;
  const sceneRoots = Array.isArray(scenes[activeSceneIndex]?.nodes)
    ? scenes[activeSceneIndex].nodes
    : [];
  const armatureIsSceneRoot = armatureIndex >= 0 && sceneRoots.includes(armatureIndex);
  const completeSkinIndices = skins.flatMap((skin, index) => {
    const jointIndices = Array.isArray(skin?.joints) ? skin.joints : [];
    const joints = new Set(jointIndices.map(nodeIndex => nodes[nodeIndex]?.name).filter(Boolean));
    return LUNA_REQUIRED_BONES.every(name => joints.has(name)) ? [index] : [];
  });
  return {
    nodeCount: nodes.length,
    missingNodes,
    missingBreathingBones,
    hasBreathingSupport: missingBreathingBones.length === 0,
    armatureIsSceneRoot,
    hasCompleteSkin: completeSkinIndices.length > 0,
    completeSkinIndices
  };
}

function skeletonSkinIsComplete(document, skinIndex) {
  if (!Number.isInteger(skinIndex)) return false;
  const nodes = Array.isArray(document.nodes) ? document.nodes : [];
  const skins = Array.isArray(document.skins) ? document.skins : [];
  const skin = skins[skinIndex];
  if (!skin) return false;
  const jointIndices = Array.isArray(skin.joints) ? skin.joints : [];
  const joints = new Set(jointIndices.map(index => nodes[index]?.name).filter(Boolean));
  return LUNA_REQUIRED_BONES.every(name => joints.has(name));
}

function inspectFacialMorphs(document, binary) {
  const candidates = [];
  const meshes = Array.isArray(document.meshes) ? document.meshes : [];
  const nodes = Array.isArray(document.nodes) ? document.nodes : [];
  const accessors = Array.isArray(document.accessors) ? document.accessors : [];
  for (let meshIndex = 0; meshIndex < meshes.length; meshIndex += 1) {
    const mesh = meshes[meshIndex];
    const names = Array.isArray(mesh?.extras?.targetNames) ? mesh.extras.targetNames : [];
    const primitives = Array.isArray(mesh?.primitives) ? mesh.primitives : [];
    for (let primitiveIndex = 0; primitiveIndex < primitives.length; primitiveIndex += 1) {
      const primitive = primitives[primitiveIndex];
      const targets = Array.isArray(primitive?.targets) ? primitive.targets : [];
      const nameSet = new Set(names);
      const missingArkit = LUNA_ARKIT_CHANNELS.filter(name => !nameSet.has(name));
      const missingVisemes = LUNA_VISEME_CHANNELS.filter(name => !nameSet.has(name));
      const nameCountMatchesTargets = names.length === targets.length;
      const skinnedOnCompleteHumanoid = nodes.some(node =>
        node?.mesh === meshIndex && skeletonSkinIsComplete(document, node?.skin)
      );
      const positionIndex = primitive?.attributes?.POSITION;
      const basePosition = Number.isInteger(positionIndex) ? accessors[positionIndex] : null;
      const basePositionValid = Boolean(
        basePosition && basePosition.type === "VEC3" && basePosition.count > 0 &&
        getAccessorLayout(document, binary, positionIndex)
      );
      const targetLayoutValid = basePositionValid && targets.every(target => {
        const accessorIndex = target?.POSITION;
        const accessor = Number.isInteger(accessorIndex) ? accessors[accessorIndex] : null;
        return Boolean(
          accessor && accessor.type === "VEC3" &&
          accessor.count === basePosition.count &&
          getAccessorLayout(document, binary, accessorIndex)
        );
      });
      const nonDeforming = [];
      const unchecked = [];

      for (let i = 0; i < names.length; i += 1) {
        const name = names[i];
        const hasDelta = morphHasGeometryDelta(document, binary, targets[i]);
        if (name !== "viseme_sil" && hasDelta !== true) {
          (hasDelta === false ? nonDeforming : unchecked).push(name);
        }
      }

      candidates.push({
        meshIndex,
        meshName: mesh?.name || "",
        primitiveIndex,
        targetCount: targets.length,
        namedTargetCount: names.length,
        nameCountMatchesTargets,
        skinnedOnCompleteHumanoid,
        basePositionValid,
        targetLayoutValid,
        missingArkit,
        missingVisemes,
        nonDeforming,
        unchecked
      });
    }
  }

  candidates.sort((a, b) =>
    (a.missingArkit.length + a.missingVisemes.length) -
      (b.missingArkit.length + b.missingVisemes.length) ||
    Number(b.nameCountMatchesTargets) - Number(a.nameCountMatchesTargets) ||
    Number(b.targetLayoutValid) - Number(a.targetLayoutValid) ||
    Number(b.skinnedOnCompleteHumanoid) - Number(a.skinnedOnCompleteHumanoid) ||
    (a.nonDeforming.length + a.unchecked.length) -
      (b.nonDeforming.length + b.unchecked.length) ||
    (b.targetCount - a.targetCount)
  );
  const best = candidates[0] || null;
  return {
    meshPrimitiveCount: candidates.length,
    bestFacePrimitive: best,
    arkitPresent: best ? LUNA_ARKIT_CHANNELS.length - best.missingArkit.length : 0,
    visemesPresent: best ? LUNA_VISEME_CHANNELS.length - best.missingVisemes.length : 0,
    requiredArkitCount: LUNA_ARKIT_CHANNELS.length,
    requiredVisemeCount: LUNA_VISEME_CHANNELS.length
  };
}

export function inspectLunaGlb(input) {
  const bytes = Buffer.isBuffer(input) ? input : Buffer.from(input || []);
  const report = {
    valid: false,
    format: "GLB 2.0",
    fileSizeBytes: bytes.length,
    fileSizeMiB: Number((bytes.length / (1024 * 1024)).toFixed(2)),
    maxRuntimeSizeMiB: 10,
    skeleton: null,
    facial: null,
    externalResources: [],
    issues: [],
    warnings: []
  };

  let parsed;
  try {
    parsed = readGlbChunks(bytes);
  } catch (error) {
    report.issues.push(error.message || "Invalid GLB.");
    return report;
  }

  const document = parsed.document;
  const binary = parsed.binary;
  if (document?.asset?.version !== "2.0") report.issues.push("The asset does not declare glTF 2.0.");

  for (const field of ["buffers", "bufferViews", "accessors", "nodes", "skins", "scenes", "meshes", "images"]) {
    if (document[field] !== undefined && !Array.isArray(document[field])) {
      report.issues.push("The glTF " + field + " field must be an array.");
    }
  }

  for (const [kind, entries] of [
    ["buffer", Array.isArray(document.buffers) ? document.buffers : []],
    ["image", Array.isArray(document.images) ? document.images : []]
  ]) {
    entries.forEach((entry, index) => {
      const uri = entry?.uri;
      if (uri && !String(uri).startsWith("data:")) {
        report.externalResources.push({ kind, index, uri: String(uri) });
      }
    });
  }
  if (report.externalResources.length) {
    report.issues.push("The GLB references external files; VEIO needs a self-contained model.");
  }
  const declaredBuffers = Array.isArray(document.buffers) ? document.buffers : [];
  const primaryBuffer = declaredBuffers[0];
  if (!primaryBuffer || !Number.isInteger(primaryBuffer.byteLength) || primaryBuffer.byteLength <= 0) {
    report.issues.push("The GLB is missing a valid geometry buffer declaration.");
  } else if (!primaryBuffer.uri && (
    !binary ||
    primaryBuffer.byteLength > binary.length ||
    binary.length - primaryBuffer.byteLength > 3
  )) {
    report.issues.push("The GLB is missing a complete embedded BIN buffer or has invalid BIN padding.");
  }
  if (bytes.length > MAX_MODEL_BYTES) {
    report.issues.push("The model exceeds VEIO's 10 MiB inline renderer budget.");
  }

  report.skeleton = inspectSkeleton(document);
  if (report.skeleton.missingNodes.length) {
    report.issues.push("Missing TalkingHead skeleton nodes: " + report.skeleton.missingNodes.join(", "));
  }
  if (!report.skeleton.hasBreathingSupport) {
    report.issues.push("Missing bones required by TalkingHead chestInhale breathing: " + report.skeleton.missingBreathingBones.join(", "));
  }
  if (!report.skeleton.armatureIsSceneRoot) {
    report.issues.push("Armature is not a root node in the active glTF scene.");
  }
  if (!report.skeleton.hasCompleteSkin) {
    report.issues.push("No single skin contains all required TalkingHead humanoid joints.");
  }

  report.facial = inspectFacialMorphs(document, binary);
  const face = report.facial.bestFacePrimitive;
  if (!face) {
    report.issues.push("No skinned mesh primitive with facial morph targets was found.");
  } else {
    if (!face.nameCountMatchesTargets) {
      report.issues.push("Facial target names do not match the number of morph target arrays.");
    }
    if (!face.skinnedOnCompleteHumanoid) {
      report.issues.push("The facial mesh is not attached to a skin containing the complete TalkingHead humanoid joint set.");
    }
    if (!face.basePositionValid || !face.targetLayoutValid) {
      report.issues.push("Facial morph targets do not share a valid position layout with the base face mesh.");
    }
    if (face.missingArkit.length) {
      report.issues.push("Missing ARKit channels: " + face.missingArkit.join(", "));
    }
    if (face.missingVisemes.length) {
      report.issues.push("Missing Oculus visemes: " + face.missingVisemes.join(", "));
    }
    if (face.nonDeforming.length) {
      report.issues.push("Neutral/no-op morph targets found: " + face.nonDeforming.join(", "));
    }
    if (face.unchecked.length) {
      report.issues.push("Morph geometry could not be inspected: " + face.unchecked.join(", "));
    }
  }

  if (!report.issues.length) {
    report.valid = true;
    report.warnings.push("Structural validation passed; visual calibration on Windows is still required.");
  }
  return report;
}
