import React from 'react';
import { LayoutDashboard, FileText, CheckSquare } from 'lucide-react';

export default function Sidebar({ queueCount }) {
  return (
    <aside className="sidebar">
      <div className="logo">
        <div className="logo-icon"></div>
        <h1>TenderShield <span>AI</span></h1>
      </div>
      <nav className="nav-menu">
        <a href="#" className="nav-item active">
          <LayoutDashboard size={20} />
          Dashboard
        </a>
        <a href="#" className="nav-item">
          <FileText size={20} />
          Tender Criteria
        </a>
        <a href="#" className="nav-item review-queue-link">
          <CheckSquare size={20} />
          Smart Review Queue <span className="badge" id="queue-badge">{queueCount}</span>
        </a>
      </nav>
    </aside>
  );
}
