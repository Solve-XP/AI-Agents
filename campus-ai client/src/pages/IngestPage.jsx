import Header from '../components/Header.jsx';
import IngestionPanel from '../components/IngestionPanel.jsx';
import './IngestPage.css';

export default function IngestPage() {
  return (
    <div className="ingest-page">
      <Header />
      <main className="ingest-main">
        <div className="ingest-page-header">
          <h1 className="ingest-page-title">Document Ingestion</h1>
          <p className="ingest-page-sub">
            Add PDF documents or bulk CSV/XLSX data files to any agent's knowledge base.
            Once ingested, agents can search and retrieve information from these files using RAG.
          </p>
        </div>
        <IngestionPanel />
      </main>
    </div>
  );
}
