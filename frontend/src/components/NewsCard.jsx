import React from 'react';

export default function NewsCard({ articles, topic }) {
  if (!articles || !articles.length) return null;
  return (
    <div className="news-card">
      <div className="card-header">
        <span className="card-label">
          {topic && topic !== 'top headlines' ? `News — ${topic}` : 'Top Headlines'}
        </span>
        <span className="card-tag">{articles.length} stories</span>
      </div>
      <div className="news-list">
        {articles.map((a, i) => (
          <a key={i} href={a.url} target="_blank" rel="noopener noreferrer" className="news-item">
            <div className="news-source">{a.source}</div>
            <div className="news-title">{a.title}</div>
            {a.description && <div className="news-desc">{a.description}</div>}
          </a>
        ))}
      </div>
    </div>
  );
}