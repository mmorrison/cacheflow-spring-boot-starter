# RiftBound Hub Design System

This document defines the core design tokens and principles for the RiftBound Hub, ensuring consistency across Web and iOS applications.

## 1. Color Palette

### Brand Colors
| Token | Hex | RGB | Description |
|---|---|---|---|
| `primary` | `#9b4dff` | `155, 77, 255` | Core Rift Purple |
| `primary-light` | `#b070ff` | `176, 112, 255` | |
| `primary-dark` | `#7b3dcc` | `123, 61, 204` | |
| `secondary` | `#00e5ff` | `0, 229, 255` | Rift Cyan |
| `accent` | `#ff00ff` | `255, 0, 255` | Rift Magenta |

### Neutrals / Grays
| Token | Hex | Description |
|---|---|---|
| `bg-dark` | `#0a0a14` | Main Background |
| `bg-darker` | `#05050a` | Deep Background |
| `surface` | `#151525` | Card/Section Background |
| `surface-elevated` | `#1e1e30` | Hover/Active Background |
| `text` | `#f0f0f5` | Main Text |
| `text-muted` | `#a0a0b0` | Subtitles / Secondary Text |
| `text-disabled` | `#606070` | |

### Semantic Colors
| Token | Hex | Description |
|---|---|---|
| `success` | `#00c853` | Green |
| `warning` | `#ffab00` | Amber |
| `error` | `#ff1744` | Red |
| `info` | `#2979ff` | Blue |

## 2. Typography

- **Font Family:** `Inter`, sans-serif
- **Base Size:** `16px` (1rem)
- **Scale:** 1.25 (Major Third)

| Token | Size (rem) | Size (px) | Weight |
|---|---|---|---|
| `h1` | `3.815rem` | ~61px | 800 (ExtraBold) |
| `h2` | `3.052rem` | ~49px | 800 |
| `h3` | `2.441rem` | ~39px | 700 (Bold) |
| `h4` | `1.953rem` | ~31px | 700 |
| `h5` | `1.563rem` | ~25px | 600 (SemiBold) |
| `h6` | `1.25rem` | 20px | 600 |
| `body` | `1rem` | 16px | 400 (Regular) |
| `small` | `0.8rem` | ~13px | 400 |

## 3. Spacing Scale

Base Unit: `4px`

| Token | Pixels | rem |
|---|---|---|
| `xs` | `4px` | `0.25rem` |
| `sm` | `8px` | `0.5rem` |
| `md` | `12px` | `0.75rem` |
| `lg` | `16px` | `1rem` |
| `xl` | `24px` | `1.5rem` |
| `2xl` | `32px` | `2rem` |
| `3xl` | `48px` | `3rem` |
| `4xl` | `64px` | `4rem` |
| `5xl` | `96px` | `6rem` |
| `6xl` | `128px` | `8rem` |

## 4. Effects & Elevation

### Glow
- `glow-primary`: `0 0 20px rgba(155, 77, 255, 0.4)`
- `glow-primary-strong`: `0 0 30px rgba(155, 77, 255, 0.6)`

### Blur
- `blur-standard`: `10px`
- `blur-heavy`: `20px`

## 5. Components (Conceptual)

### Buttons
- **Primary:** Background `primary`, text `white`, `glow-primary` on hover.
- **Secondary:** Border `primary`, text `primary`, fills `primary` on hover.
- **Outline:** Border `rgba(255, 255, 255, 0.2)`, text `white`, border `primary` on hover.

### Cards
- **Hub Card:** Background `surface`, border `1px solid rgba(255, 255, 255, 0.05)`, border `primary` and lift `5px` on hover.

## 6. Implementation

Design tokens are implemented natively in each application to ensure platform-appropriate usage while maintaining visual consistency.

### Web Dashboard (`apps/web-dashboard`)
- **CSS Variables:** Defined in `src/index.css` using the `:root` selector.
- **Utility Classes:** TailwindCSS configuration leverages these variables for consistent styling.
- **Theme:** Dark-first aesthetic with Rift Purple highlights and glow effects.

### iOS App (`apps/ios-app`)
- **Theme Engine:** Centralized in `RiftBound/Core/Theme.swift`.
- **Color Extensions:** custom `Color(hex:)` initializer allows for direct usage of design tokens.
- **Components:** Swift UI components consume `Theme.Colors` and `Theme.Spacing` for consistent layouts.

## 7. Guidelines

- **Always use tokens:** Never hard-code hex values in application code. Use CSS variables or `Theme.Colors`.
- **Maintain Contrast:** Ensure text remains readable against deep backgrounds (`bg-dark` / `surface`).
- **Glow with Purpose:** Reserve `glow-primary` for interactive elements and high-signal indicators.
