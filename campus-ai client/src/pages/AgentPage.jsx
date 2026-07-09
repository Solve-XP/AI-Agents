import { useState, useEffect, useCallback } from 'react';
import { useParams, Link } from 'react-router-dom';
import { sendChat, sendChatStream } from '../api/campusApi.js';
import { getAgentConfig } from '../config/agentsConfig.js';
import Header from '../components/Header.jsx';
import ChatWindow from '../components/ChatWindow.jsx';
import './AgentPage.css';

/* ── Local-storage helpers ───────────────────────────────── */
function uid() { return crypto.randomUUID(); }
function loadLocal(key, fallback) {
  try { const v = localStorage.getItem(key); return v ? JSON.parse(v) : fallback; }
  catch { return fallback; }
}
function saveLocal(key, val) {
  try { localStorage.setItem(key, typeof val === 'string' ? val : JSON.stringify(val)); }
  catch {}
}

/* ── Session helpers ─────────────────────────────────────── */
function makeSession() {
  return { id: uid(), title: 'New conversation', messages: [], createdAt: Date.now() };
}
function sessionTitle(session) {
  const first = session.messages.find(m => m.role === 'user');
  return first ? first.content.slice(0, 48) + (first.content.length > 48 ? '…' : '') : 'New conversation';
}

/* ── Context builder (for API payload only) ─────────────── */
function buildContext(config, identityValue) {
  if (!config?.identityField || !identityValue) return {};
  return {
    [config.identityField.key]:
      config.identityField.type === 'number' ? Number(identityValue) : identityValue,
  };
}

/* ════════════════════════════════════════════════════════════
   Main component
   ════════════════════════════════════════════════════════════ */
