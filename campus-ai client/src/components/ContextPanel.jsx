import { useState } from 'react';
import './ContextPanel.css';

export default function ContextPanel({
  agentConfig,
  identityValue,
  onIdentityChange,
  additionalParams,
  onAdditionalParamsChange,
}) {
  const [extraOpen, setExtraOpen] = useState(false);
  const [helpOpen, setHelpOpen] = useState(false);

  function addParam() {
    onAdditionalParamsChange([...additionalParams, { id: Date.now(), key: '', value: '' }]);
  }

  function removeParam(id) {
    onAdditionalParamsChange(additionalParams.filter(p => p.id !== id));
  }

  function updateParam(id, field, val) {
    onAdditionalParamsChange(
      additionalParams.map(p => p.id === id ? { ...p, [field]: val } : p)
    );
  }

  const accentColor = agentConfig?.color || '#6366f1';

  return (
    <div className="context-panel" style={{ '--agent-color': accentColor }}>
      <div className="context-panel-header">
        <span className="context-panel-title">Context</span>
        <button className="help-btn" onClick={() => setHelpOpen(true)} title="Show context key reference">
          ?
        </button>
      </div>

      {/* Identity Field */}
      {agentConfig?.identityField ? (
        <div className="context-section">
          <label className="context-label" htmlFor="identity-field">
            {agentConfig.identityField.label}
            <span className="context-pinned">pinned</span>
          </label>
          <input
            id="identity-field"
            className="form-input"
            type={agentConfig.identityField.type || 'text'}
            placeholder={agentConfig.identityField.placeholder}
            value={identityValue}
            onChange={e => onIdentityChange(e.target.value)}
          />
          <p className="context-hint">Sent with every message as <code>{agentConfig.identityField.key}</code></p>
        </div>
      ) : (
        <div className="context-section context-no-identity">
          <p>No required identity field for this agent.</p>
        </div>
      )}

      {/* Additional Parameters */}
      <div className="context-section">
        <button className="context-extra-toggle" onClick={() => setExtraOpen(o => !o)}>
          <ChevronIcon open={extraOpen} />
          Additional Parameters
          {additionalParams.filter(p => p.key).length > 0 && (
            <span className="context-param-count">
              {additionalParams.filter(p => p.key).length}
            </span>
          )}
        </button>

        {extraOpen && (
          <div className="context-extra-body">
            <p className="context-hint" style={{ marginBottom: 10 }}>
              Extra key/value context merged with every message. Click&nbsp;
              <button className="inline-help-link" onClick={() => setHelpOpen(true)}>?</button>
              &nbsp;to see which keys this agent supports.
            </p>

            {additionalParams.map(param => (
              <div key={param.id} className="param-row">
                <input
                  className="form-input param-key"
                  placeholder="key"
                  value={param.key}
                  onChange={e => updateParam(param.id, 'key', e.target.value)}
                />
                <input
                  className="form-input param-val"
                  placeholder="value"
                  value={param.value}
                  onChange={e => updateParam(param.id, 'value', e.target.value)}
                />
                <button className="param-remove" onClick={() => removeParam(param.id)} title="Remove">
                  ×
                </button>
              </div>
            ))}

            <button className="btn btn-secondary btn-sm" onClick={addParam} style={{ marginTop: 8 }}>
              + Add field
            </button>
          </div>
        )}
      </div>

      {/* Context Preview */}
      {(identityValue || additionalParams.some(p => p.key)) && (
        <div className="context-preview">
          <span className="context-preview-label">Outgoing context</span>
          <pre className="context-preview-code">{buildContextPreview(agentConfig, identityValue, additionalParams)}</pre>
        </div>
      )}

      {/* Help Modal */}
      {helpOpen && (
        <div className="modal-overlay" onClick={e => e.target === e.currentTarget && setHelpOpen(false)}>
          <div className="modal-box">
            <div className="modal-header">
              <span className="modal-title">Context Keys — {agentConfig?.displayName}</span>
              <button className="btn-icon" onClick={() => setHelpOpen(false)}>×</button>
            </div>
            <div className="modal-body">
              <pre className="context-help-text">{agentConfig?.contextHelp || 'No context reference available.'}</pre>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function buildContextPreview(config, identityValue, params) {
  const obj = {};
  if (config?.identityField && identityValue) {
    obj[config.identityField.key] = identityValue;
  }
  for (const { key, value } of params) {
    if (key) obj[key] = value;
  }
  return JSON.stringify(obj, null, 2);
}

function ChevronIcon({ open }) {
  return (
    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"
         style={{ transform: open ? 'rotate(180deg)' : 'none', transition: 'transform 0.15s', flexShrink: 0 }}>
      <polyline points="6 9 12 15 18 9"/>
    </svg>
  );
}
