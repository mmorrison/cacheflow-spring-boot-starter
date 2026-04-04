// ABOUTME: Paperclip Panel component
// ABOUTME: Lightweight React UI for managing Paperclip tasks
import React, { useState } from 'react'

// Default seed data for reset capability
const DEFAULT_SEED = [
  { id: 't1', name: 'Draft UX spec', status: 'pending', priority: 'high', owner: 'Alex', due: '2026-04-15' },
  { id: 't2', name: 'Create wireframes', status: 'in_progress', priority: 'medium', owner: 'Sam', due: '2026-04-20' },
  { id: 't3', name: 'User validation', status: 'completed', priority: 'low', owner: 'Jordan', due: '2026-04-05' },
  { id: 't4', name: 'Accessibility review', status: 'pending', priority: 'high', owner: '', due: '' },
]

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

export default function PaperclipPanel({ initialTasks = [], onChange = () => {} }) {
  const [tasks, setTasks] = useState(initialTasks.length ? initialTasks : [
    { id: 't1', name: 'Draft UX spec', status: 'pending', priority: 'high', owner: 'Alex', due: '2026-04-15' },
    { id: 't2', name: 'Create wireframes', status: 'in_progress', priority: 'medium', owner: 'Sam', due: '2026-04-20' },
    { id: 't3', name: 'User validation', status: 'completed', priority: 'low', owner: 'Jordan', due: '2026-04-05' },
    { id: 't4', name: 'Accessibility review', status: 'pending', priority: 'high', owner: '', due: '' },
  ])

  function mutate(mutator) {
    setTasks((ts) => {
      const next = mutator(ts)
      if (typeof onChange === 'function') onChange(next)
      return next
    })
  }

  function advance(id) {
    mutate((ts) => ts.map((t) =>
      t.id === id ? { ...t, status: NEXT_STATUS[t.status] } : t
    ))
  }

  function cancel(id) {
    mutate((ts) => ts.map((t) => (t.id === id ? { ...t, status: 'cancelled' } : t)))
  }

  const todayStr = new Date().toISOString().slice(0, 10)
  const [seedSnapshot] = useState(
    initialTasks.length ? initialTasks.map((t) => ({ ...t })) : DEFAULT_SEED.map((t) => ({ ...t }))
  )

  function resetToSeed() {
    mutate((ts) => seedSnapshot.map((t) => ({ ...t })))
    setExportMsg('Reset to seed')
    setTimeout(() => setExportMsg(null), 1500)
  }
  const [exportMsg, setExportMsg] = useState(null)

  function exportJson() {
    try {
      const data = JSON.stringify(tasks, null, 2)
      if (navigator.clipboard && window) {
        navigator.clipboard.writeText(data)
        setExportMsg('Exported to clipboard')
        setTimeout(() => setExportMsg(null), 1500)
      }
    } catch (e) {
      setExportMsg('Export failed')
      setTimeout(() => setExportMsg(null), 1500)
    }
  }

  // New task form state
  const [newTask, setNewTask] = useState({ name: '', priority: 'medium', owner: '', due: '' })
  const [statusFilter, setStatusFilter] = useState('all')
  const [ownerFilter, setOwnerFilter] = useState('all')
  function addTask() {
    const name = newTask.name.trim()
    if (!name) return
    const id = 't' + Math.random().toString(36).slice(2, 7)
    const t = {
      id,
      name,
      status: 'pending',
      priority: newTask.priority,
      owner: newTask.owner,
      due: newTask.due,
    }
    mutate((ts) => [...ts, t])
    setNewTask({ name: '', priority: 'medium', owner: '', due: '' })
  }

  const filteredTasks = tasks.filter((t) => {
    if (statusFilter !== 'all' && t.status !== statusFilter) return false
    if (ownerFilter !== 'all' && t.owner !== ownerFilter) return false
    return true
  })

  return (
    <section aria-label="Paperclip tasks panel" style={styles.panel}>
      <h2 style={styles.title}>Paperclip Tasks</h2>
      <div style={{marginBottom: 8, display:'flex', alignItems:'center', gap:8}}>
        <input
          placeholder="New task"
          value={newTask.name}
          onChange={(e) => setNewTask((n) => ({ ...n, name: e.target.value }))}
          style={{ ...styles.input, minWidth: 180 }}
        />
        <select value={newTask.priority} onChange={(e) => setNewTask((n) => ({ ...n, priority: e.target.value }))} style={styles.input} aria-label="new-task-priority">
          <option value="high">high</option>
          <option value="medium">medium</option>
          <option value="low">low</option>
        </select>
        <input placeholder="Owner" value={newTask.owner} onChange={(e) => setNewTask((n) => ({ ...n, owner: e.target.value }))} style={styles.input} aria-label="new-task-owner"/>
        <input type="date" value={newTask.due} onChange={(e) => setNewTask((n) => ({ ...n, due: e.target.value }))} style={styles.input} aria-label="new-task-due"/>
        <button onClick={addTask} style={styles.button} aria-label="add-task">Add Task</button>
        <button onClick={exportJson} style={styles.button} aria-label="export-tasks">Export</button>
        <button onClick={resetToSeed} style={styles.button} aria-label="reset-tasks">Reset</button>
        <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} style={styles.input} aria-label="status-filter">
          <option value="all">All Status</option>
          <option value="pending">Pending</option>
          <option value="in_progress">In Progress</option>
          <option value="completed">Completed</option>
          <option value="cancelled">Cancelled</option>
        </select>
        <select value={ownerFilter} onChange={(e) => setOwnerFilter(e.target.value)} style={styles.input} aria-label="owner-filter">
          <option value="all">All Owners</option>
          <option value="Alex">Alex</option>
          <option value="Sam">Sam</option>
          <option value="Jordan">Jordan</option>
          <option value="Taylor">Taylor</option>
        </select>
        {exportMsg ? <span style={{marginLeft: 8, fontSize: 12, color: '#374151'}}>{exportMsg}</span> : null}
      </div>
      <table style={styles.table} aria-label="tasks-table">
        <thead>
          <tr>
            <th style={styles.th}>Task</th>
            <th style={styles.th}>Status</th>
            <th style={styles.th}>Priority</th>
            <th style={styles.th}>Owner</th>
            <th style={styles.th}>Due</th>
            <th style={styles.th}>Actions</th>
          </tr>
        </thead>
        <tbody>
          {filteredTasks.map((t) => {
            const s = statusLabel(t.status)
            const isOverdue = t.due && t.due < todayStr && t.status !== 'completed' && t.status !== 'cancelled'
            return (
              <tr key={t.id}>
                <td style={styles.td}>{t.name}</td>
                <td style={styles.td}>
                  <span style={{...styles.badge, background: s.color, color: '#fff'}} aria-label={`status-${t.status}`}>
                    {s.text}
                  </span>
                  {isOverdue ? (
                    <span style={{...styles.badge, background: '#f87171', marginLeft: 6}} aria-label={`overdue-${t.id}`}>Overdue</span>
                  ) : null}
                </td>
                <td style={styles.td}>{t.priority}</td>
                <td style={styles.td}>
                  <select
                    value={t.owner || ''}
                    onChange={(e) => mutate((ts) => ts.map((x) => x.id === t.id ? { ...x, owner: e.target.value } : x))}
                    aria-label={`owner-${t.id}`}
                    style={styles.input}
                  >
                    <option value="">Unassigned</option>
                    <option value="Alex">Alex</option>
                    <option value="Sam">Sam</option>
                    <option value="Jordan">Jordan</option>
                    <option value="Taylor">Taylor</option>
                  </select>
                </td>
                <td style={styles.td}>
                  <input
                    type="date"
                    value={t.due || ''}
                    onChange={(e) => mutate((ts) => ts.map((x) => x.id === t.id ? { ...x, due: e.target.value } : x))}
                    style={styles.input}
                    aria-label={`due-${t.id}`}
                  />
                </td>
                <td style={styles.td}>
                  <button onClick={() => advance(t.id)} style={styles.button} aria-label={`advance-${t.id}`}>
                    Advance
                  </button>
                  <button onClick={() => cancel(t.id)} style={{...styles.button, marginLeft: 6}} aria-label={`cancel-${t.id}`}>
                    Cancel
                  </button>
                  <button onClick={() => setTasks((ts) => ts.filter((x) => x.id !== t.id))} style={{...styles.button, marginLeft: 6}} aria-label={`delete-${t.id}`}>
                    Delete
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
  input: {
    padding: '6px 8px',
    borderRadius: 6,
    border: '1px solid #d1d5db',
    fontSize: 12,
  },
}
