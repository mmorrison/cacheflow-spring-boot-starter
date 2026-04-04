// ABOUTME: Lightweight button component that leverages design tokens
// This module exports a single factory: createButton(label, options)
// - label: string for button text
// - options: { variant: 'primary'|'secondary' } (future extensibility)

export function createButton(label, options = {}) {
  const { variant = 'primary' } = options
  const btn = document.createElement('button')
  btn.textContent = label
  btn.className = 'rb-btn'

  // Use token-driven styling via CSS variables to stay in sync with design-system
  btn.style.fontFamily = 'var(--rb-font-family)'
  btn.style.fontSize = 'var(--rb-font-base)'
  btn.style.borderRadius = '6px'
  btn.style.cursor = 'pointer'

  if (variant === 'secondary') {
    btn.style.backgroundColor = 'var(--rb-bg-default)'
    btn.style.color = 'var(--rb-color-primary)'
    btn.style.border = '1px solid var(--rb-color-primary)'
  } else {
    btn.style.backgroundColor = 'var(--rb-color-primary)'
    btn.style.color = '#ffffff'
    btn.style.border = '0'
  }

  btn.style.padding = 'var(--rb-spacing-md) var(--rb-spacing-lg)'
  // Subtle elevation using shadow to hint towards the design-system surface concept
  btn.style.boxShadow = '0 2px 6px rgba(0,0,0,0.2)'
  return btn
}
