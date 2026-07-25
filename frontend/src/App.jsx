import React, { useEffect, useState, useRef } from 'react';
import AgentGraph from './components/AgentGraph';
import Conversation from './components/Conversation';
import StatusBar from './components/StatusBar';
import { useVoiceAssistant } from './hooks/useVoiceAssistant';
import './App.css';
import DocUpload from './components/DocUpload';

const ALERT_MINUTES_BEFORE = 5;
const CHECK_INTERVAL_MS = 60 * 1000;

function requestNotificationPermission() {
  if ('Notification' in window && Notification.permission === 'default') {
    Notification.requestPermission();
  }
}

function fireNotification(task) {
  if (!('Notification' in window) || Notification.permission !== 'granted') return;
  const n = new Notification(`Jarvis Reminder`, {
    body: `"${task.title}" is due in ${ALERT_MINUTES_BEFORE} minutes`,
    icon: '/favicon.ico',
    tag: `jarvis-task-${task.id}`,
    requireInteraction: false,
  });
  setTimeout(() => n.close(), 8000);
}

export default function App() {
  const {
    status, transcript, interimTranscript, tasks, conversation,
    error, isBrowserSupported, pendingConfirmation,
    startWakeWordListening, activateManually, handleInterruption, resetConversation,
  } = useVoiceAssistant();

  const [started, setStarted] = useState(false);
  const notifiedRef = useRef(new Set());

  const lastAction = conversation.length > 0
    ? conversation.filter(m => m.role === 'assistant').slice(-1)[0]?.action
    : null;

  const handleStart = () => {
    setStarted(true);
    startWakeWordListening();
    requestNotificationPermission();
  };

  const handleOrbClick = () => {
    if (!started) { handleStart(); return; }
    if (status === 'speaking') handleInterruption();
    else activateManually();
  };

  useEffect(() => {
    if (!started) return;
    const check = () => {
      const now = new Date();
      tasks.forEach(task => {
        if (task.completed || !task.datetime || notifiedRef.current.has(task.id)) return;
        const due = new Date(task.datetime.replace(' ', 'T'));
        if (isNaN(due)) return;
        const mins = (due - now) / 1000 / 60;
        if (mins >= 0 && mins <= ALERT_MINUTES_BEFORE) {
          fireNotification(task);
          notifiedRef.current.add(task.id);
        }
      });
    };
    check();
    const interval = setInterval(check, CHECK_INTERVAL_MS);
    return () => clearInterval(interval);
  }, [tasks, started]);

  useEffect(() => {
    const midnight = new Date();
    midnight.setHours(24, 0, 0, 0);
    const timeout = setTimeout(() => { notifiedRef.current = new Set(); }, midnight - new Date());
    return () => clearTimeout(timeout);
  }, []);

  if (!isBrowserSupported) {
    return (
      <div className="unsupported">
        <div className="unsupported-card">
          <h2>Browser not supported</h2>
          <p>Jarvis requires the Web Speech API. Please use Chrome or Edge.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="app">
      <header className="header">
        <div className="header-logo">
          <div className="logo-mark">J</div>
          <span className="logo-text">JARVIS</span>
          <span className="header-tagline">Agent Orchestrator</span>
        </div>
        <div className="header-actions">
          <div className="status-pill">
            <div className={`status-dot dot-${status}`} />
            {status === 'wake_listen' ? 'Standby' :
             status === 'listening' ? 'Listening' :
             status === 'processing' ? 'Thinking' :
             status === 'speaking' ? 'Speaking' : 'Idle'}
          </div>
          <button className="btn-ghost" onClick={resetConversation}>↺ Reset</button>
        </div>
      </header>

      <main className="main">
        <div className="graph-area" onClick={handleOrbClick}>
          <AgentGraph
            status={started ? status : 'idle'}
            lastAction={lastAction}
            transcript={started ? transcript : null}
          />

          <div className="graph-bottom">
            {interimTranscript && (
              <div className="interim-display">{interimTranscript}</div>
            )}
            {pendingConfirmation && (
              <div className="confirmation-badge">
                Awaiting confirmation — say Yes or No
              </div>
            )}
            <div className="hint-pills">
              <span className="hint-pill">"What's the weather tomorrow?"</span>
              <span className="hint-pill">"Convert 100 USD to AED"</span>
              <span className="hint-pill">"Latest AI news"</span>
              <span className="hint-pill">"Who is Nikola Tesla?"</span>
            </div>
          </div>
        </div>

        <aside className="panel-conversation">
        <div className="panel-header">
        <span className="panel-title">Conversation</span>
        <span className="panel-count">{conversation.length}</span>
        </div>
        <DocUpload onUploaded={() => {}} />
        <Conversation messages={conversation} interimTranscript={interimTranscript} />
        </aside>
      </main>

      <nav className="mobile-nav">
        <button className="mobile-nav-orb" onClick={handleOrbClick}>
          <div className="mobile-orb-dot" />
        </button>
      </nav>
    </div>
  );
}