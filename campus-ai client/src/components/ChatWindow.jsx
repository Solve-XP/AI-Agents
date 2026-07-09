import { useState, useRef, useEffect } from 'react';
import MessageBubble from './MessageBubble.jsx';
import './ChatWindow.css';

export default function ChatWindow({
  messages,
  isLoading,
  streamingId,
  useStreaming,
  onToggleStreaming,
  onSend,
  examplePrompts,
  agentColor,
  onClearSession,
  sessionId,
}) {
  const [input, setInput] = useState('');
  const endRef = useRef(null);
  const textareaRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  useEffect(() => {
    const ta = textareaRef.current;
    if (ta) {
      ta.style.height = 'auto';
      ta.style.height = Math.min(ta.scrollHeight, 180) + 'px';
    }
  }, [input]);

  function submit() {
    const text = input.trim();
    if (!text || isLoading) return;
    onSend(text);
    setInput('');
    if (textareaRef.current) textareaRef.current.style.height = 'auto';
  }

  function handleKeyDown(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      submit();
    }
  }

  return (
    <div className="chat-window" style={{ '--agent-color': agentColor }}>
      {/* Toolbar */}
      <div className="chat-toolbar">
        <div className="chat-toolbar-left">
          {sessionId ? (
            <span className="session-badge" title={`Session: ${sessionId}`}>
              <span className="session-dot" />
              Active session
            </span>
          ) : (
            <span className="session-badge session-new">
              <span className="session-dot session-dot-new" />
              New conversation
            </span>
          )}
        </div>
        <div className="chat-toolbar-right">
          <label className="streaming-toggle">
            <span className="streaming-label">Stream</span>
            <label className="toggle">
              <input
                type="checkbox"
                checked={useStreaming}
                onChange={e => onToggleStreaming(e.target.checked)}
              />
              <span className="toggle-track" />
              <span className="toggle-thumb" />
            </label>
          </label>
          {messages.length > 0 && (
            <button className="btn btn-ghost btn-sm" onClick={onClearSession} title="Clear conversation">
              <TrashIcon /> Clear
            </button>
          )}
        </div>
      </div>

      {/* Messages */}
      <div className="chat-messages">
        {messages.length === 0 ? (
          <div className="chat-empty">
            <div className="chat-empty-icon" style={{ background: agentColor }}>
              <BotIcon />
            </div>
            <h3 className="chat-empty-title">Start a conversation</h3>
            <p className="chat-empty-sub">Try one of these prompts or type your own question below.</p>
            <div className="example-prompts">
              {examplePrompts.map((p, i) => (
                <button key={i} className="example-prompt" onClick={() => onSend(p)}>
                  {p}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="messages-list">
            {messages.map(msg => (
              <MessageBubble
                key={msg.id}
                message={msg}
                isStreaming={msg.id === streamingId}
              />
            ))}
            {isLoading && !streamingId && (
              <div className="bubble-row bubble-row-assistant">
                <div className="bubble-avatar bubble-avatar-bot"
                     style={{ '--agent-color': agentColor }}>AI</div>
                <div className="bubble-content bubble-content-assistant">
                  <div className="loading-dots"><span/><span/><span/></div>
                </div>
              </div>
            )}
            <div ref={endRef} />
          </div>
        )}
      </div>

      {/* Input */}
      <div className="chat-input-area">
        <form className="chat-input-form" onSubmit={e => { e.preventDefault(); submit(); }}>
          <textarea
            ref={textareaRef}
            className="chat-textarea"
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Type your message… (Enter to send, Shift+Enter for newline)"
            rows={1}
            disabled={isLoading}
          />
          <button
            type="submit"
            className="chat-send-btn"
            disabled={!input.trim() || isLoading}
            style={{ '--agent-color': agentColor }}
          >
            {isLoading ? <span className="spinner" style={{ width: 16, height: 16 }} /> : <SendIcon />}
          </button>
        </form>
      </div>
    </div>
  );
}

function SendIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
      <line x1="22" y1="2" x2="11" y2="13"/>
      <polygon points="22,2 15,22 11,13 2,9"/>
    </svg>
  );
}
function TrashIcon() {
  return (
    <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <polyline points="3,6 5,6 21,6"/>
      <path d="M19 6l-1 14H6L5 6"/>
      <path d="M10 11v6"/><path d="M14 11v6"/>
    </svg>
  );
}
function BotIcon() {
  return (
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <rect x="3" y="11" width="18" height="10" rx="2"/>
      <path d="M12 11V3"/>
      <path d="M8 3h8"/>
      <circle cx="9" cy="16" r="1" fill="currentColor"/>
      <circle cx="15" cy="16" r="1" fill="currentColor"/>
    </svg>
  );
}
