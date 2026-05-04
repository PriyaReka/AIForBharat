import React from 'react';

function getStatusClass(status) {
    if (status === 'Eligible') return 'eligible';
    if (status === 'Not Eligible') return 'not-eligible';
    if (status === 'Manual Review') return 'manual-review';
    return '';
}

export default function AuditModal({ bidder, onClose }) {
  if (!bidder) return null;

  return (
    <div className="modal-overlay">
      <div className="modal-content glass-panel">
        <span className="close-btn" onClick={onClose}>&times;</span>
        <h2>Audit Report: {bidder.bidder_name}</h2>
        <div className="modal-body">
          <div style={{marginBottom: '20px'}}>
            <strong>Overall Verdict:</strong> <span className={`status ${getStatusClass(bidder.overall_verdict)}`}>{bidder.overall_verdict}</span>
          </div>
          <h3>Criterion Evaluation</h3>
          {bidder.criterion_evaluations.map((c, idx) => (
            <div key={idx} className="criterion-card">
              <div style={{display: 'flex', justifyContent: 'space-between', marginBottom: '8px'}}>
                <strong>{c.criterion.description}</strong>
                <span className={`status ${getStatusClass(c.verdict)}`}>{c.verdict}</span>
              </div>
              <p style={{fontSize: '0.9rem', color: 'var(--text-muted)'}}>{c.reasoning}</p>
              
              {c.evidence && c.evidence.citation && (
                <div className="citation-box">
                  <div>📑 <strong>Document:</strong> <span>{c.evidence.citation.document_name}</span> (Page {c.evidence.citation.page_number})</div>
                  <div style={{marginTop: '8px', fontStyle: 'italic'}}>"{c.evidence.citation.extracted_text}"</div>
                  <div style={{marginTop: '8px'}}>🎯 Confidence Score: {(c.evidence.confidence_score * 100).toFixed(1)}%</div>
                </div>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
