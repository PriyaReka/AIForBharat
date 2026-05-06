import React from 'react';

function getStatusClass(status) {
  if (status === 'Compliant') return 'compliant';
  if (status === 'Non-Compliant') return 'non-compliant';
  if (status === 'Escalated Review') return 'escalated-review';
  return '';
}

export default function AuditModal({ bidder, onClose }) {
  if (!bidder) return null;

  return (
    <div className="modal-overlay" role="dialog" aria-modal="true">
      <div className="modal-content glass-panel">
        <button type="button" className="close-btn" onClick={onClose} aria-label="Close">
          &times;
        </button>
        <h2 style={{ marginBottom: '0.75rem', color: 'var(--gov-header-bg)' }}>
          Criterion-level audit: {bidder.bidder_name}
        </h2>
        <div className="modal-body">
          <div style={{ marginBottom: '1rem' }}>
            <strong>Overall outcome:</strong>{' '}
            <span className={`status ${getStatusClass(bidder.overall_verdict)}`}>
              {bidder.overall_verdict}
            </span>
          </div>
          <h3 style={{ fontSize: '0.95rem', marginBottom: '0.5rem' }}>Criteria</h3>
          {bidder.criterion_evaluations.map((c, idx) => (
            <div key={idx} className="criterion-card">
              <div
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  marginBottom: '0.5rem',
                  gap: '0.5rem',
                }}
              >
                <strong style={{ fontSize: '0.9rem' }}>{c.criterion.description}</strong>
                <span className={`status ${getStatusClass(c.verdict)}`}>{c.verdict}</span>
              </div>
              <p style={{ fontSize: '0.85rem', color: 'var(--gov-text-muted)' }}>
                {c.reasoning}
              </p>

              {c.evidence && c.evidence.citation && (
                <div className="citation-box">
                  <div>
                    <strong>Document:</strong>{' '}
                    <span>{c.evidence.citation.document_name}</span> (page{' '}
                    {c.evidence.citation.page_number})
                  </div>
                  <div style={{ marginTop: '0.35rem', fontStyle: 'italic' }}>
                    &ldquo;{c.evidence.citation.extracted_text}&rdquo;
                  </div>
                  <div style={{ marginTop: '0.35rem' }}>
                    Extraction confidence: {(c.evidence.confidence_score * 100).toFixed(1)}%
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
