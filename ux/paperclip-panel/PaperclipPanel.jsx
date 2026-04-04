// ABOUTME: Paperclip Panel component
// ABOUTME: Lightweight React UI for managing Paperclip tasks
import React, { useState } from 'react'

// Simple status progression: pending -> in_progress -> completed
const NEXT_STATUS = {
  pending: 'in_progress',
  in_progress: 'completed',
  completed: 'completed',
  cancelled: 'cancelled',
}

function statusLabel(status) {
  const map = {
    pending: { text: 'Pending', color: '#6b7280' },
    in_progress: { text: 'In Progress', color: '#3b82f6' },
    completed: { text: 'Completed', color: '#10b981' },
    cancelled: { text: 'Cancelled', color: '#f87171' },
  }
  return map[status] || map.pending
}

export default function PaperclipPanel({ initialTasks = [] }) {
  const [tasks, setTasks] = useState(initialTasks.length ? initialTasks : [
    { id: 't1', name: 'Draft UX spec', status: 'pending', priority: 'high' },
    { id: 't2', name: 'Create wireframes', status: 'in_progress', priority: 'medium' },
    { id: 't3', name: 'User validation', status: 'completed', priority: 'low' },
    { id: 't4', name: 'Accessibility review', status: 'pending', priority: 'high' },
  ])

  function advance(id) {
    setTasks((ts) => ts.map((t) =>
      t.id === id ? { ...t, status: NEXT_STATUS[t.status] } : t
    ))
  }

  function cancel(id) {
    setTasks((ts) => ts.map((t) => (t.id === id ? { ...t, status: 'cancelled' } : t)))
  }

  return (
    <section aria-label="Paperclip tasks panel" style={styles.panel}>
      <h2 style={styles.title}>Paperclip Tasks</h2>
      <table style={styles.table} aria-label="tasks-table">
        <thead>
          <tr>
            <th style={styles.th}>Task</th>
            <th style={styles.th}>Status</th>
            <th style={styles.th}>Priority</th>
            <th style={styles.th}>Actions</th>
          </tr>
        </thead>
        <tbody>
          {tasks.map((t) => {
            const s = statusLabel(t.status)
            return (
              <tr key={t.id}>
                <td style={styles.td}>{t.name}</td>
                <td style={styles.td}>
                  <span style={{...styles.badge, background: s.color, color: '#fff'}} aria-label={`status-${t.status}`}>
                    {s.text}
                  </span>
                </td>
                <td style={styles.td}>{t.priority}</td>
                <td style={styles.td}>
                  <button onClick={() => advance(t.id)} style={styles.button} aria-label={`advance-${t.id}`}>
                    Advance
                  </button>
                  <button onClick={() => cancel(t.id)} style={{...styles.button, marginLeft: 6}} aria-label={`cancel-${t.id}`}>
                    Cancel
                  </button>
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </section>
  )
}

const styles = {
  panel: {
    border: '1px solid #e5e7eb',
    borderRadius: 8,
    padding: 16,
    maxWidth: 720,
    fontFamily: 'Arial, sans-serif',
  },
  title: {
    margin: '0 0 12px 0',
    fontSize: 18,
  },
  table: {
    width: '100%',
    borderCollapse: 'collapse',
  },
  th: {
    textAlign: 'left',
    padding: '8px 6px',
    fontSize: 13,
    color: '#374151',
    borderBottom: '1px solid #e5e7eb',
  },
  td: {
    padding: '8px 6px',
    verticalAlign: 'middle',
  },
  badge: {
    padding: '4px 8px',
    borderRadius: 999,
    fontSize: 12,
  },
  button: {
    padding: '6px 10px',
    borderRadius: 6,
    border: '1px solid #d1d5db',
    background: '#f8f9fa',
    cursor: 'pointer',
  },
}
