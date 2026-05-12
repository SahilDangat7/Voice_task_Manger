import React from 'react';

const statusMessages = {
  idle: 'Say "Hey Jarvis" to activate',
  wake_listen: 'Listening for wake word...',
  listening: 'Listening — speak now',
  processing: 'Thinking...',
  speaking: 'Jarvis is speaking — talk to interrupt',
};

export default function StatusBar({ status, error, onDismissError }) {
  return (
    <div className="status-bar">
      {error ? (
        <div className="status-error" onClick={onDismissError}>
          ⚠ {error} <span className="dismiss">✕</span>
        </div>
      ) : (
        <div className={`status-message status-${status}`}>
          <span className="status-dot" />
          {statusMessages[status] || 'Ready'}
        </div>
      )}
    </div>
  );
}