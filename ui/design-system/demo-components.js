// ABOUTME: Demo page that renders token-driven UI components using the design-system
import { createButton } from './components/button.js'

document.addEventListener('DOMContentLoaded', () => {
  const root = document.getElementById('demo')

  const btnPrimary = createButton('Primary Button', { variant: 'primary' })
  const btnSecondary = createButton('Secondary Button', { variant: 'secondary' })

  const wrap = document.createElement('div')
  wrap.style.display = 'flex'
  wrap.style.gap = '12px'
  wrap.style.alignItems = 'center'

  wrap.appendChild(btnPrimary)
  wrap.appendChild(btnSecondary)

  root.appendChild(wrap)
})
