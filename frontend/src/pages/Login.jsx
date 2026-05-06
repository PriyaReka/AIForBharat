import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { login, fetchMe } from '../api/workspaceApi';

export default function Login() {
  const nav = useNavigate();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    try {
      const tok = await login(username, password);
      localStorage.setItem('ts_token', tok.access_token);
      const me = await fetchMe();
      localStorage.setItem('ts_role', me.role);
      if (me.role === 'officer' || me.role === 'admin') {
        nav('/officer');
      } else {
        nav('/');
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Login failed');
    }
  };

  return (
    <div className="gov-page">
      <div className="gov-panel gov-panel-narrow">
        <h1 className="gov-heading">TenderShield — Secure Sign-In</h1>
        <p className="gov-lead">
          Government procurement officers use authenticated sessions for eligibility evaluation and audit trails.
        </p>
        <form className="gov-form" onSubmit={handleSubmit}>
          <label>
            User ID
            <input
              className="gov-input"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              autoComplete="username"
              required
            />
          </label>
          <label>
            Password
            <input
              type="password"
              className="gov-input"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password"
              required
            />
          </label>
          {error && <div className="gov-error">{String(error)}</div>}
          <button type="submit" className="gov-btn gov-btn-primary">
            Sign in
          </button>
        </form>
        <p className="gov-note">
          Demo bootstrap accounts (change via <code>TENDERSHIELD_BOOTSTRAP_PASSWORD</code>):{' '}
          <strong>officer</strong>, <strong>admin</strong>, <strong>public</strong>
        </p>
      </div>
    </div>
  );
}
