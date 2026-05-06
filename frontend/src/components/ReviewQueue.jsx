import React from 'react';

export default function ReviewQueue({ appState }) {
  const anomalies = appState.flatMap((bidder) =>
    (bidder.anomalies_detected || []).map((anomaly) => ({
      ...anomaly,
      bidder_name: bidder.bidder_name,
    }))
  );
  const escalatedItems = appState.flatMap((bidder) =>
    bidder.criterion_evaluations
      .filter((c) => c.verdict === 'Escalated Review')
      .map((c) => ({
        anomaly_type: 'Escalated review — criterion',
        severity: 'Medium',
        description: c.reasoning,
        bidder_name: bidder.bidder_name,
      }))
  );
  const queueItems = [...anomalies, ...escalatedItems];

  return (
    <section className="review-queue-section glass-panel">
      <h3>Review queue</h3>
      <p className="subtitle">Anomalies and criteria requiring officer attention</p>
      <div className="queue-list">
        {queueItems.length === 0 ? (
          <div className="empty-state">No escalations or anomalies for current results.</div>
        ) : (
          queueItems.map((item, idx) => (
            <div
              key={idx}
              className={`queue-item ${item.severity === 'High' ? 'high-severity' : ''}`}
            >
              <div className="item-header">
                <span>{item.anomaly_type}</span>
                <span>{item.bidder_name}</span>
              </div>
              <div className="item-desc">{item.description}</div>
            </div>
          ))
        )}
      </div>
    </section>
  );
}
