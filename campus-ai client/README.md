# CampusAI — Frontend

Plain **React 18 + plain CSS** frontend for the CampusAI multi-agent university assistant.  
No TypeScript. No Tailwind. No component libraries. Just JSX + CSS.

## Tech stack

| Layer | Choice |
|-------|--------|
| UI framework | React 18 (JSX) |
| Styling | Plain CSS (CSS custom properties) |
| Routing | React Router v7 |
| Build tool | Vite 6 |

---

## Quick start

```bash
npm install
npm run dev    # → http://localhost:5173
```

Point the app at your FastAPI backend:

**Option A — .env file**
```bash
cp .env.example .env
# edit VITE_API_BASE_URL=https://your-backend.example.com
```

**Option B — Runtime (no rebuild)**  
Click the ⚙ gear icon in the header, paste the URL, Save.

---

## Project structure

```
campus-ai/
├── public/favicon.svg
├── src/
│   ├── api/campusApi.js          # All fetch calls to the FastAPI backend
│   ├── config/agentsConfig.js    # Per-agent colors, identity fields, example prompts
│   ├── components/
│   │   ├── Header.jsx / .css
│   │   ├── AgentCard.jsx / .css
│   │   ├── ChatWindow.jsx / .css
│   │   ├── MessageBubble.jsx / .css
│   │   ├── ContextPanel.jsx / .css
│   │   └── IngestionPanel.jsx / .css
│   ├── pages/
│   │   ├── LandingPage.jsx / .css
│   │   ├── AgentPage.jsx / .css
│   │   └── IngestPage.jsx / .css
│   ├── App.jsx
│   ├── main.jsx
│   └── index.css
├── index.html
├── vite.config.js
├── package.json
└── .env.example
```

---

## Pages & routing

| Route | Page | Description |
|-------|------|-------------|
| `/` | LandingPage | Hero + 6-agent card grid |
| `/agent/:agentKey` | AgentPage | Chat + sidebar session history |
| `/ingest` | IngestPage | Document ingestion (Admin only) |

---

## Access control

**Ingest Docs** (`/ingest`) is only reachable via the **Admin agent** sidebar.  
No other agent shows a link to it. The route itself is not protected server-side —
add backend auth if hard enforcement is needed.

---

## Identity gate

**Student**, **Faculty**, and **HOD** agents show a one-time ID prompt on first visit:

| Agent | Field | Context key |
|-------|-------|-------------|
| Student | Roll Number | `roll_number` |
| Faculty | Faculty ID | `faculty_id` |
| HOD | Department ID | `department_id` |

The ID is saved in `localStorage` and sent in `context` with every chat request.

**T&P, Admin, Director** — no ID gate, go straight to chat.

---

## Backend API contract

| Method | Path | Body | Response |
|--------|------|------|----------|
| `GET` | `/agents` | — | `[{ key, display_name, description, tools[] }]` |
| `GET` | `/health` | — | `{ status, components }` |
| `POST` | `/chat` | `{ agent, message, session_id, context }` | `{ session_id, response, tools_used, intent }` |
| `POST` | `/chat/stream` | same | raw text stream (not SSE) |
| `POST` | `/ingestion/pdf` | multipart: `file`, `agent_scope` | `{ filename, chunks_created, status, … }` |
| `POST` | `/ingestion/bulk` | multipart: `files[]`, `agent_scope`, `target` | `{ total_files, total_chunks, results[] }` |

---

## Build for production

```bash
npm run build    # outputs to dist/
npm run preview  # serve dist/ locally
```

Deploy `dist/` to any static host (Vercel, Netlify, Nginx, S3, etc.).
