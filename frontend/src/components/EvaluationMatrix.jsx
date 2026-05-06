import React from 'react';

function getStatusClass(status) {
  if (status === 'Compliant') return 'compliant';
  if (status === 'Non-Compliant') return 'non-compliant';
  if (status === 'Escalated Review') return 'escalated-review';
  return '';
}

export default function EvaluationMatrix({ appState, onViewAudit }) {
  return (
    <section className="matrix-section glass-panel">
      <h3>Bidder eligibility matrix</h3>
      <div className="table-container">
        <table>
          <thead>
            <tr>
              <th>Bidder</th>
              <th>Overall outcome</th>
              <th>Non-compliant / escalated criteria</th>
              <th>Audit trail</th>
            </tr>
          </thead>
          <tbody>
            {appState.length === 0 ? (
              <tr>
                <td colSpan="4" className="empty-state">
                  No evaluations in this session yet.
                </td>
              </tr>
            ) : (
              appState.map((bidder, index) => {
                const flagged = bidder.criterion_evaluations
                  .filter((c) => c.verdict !== 'Compliant')
                  .map((c) => c.criterion.description);
                const flaggedText =
                  flagged.length > 0 ? flagged.join('; ') : 'None';

                return (
                  <tr key={index}>
                    <td style={{ fontWeight: 600 }}>{bidder.bidder_name}</td>
                    <td>
                      <span className={`status ${getStatusClass(bidder.overall_verdict)}`}>
                        {bidder.overall_verdict}
                      </span>
                    </td>
                    <td style={{ color: 'var(--gov-text-muted)', fontSize: '0.85rem' }}>
                      {flaggedText}
                    </td>
                    <td>
                      <button
                        type="button"
                        className="btn btn-secondary"
                        style={{ padding: '6px 12px', fontSize: '0.85rem' }}
                        onClick={() => onViewAudit(index)}
                      >
                        View detail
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
