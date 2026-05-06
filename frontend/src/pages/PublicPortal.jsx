import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import api from '../api/client';

export default function PublicPortal() {
  const [tenders, setTenders] = useState([]);
  const [err, setErr] = useState('');

  useEffect(() => {
    api
      .get('/tenders')
      .then((r) => setTenders(r.data))
      .catch((e) => setErr(e.message));
  }, []);

  const token = localStorage.getItem('ts_token');

  return (
    <div className="gov-layout">
      <header className="gov-site-header">
        <div className="gov-brand">
          <span className="gov-emblem" aria-hidden />
          <div>
            <div className="gov-brand-title">TenderShield</div>
            <div className="gov-brand-sub">Explainable eligibility analysis — public notices</div>
          </div>
        </div>
        <nav className="gov-site-nav">
          {token ? (
            <Link className="gov-link" to="/officer">
              Officer console
            </Link>
          ) : (
            <Link className="gov-btn gov-btn-outline" to="/login">
              Officer login
            </Link>
          )}
        </nav>
      </header>

      <main className="gov-main">
        <section className="gov-panel">
          <h2 className="gov-section-title">Published tender workspaces</h2>
          <p className="gov-lead">
            Listed workspaces show procurement references available for transparency. Detailed criteria and evaluations require an authenticated officer session.
          </p>
          {err && <p className="gov-error">{err}</p>}
          <div className="gov-table-wrap">
            <table className="gov-table">
              <thead>
                <tr>
                  <th>Reference</th>
                  <th>Title</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {tenders.length === 0 ? (
                  <tr>
                    <td colSpan={3} className="gov-muted">
                      No workspaces yet.
                    </td>
                  </tr>
                ) : (
                  tenders.map((t) => (
                    <tr key={t.id}>
                      <td>{t.reference_no || `TW-${t.id}`}</td>
                      <td>{t.title}</td>
                      <td>
                        <span className="gov-badge">{t.status}</span>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </section>
      </main>

      <footer className="gov-footer">
        <span>TenderShield • Procurement decision support • Audit-ready traceability</span>
      </footer>
    </div>
  );
}
