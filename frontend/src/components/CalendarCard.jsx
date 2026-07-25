import React from 'react';

export default function CalendarCard({ events, busy, action }) {
  if (action === 'calendar_freebusy') {
    return (
      <div className="wiki-card">
        <div className="card-header">
          <span className="card-label">Availability</span>
          <span className="card-tag">Calendar</span>
        </div>
        <div style={{ padding: 10 }}>
          {!busy || busy.length === 0 ? (
            <div style={{ fontSize: 12, color: '#1D9E75', fontWeight: 500 }}>
              Free all day
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 5 }}>
              {busy.map((slot, i) => (
                <div key={i} style={{
                  display: 'flex', alignItems: 'center', gap: 8,
                  padding: '5px 8px', background: '#fef0ec',
                  border: '0.5px solid #F0997B', borderRadius: 6,
                }}>
                  <span style={{ fontSize: 10, color: '#D85A30' }}>Busy</span>
                  <span style={{ fontSize: 11, color: '#1a1a1a' }}>{slot.start} → {slot.end}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    );
  }

  if (!events || !events.length) return null;

  return (
    <div className="wiki-card">
      <div className="card-header">
        <span className="card-label">
          {action === 'calendar_create' ? 'Event created' : 'Upcoming events'}
        </span>
        <span className="card-tag">{events.length} event{events.length !== 1 ? 's' : ''}</span>
      </div>
      <div>
        {events.map((event, i) => (
          <div key={i} style={{
            padding: '8px 10px',
            borderBottom: '0.5px solid #f5f4f0',
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 2 }}>
              <span style={{ fontSize: 11, fontWeight: 600, color: '#1a1a1a' }}>{event.title}</span>
            </div>
            <div style={{ fontSize: 10, color: '#7F77DD' }}>{event.start_pretty}</div>
            {event.location && (
              <div style={{ fontSize: 10, color: '#aaa', marginTop: 2 }}>{event.location}</div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}