export default function AgentPage() {
  const { agentKey } = useParams();
  const config = getAgentConfig(agentKey);

  /* Identity */
  const [identityValue, setIdentityValue] = useState(
    () => localStorage.getItem(`campusai_id_${agentKey}`) || ''
  );
  const needsId = !!config?.identityField;
  const [idReady, setIdReady] = useState(
    () => !config?.identityField || !!localStorage.getItem(`campusai_id_${agentKey}`)
  );

  /* Sessions */
  const [sessions, setSessions] = useState(
    () => loadLocal(`campusai_sessions_${agentKey}`, [])
  );
  const [activeId, setActiveId] = useState(() => {
    const saved = localStorage.getItem(`campusai_active_${agentKey}`);
    const list  = loadLocal(`campusai_sessions_${agentKey}`, []);
    if (saved && list.find(s => s.id === saved)) return saved;
    return list[0]?.id || null;
  });

  /* Chat state */
  const [isLoading, setIsLoading]     = useState(false);
  const [streamingId, setStreamingId] = useState(null);
  const [useStreaming, setStreaming]   = useState(
    () => localStorage.getItem('campusai_stream') !== 'false'
  );

  /* Reset per-agent state when agentKey changes */
  useEffect(() => {
    const list   = loadLocal(`campusai_sessions_${agentKey}`, []);
    const saved  = localStorage.getItem(`campusai_active_${agentKey}`);
    const id     = saved && list.find(s => s.id === saved) ? saved : (list[0]?.id || null);
    setSessions(list);
    setActiveId(id);
    setIdentityValue(localStorage.getItem(`campusai_id_${agentKey}`) || '');
    setIdReady(!config?.identityField || !!localStorage.getItem(`campusai_id_${agentKey}`));
    setIsLoading(false);
    setStreamingId(null);
  }, [agentKey]); // eslint-disable-line react-hooks/exhaustive-deps

  /* Active session derived values */
  const activeSession = sessions.find(s => s.id === activeId) || null;
  const messages = activeSession?.messages || [];

  /* ── Mutators ────────────────────────────────────────── */
  function updateSessions(updater) {
    setSessions(prev => {
      const next = updater(prev);
      saveLocal(`campusai_sessions_${agentKey}`, next);
      return next;
    });
  }

  function handleNewChat() {
    const s = makeSession();
    updateSessions(prev => [s, ...prev]);
    setActiveId(s.id);
    saveLocal(`campusai_active_${agentKey}`, s.id);
  }

  function handleSelectSession(id) {
    setActiveId(id);
    saveLocal(`campusai_active_${agentKey}`, id);
  }

  function handleDeleteSession(id) {
    updateSessions(prev => prev.filter(s => s.id !== id));
    if (activeId === id) {
      const remaining = sessions.filter(s => s.id !== id);
      const next = remaining[0]?.id || null;
      setActiveId(next);
      saveLocal(`campusai_active_${agentKey}`, next || '');
    }
  }

  function handleClearSession() {
    updateSessions(prev =>
      prev.map(s => s.id === activeId ? { ...s, messages: [], title: 'New conversation' } : s)
    );
  }

  const handleToggleStreaming = useCallback(val => {
    setStreaming(val);
    localStorage.setItem('campusai_stream', String(val));
  }, []);

  /* ── ID gate submit ──────────────────────────────────── */
  function handleIdSubmit() {
    if (!identityValue.trim()) return;
    saveLocal(`campusai_id_${agentKey}`, identityValue.trim());
    // Create first session if none
    if (sessions.length === 0) {
      const s = makeSession();
      updateSessions(() => [s]);
      setActiveId(s.id);
      saveLocal(`campusai_active_${agentKey}`, s.id);
    }
    setIdReady(true);
  }

  /* ── Send message ────────────────────────────────────── */
  const handleSend = useCallback(async (text) => {
    if (!text.trim() || isLoading) return;

    // Ensure there's an active session
    let sid = activeId;
    if (!sid) {
      const s = makeSession();
      updateSessions(prev => [s, ...prev]);
      setActiveId(s.id);
      saveLocal(`campusai_active_${agentKey}`, s.id);
      sid = s.id;
    }

    const context = buildContext(config, identityValue);
    const sessionRecord = sessions.find(s => s.id === sid) || makeSession();
    const backendSessionId = sessionRecord.backendSessionId || null;

    const userMsg = { id: uid(), role: 'user', content: text, timestamp: Date.now() };
    const assistantId = uid();

    // Append user message immediately
    updateSessions(prev => prev.map(s => {
      if (s.id !== sid) return s;
      const next = { ...s, messages: [...s.messages, userMsg] };
      next.title = sessionTitle(next);
      return next;
    }));
    setIsLoading(true);

    try {
      if (useStreaming) {
        const emptyAsst = { id: assistantId, role: 'assistant', content: '', timestamp: Date.now() };
        updateSessions(prev => prev.map(s =>
          s.id === sid ? { ...s, messages: [...s.messages, emptyAsst] } : s
        ));
        setStreamingId(assistantId);

        const response = await sendChatStream({
          agent: agentKey,
          message: text,
          session_id: backendSessionId || uid(),
          context,
        });

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let fullText = '';
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          fullText += decoder.decode(value, { stream: true });
          const snap = fullText;
          updateSessions(prev => prev.map(s =>
            s.id !== sid ? s : {
              ...s,
              messages: s.messages.map(m => m.id === assistantId ? { ...m, content: snap } : m)
            }
          ));
        }
        fullText += decoder.decode();
        updateSessions(prev => prev.map(s =>
          s.id !== sid ? s : {
            ...s,
            messages: s.messages.map(m => m.id === assistantId ? { ...m, content: fullText } : m)
          }
        ));

      } else {
        // Show typing dots
        updateSessions(prev => prev.map(s =>
          s.id !== sid ? s : {
            ...s,
            messages: [...s.messages, { id: assistantId, role: 'assistant', content: '', timestamp: Date.now() }]
          }
        ));

        const data = await sendChat({
          agent: agentKey,
          message: text,
          session_id: backendSessionId,
          context,
        });

        const finalAsst = {
          id: assistantId,
          role: 'assistant',
          content: data.response || '',
          tools_used: data.tools_used || [],
          intent: data.intent || null,
          timestamp: Date.now(),
        };
        updateSessions(prev => prev.map(s => {
          if (s.id !== sid) return s;
          return {
            ...s,
            backendSessionId: data.session_id || s.backendSessionId,
            messages: s.messages.map(m => m.id === assistantId ? finalAsst : m),
          };
        }));
      }
    } catch (err) {
      const errAsst = {
        id: assistantId,
        role: 'assistant',
        content: `⚠️ ${err.message || 'Request failed'}.\n\nCheck that your backend is running and the API URL is correct (⚙ gear icon in the header).`,
        timestamp: Date.now(),
      };
      updateSessions(prev => prev.map(s =>
        s.id !== sid ? s : {
          ...s,
          messages: s.messages.map(m => m.id === assistantId ? errAsst : m)
        }
      ));
    } finally {
      setIsLoading(false);
      setStreamingId(null);
    }
  }, [activeId, agentKey, config, identityValue, isLoading, useStreaming, sessions]); // eslint-disable-line

  /* ── Render guard ────────────────────────────────────── */
  if (!config) {
    return (
      <div className="agent-page">
        <Header />
        <div className="agent-not-found">
          <p>Agent "{agentKey}" not found.</p>
          <Link to="/" className="btn btn-primary">← Back</Link>
        </div>
      </div>
    );
  }

  /* ── ID Gate ─────────────────────────────────────────── */
  if (needsId && !idReady) {
    return (
      <div className="agent-page" style={{ '--agent-color': config.color }}>
        <Header />
        <div className="id-gate">
          <div className="id-gate-card">
            <div className="id-gate-icon" style={{ background: config.colorLight, color: config.color }}>
              {config.emoji}
            </div>
            <h2 className="id-gate-name">{config.displayName}</h2>
            <p className="id-gate-desc">{config.description}</p>
            <div className="id-gate-field">
              <label className="id-gate-label">{config.identityField.label}</label>
              <input
                className="form-input id-gate-input"
                type={config.identityField.type || 'text'}
                placeholder={config.identityField.placeholder}
                value={identityValue}
                autoFocus
                onChange={e => setIdentityValue(e.target.value)}
                onKeyDown={e => e.key === 'Enter' && identityValue.trim() && handleIdSubmit()}
              />
            </div>
            <button
              className="btn btn-primary id-gate-btn"
              style={{ background: config.color, borderColor: config.color }}
              disabled={!identityValue.trim()}
              onClick={handleIdSubmit}
            >
              Start Chatting →
            </button>
            <Link to="/" className="id-gate-back">← Choose a different agent</Link>
          </div>
        </div>
      </div>
    );
  }

  /* ── Main chat layout ────────────────────────────────── */
  return (
    <div className="agent-page" style={{ '--agent-color': config.color, '--agent-tint': config.colorLight }}>
      <Header />
      <div className="agent-body">
        {/* ── Sidebar ── */}
        <aside className="agent-sidebar">
          <div className="sidebar-top">
            <div className="sidebar-agent-info">
              <span className="sidebar-emoji">{config.emoji}</span>
              <span className="sidebar-name">{config.displayName}</span>
            </div>
            {identityValue && (
              <div className="sidebar-identity">
                <span className="sidebar-id-label">{config.identityField?.label || 'ID'}</span>
                <span className="sidebar-id-value">{identityValue}</span>
                {needsId && (
                  <button
                    className="sidebar-id-change"
                    onClick={() => setIdReady(false)}
                    title="Change ID"
                  >
                    Change
                  </button>
                )}
              </div>
            )}
          </div>

          <div className="sidebar-new-chat">
            <button className="btn btn-secondary btn-full" onClick={handleNewChat}>
              <PlusIcon /> New Chat
            </button>
          </div>

          <div className="sidebar-sessions">
            {sessions.length === 0 ? (
              <p className="sidebar-empty">No conversations yet.</p>
            ) : (
              sessions.map(session => (
                <div
                  key={session.id}
                  className={`sidebar-session ${session.id === activeId ? 'active' : ''}`}
                  onClick={() => handleSelectSession(session.id)}
                >
                  <div className="sidebar-session-title">{session.title}</div>
                  <div className="sidebar-session-meta">
                    {session.messages.length} msg{session.messages.length !== 1 ? 's' : ''}
                    &nbsp;·&nbsp;
                    {formatRelativeTime(session.createdAt)}
                  </div>
                  <button
                    className="sidebar-session-delete"
                    onClick={e => { e.stopPropagation(); handleDeleteSession(session.id); }}
                    title="Delete"
                  >
                    ×
                  </button>
                </div>
              ))
            )}
          </div>

          <div className="sidebar-footer">
            <Link to="/" className="sidebar-footer-link">← All Agents</Link>
            {agentKey === 'admin' && (
              <Link to="/ingest" className="sidebar-footer-link">Ingest Docs</Link>
            )}
          </div>
        </aside>

        {/* ── Chat ── */}
        <main className="agent-chat-area">
          <ChatWindow
            messages={messages}
            isLoading={isLoading}
            streamingId={streamingId}
            useStreaming={useStreaming}
            onToggleStreaming={handleToggleStreaming}
            onSend={handleSend}
            examplePrompts={config.examplePrompts}
            agentColor={config.color}
            onClearSession={handleClearSession}
            sessionId={activeSession?.backendSessionId || null}
          />
        </main>
      </div>
    </div>
  );
}

/* ── Helpers ─────────────────────────────────────────────── */
function formatRelativeTime(ts) {
  if (!ts) return '';
  const diff = Date.now() - ts;
  if (diff < 60_000) return 'just now';
  if (diff < 3_600_000) return `${Math.floor(diff / 60_000)}m ago`;
  if (diff < 86_400_000) return `${Math.floor(diff / 3_600_000)}h ago`;
  return `${Math.floor(diff / 86_400_000)}d ago`;
}

function PlusIcon() {
  return (
    <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
      <line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/>
    </svg>
  );
}
