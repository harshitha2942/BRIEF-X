-- BRIEFREADY Round 3 Migration 004
-- Additive, idempotent schema upgrade for:
--   1. Multilingual Intelligence (detected language, confidence, original text, English interpretation)
--   2. Secure Client Collaboration Portal (hashed tokens, client responses, client approvals)
--   3. Requirement Version Snapshots, Reviewer Comments & Change Impact Analysis
--   4. Email & WhatsApp Communication Logs & Notification Preferences

-- ============================================================
-- 1. Additive Multilingual Columns on Existing Tables
-- ============================================================
ALTER TABLE public.projects
    ADD COLUMN IF NOT EXISTS detected_language TEXT NOT NULL DEFAULT 'en',
    ADD COLUMN IF NOT EXISTS language_confidence DOUBLE PRECISION NOT NULL DEFAULT 1.0,
    ADD COLUMN IF NOT EXISTS preferred_client_language TEXT NOT NULL DEFAULT 'en',
    ADD COLUMN IF NOT EXISTS language_metadata JSONB NOT NULL DEFAULT '{}'::jsonb;

ALTER TABLE public.requirements
    ADD COLUMN IF NOT EXISTS original_text TEXT,
    ADD COLUMN IF NOT EXISTS original_language TEXT NOT NULL DEFAULT 'en',
    ADD COLUMN IF NOT EXISTS language_confidence DOUBLE PRECISION NOT NULL DEFAULT 1.0,
    ADD COLUMN IF NOT EXISTS english_interpretation TEXT;

ALTER TABLE public.questions
    ADD COLUMN IF NOT EXISTS preferred_language TEXT NOT NULL DEFAULT 'en',
    ADD COLUMN IF NOT EXISTS question_text_en TEXT;

