# PDF Skill — Upstream provenance

- Upstream: https://github.com/anthropics/skills/tree/main/skills/pdf
- Imported upstream snapshot: `c82f95bc9d46711013adb11f692bcd915f559ce0`
- License: Apache-2.0; see [LICENSE.txt](LICENSE.txt)
- Included: SKILL.md, REFERENCE.md, FORMS.md, and the upstream helper scripts in scripts/

The upstream files are preserved as supplied. LUNA-specific integration, execution permissions, and automated validation are not implied by copying the files. Treat all helper scripts as local utilities requiring review before use on user documents. Optional helpers need `pdfplumber` and/or `pdf2image`; PDF-to-image conversion also needs Poppler installed on the system.
