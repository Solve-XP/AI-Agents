/** All API calls against the external CampusAI FastAPI backend. */

const DEFAULT_BASE = 'http://localhost:8000';

export function getApiBaseUrl() {
  const stored = localStorage.getItem('campusai_api_base_url');
  return (stored || DEFAULT_BASE).replace(/\/$/, '');
}

export function setApiBaseUrl(url) {
  localStorage.setItem('campusai_api_base_url', url.trim().replace(/\/$/, ''));
  window.dispatchEvent(new Event('campusai_url_change'));
}

async function apiFetch(path, options = {}) {
  return fetch(`${getApiBaseUrl()}${path}`, options);
}

/** GET /agents */
export async function getAgents() {
  const res = await apiFetch('/agents');
  if (!res.ok) throw new Error(`GET /agents failed: HTTP ${res.status}`);
  return res.json();
}

/** GET /health */
export async function getHealth() {
  const res = await apiFetch('/health');
  if (!res.ok) throw new Error(`GET /health failed: HTTP ${res.status}`);
  return res.json();
}

/**
 * POST /chat — non-streaming.
 * Returns { agent, session_id, response, tools_used, intent }
 */
export async function sendChat({ agent, message, session_id, context }) {
  const res = await apiFetch('/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ agent, message, session_id, context }),
  });
  if (!res.ok) {
    const detail = await res.text().catch(() => '');
    throw new Error(`POST /chat failed: HTTP ${res.status}${detail ? ' — ' + detail : ''}`);
  }
  return res.json();
}

/**
 * POST /chat/stream — returns raw streaming plain-text.
 * Returns the raw Response object so the caller can read the stream.
 */
export async function sendChatStream({ agent, message, session_id, context }) {
  const res = await apiFetch('/chat/stream', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ agent, message, session_id, context }),
  });
  if (!res.ok) {
    const detail = await res.text().catch(() => '');
    throw new Error(`POST /chat/stream failed: HTTP ${res.status}${detail ? ' — ' + detail : ''}`);
  }
  return res;
}

/**
 * POST /ingestion/pdf — multipart/form-data
 * Returns { filename, file_type, agent_scope, chunks_created, status }
 */
export async function ingestPdf(file, agent_scope) {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('agent_scope', agent_scope);
  const res = await apiFetch('/ingestion/pdf', { method: 'POST', body: formData });
  if (!res.ok) throw new Error(`POST /ingestion/pdf failed: HTTP ${res.status}`);
  return res.json();
}

/**
 * POST /ingestion/bulk — multipart/form-data
 * Returns { total_files, total_chunks, results: [...] }
 */
export async function ingestBulk(files, agent_scope, target) {
  const formData = new FormData();
  for (const file of files) formData.append('files', file);
  formData.append('agent_scope', agent_scope);
  formData.append('target', target);
  const res = await apiFetch('/ingestion/bulk', { method: 'POST', body: formData });
  if (!res.ok) throw new Error(`POST /ingestion/bulk failed: HTTP ${res.status}`);
  return res.json();
}
