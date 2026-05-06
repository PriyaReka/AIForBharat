import React from 'react';
import { Search } from 'lucide-react';

export default function Topbar() {
  return (
    <header className="topbar">
      <div className="search-bar">
        <Search size={18} />
        <input type="text" placeholder="Search bidders or documents..." />
      </div>
      <div className="user-profile">
        <div className="avatar">PO</div>
        <span>Procurement Officer</span>
      </div>
    </header>
  );
}
