import { BrowserRouter, Routes, Route } from 'react-router-dom';
import LandingPage from './pages/LandingPage.jsx';
import AgentPage   from './pages/AgentPage.jsx';
import IngestPage  from './pages/IngestPage.jsx';

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/"                element={<LandingPage />} />
        <Route path="/agent/:agentKey" element={<AgentPage />} />
        <Route path="/ingest"          element={<IngestPage />} />
        <Route path="*"                element={<LandingPage />} />
      </Routes>
    </BrowserRouter>
  );
}
