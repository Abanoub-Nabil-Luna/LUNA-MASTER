# MarkItDown upstream snapshot

- Upstream project: https://github.com/microsoft/markitdown
- Upstream branch at import: `main`
- Pinned upstream commit: `06dd724d5ea980f03a25de87a02f5d25c68addd3`
- Commit date: 2026-12-03
- Commit message: `Bumped the mcp version. (#2958)`
- Core package version: `0.1.10`
- Upstream license: MIT (root `LICENSE`; OCR package also carries an MIT copy)
- Upstream tree size: 233 entries (203 files and 30 directories)
- LUNA mirror: 202 of the 203 upstream files are byte-for-byte SHA matched

## Explicit mirror exceptions

- `packages/markitdown-ocr/tests/ocr_test_data/pdf_scanned_report.pdf` is one upstream fixture (7,924,511 bytes) not present in this mirror. The GitHub content connector could read the upstream base64 representation but could not reliably upload the 7.9 MB blob; it is intentionally omitted rather than represented by a corrupt or partial file.
- `packages/markitdown/tests/test_files/test_mskanji.csv` exists locally, but its blob SHA is `0156f0d4860399ed8750badfe8c0a9c7fe45d8ba` while upstream expects `d67f5a317fd5d781aa48a42f9cbfd3b76e36595f`. The connector could not decode the upstream bytes as UTF-8, so the local file was preserved and not overwritten without byte-level verification.

The rest of the upstream files in this snapshot were checked against the pinned upstream Git blob SHAs. The two exceptions above are deliberate and must remain visible until they can be resolved with a raw-byte-safe transfer.
