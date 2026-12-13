#!/usr/bin/env node
/**
 * Fetch and prepare Aria as an isolated LUNA candidate.
 *
 * This intentionally does NOT replace assets/LUNA.glb. The candidate must
 * pass VEIO's strict 52-ARKit/15-viseme/skeleton/10-MiB contract first.
 */
import { createHash } from "node:crypto";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { sparsifyMorphTargets } from "./sparsify-morph-targets.mjs";
import { inspectLunaGlb } from "../src/luna-glb-contract.js";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const OUTPUT = path.join(ROOT, "assets", "LUNA_ARIA_CANDIDATE.glb");
const REPORT = path.join(ROOT, "assets", "LUNA_ARIA_CANDIDATE_REPORT.json");
const SOURCE_URL = "https://raw.githubusercontent.com/tmanas06/ai-companion/master/apps/web/public/models/aria_photorealistic.glb";
const SOURCE_SIZE = 32_159_904;
const SOURCE_BLOB_SHA1 = "8b78284934fd06fefe454a2b98b7c4a23a57b152";

function gitBlobSha1(bytes) {
  return createHash("sha1").update(Buffer.from("blob " + bytes.length + "\0")).update(bytes).digest("hex");
}

async function main() {
  const refresh = process.argv.includes("--refresh");
  let source;
  if (!refresh) {
    try {
      source = await readFile(OUTPUT);
      const cachedReport = inspectLunaGlb(source);
      if (cachedReport.valid) {
        console.log("Cached Aria candidate already passes the VEIO model contract.");
        return;
      }
      source = null;
    } catch (error) {
      if (error?.code !== "ENOENT") throw error;
    }
  }

  console.log("Downloading pinned Aria Photorealistic source (32,159,904 bytes)...");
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

  console.log("Optimizing facial morph targets and validating VEIO compatibility...");
  const result = sparsifyMorphTargets(downloaded);
  const finalReport = inspectLunaGlb(result.bytes);
  const report = {
    source: SOURCE_URL,
    sourceBytes: downloaded.length,
    sourceGitBlobSha1: actualSha,
    outputBytes: result.bytes.length,
    outputMiB: Number((result.bytes.length / (1024 * 1024)).toFixed(2)),
    optimization: result.report,
    contract: finalReport,
    promotedToDefault: false,
    note: "Candidate only. The default LUNA.glb is deliberately unchanged until Windows visual acceptance."
  };
  await mkdir(path.dirname(OUTPUT), { recursive: true });
  await writeFile(OUTPUT, result.bytes);
  await writeFile(REPORT, JSON.stringify(report, null, 2), "utf8");
  console.log(JSON.stringify({
    output: OUTPUT,
    report: REPORT,
    bytes: result.bytes.length,
    MiB: report.outputMiB,
    valid: finalReport.valid,
    arkit: finalReport.facial?.arkitPresent,
    visemes: finalReport.facial?.visemesPresent,
    skeleton: finalReport.skeleton,
    issues: finalReport.issues
  }, null, 2));
  if (!finalReport.valid) process.exitCode = 1;
}

main().catch(error => {
  console.error("[VEIO Aria candidate] " + (error?.stack ?? error.message));
  process.exitCode = 1;
});
