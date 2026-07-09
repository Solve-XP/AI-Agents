  # CampusAI — Multi-Agent University AI Assistant

  CampusAI is a production-style, **authentication-free proof-of-concept** backend
  demonstrating a full university platform powered by six specialized AI agents.
  There is no login, JWT, or RBAC — the caller simply picks which agent to talk
  to, and that agent's own tools, prompt, and permissions determine what it can
  do.

  Built with **FastAPI, LangGraph, LangChain, Ollama, PostgreSQL + pgvector,
  SQLAlchemy, and Pydantic.**

  ---

  ## 1. The Six Agents

  | Agent | Key | Responsibilities |
  |---|---|---|
  | Student Agent | `student` | Profile, marks, GPA, attendance, fees, timetable, assignments |
  | Faculty Agent | `faculty` | Enter marks/attendance, assignments, study materials, lesson planning |
  | HOD Agent | `hod` | Curriculum, department timetable, faculty workload, department reports/notices |
  | Training & Placement Agent | `tp` | Companies, placement drives, eligibility, interviews, placement documents |
  | Admin Agent | `admin` | Departments, students, faculty, fee structures, university notices, calendar, bulk import |
  | Director Agent | `director` | University-wide KPIs, dashboards, academic/placement/fee reports (read-only) |

  Every agent also has access to four **shared tools**: `rag_search`,
  `get_notices`, `get_academic_calendar`, and `calculator`.

  Each agent:
  - has its **own Python class** (`app/agents/*_agent.py`), inheriting `BaseAgent`
  - has its **own system prompt** (`app/agents/prompts/*_prompt.py`)
  - has its **own LangGraph workflow** (built per-instance via `app.workflow.engine.build_agent_graph`)
  - has its **own permissions**, enforced by the Permission Layer (`app/tools/permission.py`) — an agent can only execute tools it owns, plus shared tools
  - has its **own retrieval filter** — `rag_search` automatically scopes results to that agent's own ingested documents plus documents tagged `shared`

  ---

  ## 2. Architecture

  ```
  FastAPI
      ↓
  Workflow Engine        (app/workflow/engine.py — one compiled LangGraph StateGraph per agent)
      ↓
  Permission Layer        (app/tools/permission.py)
      ↓
  Tool Registry            (app/tools/permission.py — ToolRegistry)
      ↓
  Tools                    (app/tools/*_tools.py)
      ↓
  Services                 (app/services/*.py — LLM, embeddings, RAG, SQL, calculator, vector store)
      ↓
  Repositories              (app/repositories/*.py — all SQLAlchemy queries live here)
      ↓
  Database                 (PostgreSQL + pgvector)
  ```

  Each request runs through the same pipeline, defined once in
  `app/workflow/engine.py` and instantiated per agent:

  ```
  Load Agent → Detect Intent → Resolve Tool → Permission Check → Execute Tool → Generate Response
  ```

  No SQL appears in the workflow engine or tool layer — only repositories touch
  the database, and only via SQLAlchemy.

  ---

  ## 3. Project Structure

  ```
  campusai/
  ├── app/
  │   ├── main.py                  FastAPI app entrypoint
  │   ├── config.py                Centralized settings (pydantic-settings)
  │   ├── database.py              SQLAlchemy engine/session, init_db()
  │   ├── logging_config.py        Logging setup
  │   ├── models/                  SQLAlchemy ORM models
  │   │   ├── university.py        Departments, students, faculty, subjects, marks, attendance, fees, notices, calendar, timetable, assignments, study materials
  │   │   ├── placement.py         Companies, drives, eligibility, interviews, placement documents
  │   │   ├── documents.py         Document + DocumentChunk (pgvector embeddings)
  │   │   └── conversation.py      Conversation history
  │   ├── schemas/                 Pydantic request/response models
  │   ├── services/                Shared services (one instance each, used by all agents)
  │   │   ├── llm_service.py       Ollama chat (via langchain_ollama)
  │   │   ├── embedding_service.py Ollama embeddings
  │   │   ├── vector_store.py      pgvector access
  │   │   ├── rag_service.py       Retrieval orchestration
  │   │   ├── sql_service.py       Generic SQL helpers
  │   │   └── calculator_service.py Safe arithmetic + GPA/attendance calculations
  │   ├── repositories/            ALL SQLAlchemy queries live here
  │   ├── tools/                   Tool Registry + Permission Layer + per-agent tools
  │   │   ├── permission.py        ToolRegistry, PermissionLayer
  │   │   ├── shared_tools.py      rag_search, get_notices, get_academic_calendar, calculator
  │   │   ├── student_tools.py / faculty_tools.py / hod_tools.py / tp_tools.py / admin_tools.py / director_tools.py
  │   │   └── bootstrap.py         Registers every tool once at startup
  │   ├── agents/                  BaseAgent + 6 concrete agents + registry
  │   │   ├── base_agent.py        Shared contract, run() / run_stream()
  │   │   ├── nlu_utils.py         Lightweight entity extraction helpers
  │   │   ├── prompts/             One system prompt file per agent
  │   │   ├── student_agent.py / faculty_agent.py / hod_agent.py / tp_agent.py / admin_agent.py / director_agent.py
  │   │   └── registry.py          AgentRegistry — instantiates all 6 agents once
  │   ├── workflow/
  │   │   └── engine.py            LangGraph StateGraph builder + pipeline runner
  │   ├── ingestion/               Ingestion pipeline
  │   │   ├── chunker.py           Text chunking
  │   │   ├── pdf_ingestor.py      PDF → text → chunks → embeddings → pgvector
  │   │   ├── csv_ingestor.py      CSV → RAG index, or structured bulk import
  │   │   ├── excel_ingestor.py    XLSX → RAG index (per sheet)
  │   │   └── ingest_all.py        Scans data/ and ingests everything
  │   ├── api/                     FastAPI routers
  │   │   ├── routes_chat.py       POST /chat, POST /chat/stream
  │   │   ├── routes_ingestion.py  POST /ingestion/pdf, POST /ingestion/bulk
  │   │   ├── routes_agents.py     GET /agents
  │   │   └── routes_health.py     GET /health
  │   └── utils/
  │       ├── generate_demo_files.py  Generates realistic demo PDFs/CSVs into data/
  │       ├── seed_database.py        Seeds PostgreSQL with realistic relational demo data
  │       └── seed_data.py            Convenience: runs both of the above
  ├── data/                        Demo documents, organized by agent scope
  │   ├── student/  faculty/  hod/  tp/  admin/  director/  shared/
  ├── requirements.txt
  ├── .env.example
  ├── docker-compose.yml
  ├── Dockerfile
  ├── init_db.sql                  Enables pgvector extension (run once as superuser)
  └── README.md
  ```

  ---

  ## 4. Installation

  ### Option A — Docker Compose (recommended)

  ```bash
  git clone <this-repo> campusai && cd campusai
  cp .env.example .env
  docker compose up -d --build

  # Pull the Ollama models used by the app (one-time):
  docker exec campusai_ollama ollama pull llama3.1
  docker exec campusai_ollama ollama pull nomic-embed-text

  # Generate demo data files + seed the database:
  docker exec campusai_api python -m app.utils.seed_data

  # Ingest everything under data/ into pgvector:
  docker exec campusai_api python -m app.ingestion.ingest_all
  ```

  The API is now available at `http://localhost:8000` (interactive docs at
  `http://localhost:8000/docs`).

  ### Option B — Local (no Docker)

  Prerequisites: Python 3.12+, PostgreSQL 16+ with the `pgvector` extension
  available, and [Ollama](https://ollama.com) installed locally.

  ```bash
  cd campusai
  python -m venv .venv && source .venv/bin/activate
  pip install -r requirements.txt

  cp .env.example .env
  # edit .env if your Postgres/Ollama connection details differ

  # Create the database and enable pgvector (run once, as a superuser):
  createdb campusai
  psql -d campusai -f init_db.sql

  # Pull the Ollama models:
  ollama pull llama3.1
  ollama pull nomic-embed-text

  # Generate demo files + seed the database:
  python -m app.utils.seed_data

  # Ingest everything under data/ into pgvector:
  python -m app.ingestion.ingest_all

  # Run the API:
  uvicorn app.main:app --reload
  ```

  ---

  ## 5. Ingestion

  Every file under `data/<scope>/` (scope ∈ `student, faculty, hod, tp, admin,
  director, shared`) is ingested with that folder name as its `agent_scope`,
  which becomes the retrieval filter for that agent's `rag_search` tool (plus
  every agent can also see `shared`-scoped documents).

  Run the full ingestion in one command:

  ```bash
  python -m app.ingestion.ingest_all
  ```

  This:
  1. Scans every subdirectory of `data/`.
  2. For **PDFs**: extracts text per page → chunks → embeds (Ollama
    `nomic-embed-text`) → stores in `document_embeddings` (pgvector), with
    `agent`, `source`, `document`, `page`, and `chunk` metadata.
  3. For **CSV/XLSX**: renders rows into readable text → chunks → embeds →
    stores the same way, so structured reference data (fee tables, eligibility
    criteria, timetables) is also searchable via `rag_search`.

  You can also ingest ad hoc files through the API:

  ```bash
  # Single PDF
  curl -X POST http://localhost:8000/ingestion/pdf \
    -F "file=@/path/to/handbook.pdf" \
    -F "agent_scope=faculty"

  # Bulk CSV/XLSX — generic RAG indexing
  curl -X POST http://localhost:8000/ingestion/bulk \
    -F "files=@/path/to/notices.csv" \
    -F "agent_scope=shared" \
    -F "target=generic"

  # Bulk CSV — structured import directly into the students/faculty tables
  curl -X POST http://localhost:8000/ingestion/bulk \
    -F "files=@/path/to/new_students.csv" \
    -F "agent_scope=admin" \
    -F "target=students"
  ```

  ---

  ## 6. API Reference

  | Method | Path | Description |
  |---|---|---|
  | `POST` | `/chat` | Send a message to a specific agent, get a complete response |
  | `POST` | `/chat/stream` | Same as `/chat`, but streams the response as plain text chunks |
  | `POST` | `/ingestion/pdf` | Ingest a single PDF into pgvector for a given agent scope |
  | `POST` | `/ingestion/bulk` | Ingest one or more CSV/XLSX files (RAG index or structured import) |
  | `GET` | `/agents` | List all six agents, their descriptions, and available tools |
  | `GET` | `/health` | Liveness/readiness check (API, database, Ollama) |

  ### `POST /chat` example

  ```bash
  curl -X POST http://localhost:8000/chat \
    -H "Content-Type: application/json" \
    -d '{
          "agent": "student",
          "message": "Explain Unit 3 of Operating System.",
          "context": {"roll_number": "CSE2201"}
        }'
  ```

  Response:

  ```json
  {
    "agent": "student",
    "session_id": "b8e1...",
    "response": "Unit 3 covers memory management and deadlocks...",
    "tools_used": [
      {"tool_name": "rag_search", "input": {...}, "output_summary": "Returned fields: query, results, context"}
    ],
    "intent": "fallback_rag"
  }
  ```

  Because the underlying entities (student id, subject id, faculty id, etc.)
  aren't always present in free text, pass them explicitly via the optional
  `context` object (e.g. `{"student_id": 3}`, `{"faculty_id": 2, "subject_id": 1}`)
  when calling tools that require them — the same pattern a real frontend would
  use once it has that identifier from its own state.

  ---

  ## 7. Data Ownership & Flow

  | Data | Owner (writes) | Readers |
  |---|---|---|
  | Departments, students, faculty, subjects, fee structures, university notices, calendar | Admin | All |
  | Marks, attendance, assignments, study materials | Faculty | Student (own), HOD, Director |
  | Timetable, curriculum, department notices/reports | HOD | Student, Faculty, Director |
  | Companies, drives, eligibility, interviews, placement documents | Training & Placement | Student, Director |
  | University-wide analytics | — (read-only) | Director |

  Because every agent shares the same PostgreSQL database through the
  repository layer, data created by one agent is immediately visible to every
  other agent that's allowed to read it — e.g. a student created by the Admin
  Agent instantly appears in the Director Agent's KPI dashboard and can
  immediately have marks entered by the Faculty Agent.

  ---

  ## 8. Adding Authentication Later

  This POC is intentionally authentication-free. Because the FastAPI routes,
  workflow engine, tools, services, and repositories are fully decoupled, adding
  authentication later only requires:
  1. Adding an auth dependency/middleware in `app/api/*` (e.g. verifying a JWT
    and injecting `current_user`).
  2. Passing the resolved identity into the existing `context` dict already
    accepted by `/chat` and `/chat/stream` (e.g. auto-filling `student_id` or
    `faculty_id` instead of requiring the caller to supply it).

  No changes are required to agents, tools, services, repositories, or the
  workflow engine.
