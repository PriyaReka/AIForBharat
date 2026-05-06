import React from 'react';

export default function ReviewQueue({ appState }) {
  const anomalies = appState.flatMap(bidder => 
    bidder.anomalies_detected.map(anomaly => ({
      ...anomaly,
      bidder_name: bidder.bidder_name
    }))
  );
  const manualReviewItems = appState.flatMap(bidder =>
    bidder.criterion_evaluations
      .filter(c => c.verdict === 'Manual Review')
      .map(c => ({
        anomaly_type: 'Manual Review Required',
        severity: 'Medium',
        description: c.reasoning,
        bidder_name: bidder.bidder_name
      }))
  );
  const queueItems = [...anomalies, ...manualReviewItems];

  return (
    <section className="review-queue-section glass-panel">
      <h3>⚠️ Smart Review Queue</h3>
      <p className="subtitle">High-priority anomalies and manual reviews</p>
      <div className="queue-list">
        {queueItems.length === 0 ? (
          <div className="empty-state">Run simulation to process bidders.</div>
        ) : (
          queueItems.map((anomaly, idx) => (
            <div key={idx} className={`queue-item ${anomaly.severity === 'High' ? 'high-severity' : ''}`}>
              <div className="item-header">
                <span>{anomaly.anomaly_type}</span>
                <span>{anomaly.bidder_name}</span>
              </div>
              <div className="item-desc">{anomaly.description}</div>
            </div>
          ))
        )}
      </div>
    </section>
  );
}
