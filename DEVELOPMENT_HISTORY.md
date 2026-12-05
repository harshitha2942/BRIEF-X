# Development History & AI Tooling Documentation

**Project:** BRIEFREADY  
**Team:** TRINETRA  
**Event:** International Hackathon – CodeCrafters India Round 2  

## Phased Build Log

1. **Phase 1 — Project Structure & Foundations**
   - Initialized FastAPI backend (`backend/`) with Pydantic v2 settings, typed error handling, and `/api/health`.
   - Scaffolded Next.js App Router frontend (`frontend/`) with TypeScript, Tailwind CSS, Lucide icons, and Recharts.
2. **Phase 2 — Database Schema, Auth & Project Management**
   - Authored Supabase PostgreSQL + `pgvector` schema (`supabase/migrations/001_initial_schema.sql`) and strict Row Level Security policies (`002_rls_policies.sql`).
   - Built repository abstraction (`DatabaseRepository`) with both `SupabaseRepository` and thread-safe `SQLiteRepository` for local development/testing.
   - Implemented signup, login, JWT/Supabase Auth verification, and per-user project ownership isolation.
3. **Phase 3 — Request Intake & Document Processing**
   - Built `TextExtractionService` supporting `.txt`, `.pdf` (`pypdf`), and `.docx` (`python-docx`) with file-type, binary header, size-limit (5 MB), and control-character sanitization checks.
   - Added `/api/projects/extract-document` for pre-submission extracted text review.
4. **Phase 4 — AI Requirement Analysis & Classification**
   - Implemented modular `LLMProvider` interface (`GeminiProvider` primary via `google-genai` structured JSON output + `OpenAIProvider` adapter).
   - Stored version-controlled prompts under `backend/app/prompts/v1/` with untrusted `<client_request_data>` wrapping.
   - Enforced strict error propagation (`503`/`502`) when AI providers fail, preserving original client requests instead of fabricating results.
5. **Phase 5 — Deterministic Validation, Evidence Checks & Clarifications**
   - Built `PreprocessingService` (spaCy + deterministic sentence-span matching) and `SemanticSimilarityService` (Sentence Transformers with TF-IDF fallback).
   - Implemented `ValidationService` checking missing fields, source-text evidence spans (downgrading unsupported `CONFIRMED` items), duplicate requirements, dependencies, confidence thresholds, potential contradictions, and a transparent deterministic Completeness Score.
6. **Phase 6 — Requirement Review & Clarifications UI**
   - Implemented `/dashboard`, `/projects/new`, `/projects/[id]`, `/projects/[id]/analysis`, `/projects/[id]/clarifications`, `/login`, `/signup`, and `/settings` with the dark navy/teal design system.
7. **Phase 7 — Editable Brief, Exports & Version History**
   - Built 13-section `BriefEditor` ensuring unresolved questions stay out of confirmed scope.
   - Implemented immutable `brief_versions` creation, `ExportService` (ReportLab PDF & `python-docx` DOCX), and `/projects/[id]/history`.
8. **Phase 8 — Testing & Deployment Preparation**
   - Executed automated backend `pytest` suite (12/12 tests passing covering auth isolation, intake, Test Cases 1–3, validation, LLM failure handling, brief versioning, and PDF/DOCX exports) and Next.js production build & lint checks.

## Honest Disclosure of AI Development Tools
- AI coding assistance (Antigravity) was used to scaffold boilerplate, author backend/frontend modules, write unit/integration tests, and draft documentation.
- All business logic invariants (evidence verification, deterministic completeness scoring, non-overwriting brief versions, cross-user isolation, and API error handling) were verified through automated tests and production builds.
- Note on offline test execution: Automated backend `pytest` tests use a deterministic `LLMProvider` test double (`DeterministicCaseLLM`) so CI/local verification runs reliably without incurring live Gemini API calls; live Gemini execution requires configuring `GEMINI_API_KEY` in `backend/.env`.
