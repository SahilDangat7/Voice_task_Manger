import React from 'react';

const PRIORITY_COLORS = {
  urgent: { color: '#ff4444', bg: '#ff444418', label: 'URGENT' },
  high:   { color: '#ff9500', bg: '#ff950018', label: 'HIGH' },
  medium: null,
  low:    { color: '#7aa3c0', bg: '#7aa3c018', label: 'LOW' },
};

const RECURRENCE_LABELS = {
  daily:     '↻ daily',
  weekly:    '↻ weekly',
  biweekly:  '↻ biweekly',
  monthly:   '↻ monthly',
};

function getRecurrenceLabel(r) {
  if (!r) return null;
  if (RECURRENCE_LABELS[r]) return RECURRENCE_LABELS[r];
  if (r.startsWith('every ')) return `↻ ${r}`;
  return `↻ ${r}`;
}

function getIndicatorColor(task) {
  if (task.completed) return '#3a5570';
  const p = PRIORITY_COLORS[task.priority];
  return p ? p.color : '#00d4ff';
}

export default function TaskList({ tasks }) {
  if (!tasks || tasks.length === 0) {
    return (
      <div className="task-list-empty">
        <div className="empty-icon">📋</div>
        <p>No tasks yet.</p>
        <p className="empty-hint">Say "Hey Jarvis, add a task" to get started.</p>
      </div>
    );
  }

  const sorted = [...tasks].sort((a, b) => {
    if (a.completed !== b.completed) return a.completed - b.completed;
    const order = { urgent: 0, high: 1, medium: 2, low: 3 };
    return (order[a.priority] ?? 2) - (order[b.priority] ?? 2);
  });

  return (
    <ul className="task-list" style={{ listStyle: 'none' }}>
      {sorted.map(task => {
        const priority = PRIORITY_COLORS[task.priority];
        const recurrence = getRecurrenceLabel(task.recurrence);

        return (
          <li key={task.id} className={`task-item ${task.completed ? 'completed' : ''}`}>
            <div className="task-indicator" style={{ background: getIndicatorColor(task) }} />
            <div className="task-content">
              <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>
                <span className="task-title">{task.title}</span>
                {priority && !task.completed && (
                  <span style={{
                    fontSize: 9, fontFamily: 'var(--font-display)',
                    letterSpacing: '1px', padding: '1px 6px',
                    borderRadius: 4, border: `1px solid ${priority.color}`,
                    color: priority.color, background: priority.bg,
                    flexShrink: 0,
                  }}>
                    {priority.label}
                  </span>
                )}
              </div>
              {task.datetime && (
                <span className="task-time" style={{ color: 'var(--text-secondary)' }}>
                  {task.datetime}
                </span>
              )}
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginTop: 2 }}>
                <span className="task-id">#{task.id}</span>
                {recurrence && !task.completed && (
                  <span style={{
                    fontSize: 9, fontFamily: 'var(--font-display)',
                    letterSpacing: '1px', color: '#a855f7',
                  }}>
                    {recurrence}
                  </span>
                )}
              </div>
            </div>
          </li>
        );
      })}
    </ul>
  );
}