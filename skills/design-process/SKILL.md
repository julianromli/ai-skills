---
name: design-process
description: >-
  Run a 5-step first-principles design process before jumping into UI or code:
  (1) ask why and interview to lock the problem and JTBD [STOP GATE], (2) audit
  the real screens and codebase on a design canvas, (3) benchmark conventions
  (Mobbin MCP or web) and place the reference screenshots on the canvas, (4)
  explore 3 structural directions with trade-offs on the canvas [STOP GATE], (5)
  apply the design system, log gaps, and execute. Works with any AI canvas tool
  the user brings (Paper, Wonder, pen.dev, Figma MCP, Figma Console MCP, or
  others), detected at Step 0. Use at the start of any feature design, UX
  redesign, or canvas-based design session.
---
# Design Process

Force first-principles design thinking *before* touching pixels or code. A design system tells you what a component looks like; this process tells you to ask why first, audit reality, benchmark real apps, explore trade-offs, and only then apply the design system.

Adapted from Putri Karunia's agentic design process, with two mandatory human-in-the-loop gates so the designer stays in the driver's seat. It is **canvas-agnostic**: the steps stay the same whatever design canvas the user works in; only the tool calls change. Step 0 picks the canvas.

## Hard Rules

1. **Never jump straight from a ticket/prompt into UI.** Do not open the canvas to design or write component code until Step 1 is confirmed.
2. **Stop at both gates.** Always pause and wait for the user's explicit sign-off after **Step 1** (problem & framing) and after **Step 4** (picking a direction). Never skip a gate to "be helpful."
3. **Design on reality, not ticket text.** Always inspect the real screens and codebase before proposing changes. Tickets describe symptoms or premature solutions, not the full surface area.
4. **Separate exploration from polish.** Step 4 explores 3 genuinely different structural directions with explicit trade-offs, not 3 color/padding variations of the same layout.
5. **Record design-system gaps.** Whenever the design system has no answer for a new pattern, write the gap down explicitly instead of inventing silently.
6. **Never destroy the user's work on the canvas.** Duplicate or build beside the original; don't modify or delete original frames, pages, components, or tokens unless the user explicitly asks.

## The Process

```
Ticket / Feature Idea
  │
  ▼
Step 0: Detect the Canvas Tool
  ▼
Step 1: Ask Why First (Chat Interview)
  ├── [GATE 1 — STOP] Confirm user, problem, JTBD, and success criteria
  ▼
Step 2: Audit the App Today (Canvas + Codebase)
  ▼
Step 3: Benchmark Real Patterns (Mobbin MCP or web)
  ▼
Step 4: Explore 3 Directions + Trade-offs (Canvas)
  ├── [GATE 2 — STOP] User picks a direction (or hybrid)
  ▼
Step 5: Check Design System, Log Gaps & Execute (Canvas → Code)
```

---

## Step 0 — Detect the Canvas Tool

Work in whatever canvas the user brings. Decide in this order:

1. **The user named a tool or pasted a link** (a Paper, Wonder, pen.dev, or Figma URL, a `.fig` or `.pen` file, etc.): use that tool.
2. **Otherwise, look at what's connected:** list the available MCP servers/tools and match names like `paper`, `wonder`, `pen` / `pencil`, `figma`, `figma-console`, `framer`, `penpot`, `excalidraw`, `tldraw`. If exactly one canvas tool is connected, use it. If several are, ask which one (one short question).
3. **Nothing connected:** fall back to an HTML/CSS canvas (one page, sections as frames) rendered to screenshots, and tell the user which canvas tool could be connected instead.

Then **read that tool's real schema** before calling it; never assume tool names from memory. Map its tools onto the five capabilities this process needs:

| Capability | What to look for in the tool's schema |
| --- | --- |
| **Read / inspect** | get file, get node, get selection, get design context, list pages/frames, read variables/tokens/styles |
| **Create / edit** | create frame/node, write HTML/JSX/SVG into the canvas, duplicate node, set properties/auto-layout |
| **See the result** | screenshot, export image, render node |
| **Design system** | variables, tokens, styles, components, libraries, available fonts |
| **Code bridge** | get code / design context for a node, code-connect mappings |

Known shapes (verify against the live schema each time; tools change):

- **Paper:** HTML-native canvas; write HTML/CSS into artboards, read nodes, screenshot artboards.
- **Wonder:** file → branch → page → node URLs (`?nodeId=`); read nodes, create/duplicate frames, design tokens/variables, screenshots.
- **pen.dev:** `.pen` design files driven through its MCP; read the schema for its node and editing tools before use.
- **Figma MCP (official Dev Mode / remote):** mostly *read*: design context, code, variables, screenshots of a selected node. Often can't create frames; if so, do the exploration in another canvas or code and say so.
- **Figma Console MCP:** read *and write* through the Figma plugin bridge: create/edit nodes, variables, components, screenshots. Needs the desktop app and plugin running.
- **Anything else:** treat it the same way: find its read, create, screenshot, and token tools, and note missing capabilities.

State in one line which canvas you'll use and any capability it lacks (e.g. "Figma MCP is read-only here, so I'll explore directions in Paper and link back").

### Canvas gotchas (any tool)

- **Fonts:** a custom font may render as a fallback in the tool's screenshots. Check the font is in the tool's font list, set it through the type token/style, and remove hard-coded per-layer font overrides that bypass the token. If screenshots fall back, say so and tell the user to view it in the app.
- **Tokens over hard-codes:** prefer the file's existing variables/tokens/styles over raw values; if a layer overrides a token, flag it.
- **Links:** after creating frames, report a direct link to each new frame/node when the tool supports it.
- **Clean up only your own drafts**, never the user's.

---

