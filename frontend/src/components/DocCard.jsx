import React from 'react';

export default function DocCard({ data }) {
  if (!data) return null;
  return (
    <div className="wiki-card">
      <div className="card-header">
        <span className="card-label">Document answer</span>
        <span className="card-tag">{data.sources?.join(', ')}</span>
      </div>
      <div style={{ padding: '10px 12px' }}>
        <div style={{ fontSize: 12, color: '#1a1a1a', lineHeight: 1.7 }}>
          {data.answer}
        </div>
        <div style={{ marginTop: 8, fontSize: 9, color: '#bbb', textTransform: 'uppercase', letterSpacing: 1 }}>
          {data.chunks_used} chunks referenced · {data.sources?.length} source{data.sources?.length !== 1 ? 's' : ''}
        </div>
      </div>
    </div>
  );
}