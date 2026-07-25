import React from 'react';

function EmailItem({ email }) {
  const from = email.from?.split('<')[0].trim() || email.from;
  const date = email.date ? new Date(email.date).toLocaleDateString('en-US', {
    month: 'short', day: 'numeric'
  }) : '';

  return (
    <div style={{
      padding: '8px 10px',
      borderBottom: '0.5px solid #f5f4f0',
      transition: 'background 0.15s',
    }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 2 }}>
        <span style={{ fontSize: 11, fontWeight: 600, color: '#1a1a1a' }}>{from}</span>
        <span style={{ fontSize: 9, color: '#ccc' }}>{date}</span>
      </div>
      <div style={{ fontSize: 11, color: '#555', marginBottom: 2 }}>{email.subject}</div>
      {email.snippet && (
        <div style={{
          fontSize: 10, color: '#aaa', lineHeight: 1.4,
          display: '-webkit-box', WebkitLineClamp: 2,
          WebkitBoxOrient: 'vertical', overflow: 'hidden'
        }}>
          {email.snippet.replace(/&#39;/g, "'").replace(/&amp;/g, '&')}
        </div>
      )}
    </div>
  );
}

export default function GmailCard({ emails, action, draft }) {
  if (action === 'gmail_draft' && draft) {
    return (
      <div className="wiki-card">
        <div className="card-header">
          <span className="card-label">Draft created</span>
          <span className="card-tag">Gmail</span>
        </div>
        <div style={{ padding: 10 }}>
          <div style={{ marginBottom: 6 }}>
            <span style={{ fontSize: 9, color: '#bbb', textTransform: 'uppercase', letterSpacing: 1 }}>To</span>
            <div style={{ fontSize: 12, color: '#1a1a1a', marginTop: 2 }}>{draft.to}</div>
          </div>
          <div style={{ marginBottom: 6 }}>
            <span style={{ fontSize: 9, color: '#bbb', textTransform: 'uppercase', letterSpacing: 1 }}>Subject</span>
            <div style={{ fontSize: 12, color: '#1a1a1a', marginTop: 2 }}>{draft.subject}</div>
          </div>
          <div style={{
            marginTop: 8, padding: '6px 10px',
            background: '#fafaf8', borderRadius: 6,
            border: '0.5px solid #f0ede8', fontSize: 11, color: '#888'
          }}>
            {draft.body}
          </div>
          <div style={{ marginTop: 8, fontSize: 10, color: '#D85A30' }}>
            Open Gmail to review and send →
          </div>
        </div>
      </div>
    );
  }

  if (!emails || !emails.length) return null;

  return (
    <div className="wiki-card">
      <div className="card-header">
        <span className="card-label">
          {action === 'gmail_search' ? 'Search results' : 'Unread emails'}
        </span>
        <span className="card-tag">{emails.length} emails</span>
      </div>
      <div>
        {emails.map((email, i) => (
          <EmailItem key={i} email={email} />
        ))}
      </div>
    </div>
  );
}