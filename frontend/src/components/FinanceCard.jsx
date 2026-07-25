import React from 'react';

export default function FinanceCard({ data, action }) {
  if (!data) return null;
  const isConversion = action === 'conversion_done';
  return (
    <div className="finance-card">
      <div className="card-header">
        <span className="card-label">{isConversion ? 'Conversion' : 'Exchange Rate'}</span>
        <span className="card-tag">{data.base} → {data.target}</span>
      </div>
      <div className="finance-body">
        {isConversion ? (
          <>
            <div className="finance-row">
              <span className="finance-label">Amount</span>
              <span className="finance-value">{data.amount} {data.base}</span>
            </div>
            <div className="finance-divider" />
            <div className="finance-row">
              <span className="finance-label">Result</span>
              <span className="finance-highlight">{data.converted} {data.target}</span>
            </div>
            <div className="finance-row">
              <span className="finance-label">Rate</span>
              <span className="finance-muted">1 {data.base} = {data.rate} {data.target}</span>
            </div>
          </>
        ) : (
          <>
            <div className="finance-row">
              <span className="finance-label">Rate</span>
            </div>
            <div className="finance-divider" />
            <div className="finance-row">
              <span className="finance-highlight">1 {data.base} = {data.rate} {data.target}</span>
            </div>
          </>
        )}
      </div>
    </div>
  );
}