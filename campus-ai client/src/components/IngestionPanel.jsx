import { useState, useRef } from 'react';
import { ingestPdf, ingestBulk } from '../api/campusApi.js';
import { AGENT_SCOPE_OPTIONS } from '../config/agentsConfig.js';
import './IngestionPanel.css';

const TARGET_OPTIONS = ['generic', 'students', 'faculty'];

export default function IngestionPanel() {
  const [mode, setMode] = useState('pdf'); // 'pdf' | 'bulk'

  // Shared state
  const [agentScope, setAgentScope] = useState('shared');
  const [status, setStatus] = useState('idle'); // idle | loading | success | error
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');

  // PDF mode
  const [pdfFile, setPdfFile] = useState(null);
  const pdfRef = useRef(null);

  // Bulk mode
  const [bulkFiles, setBulkFiles] = useState([]);
  const [target, setTarget] = useState('generic');
  const bulkRef = useRef(null);

  function reset() {
    setPdfFile(null);
    setBulkFiles([]);
    setResult(null);
    setError('');
    setStatus('idle');
    if (pdfRef.current) pdfRef.current.value = '';
    if (bulkRef.current) bulkRef.current.value = '';
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setStatus('loading');
    setError('');
    setResult(null);
    try {
      if (mode === 'pdf') {
        if (!pdfFile) throw new Error('Please select a PDF file.');
        const res = await ingestPdf(pdfFile, agentScope);
        setResult({ type: 'pdf', data: res });
      } else {
        if (!bulkFiles.length) throw new Error('Please select at least one file.');
        const res = await ingestBulk(bulkFiles, agentScope, target);
        setResult({ type: 'bulk', data: res });
      }
      setStatus('success');
    } catch (err) {
      setError(err.message || 'Ingestion failed. Check your API URL and try again.');
      setStatus('error');
    }
  }

  return (
    <div className="ingest-panel card">
      <div className="ingest-panel-header">
        <h2 className="ingest-title">Ingest Documents</h2>
        <p className="ingest-sub">Upload PDF or CSV/XLSX files into the CampusAI knowledge base.</p>
      </div>

      {/* Mode tabs */}
      <div className="ingest-tabs">
        <button
          className={`ingest-tab ${mode === 'pdf' ? 'active' : ''}`}
          onClick={() => { setMode('pdf'); reset(); }}
        >
          📄 Single PDF
        </button>
        <button
          className={`ingest-tab ${mode === 'bulk' ? 'active' : ''}`}
          onClick={() => { setMode('bulk'); reset(); }}
        >
          📦 Bulk CSV / XLSX
        </button>
      </div>

      <form className="ingest-form" onSubmit={handleSubmit}>
        {/* Agent scope */}
        <div className="form-group">
          <label className="form-label" htmlFor="agent-scope">Agent Scope</label>
          <select
            id="agent-scope"
            className="form-select"
            value={agentScope}
            onChange={e => setAgentScope(e.target.value)}
          >
            {AGENT_SCOPE_OPTIONS.map(s => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>
          <p className="form-hint">Which agent's knowledge base to add this content to.</p>
        </div>

        {/* PDF mode */}
        {mode === 'pdf' && (
          <div className="form-group">
            <label className="form-label" htmlFor="pdf-file">PDF File</label>
            <div
              className={`drop-zone ${pdfFile ? 'has-file' : ''}`}
              onClick={() => pdfRef.current?.click()}
            >
              <input
                id="pdf-file"
                ref={pdfRef}
                type="file"
                accept=".pdf,application/pdf"
                style={{ display: 'none' }}
                onChange={e => { setPdfFile(e.target.files[0] || null); setResult(null); setError(''); }}
              />
              {pdfFile ? (
                <div className="drop-file-info">
                  <span className="drop-file-name">📄 {pdfFile.name}</span>
                  <span className="drop-file-size">{(pdfFile.size / 1024).toFixed(0)} KB</span>
                  <button type="button" className="btn-text" onClick={e => { e.stopPropagation(); setPdfFile(null); }}>Remove</button>
                </div>
              ) : (
                <>
                  <p className="drop-placeholder-title">Drop PDF here or click to browse</p>
                  <p className="drop-placeholder-sub">PDF files only</p>
                </>
              )}
            </div>
          </div>
        )}

        {/* Bulk mode */}
        {mode === 'bulk' && (
          <>
            <div className="form-group">
              <label className="form-label" htmlFor="bulk-files">CSV / XLSX Files</label>
              <div
                className={`drop-zone ${bulkFiles.length ? 'has-file' : ''}`}
                onClick={() => bulkRef.current?.click()}
              >
                <input
                  id="bulk-files"
                  ref={bulkRef}
                  type="file"
                  accept=".csv,.xlsx,application/vnd.ms-excel,text/csv"
                  multiple
                  style={{ display: 'none' }}
                  onChange={e => { setBulkFiles(Array.from(e.target.files)); setResult(null); setError(''); }}
                />
                {bulkFiles.length ? (
                  <div className="drop-file-info">
                    <span className="drop-file-name">📦 {bulkFiles.length} file{bulkFiles.length !== 1 ? 's' : ''} selected</span>
                    <span className="drop-file-size">{bulkFiles.map(f => f.name).join(', ')}</span>
                    <button type="button" className="btn-text" onClick={e => { e.stopPropagation(); setBulkFiles([]); }}>Remove all</button>
                  </div>
                ) : (
                  <>
                    <p className="drop-placeholder-title">Drop CSV/XLSX files here or click to browse</p>
                    <p className="drop-placeholder-sub">Multiple files allowed</p>
                  </>
                )}
              </div>
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="target">Target</label>
              <select
                id="target"
                className="form-select"
                value={target}
                onChange={e => setTarget(e.target.value)}
              >
                {TARGET_OPTIONS.map(t => (
                  <option key={t} value={t}>{t}</option>
                ))}
              </select>
            </div>
          </>
        )}

        {error && (
          <div className="ingest-error">⚠ {error}</div>
        )}

        <div className="ingest-actions">
          <button type="submit" className="btn btn-primary" disabled={status === 'loading'}>
            {status === 'loading' ? (
              <><span className="spinner" style={{ width: 14, height: 14, borderWidth: 2 }} /> Processing…</>
            ) : (
              mode === 'pdf' ? 'Upload & Ingest PDF' : 'Bulk Ingest Files'
            )}
          </button>
          {result && (
            <button type="button" className="btn btn-secondary" onClick={reset}>Reset</button>
          )}
        </div>
      </form>

      {/* Results */}
      {result && (
        <div className="ingest-result">
          <div className="ingest-result-header">
            <span className="ingest-result-ok">✓ Ingestion complete</span>
            {result.type === 'bulk' && (
              <span className="ingest-result-summary">
                {result.data.total_files} files · {result.data.total_chunks} chunks
              </span>
            )}
          </div>
          {result.type === 'pdf' ? (
            <table className="ingest-table">
              <tbody>
                <tr><td>File</td><td>{result.data.filename}</td></tr>
                <tr><td>Type</td><td>{result.data.file_type}</td></tr>
                <tr><td>Scope</td><td>{result.data.agent_scope}</td></tr>
                <tr><td>Chunks</td><td>{result.data.chunks_created}</td></tr>
                <tr><td>Status</td><td><span className={`status-pill status-${result.data.status}`}>{result.data.status}</span></td></tr>
              </tbody>
            </table>
          ) : (
            <table className="ingest-table">
              <thead>
                <tr><th>File</th><th>Type</th><th>Scope</th><th>Chunks</th><th>Status</th></tr>
              </thead>
              <tbody>
                {result.data.results?.map((r, i) => (
                  <tr key={i}>
                    <td>{r.filename}</td>
                    <td>{r.file_type}</td>
                    <td>{r.agent_scope}</td>
                    <td>{r.chunks_created}</td>
                    <td><span className={`status-pill status-${r.status}`}>{r.status}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}
    </div>
  );
}