-- ============================================================
-- 2. Secure Client Collaboration Tables
-- ============================================================
CREATE TABLE IF NOT EXISTS public.client_share_links (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    token_hash TEXT NOT NULL UNIQUE,
    token_prefix TEXT NOT NULL DEFAULT '',
    client_name TEXT NOT NULL DEFAULT '',
    client_email TEXT,
    client_phone TEXT,
    preferred_language TEXT NOT NULL DEFAULT 'en',
    expires_at TIMESTAMPTZ NOT NULL,
    revoked_at TIMESTAMPTZ,
    last_accessed_at TIMESTAMPTZ,
    access_count INTEGER NOT NULL DEFAULT 0 CHECK (access_count >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.client_responses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    share_link_id UUID REFERENCES public.client_share_links(id) ON DELETE SET NULL,
    user_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    question_id UUID REFERENCES public.questions(id) ON DELETE SET NULL,
    requirement_id UUID REFERENCES public.requirements(id) ON DELETE SET NULL,
    client_name TEXT NOT NULL DEFAULT '',
    response_text TEXT NOT NULL,
    response_language TEXT NOT NULL DEFAULT 'en',
    additional_notes TEXT,
    revalidation_summary JSONB NOT NULL DEFAULT '{}'::jsonb,
    review_status TEXT NOT NULL DEFAULT 'PENDING_OWNER_REVIEW' CHECK (
        review_status IN ('PENDING_OWNER_REVIEW', 'ACCEPTED', 'REJECTED')
    ),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.client_approvals (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    share_link_id UUID REFERENCES public.client_share_links(id) ON DELETE SET NULL,
    user_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    artifact_type TEXT NOT NULL CHECK (artifact_type IN ('SCOPE', 'PROPOSAL')),
    artifact_version_id UUID,
    version_number INTEGER CHECK (version_number IS NULL OR version_number >= 1),
    decision TEXT NOT NULL CHECK (decision IN ('APPROVED', 'REJECTED')),
    client_name TEXT NOT NULL DEFAULT '',
    comment TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================
-- 3. Version Snapshots, Reviewer Comments & Impact Analysis
-- ============================================================
CREATE TABLE IF NOT EXISTS public.requirement_versions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    version_number INTEGER NOT NULL CHECK (version_number >= 1),
    trigger_event TEXT NOT NULL DEFAULT 'ANALYSIS',
    requirements_snapshot JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (project_id, version_number)
);

CREATE TABLE IF NOT EXISTS public.reviewer_comments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    requirement_id UUID REFERENCES public.requirements(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    author_name TEXT NOT NULL DEFAULT '',
    comment_text TEXT NOT NULL,
    source_quote TEXT,
    status TEXT NOT NULL DEFAULT 'OPEN' CHECK (status IN ('OPEN', 'RESOLVED')),
    resolved_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.change_impact_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    from_version INTEGER,
    to_version INTEGER,
    baseline_request_text TEXT NOT NULL,
    updated_request_text TEXT NOT NULL,
    summary JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================
-- 4. Notification Preferences & Communication Logs
-- ============================================================
CREATE TABLE IF NOT EXISTS public.notification_preferences (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    client_email TEXT,
    client_whatsapp TEXT,
    email_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    whatsapp_enabled BOOLEAN NOT NULL DEFAULT FALSE,
    whatsapp_consent BOOLEAN NOT NULL DEFAULT FALSE,
    reminder_hours INTEGER NOT NULL DEFAULT 24 CHECK (reminder_hours >= 1 AND reminder_hours <= 720),
    last_reminded_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (project_id)
);

CREATE TABLE IF NOT EXISTS public.communication_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    channel TEXT NOT NULL CHECK (channel IN ('EMAIL', 'WHATSAPP')),
    event_type TEXT NOT NULL,
    recipient TEXT NOT NULL DEFAULT '',
    subject TEXT,
    message_body TEXT NOT NULL,
    portal_url TEXT,
    status TEXT NOT NULL CHECK (status IN ('SENT', 'FAILED', 'SKIPPED', 'NOT_CONFIGURED')),
    provider_message_id TEXT,
    dedup_key TEXT,
    retry_count INTEGER NOT NULL DEFAULT 0 CHECK (retry_count >= 0),
    error_message TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================
-- 5. Indexes & Row Level Security
-- ============================================================
CREATE INDEX IF NOT EXISTS idx_client_share_links_project_id ON public.client_share_links(project_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_client_share_links_token_hash ON public.client_share_links(token_hash);
CREATE INDEX IF NOT EXISTS idx_client_responses_project_id ON public.client_responses(project_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_client_approvals_project_id ON public.client_approvals(project_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_requirement_versions_project_id ON public.requirement_versions(project_id, version_number DESC);
CREATE INDEX IF NOT EXISTS idx_reviewer_comments_project_id ON public.reviewer_comments(project_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_reviewer_comments_req_id ON public.reviewer_comments(requirement_id);
CREATE INDEX IF NOT EXISTS idx_change_impact_project_id ON public.change_impact_records(project_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_comm_logs_project_id ON public.communication_logs(project_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_comm_logs_dedup_key ON public.communication_logs(project_id, dedup_key);

ALTER TABLE public.client_share_links ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.client_responses ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.client_approvals ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.requirement_versions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.reviewer_comments ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.change_impact_records ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.notification_preferences ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.communication_logs ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "client_share_links_all_own" ON public.client_share_links;
CREATE POLICY "client_share_links_all_own" ON public.client_share_links
    FOR ALL USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "client_responses_all_own" ON public.client_responses;
CREATE POLICY "client_responses_all_own" ON public.client_responses
    FOR ALL USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "client_approvals_all_own" ON public.client_approvals;
CREATE POLICY "client_approvals_all_own" ON public.client_approvals
    FOR ALL USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "requirement_versions_all_own" ON public.requirement_versions;
CREATE POLICY "requirement_versions_all_own" ON public.requirement_versions
    FOR ALL USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "reviewer_comments_all_own" ON public.reviewer_comments;
CREATE POLICY "reviewer_comments_all_own" ON public.reviewer_comments
    FOR ALL USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "change_impact_records_all_own" ON public.change_impact_records;
CREATE POLICY "change_impact_records_all_own" ON public.change_impact_records
    FOR ALL USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "notification_preferences_all_own" ON public.notification_preferences;
CREATE POLICY "notification_preferences_all_own" ON public.notification_preferences
    FOR ALL USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "communication_logs_all_own" ON public.communication_logs;
CREATE POLICY "communication_logs_all_own" ON public.communication_logs
    FOR ALL USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);
