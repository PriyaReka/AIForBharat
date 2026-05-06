import React, { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import EvaluationMatrix from '../components/EvaluationMatrix';
import ReviewQueue from '../components/ReviewQueue';
import StatsGrid from '../components/StatsGrid';
import AuditModal from '../components/AuditModal';
import {
  listTenders,
  createTender,
  uploadExtractRulebook,
  approveRulebook,
  addBidder,
  listBidders,
  uploadBidderDocs,
  evaluateBidder,
  fetchAuditReport,
  fetchMe,
} from '../api/workspaceApi';

export default function OfficerWorkspace() {
  const [tenders, setTenders] = useState([]);
  const [selectedTenderId, setSelectedTenderId] = useState('');
  const [newTitle, setNewTitle] = useState('');
  const [newRef, setNewRef] = useState('');
  const [bidderName, setBidderName] = useState('');
  const [bidders, setBidders] = useState([]);
  const [selectedBidderId, setSelectedBidderId] = useState('');
  const [evalResults, setEvalResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const [auditModalIdx, setAuditModalIdx] = useState(null);
  const [auditJson, setAuditJson] = useState(null);

  const rulebookRef = useRef(null);
  const bidderFilesRef = useRef(null);

  const load = async () => {
    const data = await listTenders();
    setTenders(data);
    if (!selectedTenderId && data.length) {
      setSelectedTenderId(String(data[0].id));
    }
  };

  useEffect(() => {
    fetchMe()
      .then((me) => localStorage.setItem('ts_role', me.role))
      .catch(() => {
        localStorage.removeItem('ts_token');
        window.location.href = '/login';
      });
  }, []);

  useEffect(() => {
    load().catch(console.error);
  }, []);

  useEffect(() => {
    if (!selectedTenderId) return;
    setSelectedBidderId('');
    setEvalResults([]);
    listBidders(Number(selectedTenderId))
      .then(setBidders)
      .catch(() => setBidders([]));
  }, [selectedTenderId]);

  const handleCreateTender = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      await createTender({ title: newTitle, reference_no: newRef || null });
      setNewTitle('');
      setNewRef('');
      await load();
    } finally {
      setLoading(false);
    }
  };

  const handleRulebook = async (e) => {
    const file = e.target.files?.[0];
    if (!file || !selectedTenderId) return;
    setLoading(true);
    try {
      await uploadExtractRulebook(Number(selectedTenderId), file);
      await load();
      alert('Rulebook extracted. Review and approve before evaluating bidders.');
    } catch (err) {
      alert(err.response?.data?.detail || err.message);
    } finally {
      setLoading(false);
      if (rulebookRef.current) rulebookRef.current.value = '';
    }
  };

  const handleApprove = async () => {
    if (!selectedTenderId) return;
    setLoading(true);
    try {
      await approveRulebook(Number(selectedTenderId));
      await load();
      alert('Rulebook approved. You may register bidders and run evaluation.');
    } catch (err) {
      alert(err.response?.data?.detail || err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleAddBidder = async (e) => {
    e.preventDefault();
    if (!selectedTenderId || !bidderName.trim()) return;
    setLoading(true);
    try {
      const b = await addBidder(Number(selectedTenderId), bidderName.trim());
      setBidders((prev) => [...prev, b]);
      setSelectedBidderId(String(b.id));
      setBidderName('');
    } catch (err) {
      alert(err.response?.data?.detail || err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleBidderFiles = async (e) => {
    const files = e.target.files;
    if (!files?.length || !selectedTenderId || !selectedBidderId) return;
    setLoading(true);
    try {
      await uploadBidderDocs(Number(selectedTenderId), Number(selectedBidderId), files);
      alert('Documents uploaded.');
    } catch (err) {
      alert(err.response?.data?.detail || err.message);
    } finally {
      setLoading(false);
      if (bidderFilesRef.current) bidderFilesRef.current.value = '';
    }
  };

  const handleEvaluate = async () => {
    if (!selectedTenderId || !selectedBidderId) return;
    setLoading(true);
    try {
      const result = await evaluateBidder(
        Number(selectedTenderId),
        Number(selectedBidderId)
      );
      const bidderLabel =
        bidders.find((b) => String(b.id) === String(selectedBidderId))?.bidder_name ||
        result.bidder_name;
      setEvalResults((prev) => [...prev.filter((r) => r.bidder_name !== bidderLabel), { ...result, bidder_name: bidderLabel }]);
    } catch (err) {
      alert(err.response?.data?.detail || err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleExportAudit = async () => {
    if (!selectedTenderId) return;
    try {
      const report = await fetchAuditReport(Number(selectedTenderId));
      setAuditJson(report);
      const blob = new Blob([JSON.stringify(report, null, 2)], {
        type: 'application/json',
      });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `tendershield_audit_${selectedTenderId}.json`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      alert(err.response?.data?.detail || err.message);
    }
  };

  const logout = () => {
    localStorage.removeItem('ts_token');
    localStorage.removeItem('ts_role');
    window.location.href = '/';
  };

  return (
    <div className="gov-layout">
      <header className="gov-site-header">
        <div className="gov-brand">
          <span className="gov-emblem" aria-hidden />
          <div>
            <div className="gov-brand-title">TenderShield — Officer Console</div>
            <div className="gov-brand-sub">Workspace • Rulebook • Evidence • Deterministic evaluation</div>
          </div>
        </div>
        <nav className="gov-site-nav">
          <Link className="gov-link" to="/">
            Public portal
          </Link>
          <button type="button" className="gov-btn gov-btn-outline" onClick={logout}>
            Sign out
          </button>
        </nav>
      </header>

      <main className="gov-main gov-main-wide">
        <section className="gov-panel">
          <h2 className="gov-section-title">1. Tender workspace</h2>
          <form className="gov-form gov-form-inline" onSubmit={handleCreateTender}>
            <label>
              Title
              <input
                className="gov-input"
                value={newTitle}
                onChange={(e) => setNewTitle(e.target.value)}
                required
              />
            </label>
            <label>
              Reference no. (optional)
              <input
                className="gov-input"
                value={newRef}
                onChange={(e) => setNewRef(e.target.value)}
              />
            </label>
            <button type="submit" className="gov-btn gov-btn-primary" disabled={loading}>
              Create workspace
            </button>
          </form>
          <label className="gov-field">
            Active workspace
            <select
              className="gov-select"
              value={selectedTenderId}
              onChange={(e) => setSelectedTenderId(e.target.value)}
            >
              <option value="">Select…</option>
              {tenders.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.reference_no ? `${t.reference_no} — ` : ''}
                  {t.title} ({t.status})
                </option>
              ))}
            </select>
          </label>
        </section>

        <section className="gov-panel">
          <h2 className="gov-section-title">2. Tender rulebook (extract once, then approve)</h2>
          <p className="gov-muted">
            Upload the tender document. The system extracts structured criteria for officer validation before any bidder evaluation.
          </p>
          <div className="gov-actions">
            <button
              type="button"
              className="gov-btn gov-btn-secondary"
              onClick={() => rulebookRef.current?.click()}
              disabled={!selectedTenderId || loading}
            >
              Upload tender document & extract
            </button>
            <input
              ref={rulebookRef}
              type="file"
              style={{ display: 'none' }}
              onChange={handleRulebook}
            />
            <button
              type="button"
              className="gov-btn gov-btn-primary"
              onClick={handleApprove}
              disabled={!selectedTenderId || loading}
            >
              Approve rulebook
            </button>
          </div>
        </section>

        <section className="gov-panel">
          <h2 className="gov-section-title">3. Bidder submission</h2>
          <form className="gov-form gov-form-inline" onSubmit={handleAddBidder}>
            <label>
              Bidder / firm name
              <input
                className="gov-input"
                value={bidderName}
                onChange={(e) => setBidderName(e.target.value)}
              />
            </label>
            <button type="submit" className="gov-btn gov-btn-secondary" disabled={!selectedTenderId || loading}>
              Register bidder
            </button>
          </form>
          <label className="gov-field">
            Registered bidders (this session)
            <select
              className="gov-select"
              value={selectedBidderId}
              onChange={(e) => setSelectedBidderId(e.target.value)}
            >
              <option value="">Select bidder…</option>
              {bidders.map((b) => (
                <option key={b.id} value={b.id}>
                  {b.bidder_name}
                </option>
              ))}
            </select>
          </label>
          <div className="gov-actions">
            <button
              type="button"
              className="gov-btn gov-btn-secondary"
              onClick={() => bidderFilesRef.current?.click()}
              disabled={!selectedBidderId || loading}
            >
              Upload evidence documents
            </button>
            <input
              ref={bidderFilesRef}
              type="file"
              multiple
              style={{ display: 'none' }}
              onChange={handleBidderFiles}
            />
            <button
              type="button"
              className="gov-btn gov-btn-primary"
              onClick={handleEvaluate}
              disabled={!selectedBidderId || loading}
            >
              Run evaluation
            </button>
          </div>
        </section>

        <section className="gov-panel">
          <h2 className="gov-section-title">4. Results & audit</h2>
          <div className="gov-actions" style={{ marginBottom: '1rem' }}>
            <button type="button" className="gov-btn gov-btn-outline" onClick={handleExportAudit}>
              Download full audit JSON (server-backed)
            </button>
          </div>
          <StatsGrid appState={evalResults} />
          <div className="gov-grid-two">
            <ReviewQueue appState={evalResults} />
            <EvaluationMatrix appState={evalResults} onViewAudit={setAuditModalIdx} />
          </div>
        </section>

        {auditJson && (
          <section className="gov-panel gov-muted">
            <strong>Last audit snapshot loaded.</strong> Use downloaded JSON for formal records; it includes extraction runs and criterion-level traces.
          </section>
        )}
      </main>

      <AuditModal
        bidder={auditModalIdx !== null ? evalResults[auditModalIdx] : null}
        onClose={() => setAuditModalIdx(null)}
      />

      <footer className="gov-footer">
        <span>Deterministic rules • Explainable decisions • Escalation instead of silent disqualification</span>
      </footer>
    </div>
  );
}
