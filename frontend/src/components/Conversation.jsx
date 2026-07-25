import React, { useEffect, useRef } from 'react';
import NewsCard from './NewsCard';
import FinanceCard from './FinanceCard';
import WeatherCard from './WeatherCard';
import WikiCard from './WikiCard';
import WeatherMLCard from './WeatherMLCard';
import GmailCard from './GmailCard';
import CalendarCard from './CalendarCard';
import SearchCard from './SearchCard';
import DocCard from './DocCard';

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
              {msg.timestamp
                ? new Date(msg.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
                : ''}
            </span>
          </div>
          <div className="message-bubble">
            {msg.content}
          </div>

          {msg.role === 'assistant' && msg.action === 'get_news' && msg.news && (
            <NewsCard articles={msg.news} topic={msg.topic} />
          )}

          {msg.role === 'assistant' &&
            (msg.action === 'get_rate' || msg.action === 'convert') &&
            msg.rate_data && (
              <FinanceCard data={msg.rate_data} action={msg.performed_action} />
          )}

          {msg.role === 'assistant' && msg.action === 'get_weather' && msg.weather && (
            <WeatherCard data={msg.weather} />
          )}
          
          {msg.role === 'assistant' && msg.weather_ml && (
            <WeatherMLCard data={msg.weather_ml} action={msg.action} />
          )}

          {msg.role === 'assistant' && msg.action === 'wiki_search' && msg.wiki && (
            <WikiCard data={msg.wiki} />
          )}
          {msg.role === 'assistant' &&
            ['gmail_unread','gmail_search','gmail_draft','gmail_send'].includes(msg.action) && (
            <GmailCard
              emails={msg.emails}
              action={msg.action}
              draft={msg.draft}
            />
          )}

          {msg.role === 'assistant' &&
            ['calendar_upcoming','calendar_day','calendar_create','calendar_freebusy'].includes(msg.action) && (
            <CalendarCard
              events={msg.events}
              busy={msg.busy}
              action={msg.action}
            />
          )}
          {msg.role === 'assistant' &&
            (msg.action === 'web_search' || msg.action === 'web_search_news') &&
            msg.search && (
              <SearchCard data={msg.search} action={msg.action} />
          )}

          {msg.role === 'assistant' && msg.action === 'doc_query' && msg.doc_result && (
            <DocCard data={msg.doc_result} />
          )}

          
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