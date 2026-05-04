import React from 'react';

export default function StatsGrid({ appState }) {
  const total = appState.length;
  const eligible = appState.filter(b => b.overall_verdict === 'Eligible').length;
  const review = appState.filter(b => b.overall_verdict === 'Manual Review').length;
  const anomalies = appState.reduce((sum, b) => sum + b.anomalies_detected.length, 0);

  return (
    <div className="stats-grid" id="stats-container">
      <div className="stat-card glass-panel">
          <span className="text-muted">Total Bidders</span>
          <span className="stat-value">{total}</span>
      </div>
      <div className="stat-card glass-panel">
          <span className="text-muted" style={{color: 'var(--success)'}}>Eligible</span>
          <span className="stat-value">{eligible}</span>
      </div>
      <div className="stat-card glass-panel">
          <span className="text-muted" style={{color: 'var(--warning)'}}>Manual Review</span>
          <span className="stat-value">{review}</span>
      </div>
      <div className="stat-card glass-panel">
          <span className="text-muted" style={{color: 'var(--danger)'}}>Anomalies Detected</span>
          <span className="stat-value">{anomalies}</span>
      </div>
    </div>
  );
}
