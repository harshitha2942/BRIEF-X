# BRIEFREADY
**AI-Powered Requirement Intelligence & Clarification Platform**  
*International Hackathon – CodeCrafters India Round 2 | Team TRINETRA*

> **Core Design Principle:** AI proposes. Deterministic checks validate. Humans approve.

---

## 1. Overview

BRIEFREADY transforms vague, incomplete, unstructured client requests (pasted text or uploaded TXT/PDF/DOCX documents) into clear, structured, traceable, and approved project briefs.

Key capabilities:
- **Four-state classification:** `CONFIRMED`, `MISSING`, `AMBIGUOUS`, and `CONFLICTING`.
- **Evidence verification:** Every `CONFIRMED` requirement must map to verifiable source text (or a verified client clarification answer). AI assumptions are never silently labeled as confirmed client requirements.
- **Prioritized Clarification Engine:** Generates non-repetitive questions ranked by `CRITICAL`, `HIGH`, `MEDIUM`, `LOW` based on scope, cost, dependency, and delivery impact.
- **Deterministic Validation Engine:** Independent Pydantic + rule-based checks for missing fields, evidence spans, semantic duplicates, dependency integrity, confidence thresholds, and potential contradictions.
- **Transparent Completeness Score:** Deterministic weighted formula with explicit breakdown and penalty metrics.
- **Editable Project Brief & Immutable Versioning:** 13-section brief editor where every save/approval creates a new version (`v1`, `v2`, ...) without overwriting prior approved versions.
- **Document Exports:** Clean PDF (`ReportLab`) and DOCX (`python-docx`) downloads.

---

## 2. Architecture & Repository Layout

```text
├── frontend/                   # Next.js (App Router, TypeScript, Tailwind CSS, Recharts, Lucide)
│   └── src/
│       ├── app/                # Routes: /login, /signup, /dashboard, /projects/new, /projects/[id]/*, /settings
│       ├── components/         # AppShell, RequirementCard, QuestionCard, BriefEditor, ExportControls, etc.
│       ├── lib/                # Typed API client & AuthContext
│       └── types/              # TypeScript interfaces matching Pydantic schemas
├── backend/                    # Python FastAPI + Pydantic v2 + Uvicorn
│   ├── app/
│   │   ├── api/routes/         # Auth, Projects, Analysis, Requirements, Clarifications, Validation, Brief, Export, History, Health
│   │   ├── core/               # Settings, JWT/Supabase security, typed error handling
│   │   ├── db/                 # Abstract repository, Supabase PostgreSQL repo, SQLite local dev/test repo
│   │   ├── models/             # Pydantic v2 request/response & LLM structured schemas
│   │   ├── prompts/v1/         # Version-controlled prompt templates
│   │   └── services/           # Modular NLP, AI (Gemini + OpenAI adapter), Validation, Brief, and Export services
│   └── tests/                  # Pytest suite covering auth, intake, AI cases 1–3, validation, exports & history
├── supabase/migrations/        # PostgreSQL + pgvector relational schema & Row Level Security policies
├── render.yaml                 # Render web service deployment config
└── DEVELOPMENT_HISTORY.md      # Honest development log & AI tooling notes
```

---

## 3. Prerequisites & Installation

### Backend (Python 3.11+)
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate | macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

### Frontend (Node.js 20+)
```bash
cd frontend
npm install
cp .env.example .env.local
```

---

## 4. Environment Configuration

### `backend/.env`
- `GEMINI_API_KEY`: Your Google Gemini API key (required for live AI analysis).
- `GEMINI_MODEL`: Defaults to `gemini-2.5-flash`.
- `LLM_PROVIDER`: `gemini` (default) or `openai` (modular adapter).
- `STORAGE_BACKEND`: `auto` (uses `supabase` when `SUPABASE_URL` & `SUPABASE_SERVICE_ROLE_KEY` are set, otherwise `sqlite` for local development).
- `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`: Server-side Supabase credentials (never exposed to the frontend).
- `JWT_SECRET`: Secret key for signing local session tokens.
- `CORS_ORIGINS`: Comma-separated allowed frontend origins (e.g., `http://localhost:3000`).

### `frontend/.env.local`
- `NEXT_PUBLIC_API_BASE_URL`: Backend URL (e.g., `http://localhost:8000`).

---

## 5. Database Setup (Supabase PostgreSQL + pgvector + RLS)

Run the SQL migrations in order inside your Supabase SQL Editor (or `psql`):
1. `supabase/migrations/001_initial_schema.sql` — creates `users`, `projects`, `documents`, `requirements`, `questions`, `decisions`, `brief_versions`, `audit_logs`, constraints, indexes, and `pgvector` HNSW index.
2. `supabase/migrations/002_rls_policies.sql` — enables Row Level Security (`auth.uid() = user_id`) on all tables.

---

## 6. Running Locally

Start the backend API:
```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

Start the frontend UI:
```bash
cd frontend
npm run dev
```

Visit `http://localhost:3000`. Interactive OpenAPI docs are available at `http://localhost:8000/docs`.

---

## 7. API Endpoints Summary

- `GET /api/health` — Runtime health & active storage/LLM diagnostics
- `POST /api/auth/signup`, `POST /api/auth/login`, `GET /api/auth/me`
- `POST /api/projects/extract-document` — Safe TXT/PDF/DOCX preview extraction
- `POST /api/projects`, `GET /api/projects`, `GET /api/projects/{project_id}`, `DELETE /api/projects/{project_id}`
- `POST /api/projects/{project_id}/analyze`, `GET /api/projects/{project_id}/analysis`
- `GET /api/projects/{project_id}/requirements`, `PATCH /api/requirements/{requirement_id}`
- `GET /api/projects/{project_id}/questions`, `POST /api/questions/{question_id}/answer`
- `POST /api/projects/{project_id}/validate`
- `POST /api/projects/{project_id}/brief`, `GET /api/projects/{project_id}/brief`
- `GET /api/projects/{project_id}/export/pdf`, `GET /api/projects/{project_id}/export/docx`
- `GET /api/projects/{project_id}/history`

---

## 8. Testing

Run the automated backend test suite:
```bash
cd backend
pytest -v tests
```

Run the frontend production build & lint checks:
```bash
cd frontend
npm run build
npm run lint
```

---

## 9. Deployment (Vercel + Render + Supabase)

1. **Database & Auth (Supabase):** Apply `supabase/migrations/001_initial_schema.sql` and `002_rls_policies.sql`. Copy `SUPABASE_URL`, `SUPABASE_ANON_KEY`, and `SUPABASE_SERVICE_ROLE_KEY`.
2. **Backend (Render):** Connect the repository using `render.yaml` (`rootDir: backend`, health check `/api/health`). Configure `GEMINI_API_KEY`, Supabase credentials, and `CORS_ORIGINS=https://your-vercel-domain.vercel.app`.
3. **Frontend (Vercel):** Import the repository with **Root Directory** set to `frontend`, set `NEXT_PUBLIC_API_BASE_URL=https://your-render-service.onrender.com`, and deploy.
