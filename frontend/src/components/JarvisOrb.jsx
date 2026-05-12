import React from 'react';

const statusColors = {
  idle: '#00d4ff',
  wake_listen: '#7c3aed',
  listening: '#00ff88',
  processing: '#f59e0b',
  speaking: '#ff6b6b',
};

export default function JarvisOrb({ status, onClick, interimTranscript }) {
  const color = statusColors[status] || statusColors.idle;

  return (
    <div className="orb-wrapper" onClick={onClick}>
      <div className={`orb orb-${status}`} style={{ '--orb-color': color }}>
        <div className="orb-ring orb-ring-1" />
        <div className="orb-ring orb-ring-2" />
        <div className="orb-ring orb-ring-3" />
        <div className="orb-core">
          <div className="orb-inner">
            {status === 'listening' && <div className="orb-pulse" />}
            {status === 'processing' && <div className="orb-spinner" />}
            {status === 'speaking' && (
              <div className="orb-waves">
                {[...Array(5)].map((_, i) => (
                  <div key={i} className="orb-wave-bar" style={{ animationDelay: `${i * 0.1}s` }} />
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
      <div className="orb-label">{status.replace('_', ' ').toUpperCase()}</div>
    </div>
  );
}