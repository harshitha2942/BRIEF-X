-- BRIEFREADY Initial Database Schema for Supabase PostgreSQL + pgvector
-- Migration 001: Extensions, Relational Tables, Constraints, and Indexes

CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "vector";

-- 1. Users profile table (linked to Supabase Auth users when using Supabase Auth)
CREATE TABLE IF NOT EXISTS public.users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email TEXT NOT NULL UNIQUE,
    full_name TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. Projects table
CREATE TABLE IF NOT EXISTS public.projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    title TEXT NOT NULL CHECK (char_length(trim(title)) >= 2),
    raw_request TEXT NOT NULL CHECK (char_length(trim(raw_request)) >= 10),
    normalized_request TEXT,
    status TEXT NOT NULL DEFAULT 'DRAFT' CHECK (
        status IN (
            'DRAFT',
            'ANALYZED',
            'NEEDS_CLARIFICATION',
            'VALIDATED',
            'BRIEF_APPROVED',
            'ANALYSIS_FAILED'
        )
    ),
    completeness_score DOUBLE PRECISION NOT NULL DEFAULT 0.0 CHECK (
        completeness_score >= 0.0 AND completeness_score <= 100.0
    ),
    completeness_breakdown JSONB NOT NULL DEFAULT '{}'::jsonb,
    last_error TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. Documents table (uploaded TXT, PDF, DOCX metadata + extracted text)
CREATE TABLE IF NOT EXISTS public.documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    filename TEXT NOT NULL,
    file_type TEXT NOT NULL CHECK (file_type IN ('txt', 'pdf', 'docx')),
    file_size_bytes INTEGER NOT NULL CHECK (file_size_bytes > 0 AND file_size_bytes <= 5242880),
    extracted_text TEXT NOT NULL,
    embedding vector(384),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. Requirements table (with pgvector embedding for semantic retrieval & duplicate checks)
CREATE TABLE IF NOT EXISTS public.requirements (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    code TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    category TEXT NOT NULL CHECK (
        category IN (
            'FUNCTIONAL',
            'NON_FUNCTIONAL',
            'ENTITY',
            'CONSTRAINT',
            'DELIVERABLE',
            'USER_ROLE',
            'DEPENDENCY',
            'DEADLINE',
            'ACCEPTANCE_CRITERIA'
        )
    ),
    status TEXT NOT NULL CHECK (
        status IN ('CONFIRMED', 'MISSING', 'AMBIGUOUS', 'CONFLICTING')
    ),
    human_review_status TEXT NOT NULL DEFAULT 'PENDING' CHECK (
        human_review_status IN ('PENDING', 'APPROVED', 'REJECTED', 'NEEDS_REVIEW')
    ),
    confidence_score DOUBLE PRECISION NOT NULL CHECK (
        confidence_score >= 0.0 AND confidence_score <= 1.0
    ),
    source_evidence TEXT,
    source_span JSONB,
    classification_reason TEXT NOT NULL,
    suggested_clarification TEXT,
    is_inferred BOOLEAN NOT NULL DEFAULT FALSE,
    needs_human_review BOOLEAN NOT NULL DEFAULT FALSE,
    validation_flags JSONB NOT NULL DEFAULT '[]'::jsonb,
    depends_on JSONB NOT NULL DEFAULT '[]'::jsonb,
    conflict_with JSONB NOT NULL DEFAULT '[]'::jsonb,
    embedding vector(384),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (project_id, code)
);

-- 5. Clarification Questions table
CREATE TABLE IF NOT EXISTS public.questions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    requirement_id UUID REFERENCES public.requirements(id) ON DELETE SET NULL,
    related_requirement_code TEXT,
    question_text TEXT NOT NULL,
    priority TEXT NOT NULL CHECK (priority IN ('CRITICAL', 'HIGH', 'MEDIUM', 'LOW')),
    impact_dimensions JSONB NOT NULL DEFAULT '[]'::jsonb,
    explanation TEXT NOT NULL,
    suggested_options JSONB NOT NULL DEFAULT '[]'::jsonb,
    user_answer TEXT,
    status TEXT NOT NULL DEFAULT 'OPEN' CHECK (
        status IN ('OPEN', 'ANSWERED', 'SKIPPED', 'RESOLVED')
    ),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 6. Decisions table (tracks human review approvals, edits, overrides)
CREATE TABLE IF NOT EXISTS public.decisions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    requirement_id UUID REFERENCES public.requirements(id) ON DELETE SET NULL,
    user_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    action TEXT NOT NULL,
    previous_value TEXT,
    new_value TEXT,
    note TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 7. Brief Versions table (immutable versioned snapshots; approvals never overwrite prior versions)
CREATE TABLE IF NOT EXISTS public.brief_versions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    version_number INTEGER NOT NULL CHECK (version_number >= 1),
    approval_status TEXT NOT NULL DEFAULT 'DRAFT' CHECK (
        approval_status IN ('DRAFT', 'PENDING_APPROVAL', 'APPROVED')
    ),
    content JSONB NOT NULL,
    created_by UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    decision_note TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (project_id, version_number)
);

-- 8. Audit Logs table
CREATE TABLE IF NOT EXISTS public.audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID REFERENCES public.projects(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    event_type TEXT NOT NULL,
    summary TEXT NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Indexes for query performance and semantic retrieval
CREATE INDEX IF NOT EXISTS idx_projects_user_id ON public.projects(user_id);
CREATE INDEX IF NOT EXISTS idx_projects_status ON public.projects(status);
CREATE INDEX IF NOT EXISTS idx_documents_project_id ON public.documents(project_id);
CREATE INDEX IF NOT EXISTS idx_requirements_project_id ON public.requirements(project_id);
CREATE INDEX IF NOT EXISTS idx_requirements_status ON public.requirements(status);
CREATE INDEX IF NOT EXISTS idx_questions_project_id ON public.questions(project_id);
CREATE INDEX IF NOT EXISTS idx_questions_status ON public.questions(status);
CREATE INDEX IF NOT EXISTS idx_decisions_project_id ON public.decisions(project_id);
CREATE INDEX IF NOT EXISTS idx_brief_versions_project_id ON public.brief_versions(project_id, version_number DESC);
CREATE INDEX IF NOT EXISTS idx_audit_logs_project_id ON public.audit_logs(project_id, created_at DESC);

-- pgvector IVFFlat / HNSW index for semantic similarity search on requirements
CREATE INDEX IF NOT EXISTS idx_requirements_embedding ON public.requirements
    USING hnsw (embedding vector_cosine_ops);
