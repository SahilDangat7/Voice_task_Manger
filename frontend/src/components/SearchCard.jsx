import React from 'react';

export default function SearchCard({ data, action }) {
  if (!data) return null;
  const isNews = action === 'web_search_news';

  return (
    <div className="wiki-card">
      <div className="card-header">
        <span className="card-label">{isNews ? 'Web search · news' : 'Web search'}</span>
        <span className="card-tag">{data.sources?.length || 0} sources</span>
      </div>
      {data.answer && (
        <div style={{ padding: '10px 12px', borderBottom: '0.5px solid #f0ede8', fontSize: 12, color: '#1a1a1a', lineHeight: 1.6, background: '#fafaf8' }}>
          {data.answer}
        </div>
      )}
      <div>
        {(data.sources || []).map((s, i) => (
          <a key={i} href={s.url} target="_blank" rel="noopener noreferrer" style={{ display: 'block', padding: '8px 12px', borderBottom: '0.5px solid #f5f4f0', textDecoration: 'none' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 2 }}>
              <span style={{ fontSize: 11, fontWeight: 600, color: '#1a1a1a' }}>{s.title}</span>
              {s.published_date && (
                <span style={{ fontSize: 9, color: '#ccc' }}>{new Date(s.published_date).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}</span>
              )}
            </div>
            <div style={{ fontSize: 10, color: '#7F77DD', marginBottom: 2 }}>{new URL(s.url).hostname.replace('www.', '')}</div>
            {s.snippet && <div style={{ fontSize: 10, color: '#aaa', lineHeight: 1.4, display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical', overflow: 'hidden' }}>{s.snippet}</div>}
          </a>
        ))}
      </div>
    </div>
  );
}
