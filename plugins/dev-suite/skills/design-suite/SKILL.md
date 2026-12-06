---
name: design-suite
description: >-
  Unified Frontend Design & Motion Intelligence Hub. Combines Taste-Skill (art direction, editorial layouts,
  and anti-AI-slop frontend), Transitions.dev (GPU-accelerated CSS transition tokens and 43+ motion patterns),
  React Bits (animated backgrounds, text effects, and interactive components), Astryx (Meta's React 19+ StyleX
  agent-ready component system), and UI/UX Pro Max (design systems, 194 product palettes, accessibility WCAG AA).
allowed-tools:
  - run_command
  - read_file
  - write_file
  - edit_file
---

# UI/UX Pro Max — Design, Taste & Motion Suite (`design-suite`)

The definitive frontend design and animation intelligence for web, mobile, and desktop applications.

## 1. Core Design Pillars

### A. Enterprise & Agent-Ready Components (`meta/astryx`)
- **React 19+ & StyleX Architecture**: 150+ accessible components with pre-compiled atomic CSS in layers (`@layer astryx-base`).
- **Zero Lock-in**: Works with pure CSS, Tailwind `className`, or typed `xstyle` (StyleX).
- **Instant Theming**: CSS custom properties cascade (`var(--color-...)`) with zero re-renders on theme/dark-mode switches.
- **Agent CLI**: Non-blocking `init` (creates `AGENTS.md` contracts) and `swizzle <Component>` to eject source directly into project.
- Full guide: [`references/astryx-guide.md`](references/astryx-guide.md).

### B. Art Direction & Anti-AI Slop (`taste-skill`)
- **No Template Clichés**: Avoid the generic AI-generated look (repetitive purple-on-black cards, floating 3D balls, bloated hero copy).
- **One System, Equal Edges**: Enforce strict vertical rhythm and symmetrical outer margins.
- **Dealt Moments**: Dedicate one memorable, focused moment per screen rather than competing micro-animations.
- **Editorial Typography & Hierarchy**: Bold contrast between display titles and legible body copy.
- Full guide: [`references/art-direction-taste.md`](references/art-direction-taste.md).

### C. Motion Tokens & GPU Transitions (`transitions.dev`)
- **Compositor-Only Motion**: Animate strictly with `transform` and `opacity` to avoid layout recalculation (zero CLS).
- **Standard Motion Tokens**:
  ```css
  :root {
    --duration-instant: 100ms;
    --duration-fast: 180ms;
    --duration-normal: 260ms;
    --duration-slow: 400ms;
    --ease-out: cubic-bezier(0.16, 1, 0.3, 1);
    --ease-in-out: cubic-bezier(0.65, 0, 0.35, 1);
    --ease-spring: cubic-bezier(0.34, 1.56, 0.64, 1);
  }
  ```
- **43+ Transition Patterns**: Modals, dropdowns, sliding tabs, skeleton loaders, error shakes, and reveals.
- Full guide: [`references/transitions-tokens.md`](references/transitions-tokens.md).

### D. Interactive Components & Animations (`react-bits`)
- **Text Animations**: `BlurText`, `DecryptedText`, `CountUp`, `CircularText`, `EchoText`.
- **Interactive UI Bits**: `BorderGlow`, `CardNav`, `CardSwap`, `BounceCards`, `AnimatedList`, `BubbleMenu`.
- **Dynamic Backgrounds & FX**: `Aurora`, `Balatro`, `Beams`, `DarkVeil`, `ClickSpark`, `BlobCursor`.
- Full catalog: [`references/react-bits-catalog.md`](references/react-bits-catalog.md).

### E. Design Systems & Interaction Integrity (`ui-ux-pro-max`)
- **Accessibility**: Minimum 4.5:1 text contrast (WCAG 2.2 AA), touch targets 44×44px, `prefers-reduced-motion`.
- **Click-Path Audit**: 4-state lifecycle (`Idle` → `Loading` → `Success/Error` → `Settled`) and double-submit prevention.

### F. Gemini 4 Frontend Discipline (`google-gemini/demolab`)
- **Typography & Layout Limits**: At most 2 font families (`tabular-nums` instead of a 3rd mono font), at most 3 body size steps, zero `<13px` text above the fold, and direct live-content opening for dashboards/tools.
- **Zero Decorative Clutter**: No eyebrow kickers, no decorative badges/chips, no nested card-in-card borders, and max 1 primary CTA per section.
- Full checklist: [`references/gemini-frontend-guide.md`](references/gemini-frontend-guide.md).

### G. Portable Contracts (`DESIGN.md` & `SITE.md`)
- **Single-File Design System**: Extract or maintain `DESIGN.md` (palette, CSS variables, typography, interaction states) and `SITE.md` (live route/screen manifest) locally without requiring a persistent Stitch MCP server.
- Full workflow: [`references/design-md-and-site-md.md`](references/design-md-and-site-md.md).

### H. Static UI Code Audit (`ui-code-audit` + `impeccable`)
- **Deterministic Slop Detector**: Run `impeccable.exe detect` (62 rules, zero LLM) before manual `rg` inspection, classify findings into `Floor` (blocking), `Reflex` (needs justification), and `Finish` (optional polish), and use [`references/impeccable-vocabulary.md`](references/impeccable-vocabulary.md) for surgical refinement (`critique`, `audit`, `polish`, `bolder`, `quieter`, `harden`).
- **Source-Level Review**: Audit React/CSS/Tailwind and Rust `egui` UI code via `rg` + line-anchored findings (`path:line`, What/Why/Fix) to catch hidden states and accessibility regressions beyond screenshots.
- Checklist: [`references/ui-code-audit.md`](references/ui-code-audit.md).

## 2. Fast Search & Extraction Tools
Query design patterns or extract portable contracts and static HTML snapshots from the shell:
```powershell
python C:\Projetos\agent-toolkit\plugins\dev-suite\skills\design-suite\scripts\search.py "<query>" [--domain astryx|taste|transition|react-bits|color|typography]
python C:\Projetos\agent-toolkit\plugins\dev-suite\skills\design-suite\scripts\extract_design_md.py --project <caminho> --out DESIGN.md --site SITE.md
python C:\Projetos\agent-toolkit\plugins\dev-suite\skills\design-suite\scripts\extract_design_md.py --enhance-prompt "<pedido>" --design DESIGN.md
python C:\Projetos\agent-toolkit\plugins\dev-suite\skills\design-suite\scripts\extract_static_html.py http://localhost:3000 -o snapshot.html
C:\Projetos\tools\bin\impeccable\impeccable.exe detect <arquivo_ou_pasta> --json
```

## 3. Integração automática (Handoffs)
- **Refino de especificação a cota zero**: acionar `llm-router` (`extract_design_md.py --enhance-prompt`) antes de gerar interfaces complexas.
- **Implementação limpa**: aplicar `code-minimalist` para gerar apenas o menor diff funcional sem dependências supérfluas.
- **Desktop Rust (`egui`)**: em apps Windows nativos, combinar com `rust-engineer` (`references/egui-windows-desktop.md`).
- **Animações e walkthroughs de UI**: enviar `DESIGN.md` + capturas para `video-director` (`references/ui-walkthrough-remotion.md`).
- **Entrega de snapshots**: arquivar snapshots HTML/PNG de revisão no Google Drive via `gdrive`.
- **Fechamento**: validar build/testes e versionar via `git-hygiene`.
