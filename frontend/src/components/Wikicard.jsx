import React from 'react';

export default function WikiCard({ data }) {
  if (!data) return null;
  return (
    <div className="wiki-card">
      <div className="card-header">
        <span className="card-label">Wikipedia</span>
        <span className="card-tag">{data.title}</span>
      </div>
      <div className="wiki-body">
        {data.thumbnail && (
          <img src={data.thumbnail} alt={data.title} className="wiki-thumb" />
        )}
        <div className="wiki-content">
          <div className="wiki-title">{data.title}</div>
          <div className="wiki-summary">{data.summary}</div>
          {data.url && (
            <a href={data.url} target="_blank" rel="noopener noreferrer" className="wiki-link">
              Read more →
            </a>
          )}
        </div>
      </div>
    </div>
  );
}