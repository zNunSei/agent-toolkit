# Gemini 4 Frontend Design Checklist (`google-gemini/demolab`, Apache-2.0)

Rules calibrated for Gemini 4 models when creating or redesigning web interfaces.

## 1. Visual Direction & Color
- Honor explicit style requests; otherwise derive palette, contrast, and layout rhythm from the subject's real materials and audience.
- Avoid defaulting to warm beige/terracotta or dark slate with neon purple unless requested.
- Keep desktop navigation on a single compact line with a prominent brand title/wordmark. On hero-led pages, bleed the hero seamlessly to `y = 0` behind a borderless header bar, adding surface separation on scroll.
- Define clean theme tokens (`:root` CSS variables or Tailwind `@theme`) with WCAG AA `4.5:1` text contrast.

## 2. Opening Format & Typography Discipline
- **Opening format fit**: Content/workspace apps (dashboards, docs, news, tools) open directly into live content with zero marketing hero banner. Hero-led pages use a bold non-split composition bleeding to `y = 0` with `<= 25` words of supporting copy, one primary action, and no bottom KPI/spec strip.
- **Font limits**: At most `2` font families. Use `font-variant-numeric: tabular-nums` on the body font instead of a 3rd monospace font (unless building a code/terminal/docs tool).
- **Body hierarchy**: At most `3` distinct body font-size steps below the hero (`4` only for dense dashboards/tables); zero `< 13px` (`0.8125rem`) text above the fold; sentence-case UI labels.

## 3. Zero Decorative UI Clutter
- Start sections directly with `<h1>`/`<h2>` — no `.eyebrow`/`.kicker` labels or `ALL CAPS` kickers above headings.
- No decorative non-interactive badges, chips, or category tags above headings, over images, or inside cards.
- At most one primary CTA button per content section; use non-button controls (segmented toggle, tabs, radios, `<select>`) for mode/filter/size choices.
- Group content with whitespace, `1px` dividers, or surface tint instead of nested card-in-card borders.
- No decorative numbering (`01`, `[ 01 / 04 ]`) or synthetic `"LIVE"`/`"SCROLL"` cues.
- Lead headings with user benefits rather than raw specs, keep headlines whole without `<br><em>` italic splits, and avoid em-dashes in generated UI copy.

## 4. Pre-Delivery Visual Critique
- Run the local server and capture screenshots on both **desktop** (opening viewport + scrolled below-the-fold) and **mobile (`390x844`)**.
- Verify single-line desktop nav, scrolled header separation, zero text collisions, explicit CSS transition properties (never `transition: all`), and `@media (prefers-reduced-motion: reduce)`.
