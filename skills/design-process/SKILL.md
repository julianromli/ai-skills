---
name: design-process
description: >-
  Run a 5-step first-principles AI design process before jumping into UI or
  code: (1) ask why / interview user to lock problem & JTBD [STOP GATE], (2)
  audit real app screens & codebase on Paper canvas, (3) benchmark conventions
  via Mobbin MCP, (4) explore 3 structural directions with trade-offs on Paper
  [STOP GATE], (5) apply design system, log gaps, and execute. Use at the start
  of any feature design, UX redesign, or Paper + Mobbin MCP design session.
---
# Design Process

Force first-principles design thinking *before* touching pixels or code. A design system tells you what a component looks like; this process tells you to ask why first, audit reality, benchmark real apps, explore trade-offs, and only then apply the design system.

Adapted from Putri Karunia's agentic design process for a **Paper + Mobbin MCP** workflow, with two mandatory human-in-the-loop gates so the designer stays in the driver's seat.

## Hard Rules

1. **Never jump straight from a ticket/prompt into UI.** Do not open Paper to design or write component code until Step 1 is confirmed.
2. **Stop at both gates.** Always pause and wait for the user's explicit sign-off after **Step 1** (problem & framing) and after **Step 4** (picking a direction). Never skip a gate to "be helpful."
3. **Design on reality, not ticket text.** Always inspect the real screens and codebase before proposing changes. Tickets describe symptoms or premature solutions, not the full surface area.
4. **Separate exploration from polish.** Step 4 explores 3 genuinely different structural directions with explicit trade-offs — not 3 color/padding variations of the same layout.
5. **Record design-system gaps.** Whenever the design system has no answer for a new pattern, write the gap down explicitly instead of inventing silently.

## The 5-Step Process

```
Ticket / Feature Idea
  │
  ▼
Step 1: Ask Why First (Chat Interview)
  ├── [GATE 1 — STOP] Confirm user, problem, JTBD, and success criteria
  ▼
Step 2: Audit the App Today (Paper Canvas + Codebase)
  ▼
Step 3: Benchmark Real Patterns (Mobbin MCP)
  ▼
Step 4: Explore 3 Directions + Trade-offs (Paper Canvas)
  ├── [GATE 2 — STOP] User picks a direction (or hybrid)
  ▼
Step 5: Check Design System, Log Gaps & Execute (Paper → Code)
```

---

## Step 1 — Ask Why First (Chat Interview)

Do **not** take the request literally (e.g., *"add a label for X"*). Interview the user until the problem is sharp. Ask concise, specific questions — 2–4 at a time, or one focused round if the brief is already detailed — covering:

- **Who is the user?** Name the exact persona and context (e.g., *"a developer handing a task to an AI agent"*).
- **What is the actual confusion or friction?** What question are they trying to answer right now that the UI fails to answer?
- **What is the job to be done (JTBD)?** What decision or action follows once they understand it?
- **Constraints & scope:** Where does this live (web, desktop, mobile)? Are there non-negotiable business or technical constraints?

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

## Step 2 — Audit the App as It Is Today (Paper + Codebase)

Never design from a ticket description alone.

1. **Inspect every place this concept appears** in the real app and codebase (e.g., cards, modals, panels, settings, empty/error states). List every surface and note inconsistencies in naming, hierarchy, or behavior.
2. **Pull the real current screens onto the Paper canvas** in an `01 · Current State` section/frame so the design happens directly beside what customers actually see.
3. **Flag hidden coupling:** Note where the same piece of data or control is duplicated, conflicting, or formatted differently across screens.

Output a short audit summary (3–5 bullets) before moving to Step 3.

---

## Step 3 — Look at How Others Do It (Mobbin MCP)

Check how best-in-class products that your users already use solve the exact same job.

1. **Query Mobbin MCP** (`search_screens`, `search_flows`, `search_sections`) for the specific interaction pattern and 2–4 comparable products in the user's mental model.
2. **Extract the structural convention**, not the skin:
   - Where does the control live (trigger position, anchor)?
   - How much information is shown at rest vs. on disclosure?
   - What mental model or phrasing do users already recognize?
3. **Summarize 3–5 concrete takeaways** (1 line each) and place key reference notes next to the canvas in `02 · Benchmarks`.

*(If Mobbin MCP is unavailable or the pattern is niche/desktop-only, fall back to web search/screenshots of known reference apps and note that explicitly.)*

---

## Step 4 — Try 3 Directions with Explicit Trade-offs (Paper Canvas)

Create **3 structurally distinct directions** on the Paper canvas (`03 · Directions`: Option A, Option B, Option C). Each option must solve the *real* problem from Step 1, not just tweak styling.

For every direction, test it mentally (and visually where critical) against **all surfaces found in Step 2**, then write a concise trade-off card:

| Option | Concept | What it gives | What it gives up | Fits all surfaces? |
| --- | --- | --- | --- | --- |
| **A** | … | … | … | Yes / Partial / No |
| **B** | … | … | … | Yes / Partial / No |
| **C** | … | … | … | Yes / Partial / No |

Include your **recommendation** in 2 sentences stating *why* one option wins across the real surfaces from Step 2.

### Gate 2 — Mandatory Stop
Present the 3 directions + trade-off table and ask the user which direction (or hybrid) to lock in.
**Do not apply final design-system polish or write production code until the user chooses.**

---

## Step 5 — Check the Design System, Log Gaps & Execute

Only after the direction is locked:

1. **Map to existing design-system components and layout rules** (tokens, typography, spacing, control placement rules like *"label on the left, control on the right"*, states, accessibility).
2. **Log design-system gaps:** If the chosen direction needs a new token, variant, or pattern not yet in the design system, write a short `Design System Gaps` list (what's missing, proposed addition, why).
3. **Finalize the chosen screen(s) in Paper** (`04 · Final`) across key states (default, hover/focus, open/expanded, empty/edge cases).
4. **Hand off or build** cleanly in code, verifying the result in the real app before shipping.

## Quick Exit (When to Lighten the Process)

If the task is a pure visual bug fix (e.g., broken alignment, wrong token, 1px overlap) with zero product ambiguity, say so in one line and skip directly to Step 2 + Step 5 instead of running a full interview.
