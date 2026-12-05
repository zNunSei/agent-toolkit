# UI Motion Tokens & GPU-Accelerated Transitions (`transitions.dev`)

Based on the canonical patterns from `Jakubantalik/transitions.dev`.

## 1. Standard CSS Motion Tokens

```css
:root {
  /* Durations */
  --duration-instant: 100ms;
  --duration-fast: 180ms;
  --duration-normal: 260ms;
  --duration-slow: 400ms;
  --duration-deliberate: 600ms;

  /* Easing Curves */
  --ease-standard: cubic-bezier(0.2, 0, 0, 1);
  --ease-out: cubic-bezier(0.16, 1, 0.3, 1);      /* Deceleration for entrances */
  --ease-in: cubic-bezier(0.7, 0, 0.84, 0);       /* Acceleration for exits */
  --ease-in-out: cubic-bezier(0.65, 0, 0.35, 1);  /* Symmetrical transitions */
  --ease-spring: cubic-bezier(0.34, 1.56, 0.64, 1);/* Bouncy micro-feedback */
  --ease-bounce: cubic-bezier(0.175, 0.885, 0.32, 1.275);
}

@media (prefers-reduced-motion: reduce) {
  :root {
    --duration-instant: 0ms;
    --duration-fast: 0ms;
    --duration-normal: 0ms;
    --duration-slow: 0ms;
  }
}
```

## 2. Golden Rule: Compositor-Only Transitions
**Never animate:** `width`, `height`, `top`, `left`, `margin`, `padding` (causes layout recalculation & frame drops).
**Always animate:** `transform` (`translate3d`, `scale`) and `opacity` (handled on GPU compositor thread).

## 3. High-Frequency Transition Patterns

### A. Dropdown / Menu Popover
```css
.popover {
  opacity: 0;
  transform: scale(0.96) translateY(-4px);
  transform-origin: top center;
  transition: opacity var(--duration-fast) var(--ease-out),
              transform var(--duration-fast) var(--ease-out);
  pointer-events: none;
}
.popover[data-state="open"] {
  opacity: 1;
  transform: scale(1) translateY(0);
  pointer-events: auto;
}
```

### B. Modal / Dialog Backdrop & Card
```css
.dialog-backdrop {
  opacity: 0;
  transition: opacity var(--duration-normal) var(--ease-standard);
}
.dialog-backdrop[data-state="open"] {
  opacity: 1;
}

.dialog-card {
  opacity: 0;
  transform: scale(0.95) translateY(8px);
  transition: opacity var(--duration-normal) var(--ease-out),
              transform var(--duration-normal) var(--ease-spring);
}
.dialog-card[data-state="open"] {
  opacity: 1;
  transform: scale(1) translateY(0);
}
```

### C. Error Shake
```css
@keyframes error-shake {
  0%, 100% { transform: translateX(0); }
  20%, 60% { transform: translateX(-4px); }
  40%, 80% { transform: translateX(4px); }
}
.input-error {
  animation: error-shake 320ms var(--ease-in-out);
}
```

### D. Skeleton Shimmer
```css
.skeleton {
  background: linear-gradient(90deg, rgba(255,255,255,0.04) 25%, rgba(255,255,255,0.12) 50%, rgba(255,255,255,0.04) 75%);
  background-size: 200% 100%;
  animation: shimmer 1.6s infinite linear;
}
@keyframes shimmer {
  0% { background-position: 200% 0; }
  100% { background-position: -200% 0; }
}
```