## Step 1 — Ask Why First (Chat Interview)

Do **not** take the request literally (e.g., *"add a label for X"*). Interview the user until the problem is sharp. Ask concise, specific questions, 2–4 at a time, or one focused round if the brief is already detailed, covering:

- **Who is the user?** Name the exact persona and context (e.g., *"a developer handing a task to an AI agent"*).
- **What is the actual confusion or friction?** What question are they trying to answer right now that the UI fails to answer?
- **What is the job to be done (JTBD)?** What decision or action follows once they understand it?
- **Constraints & scope:** Where does this live (web, desktop, mobile)? Frame sizes needed? Are there non-negotiable business or technical constraints?

### Gate 1 — Mandatory Stop
Summarize the agreed **Problem Brief** in 4–6 lines:
- **User:** …
- **Problem:** …
- **JTBD:** …
- **Success looks like:** …
- **Non-goals / constraints:** …

Ask: *"Does this framing match what we're solving, or should we adjust before I audit the current screens?"*
**Do not proceed to Step 2 until the user confirms.**

---

## Step 2 — Audit the App as It Is Today (Canvas + Codebase)

Never design from a ticket description alone.

1. **Inspect every place this concept appears** in the real app and codebase (e.g., cards, modals, panels, settings, empty/error states). List every surface and note inconsistencies in naming, hierarchy, or behavior.
2. **Put the real current screens on the canvas** in an `01 · Current State` section/page/frame so the design happens directly beside what customers actually see. Use the canvas's own import (screenshot, HTML, or image node). If the existing design already lives in the canvas, reference it rather than copying.
3. **Read the file's design system** with the canvas's token/variable/style tools (colors, type, spacing, components) so Step 5 has real values.
4. **Flag hidden coupling:** Note where the same piece of data or control is duplicated, conflicting, or formatted differently across screens.

Output a short audit summary (3–5 bullets) before moving to Step 3.

---

## Step 3 — Look at How Others Do It (Mobbin MCP or Web)

Check how best-in-class products that your users already use solve the exact same job, and **put the references on the canvas** so the user sees exactly what you looked at, not just your summary.

1. **Query Mobbin MCP** if connected (`search_screens`, `search_flows`, `search_sections`) for the specific interaction pattern and 2–4 comparable products in the user's mental model. Pick 4–8 of the most relevant screens/flows.
2. **Place the reference images on the canvas** in a `02 · Benchmarks` section/page/frame beside the work:
   - Use the actual screenshot images Mobbin returns (download the image URL to a local file first if the canvas tool needs a file or upload, or insert the URL directly if it accepts remote images).
   - Group them per product or per pattern, in a row or grid at a consistent height.
   - Under each image add a small caption: app name, screen/flow name, platform, and the Mobbin link.
   - If the tool can't insert images, place a labeled placeholder frame with the Mobbin link and say so to the user.
3. **Extract the structural convention**, not the skin:
   - Where does the control live (trigger position, anchor)?
   - How much information is shown at rest vs. on disclosure?
   - What mental model or phrasing do users already recognize?
4. **Annotate on the canvas:** add a short takeaway note next to each reference group, plus a summary card with **3–5 concrete takeaways** (1 line each). Repeat those takeaways in chat with a link to the `02 · Benchmarks` frame.

*(If Mobbin MCP is unavailable or the pattern is niche/desktop-only, fall back to web search/screenshots of known reference apps, place those on the canvas the same way with source links, and note the fallback explicitly.)*

---

## Step 4 — Try 3 Directions with Explicit Trade-offs (Canvas)

Create **3 structurally distinct directions** on the canvas (`03 · Directions`: Option A, Option B, Option C), built beside the original, never over it. Each option must solve the *real* problem from Step 1, not just tweak styling. If the user asked for a specific number of variants, use that number.

For every direction, test it mentally (and visually where critical, using the canvas's screenshot tool) against **all surfaces found in Step 2**, then write a concise trade-off card:

| Option | Concept | What it gives | What it gives up | Fits all surfaces? |
| --- | --- | --- | --- | --- |
| **A** | … | … | … | Yes / Partial / No |
| **B** | … | … | … | Yes / Partial / No |
| **C** | … | … | … | Yes / Partial / No |

Include your **recommendation** in 2 sentences stating *why* one option wins across the real surfaces from Step 2. Share a direct link to each option's frame when the tool supports it.

### Gate 2 — Mandatory Stop
Present the directions + trade-off table and ask the user which direction (or hybrid) to lock in.
**Do not apply final design-system polish or write production code until the user chooses.**

---

## Step 5 — Check the Design System, Log Gaps & Execute

Only after the direction is locked:

1. **Map to existing design-system components and layout rules** (tokens, typography, spacing, control placement rules like *"label on the left, control on the right"*, states, accessibility), using the file's real variables/styles from Step 2.
2. **Log design-system gaps:** If the chosen direction needs a new token, variant, or pattern not yet in the design system, write a short `Design System Gaps` list (what's missing, proposed addition, why).
3. **Finalize the chosen screen(s) on the canvas** (`04 · Final`) across key states (default, hover/focus, open/expanded, empty/edge cases) and the frame sizes the user needs (e.g. mobile and a desktop frame such as 1440 or 1920×1080), adapting the layout for each size instead of stretching it.
4. **Hand off or build** cleanly in code (use the canvas's code-bridge tools if it has them), verifying the result in the real app before shipping.

## Quick Exit (When to Lighten the Process)

If the task is a pure visual bug fix (e.g., broken alignment, wrong token, 1px overlap) with zero product ambiguity, or the user explicitly asks for quick variants of an existing design, say so in one line and skip directly to Step 0 + Step 2 + Step 4/5 instead of running the full interview. Step 0 always runs.
