import React, { useState, useRef } from 'react';
import { uploadAndExtractTender, uploadSubmission } from './api/tenderApi';
import Sidebar from './components/Sidebar';
import Topbar from './components/Topbar';
import StatsGrid from './components/StatsGrid';
import EvaluationMatrix from './components/EvaluationMatrix';
import ReviewQueue from './components/ReviewQueue';
import AuditModal from './components/AuditModal';

function App() {
  const [appState, setAppState] = useState([]);
  const [currentRules, setCurrentRules] = useState(null);
  const [loadingTender, setLoadingTender] = useState(false);
  const [loadingSubmission, setLoadingSubmission] = useState(false);
  const [selectedBidderIndex, setSelectedBidderIndex] = useState(null);

  const tenderInputRef = useRef(null);
  const submissionInputRef = useRef(null);
  const getApiErrorMessage = (error, fallbackMessage) => {
    const detail = error?.response?.data?.detail;
    if (typeof detail === 'string' && detail.trim()) {
      return `${fallbackMessage}\n\nDetails: ${detail}`;
    }
    return fallbackMessage;
  };

  const handleUploadTender = async (event) => {
    const file = event.target.files[0];
    if (!file) return;

    setLoadingTender(true);
    try {
      const data = await uploadAndExtractTender(file);
      setCurrentRules(data);
      alert("Tender rules successfully extracted!");
    } catch (error) {
      console.error(error);
      alert(getApiErrorMessage(error, "Failed to extract tender rules. Ensure backend is running."));
    } finally {
      setLoadingTender(false);
      if (tenderInputRef.current) tenderInputRef.current.value = '';
    }
  };

  const handleUploadSubmission = async (event) => {
    const files = event.target.files;
    if (!files || files.length === 0) return;
    if (!currentRules) {
      alert("Please upload and extract a tender document first.");
      if (submissionInputRef.current) submissionInputRef.current.value = '';
      return;
    }

    const bidderName = prompt("Enter bidder name for this submission:", "New Bidder");
    if (!bidderName) {
      if (submissionInputRef.current) submissionInputRef.current.value = '';
      return;
    }

    setLoadingSubmission(true);
    try {
      const data = await uploadSubmission(bidderName, currentRules, files);
      
      setAppState(prev => [...prev, data]);
      alert(`Evaluation complete for ${bidderName}`);
    } catch (error) {
      console.error(error);
      alert(getApiErrorMessage(error, "Failed to verify submission."));
    } finally {
      setLoadingSubmission(false);
      if (submissionInputRef.current) submissionInputRef.current.value = '';
    }
  };

  const generateAuditReport = () => {
    const report = {
      generated_at: new Date().toISOString(),
      tender_name: currentRules?.tender_name || "CRPF Infrastructure Tender",
      bidder_reports: appState,
    };
    const blob = new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' });
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `tendershield_audit_report_${Date.now()}.json`;
    link.click();
    window.URL.revokeObjectURL(url);
  };

  const queueCount = appState.reduce((sum, bidder) => {
    const manualCriteriaCount = bidder.criterion_evaluations.filter(c => c.verdict === 'Manual Review').length;
    const bidderLevelManual = bidder.overall_verdict === 'Manual Review' ? 1 : 0;
    return sum + bidder.anomalies_detected.length + manualCriteriaCount + bidderLevelManual;
  }, 0);

  return (
    <div className="app-container">
      <Sidebar queueCount={queueCount} />
      
      <main className="main-content">
        <Topbar />

        <div className="dashboard-header">
          <h2>Evaluation Matrix: <span className="highlight">CRPF Infrastructure Tender</span></h2>
          <div className="actions">
            <button 
              className="btn btn-primary" 
              onClick={() => tenderInputRef.current?.click()}
              disabled={loadingTender}
            >
              {loadingTender ? "Extracting..." : "Upload Tender Document"}
            </button>
            <input 
              type="file" 
              ref={tenderInputRef} 
              style={{ display: 'none' }} 
              onChange={handleUploadTender} 
            />

            <button 
              className="btn btn-secondary" 
              onClick={() => submissionInputRef.current?.click()}
              disabled={loadingSubmission || !currentRules}
            >
              {loadingSubmission ? "Evaluating..." : "Upload Bidder Submission"}
            </button>
            <input 
              type="file" 
              ref={submissionInputRef} 
              multiple 
              style={{ display: 'none' }} 
              onChange={handleUploadSubmission} 
            />

            <button className="btn btn-primary" onClick={generateAuditReport}>
              Export Audit Report
            </button>
          </div>
        </div>

        <StatsGrid appState={appState} />

        <div className="content-grid">
          <ReviewQueue appState={appState} />
          <EvaluationMatrix appState={appState} onViewAudit={setSelectedBidderIndex} />
        </div>

        <AuditModal 
          bidder={selectedBidderIndex !== null ? appState[selectedBidderIndex] : null} 
          onClose={() => setSelectedBidderIndex(null)} 
        />
      </main>
    </div>
  );
}

export default App;
