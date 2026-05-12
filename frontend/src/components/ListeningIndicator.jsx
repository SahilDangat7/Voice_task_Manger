import React from 'react';

export default function ListeningIndicator({ active }) {
  if (!active) return null;
  return (
    <div className="listening-indicator">
      {[...Array(4)].map((_, i) => (
        <div key={i} className="listening-bar" style={{ animationDelay: `${i * 0.15}s` }} />
      ))}
    </div>
  );
}