import React from 'react';

export default function StatsGrid({ appState }) {
  const total = appState.length;
  const compliant = appState.filter((b) => b.overall_verdict === 'Compliant').length;
  const escalated = appState.filter((b) => b.overall_verdict === 'Escalated Review').length;
  const anomalies = appState.reduce((sum, b) => sum + (b.anomalies_detected?.length || 0), 0);

  return (
    <div className="stats-grid" id="stats-container">
      <div className="stat-card glass-panel">
        <span className="text-muted">Bidders evaluated</span>
        <span className="stat-value">{total}</span>
      </div>
      <div className="stat-card glass-panel">
        <span className="text-muted" style={{ color: 'var(--status-compliant-fg)' }}>
          Compliant
        </span>
        <span className="stat-value">{compliant}</span>
      </div>
      <div className="stat-card glass-panel">
        <span className="text-muted" style={{ color: 'var(--status-escalated-fg)' }}>
          Escalated review
        </span>
        <span className="stat-value">{escalated}</span>
      </div>
      <div className="stat-card glass-panel">
        <span className="text-muted" style={{ color: 'var(--status-noncompliant-fg)' }}>
          Anomalies flagged
        </span>
        <span className="stat-value">{anomalies}</span>
      </div>
    </div>
  );
}
