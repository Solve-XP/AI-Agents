import { useNavigate } from 'react-router-dom';
import { getAgentConfig } from '../config/agentsConfig.js';
import './AgentCard.css';

/**
 * Renders one agent card on the landing page.
 * `agentData` comes from GET /agents (live) and is merged with local config.
 */
export default function AgentCard({ agentData }) {
  const navigate = useNavigate();
  const config = getAgentConfig(agentData.key);

  const color = config?.color || '#6366f1';
  const colorLight = config?.colorLight || '#eef2ff';
  const emoji = config?.emoji || '🤖';
  const displayName = agentData.display_name || config?.displayName || agentData.key;
  const description = agentData.description || config?.description || '';
  const tools = agentData.tools || [];

  return (
    <button
      className="agent-card"
      style={{ '--agent-color': color, '--agent-tint': colorLight }}
      onClick={() => navigate(`/agent/${agentData.key}`)}
    >
      <div className="agent-card-top">
        <div className="agent-card-icon">{emoji}</div>
        <div className="agent-card-meta">
          <h3 className="agent-card-name">{displayName}</h3>
          <p className="agent-card-desc">{description}</p>
        </div>
      </div>

      {tools.length > 0 && (
        <div className="agent-card-tools">
          {tools.slice(0, 4).map(tool => (
            <span key={tool} className="tool-pill">
              {formatToolName(tool)}
            </span>
          ))}
          {tools.length > 4 && (
            <span className="tool-pill tool-pill-more">+{tools.length - 4} more</span>
          )}
        </div>
      )}

      <div className="agent-card-cta">
        Open chat →
      </div>
    </button>
  );
}

function formatToolName(name) {
  return name.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
}
