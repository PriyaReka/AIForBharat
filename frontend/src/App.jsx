import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import PublicPortal from './pages/PublicPortal';
import Login from './pages/Login';
import OfficerWorkspace from './pages/OfficerWorkspace';

function ProtectedOfficer({ children }) {
  const token = localStorage.getItem('ts_token');
  const role = localStorage.getItem('ts_role');
  if (!token) {
    return <Navigate to="/login" replace />;
  }
  if (role !== 'officer' && role !== 'admin') {
    return <Navigate to="/" replace />;
  }
  return children;
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<PublicPortal />} />
        <Route path="/login" element={<Login />} />
        <Route
          path="/officer"
          element={
            <ProtectedOfficer>
              <OfficerWorkspace />
            </ProtectedOfficer>
          }
        />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
