import { useState, useEffect } from 'react';
import { getAgents } from '../api/campusApi.js';
import { AGENTS_CONFIG } from '../config/agentsConfig.js';
import Header from '../components/Header.jsx';
import AgentCard from '../components/AgentCard.jsx';
import './LandingPage.css';

export default function LandingPage() {
  const [agents, setAgents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let cancelled = false;
    getAgents()
      .then(data => { if (!cancelled) { setAgents(data); setLoading(false); } })
      .catch(() => {
        if (cancelled) return;
        // Fallback to local config if backend not reachable
        const fallback = Object.values(AGENTS_CONFIG).map(c => ({
          key: c.key,
          display_name: c.displayName,
          description: c.description,
          tools: [],
        }));
        setAgents(fallback);
        setError('Backend unreachable — showing local agent list. Configure the API URL via the gear icon above.');
        setLoading(false);
      });
    return () => { cancelled = true; };
  }, []);

  return (
    <div className="landing-page">
      <Header />

      <main className="landing-main">
        {/* Hero */}
        <section className="landing-hero">
          <div className="landing-hero-badge">University AI Platform</div>
          <h1 className="landing-hero-title">CampusAI</h1>
          <p className="landing-hero-sub">
            Six specialised AI agents, each powered by its own tools and knowledge base.
            Pick the right agent for your role to get accurate, contextual answers instantly.
          </p>
        </section>

        {/* Error banner */}
        {error && (
          <div className="landing-error-banner">{error}</div>
        )}

        {/* Agent grid */}
        <section className="landing-section">
          <h2 className="landing-section-title">Choose an Agent</h2>
          {loading ? (
            <div className="landing-loading">
              <div className="loading-dots"><span/><span/><span/></div>
              <p>Loading agents…</p>
            </div>
          ) : (
            <div className="agents-grid">
              {agents.map(agent => (
                <AgentCard key={agent.key} agentData={agent} />
              ))}
            </div>
          )}
        </section>

        {/* Quick-start guide */}
        <section className="landing-section landing-guide">
          <h2 className="landing-section-title">How it works</h2>
          <div className="guide-steps">
            {[
              { n: '1', title: 'Choose your agent', body: 'Select the agent that matches your role — Student, Faculty, HOD, T&P, Admin, or Director.' },
              { n: '2', title: 'Set your identity', body: 'Enter your Roll Number or Faculty ID so the agent can look up your specific data.' },
              { n: '3', title: 'Start chatting', body: 'Ask questions in plain language. The agent uses specialised tools to fetch real data from the university system.' },
            ].map(step => (
              <div key={step.n} className="guide-step">
                <div className="guide-step-num">{step.n}</div>
                <div>
                  <p className="guide-step-title">{step.title}</p>
                  <p className="guide-step-body">{step.body}</p>
                </div>
              </div>
            ))}
          </div>
        </section>
      </main>

      <footer className="landing-footer">
        CampusAI — Powered by LangGraph multi-agent AI ·{' '}
        <a className="footer-link" href="/ingest">Ingest documents</a>
      </footer>
    </div>
  );
}
