import React, { useEffect, useState, useRef, useCallback } from 'react';
import JarvisOrb from './components/JarvisOrb';
import TaskList from './components/TaskList';
import Conversation from './components/Conversation';
import StatusBar from './components/StatusBar';
import { useVoiceAssistant } from './hooks/useVoiceAssistant';
import './App.css';

// How many minutes before due time to fire the alert
const ALERT_MINUTES_BEFORE = 5;
const CHECK_INTERVAL_MS = 60 * 1000; // check every minute

function requestNotificationPermission() {
  if ('Notification' in window && Notification.permission === 'default') {
    Notification.requestPermission();
  }
}

function fireNotification(task) {
  if (!('Notification' in window) || Notification.permission !== 'granted') return;

  const n = new Notification(`⏰ Jarvis Reminder`, {
    body: `"${task.title}" is due in ${ALERT_MINUTES_BEFORE} minutes`,
    icon: '/favicon.ico',
    badge: '/favicon.ico',
    tag: `jarvis-task-${task.id}`,   // prevents duplicate notifications for same task
    requireInteraction: false,
  });

  // Auto-close after 8 seconds
  setTimeout(() => n.close(), 8000);
}

export default function App() {
  const {
    status, transcript, interimTranscript, tasks, conversation,
    error, isWakeWordMode, isBrowserSupported, pendingConfirmation,
    startWakeWordListening, activateManually, handleInterruption, resetConversation,
  } = useVoiceAssistant();

  const [started, setStarted] = useState(false);
  const [activePanel, setActivePanel] = useState('conversation');

  // Track which task IDs we've already notified so we don't repeat
  const notifiedRef = useRef(new Set());

  // Request permission on first start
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

  // Notification checker
  useEffect(() => {
    if (!started) return;

    const check = () => {
      const now = new Date();

      tasks.forEach(task => {
        if (task.completed) return;
        if (!task.datetime) return;
        if (notifiedRef.current.has(task.id)) return;

        const due = new Date(task.datetime.replace(' ', 'T'));
        if (isNaN(due)) return;

        const minsUntilDue = (due - now) / 1000 / 60;

        if (minsUntilDue >= 0 && minsUntilDue <= ALERT_MINUTES_BEFORE) {
          fireNotification(task);
          notifiedRef.current.add(task.id);
        }
      });
    };

    check(); // run immediately when tasks change
    const interval = setInterval(check, CHECK_INTERVAL_MS);
    return () => clearInterval(interval);
  }, [tasks, started]);

  // Reset notified set daily (handles recurring tasks)
  useEffect(() => {
    const midnight = new Date();
    midnight.setHours(24, 0, 0, 0);
    const msUntilMidnight = midnight - new Date();
    const timeout = setTimeout(() => {
      notifiedRef.current = new Set();
    }, msUntilMidnight);
    return () => clearTimeout(timeout);
  }, []);

  if (!isBrowserSupported) {
    return (
      <div className="unsupported">
        <div className="unsupported-card">
          <h2>Browser Not Supported</h2>
          <p>Jarvis requires the Web Speech API. Please use Google Chrome or Microsoft Edge.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="app">
      <div className="bg-grid" />
      <div className="bg-glow bg-glow-1" />
      <div className="bg-glow bg-glow-2" />
      <div className="bg-glow bg-glow-3" />

      <header className="header">
        <div className="header-logo">
          <span className="logo-j">J</span>
          <span className="logo-text">ARVIS</span>
        </div>
        <div className="header-tagline">Voice Task Intelligence</div>
        <div className="header-actions">
          <button className="btn-ghost" onClick={resetConversation}>↺ Reset</button>
          <div className="task-count">{tasks.length} task{tasks.length !== 1 ? 's' : ''}</div>
        </div>
      </header>

      <main className="main">
        <aside className="panel panel-tasks">
          <div className="panel-header">
            <span className="panel-title">TASKS</span>
            <span className="panel-count">{tasks.length}</span>
          </div>
          <TaskList tasks={tasks} />
        </aside>

        <section className="center">
          <div className="center-top">
            {!started && (
              <div className="splash-text">
                <h1>Hello, I'm <span className="accent">Jarvis</span></h1>
                <p>Your AI voice task manager.<br />Click the orb to begin.</p>
              </div>
            )}
            {started && transcript && (
              <div className="last-transcript">
                <span className="transcript-label">YOU SAID</span>
                <span className="transcript-text">"{transcript}"</span>
              </div>
            )}
          </div>

          <div className="orb-section">
            <JarvisOrb
              status={started ? status : 'idle'}
              onClick={handleOrbClick}
              interimTranscript={interimTranscript}
            />
          </div>

          <div className="center-bottom">
            {interimTranscript && (
              <div className="interim-display">
                <span className="interim-text">{interimTranscript}</span>
              </div>
            )}
            {pendingConfirmation && (
              <div className="confirmation-badge">
                ⚠ Awaiting confirmation — say "Yes" or "No"
              </div>
            )}
            <StatusBar
              status={started ? status : 'idle'}
              error={error}
              onDismissError={() => {}}
            />
            <div className="hint-pills">
              <span className="hint-pill">"Create a task for gym tomorrow at 7 AM"</span>
              <span className="hint-pill">"What are my tasks today?"</span>
              <span className="hint-pill">"Delete the gym task"</span>
            </div>
          </div>
        </section>

        <aside className="panel panel-conversation">
          <div className="panel-header">
            <span className="panel-title">CONVERSATION</span>
            <span className="panel-count">{conversation.length}</span>
          </div>
          <Conversation messages={conversation} interimTranscript={interimTranscript} />
        </aside>
      </main>

      <nav className="mobile-nav">
        <button
          className={`mobile-nav-btn ${activePanel === 'tasks' ? 'active' : ''}`}
          onClick={() => setActivePanel('tasks')}
        >
          📋 Tasks
        </button>
        <button className="mobile-nav-orb" onClick={handleOrbClick}>
          <div className={`mobile-orb-dot status-${status}`} />
        </button>
        <button
          className={`mobile-nav-btn ${activePanel === 'conversation' ? 'active' : ''}`}
          onClick={() => setActivePanel('conversation')}
        >
          💬 Chat
        </button>
      </nav>
    </div>
  );
}