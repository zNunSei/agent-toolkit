# Art Direction & Anti-AI Slop Frontend Guide (`taste-skill`)

Based on the core principles of `taste-skill` (Leonxlnx): building web interfaces at the caliber of Figma, Linear, and x.ai.

## 1. The Anti-Slop Visual Rules
- **Kill the Template Gradient**: Never use full-viewport purple/cyan radial gradients behind generic rounded cards. Use intentional backdrop lighting or solid architectural contrast.
- **One System, Equal Edges**:
  - Keep the outer container gutter identical across all sections.
  - Symmetrical grid borders: if a card has a 1px border, ensure adjacent cards align pixel-perfect with shared border collapse or consistent 12px/16px gaps.
- **Real UI & Photography over 3D Bloat**:
  - Replace generic floating 3D spheres/cylinders with real product screenshots, technical diagrams, or authentic licensed photography.
  - Render 3D only when the product itself is hardware or spatial.
- **One Dealt Moment per Page**:
  - Pick *one* standout interactive moment per page: an interactive interactive dial, an accordion that reveals layered cards, or a subtle canvas particle grid. Do not animate everything simultaneously.

## 2. Hero Section Archetypes
1. **Centred Editorial**: Massive typographic statement (48px–72px display font), high-contrast subtitle, single primary action, clean screenshot below.
2. **Split Architectural**: Left column with concise value prop and bullet metrics; right column with live interactive component preview.
3. **Film & Product**: Dark-mode canvas, crisp typography, centered product showcase with subtle ambient glow (`--ease-out` entrance).

## 3. Typography & Copy Standards
- **Plain, Direct Voice**: State what the product does in the first 5 words. No buzzword inflation ("supercharge your workflow with next-gen synergy").
- **Font Scale**:
  - Display: 48px–64px, tight tracking (`letter-spacing: -0.03em`).
  - Headings: 24px–32px, semi-bold (`letter-spacing: -0.02em`).
  - Body: 15px–16px, line-height 1.55 to 1.65, regular weight.
  - Microcopy / Labels: 12px–13px, medium weight, uppercase with +0.05em tracking when used as badges.
