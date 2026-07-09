import { useState, useEffect } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { getHealth, getApiBaseUrl, setApiBaseUrl } from '../api/campusApi.js';
import './Header.css';

export default function Header() {
  const location = useLocation();
  const [health, setHealth] = useState(null); // null | { status, components }
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [apiUrl, setApiUrl] = useState(() => getApiBaseUrl());
  const [tempUrl, setTempUrl] = useState(() => getApiBaseUrl());

  // Poll health every 30s
  useEffect(() => {
    let cancelled = false;
    function check() {
      getHealth()
        .then(h => { if (!cancelled) setHealth(h); })
        .catch(() => { if (!cancelled) setHealth({ status: 'offline' }); });
    }
    check();
    const id = setInterval(check, 30_000);
    return () => { cancelled = true; clearInterval(id); };
  }, []);

  // Listen for URL changes from other components
  useEffect(() => {
    const handler = () => setApiUrl(getApiBaseUrl());
    window.addEventListener('campusai_url_change', handler);
    return () => window.removeEventListener('campusai_url_change', handler);
  }, []);

  function saveUrl() {
    setApiBaseUrl(tempUrl);
    setApiUrl(tempUrl);
    setSettingsOpen(false);
  }

  const statusColor =
    health?.status === 'healthy' ? '#10b981'
    : health?.status === 'degraded' ? '#f59e0b'
    : health?.status === 'offline' ? '#ef4444'
    : '#94a3b8';
  const statusLabel =
    health?.status === 'healthy'  ? 'Healthy'
    : health?.status === 'degraded' ? 'Degraded'
    : health?.status === 'offline' ? 'Offline'
    : 'Checking…';

  return (
    <>
      {health?.status === 'degraded' && (
        <div className="header-degraded-banner">
          ⚠️ Some backend services (e.g. the language model) may be unavailable right now.
        </div>
      )}

      <header className="app-header">
        <Link to="/" className="header-brand">
          <div className="header-logo">C</div>
          <span className="header-title">CampusAI</span>
        </Link>

        <nav className="header-nav">
          <Link
            to="/"
            className={`header-nav-link ${location.pathname === '/' ? 'active' : ''}`}
          >
            Agents
          </Link>
        </nav>

        <div className="header-right">
          <div className="health-badge" title={`Backend: ${statusLabel}`}>
            <span className="health-dot" style={{ background: statusColor }} />
            <span className="health-label">{statusLabel}</span>
          </div>

          <button
            className="btn-icon"
            onClick={() => { setTempUrl(getApiBaseUrl()); setSettingsOpen(true); }}
            title="Configure API URL"
          >
            <SettingsIcon />
          </button>
        </div>
      </header>

      {settingsOpen && (
        <div className="modal-overlay" onClick={e => e.target === e.currentTarget && setSettingsOpen(false)}>
          <div className="modal-box">
            <div className="modal-header">
              <span className="modal-title">Backend Configuration</span>
              <button className="btn-icon" onClick={() => setSettingsOpen(false)}>
                <CloseIcon />
              </button>
            </div>
            <div className="modal-body" style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
              <div className="form-group">
                <label className="form-label">API Base URL</label>
                <p className="form-hint">Where your CampusAI FastAPI backend is running.</p>
                <input
                  className="form-input"
                  value={tempUrl}
                  onChange={e => setTempUrl(e.target.value)}
                  placeholder="http://localhost:8000"
                  onKeyDown={e => e.key === 'Enter' && saveUrl()}
                />
              </div>
              <div style={{ display: 'flex', gap: 8, justifyContent: 'flex-end' }}>
                <button className="btn btn-secondary" onClick={() => setSettingsOpen(false)}>Cancel</button>
                <button className="btn btn-primary" onClick={saveUrl}>Save</button>
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  );
}

function SettingsIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <circle cx="12" cy="12" r="3"/>
      <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/>
    </svg>
  );
}
function CloseIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>
    </svg>
  );
}
