import React, { useEffect, useRef } from 'react';

export default function Conversation({ messages, interimTranscript }) {
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, interimTranscript]);

  if (!messages.length && !interimTranscript) {
    return (
      <div className="conversation-empty">
        <p>Conversation will appear here.<br/><br/>Say "Hey Jarvis" to begin.</p>
      </div>
    );
  }

  return (
    <div className="conversation">
      {messages.map((msg, i) => (
        <div key={i} className={`message message-${msg.role}`}>
          <div className="message-sender">
            {msg.role === 'user' ? 'YOU' : 'JARVIS'}
            <span className="message-time">
              {msg.timestamp ? new Date(msg.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : ''}
            </span>
          </div>
          <div className="message-bubble">
            {msg.content}
            {msg.action && msg.action !== 'none' && (
              <span className="message-action-badge">{msg.action}</span>
            )}
          </div>
        </div>
      ))}
      {interimTranscript && (
        <div className="message message-user message-interim">
          <div className="message-sender">YOU</div>
          <div className="message-bubble interim">
            <span className="interim-dots">●</span>
            {interimTranscript}
          </div>
        </div>
      )}
      <div ref={bottomRef} />
    </div>
  );
}