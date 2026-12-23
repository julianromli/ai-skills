# AI Skills Collection

A curated collection of AI agent skills for coding, frontend, debugging, product thinking, and workflow automation.

## Overview

This repository contains reusable skill packages in the `skills/` directory. Each skill is designed to help an AI agent operate with more focused workflows, better domain knowledge, and stronger execution quality.

## Repository Structure

```text
.
├── skills/          # Skill packages
└── README.md        # Repository overview
```

## Available Skills

| Skill | Focus |
| --- | --- |
| `agent-browser` | Browser automation and web interaction |
| `agent-qa-testing` | Natural-language web testing with advanced memidex memory and self-improvement |
| `brainstorming` | Idea shaping, design thinking, and clarification |
| `clone-website` | Website reverse-engineering and cloning workflows |
| `color-audit` | Audit color usage on a screen or codebase against Isaac's "Color for Designers" checklist, captured with the agent-browser CLI, with an annotated sheet |
| `collapsible-sidebar` | Sidebar collapse with allow-discrete label fades |
| `design-system-from-codebase` | Build a public design system site from an app codebase, then keep it in sync |
| `design-engineer-router` | Picks and runs Emil Kowalski design skills on every UI task (emil-* skills not included) |
| `design-process` | 5-step first-principles AI design process for any AI canvas tool (Paper, Wonder, pen.dev, Figma MCP, Figma Console MCP, and more), Mobbin references placed on the canvas, two human gates |
| `composition-patterns` | Scalable React composition patterns |
| `convex-best-practices` | Production-ready Convex app guidance |
| `deploy-to-vercel` | Vercel deployment workflows |
| `faiz-editorial-film-edit` | Archival editorial film edits for presenter videos, rendered with raea |
| `flat-isometric-motion` | Playful flat-isometric SVG illustrations for websites and apps, animated live in the page with 3D re-projection and Echo motion blur; optional 60fps MP4 export; inspired by @desdivj |
| `frontend-design` | High-quality frontend design direction |
| `frontend-skill` | Strong UI structure for landing pages and apps |
| `gpt-tasteskill` | Advanced visual taste and motion direction |
| `grainy-gradient` | Soft grainy gradient backgrounds and covers |
| `hermes-wag-summarizer` | Automated WhatsApp group summary cronjobs via Hermes |
| `landing-page-copywriter` | Conversion-focused landing page copy |
| `make-interfaces-feel-better` | UI polish, motion, and interaction refinement |
| `medical-qa-research` | Evidence-based multilingual medical Q&A, 60 clinical calculators, 52 health quizzes, and 134,700+ Vietnam medical & BHYT facilities via zero-auth MCP ([Health Vietnam](https://github.com/healthvietnam/healthvietnam.com), educational reference, Zero-PHI) |
| `mobbin` | Mobbin UI references through the MCP and the REST API: search screens, flows and sections, and save hi-res images to disk (the MCP `image_url` is full size, the inline preview is not); `scripts/mobbin.py` needs a Team or Enterprise API key for bulk downloads |
| `morphing-avatar-menu` | Morphing avatar-to-menu with dual layoutId springs in React + Motion |
| `nice-scrollbar` | Polished overlay scrollbar based on @kubai087 (枯白 Kubai)'s "999 Design Tips 032": thin overlay bar, thumb thickens on hover/drag, length cap in menus, sticky horizontal bar, optional search marks and position bubble |
| `pdf` | PDF reading, generation, and review workflows |
| `plus-lighter-text` | Text over colored backgrounds with mix-blend-mode: plus-lighter instead of opacity, so it reads like light instead of looking muddy |
| `prd` | Product requirements and planning docs |
| `react-best-practices` | React and Next.js performance patterns |
| `react-native-skills` | React Native and Expo best practices |
| `react-view-transitions` | Native-feeling React view transitions |
| `receiving-code-review` | Handling and validating review feedback |
| `refactor-clean` | Safe cleanup and dead-code removal |
| `requesting-code-review` | Preparing work for code review |
| `scrollbar-gutter` | Prevent 12–15px horizontal layout shift with scrollbar-gutter: stable |
| `seo-audit` | SEO auditing and diagnostics |
| `shadcn` | shadcn/ui management and usage |
| `sidebar-polish` | Build a new app sidebar from scratch or polish an existing one: parametric 5-knob alignment on one icon spine, mirrored spines, shared header/top-bar rhythm, and collapse to an icon rail that keeps icons and rows in place |
| `skeleton-dither` | ASCII dither skeletons and decode reveals |
| `social-content` | Social media content workflows |
| `supabase-postgres-best-practices` | Postgres and Supabase optimization |
| `systematic-debugging` | Structured debugging workflows |
| `ui-ux-pro-max` | Broad UI/UX system guidance |
| `web-design-guidelines` | UI review and accessibility checks |
| `youtube-thumbnail-formats` | 24 proven YouTube thumbnail formats (by HitachiVisuals) with reference screenshots, data rules, niche cheat sheet, and 3-variant A/B testing workflow |
| `yt-tutor-video-edit` | YouTube tutorial edits from Shotbase, Cap or CleanShot X: cuts, prompt zooms, SRT, chapters, -14 LUFS, merge, HEVC (needs cap-course-edit, not included) |

## How to Use

1. Browse the `skills/` folder.
2. Open the target skill directory.
3. Read its `SKILL.md` file for instructions, scope, and workflow.
4. Use any included supporting files such as references, scripts, assets, or examples.

## Notes

- `.skill-lock.json` is intentionally ignored and not committed.
- Skill folders may include helper docs, assets, scripts, and references in addition to `SKILL.md`.

## Contributing

If you want to expand this collection, add or update skill folders inside `skills/` and keep each skill self-contained and well-documented.
