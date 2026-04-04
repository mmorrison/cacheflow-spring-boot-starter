ABOUTME: Design System Tokens

This directory contains the RiftBound Hub design system tokens used by the UI.
Files:
- design-tokens.json: human and machine readable token definitions (colors, typography, spacing)
- tokens.css: CSS variables mapping to the token values for quick prototyping

How to use:
- Import tokens.css in your global stylesheet to expose CSS variables.
- Access tokens from design-tokens.json in build tooling or runtime if you have a token loader.

Example:
  color: var(--rb-color-primary);
  font-family: var(--rb-font-family);
