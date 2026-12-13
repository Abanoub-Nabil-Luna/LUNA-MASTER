#!/usr/bin/env node
/**
 * Fetch and prepare Aria as an isolated LUNA candidate.
 *
 * This intentionally does NOT replace assets/LUNA.glb. The candidate must
 * pass VEIO's strict 52-ARKit/15-viseme/skeleton/10-MiB contract first, and
 * the upstream asset license must be resolved before any redistribution.
 *
 * Pipeline: pinned fetch (size + git-blob SHA-1 verified) -> real retargeting
 * (armature root, missing visemes from real phoneme shapes, dead-target
 * removal) -> texture recompression -> sparse morph optimization -> strict
 * contract validation -> atomic writes. The JSON report is (re)written on
 * every run, including cached-source runs.
 */
import { createHash } from "node:crypto";
import { mkdir, readFile, rename, rm, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { sparsifyMorphTargets } from "./sparsify-morph-targets.mjs";
import { buildAriaAvatar } from "./aria-build.mjs";
import { inspectLunaGlb } from "../src/luna-glb-contract.js";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const OUTPUT = path.join(ROOT, "assets", "LUNA_ARIA_CANDIDATE.glb");
const REPORT = path.join(ROOT, "assets", "LUNA_ARIA_CANDIDATE_REPORT.json");
// Immutable pinned revision: the last upstream commit that touched the file.
const SOURCE_URL = "https://raw.githubusercontent.com/tmanas06/ai-companion/c265b645c9d37816a58ed55b14c3b20f42d57550/apps/web/public/models/aria_photorealistic.glb";
const SOURCE_REPO_URL = "https://github.com/tmanas06/ai-companion";
const SOURCE_REVISION = "c265b645c9d37816a58ed55b14c3b20f42d57550";
const SOURCE_REVISION_DATE = "2026-11-06T05:00:28Z";
const SOURCE_SIZE = 32_159_904;
const SOURCE_BLOB_SHA1 = "8b78284934fd06fefe454a2b98b7c4a23a57b152";
// The upstream repository declares no license; the candidate is therefore
// prepared and validated locally only and must never be redistributed.
const UPSTREAM_LICENSE = "UNRESOLVED — upstream repository declares no license";

function gitBlobSha1(bytes) {
  return createHash("sha1").update(Buffer.from("blob " + bytes.length + "\0")).update(bytes).digest("hex");
}

async function writeAtomically(target, data) {
  const temp = target + ".tmp";
  await writeFile(temp, data);
  await rename(temp, target);
}

function baseReport(extra) {
  return {
    schemaVersion: 1,
    source: {
      url: SOURCE_URL,
      repository: SOURCE_REPO_URL,
      revision: SOURCE_REVISION,
      revisionDate: SOURCE_REVISION_DATE,
      bytes: SOURCE_SIZE,
      gitBlobSha1: SOURCE_BLOB_SHA1,
      license: UPSTREAM_LICENSE,
      redistributionAllowed: false
    },
    promotedToDefault: false,
    promotionBlockedBy: [
      "upstream asset license is unresolved; local-only candidate",
      "Windows visual acceptance has not been performed"
    ],
    ...extra
  };
}

async function inspectCachedSource() {
  const cached = await readFile(OUTPUT);
  const finalReport = inspectLunaGlb(cached);
  const report = baseReport({
    run: { mode: "cached", note: "Validated the locally cached candidate without re-downloading." },
    outputBytes: cached.length,
    outputMiB: Number((cached.length / (1024 * 1024)).toFixed(2)),
    contract: finalReport
  });
  await mkdir(path.dirname(REPORT), { recursive: true });
  await writeAtomically(REPORT, JSON.stringify(report, null, 2));
  console.log(JSON.stringify({
    output: OUTPUT,
    report: REPORT,
    mode: "cached",
    bytes: cached.length,
    valid: finalReport.valid,
    arkit: finalReport.facial?.arkitPresent,
    visemes: finalReport.facial?.visemesPresent,
    issues: finalReport.issues
  }, null, 2));
  if (!finalReport.valid) process.exitCode = 1;
  return finalReport.valid;
}

async function buildFromPinnedSource() {
  console.log("Downloading pinned Aria Photorealistic source (" + SOURCE_SIZE + " bytes)...");
  const response = await fetch(SOURCE_URL, { redirect: "follow" });
  if (!response.ok) throw new Error("Aria download failed: HTTP " + response.status);
  const downloaded = Buffer.from(await response.arrayBuffer());
  if (downloaded.length !== SOURCE_SIZE) {
    throw new Error("Aria source size mismatch: expected " + SOURCE_SIZE + ", received " + downloaded.length);
  }
  const actualSha = gitBlobSha1(downloaded);
  if (actualSha !== SOURCE_BLOB_SHA1) {
    throw new Error("Aria source integrity mismatch: expected " + SOURCE_BLOB_SHA1 + ", received " + actualSha);
  }

  console.log("Retargeting Aria for the VEIO LUNA contract (armature root, visemes, textures)...");
  const sharp = (await import("sharp")).default;
  const built = await buildAriaAvatar(downloaded, sharp);

  console.log("Optimizing facial morph targets...");
  const sparse = sparsifyMorphTargets(built.bytes);
  const finalReport = inspectLunaGlb(sparse.bytes);
  const savingsBytes = downloaded.length - sparse.bytes.length;
  const report = baseReport({
    run: { mode: "full-build" },
    outputBytes: sparse.bytes.length,
    outputMiB: Number((sparse.bytes.length / (1024 * 1024)).toFixed(2)),
    outputGitBlobSha1: gitBlobSha1(sparse.bytes),
    savingsBytes,
    savingsPercent: Number(((savingsBytes / downloaded.length) * 100).toFixed(2)),
    withinRuntimeBudget: sparse.bytes.length <= 10 * 1024 * 1024,
    conversion: built.audit,
    optimization: sparse.report,
    contract: finalReport
  });
  await mkdir(path.dirname(OUTPUT), { recursive: true });
  await writeAtomically(OUTPUT, sparse.bytes);
  await writeAtomically(REPORT, JSON.stringify(report, null, 2));
  console.log(JSON.stringify({
    output: OUTPUT,
    report: REPORT,
    bytes: sparse.bytes.length,
    MiB: report.outputMiB,
    savingsPercent: report.savingsPercent,
    valid: finalReport.valid,
    arkit: finalReport.facial?.arkitPresent,
    visemes: finalReport.facial?.visemesPresent,
    skeleton: finalReport.skeleton,
    issues: finalReport.issues,
    warnings: finalReport.warnings
  }, null, 2));
  if (!finalReport.valid) process.exitCode = 1;
}

async function main() {
  const refresh = process.argv.includes("--refresh");
  if (!refresh) {
    try {
      if (await inspectCachedSource()) return;
      console.log("Cached Aria candidate no longer passes the contract; rebuilding from the pinned source.");
    } catch (error) {
      if (error?.code !== "ENOENT") {
        console.log("Cached Aria candidate is unreadable (" + error.message + "); rebuilding from the pinned source.");
      }
    }
  }
  await rm(OUTPUT + ".tmp", { force: true });
  await buildFromPinnedSource();
}

main().catch(error => {
  console.error("[VEIO Aria candidate] " + (error?.stack ?? error.message));
  process.exitCode = 1;
});
