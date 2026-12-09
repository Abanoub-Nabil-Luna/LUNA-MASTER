---
name: internal-comms
description: Write clear daily and workplace communications such as messages, emails, status updates, weekly summaries, FAQs, meeting follow-ups, and incident notices. Preserve facts and adapt tone to the audience.
license: Apache-2.0; see LICENSE.txt and UPSTREAM.md.
compatibility: VEIO Agent Skills; Arabic and English.
metadata:
  author: VEIO
  category: communication
  upstream: anthropics/skills/skills/internal-comms
  upstream_commit: c82f95bc9d46711013adb11f692bcd915f559ce0
  adaptation: VEIO-specific
  version: "1.0"
---

# Everyday and workplace communication

Use this skill when writing or improving emails, short messages, team updates, meeting follow-ups, weekly digests, FAQs, incident notices, announcements, or other communication that must be clear and appropriate to its audience.

This is an adapted version of Anthropic's open-source Internal Comms skill. It keeps the upstream communication formats and adapts them for LUNA/VEIO, Arabic and English, personal use, and the tools that are actually connected.

## Workflow

1. Identify the audience, purpose, channel, and time period. Ask only for an essential missing detail; otherwise use sensible defaults and mark assumptions.
2. Use facts the user supplied or sources that are actually available and authorized. Do not invent dates, numbers, commitments, decisions, quotes, or links. Mark missing details clearly.
3. Choose a format:
   - **Progress / Plans / Problems (3P):** concise status for a team or project.
   - **Newsletter:** a scannable digest for a group.
   - **FAQ:** one question and one evidence-based answer per item.
   - **General communication:** email, message, announcement, apology, update, meeting summary, or incident notice.
4. Draft the most important point first. Use active voice, short paragraphs, and a tone appropriate to the audience.
5. Check names, dates, amounts, claims, links, and requested actions. Separate confirmed facts from assumptions.
6. Present the complete draft for review. Never send, publish, or message anyone unless a connected sending tool exists and the user explicitly approves the exact action and recipients.

## Guidance

- For work teams, use neutral and measurable wording. For personal messages, keep the user's natural voice.
- Do not pretend to be part of a company, family, or team; write in the requested voice without claiming experiences or actions that did not happen.
- A 3P update normally covers one week: progress achieved, next plans, and blockers. Keep each section to one to three sentences.
- A newsletter should prioritize material that affects the intended audience and avoid duplicate or overly granular updates.
- FAQs should be based on authoritative messages or documents. If no confirmed answer exists, say what remains unknown and who can resolve it.
- For sensitive or consequential messages, draft first and let the user approve the wording before sending.
- Respond in the language the user is using unless they ask for another language.

## Format references

Read the matching file with the Agent Skills resource reader before drafting when a strict structure is required:
- `references/3p-updates.md`
- `references/company-newsletter.md`
- `references/faq-answers.md`
- `references/general-comms.md`

## Boundaries

This skill supplies writing guidance only. It does not create a mail connection, send a message, access private company systems, execute scripts, or bypass VEIO's approval gates.
