---
name: frontend-design
description: Design and improve distinctive, polished VEIO desktop interfaces with strong visual hierarchy, Arabic RTL support, purposeful interactions, and Windows-friendly performance.
license: Apache-2.0; see LICENSE.txt and UPSTREAM.md.
compatibility: VEIO desktop UI, PySide6, Python 3.11+, Windows 10/11.
metadata:
  author: VEIO
  category: design
  upstream: anthropics/skills/skills/frontend-design
  upstream_commit: c82f95bc9d46711013adb11f692bcd915f559ce0
  adaptation: VEIO-specific
  version: "1.0"
---

# VEIO interface design

Use this skill when designing, reviewing, or materially changing a VEIO screen, window, component, interaction, animation, or visual system.

This is an adaptation of Anthropic's frontend-design skill for VEIO's native PySide6 desktop application. It is design guidance only. It does not authorize code changes, file writes, network calls, package installs, or bypasses of VEIO permissions.

## 1. Start from the real VEIO context

Before proposing a design:

1. Inspect the exact screen and its real implementation. Trace the navigation, state, data, signals, and actions that already exist.
2. Inspect the current design primitives in modules/ui, luna_design, lok_ui_kit, and the relevant page/component. Reuse an existing primitive when appropriate; do not create a second theme system.
3. Identify the user's task, the most important action, the information required to make that decision, and the error or empty states.
4. Confirm whether the screen uses Arabic RTL, English LTR, or mixed content. Keep layout direction, text direction, alignment, icon placement, and keyboard navigation coherent.
5. Preserve VEIO's identity and the LUNA assistant persona. Borrow principles, not another product's branding, exact layout, logos, or signature visual treatment.

Do not assume that a web landing-page pattern belongs in a desktop application. Native desktop workflows need clear window hierarchy, predictable focus, resilient resizing, and efficient repeated use.

## 2. Give every screen a visual point of view

Create a compact design plan before implementation:

- Purpose: one sentence describing what the screen helps the user finish.
- Hierarchy: identify the primary action, the supporting information, and secondary actions.
- Color: define a restrained palette with explicit semantic roles (background, surface, text, muted text, accent, success, warning, danger, focus). Do not use color as the only status signal.
- Typography: use the app's available font stack and a deliberate scale for title, section heading, body, helper text, and compact metadata. Verify Arabic glyph coverage before choosing a family.
- Geometry: define spacing, density, grouping, alignment, and resizing behavior. Do not apply the same radius, border, or shadow to every element by habit.
- Signature detail: choose at most one distinctive visual moment for the screen; keep the rest disciplined.

Avoid generic gradients, decorative glow, random glass panels, excessive cards, all-caps micro-labels, arbitrary icon decoration, and oversized hero content unless the task genuinely benefits from them. Transparency and glow must preserve contrast and text readability.

## 3. Make interactions meaningful

VEIO should feel responsive and capable, not busy.

- Provide immediate feedback after a user action: selected, expanded, saved, running, completed, failed, or cancelled.
- Use progressive disclosure for advanced controls and keep frequently used actions close to the content they affect.
- Give every interactive control a clear purpose, visible enabled/disabled state, focus state, and accessible name or tooltip.
- Support keyboard navigation, Enter/Escape behavior, logical tab order, and visible focus. Do not make an essential action available only on hover.
- Use a confirmation only for a consequential action. Explain the effect, scope, and whether undo or recovery is possible.
- Make labels consistent across the flow: the button, completion message, and history entry should use the same action name.

Animations must explain a state change, reveal hierarchy, or provide feedback. Prefer short, interruptible transitions. Respect reduced-motion settings where available, avoid blocking the UI thread, and never animate merely to decorate every component.

## 4. Respect the desktop and device budget

- Target a Windows desktop window first; verify practical minimum sizes, resizing, display scaling, and common laptop resolutions.
- Avoid large background blurs, continuous repaints, high-frequency timers, and expensive shadow stacks.
- Keep network, file, model, and image work out of the Qt UI thread. Deliver results through Qt signals or an existing worker/bridge pattern.
- Avoid new heavyweight dependencies for visual polish. Prefer existing Qt widgets, SVG/icon resources, and current design utilities.
- Handle window closing while workers are running. Do not update deleted widgets or destroy a running QThread.
- Never put real credentials, private paths, or sensitive user information into screenshots, previews, logs, or placeholder content.

## 5. Build and review in deliberate passes

1. Audit: inspect existing code, visual tokens, and neighboring screens.
2. Plan: specify hierarchy, layout, typography, palette, key interaction, and failure/empty states.
3. Implement: use the existing owner module and shared components. Avoid broad rewrites when a focused integration is safer.
4. Review: check Arabic RTL, English LTR, focus, keyboard behavior, resizing, contrast, status feedback, and UI-thread safety.
5. Test: add focused tests for state, signals, action enablement, and error paths. Run available tests and report any unexecuted visual/device checks honestly.
6. Refine: remove one unnecessary decoration or interaction before calling the design complete.

## 6. Quality checklist

A VEIO screen is not ready merely because it looks attractive. Verify:

- The main task is clear without reading implementation terminology.
- Primary and secondary actions are visually distinct.
- Every control has a working behavior and a coherent state.
- RTL/LTR content does not collide or reverse icons incorrectly.
- Text remains readable over transparency and at Windows display scaling.
- The screen remains usable with keyboard and without animation.
- Long operations never freeze the window.
- Empty, loading, success, failure, and cancelled states are covered.
- The implementation respects VEIO permissions, privacy mode, and emergency stop.
- No source product's exact branding or signature design has been copied.

## Boundaries

This skill does not grant design approval or modify files by itself. When a code change is requested, inspect the relevant files, follow VEIO's existing architecture, request any required write approval, and test the actual implementation.