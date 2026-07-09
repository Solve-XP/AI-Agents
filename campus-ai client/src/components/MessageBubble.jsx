import { useState } from 'react';
import './MessageBubble.css';

export default function MessageBubble({ message, isStreaming }) {
  const [detailsOpen, setDetailsOpen] = useState(false);
  const isUser = message.role === 'user';

  return (
    <div className={`bubble-row ${isUser ? 'bubble-row-user' : 'bubble-row-assistant'}`}
         style={{ animation: 'fade-in 0.2s ease' }}>
      {!isUser && (
        <div className="bubble-avatar bubble-avatar-bot">AI</div>
      )}

      <div className="bubble-body">
        {/* Intent badge */}
        {!isUser && message.intent && (
          <span className="bubble-intent">{message.intent}</span>
        )}

        {/* Content */}
        <div className={`bubble-content ${isUser ? 'bubble-content-user' : 'bubble-content-assistant'}`}>
          {isUser ? (
            <p style={{ whiteSpace: 'pre-wrap', margin: 0 }}>{message.content}</p>
          ) : message.content ? (
            <>
              <div className="bubble-text" dangerouslySetInnerHTML={{ __html: renderMarkdown(message.content) }} />
              {isStreaming && <span className="stream-cursor" />}
            </>
          ) : (
            <div className="loading-dots">
              <span /><span /><span />
            </div>
          )}
        </div>

        {/* Timestamp */}
        {message.timestamp && (
          <span className="bubble-time">
            {new Date(message.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
          </span>
        )}

        {/* Tools used / intent details (assistant only) */}
        {!isUser && (message.tools_used?.length > 0 || message.intent) && (
          <div className="bubble-details">
            <button
              className="bubble-details-toggle"
              onClick={() => setDetailsOpen(o => !o)}
            >
              <ChevronIcon open={detailsOpen} />
              {detailsOpen ? 'Hide' : 'Show'} details
              {message.tools_used?.length > 0 && (
                <span className="bubble-tools-count">{message.tools_used.length} tool{message.tools_used.length !== 1 ? 's' : ''} used</span>
              )}
            </button>
            {detailsOpen && (
              <div className="bubble-details-body">
                {message.intent && (
                  <div className="detail-row">
                    <span className="detail-label">Intent</span>
                    <span className="detail-value">{message.intent}</span>
                  </div>
                )}
                {message.tools_used?.map((t, i) => (
                  <div key={i} className="detail-tool">
                    <div className="detail-tool-name">🔧 {t.tool_name}</div>
                    {t.input && (
                      <pre className="detail-code">{JSON.stringify(t.input, null, 2)}</pre>
                    )}
                    {t.output_summary && (
                      <p className="detail-output">{t.output_summary}</p>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      {isUser && (
        <div className="bubble-avatar bubble-avatar-user">U</div>
      )}
    </div>
  );
}

function ChevronIcon({ open }) {
  return (
    <svg
      width="12" height="12" viewBox="0 0 24 24" fill="none"
      stroke="currentColor" strokeWidth="2.5"
      style={{ transform: open ? 'rotate(180deg)' : 'none', transition: 'transform 0.15s', flexShrink: 0 }}
    >
      <polyline points="6 9 12 15 18 9"/>
    </svg>
  );
}

/**
 * Minimal markdown → HTML renderer.
 * Input text is fully HTML-escaped first to prevent XSS,
 * then safe markdown tokens are replaced with trusted HTML tags.
 */
function renderMarkdown(text) {
  if (!text) return '';

  // Step 1: extract and stash code blocks before escaping,
  // so their content isn't mangled by later regex.
  const codeBlocks = [];
  let s = text.replace(/```[\w]*\n?([\s\S]*?)```/g, (_, c) => {
    const i = codeBlocks.length;
    codeBlocks.push(escHtml(c.trim()));
    return `\x00CB${i}\x00`;
  });

  const inlineCodes = [];
  s = s.replace(/`([^`]+)`/g, (_, c) => {
    const i = inlineCodes.length;
    inlineCodes.push(escHtml(c));
    return `\x00IC${i}\x00`;
  });

  // Step 2: escape the rest of the text (prevents XSS from model output)
  s = s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

  // Step 3: apply markdown transforms (these add only trusted HTML)
  s = s
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.+?)\*/g, '<em>$1</em>')
    .replace(/^[*-]\s+(.+)$/gm, '<li>$1</li>')
    .replace(/^\d+\.\s+(.+)$/gm, '<li>$1</li>')
    .replace(/(<li>.*<\/li>(\n|$))+/g, m => `<ul>${m}</ul>`);

  // Step 4: restore code placeholders
  s = s.replace(/\x00CB(\d+)\x00/g, (_, i) =>
    `<pre class="md-pre"><code>${codeBlocks[Number(i)]}</code></pre>`);
  s = s.replace(/\x00IC(\d+)\x00/g, (_, i) =>
    `<code class="md-code">${inlineCodes[Number(i)]}</code>`);

  // Step 5: paragraphs
  s = s.split(/\n\n+/)
    .map(block => block.trim().startsWith('<') ? block : `<p>${block.replace(/\n/g, '<br>')}</p>`)
    .join('');

  return s;
}

function escHtml(s) {
  return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}
