import React from 'react';

function getStatusClass(status) {
    if (status === 'Eligible') return 'eligible';
    if (status === 'Not Eligible') return 'not-eligible';
    if (status === 'Manual Review') return 'manual-review';
    return '';
}

export default function EvaluationMatrix({ appState, onViewAudit }) {
  return (
    <section className="matrix-section glass-panel">
      <h3>Bidder Eligibility Matrix</h3>
      <div className="table-container">
        <table>
          <thead>
            <tr>
              <th>Bidder Name</th>
              <th>Overall Verdict</th>
              <th>Failed / Flagged Criteria</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {appState.length === 0 ? (
              <tr>
                <td colSpan="4" className="empty-state">No data available.</td>
              </tr>
            ) : (
              appState.map((bidder, index) => {
                const failedOrFlagged = bidder.criterion_evaluations
                  .filter(c => c.verdict !== 'Eligible')
                  .map(c => c.criterion.description);
                const flaggedText = failedOrFlagged.length > 0 ? failedOrFlagged.join(", ") : "None";

                return (
                  <tr key={index}>
                    <td style={{fontWeight: 600}}>{bidder.bidder_name}</td>
                    <td><span className={`status ${getStatusClass(bidder.overall_verdict)}`}>{bidder.overall_verdict}</span></td>
                    <td style={{color: 'var(--text-muted)', fontSize: '0.85rem'}}>{flaggedText}</td>
                    <td>
                      <button className="btn btn-secondary" style={{padding: '6px 12px', fontSize: '0.85rem'}} onClick={() => onViewAudit(index)}>
                        View Audit
                      </button>
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
