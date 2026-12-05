-- BRIEFREADY Migration 003: Project Scope Generator & Professional Proposal Generator
-- Safe, additive migration with strict per-user RLS policies

CREATE TABLE IF NOT EXISTS public.project_scopes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    version_number INTEGER NOT NULL CHECK (version_number >= 1),
    approval_status TEXT NOT NULL DEFAULT 'DRAFT' CHECK (
        approval_status IN ('DRAFT', 'APPROVED')
    ),
    content JSONB NOT NULL,
    decision_note TEXT,
    approved_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (project_id, version_number)
);

CREATE TABLE IF NOT EXISTS public.project_proposals (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    scope_version_id UUID REFERENCES public.project_scopes(id) ON DELETE SET NULL,
    version_number INTEGER NOT NULL CHECK (version_number >= 1),
    approval_status TEXT NOT NULL DEFAULT 'DRAFT' CHECK (
        approval_status IN ('DRAFT', 'APPROVED')
    ),
    content JSONB NOT NULL,
    decision_note TEXT,
    approved_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (project_id, version_number)
);

CREATE INDEX IF NOT EXISTS idx_project_scopes_project_id
    ON public.project_scopes(project_id, version_number DESC);
CREATE INDEX IF NOT EXISTS idx_project_scopes_user_id
    ON public.project_scopes(user_id);

CREATE INDEX IF NOT EXISTS idx_project_proposals_project_id
    ON public.project_proposals(project_id, version_number DESC);
CREATE INDEX IF NOT EXISTS idx_project_proposals_user_id
    ON public.project_proposals(user_id);

ALTER TABLE public.project_scopes ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.project_proposals ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "project_scopes_all_own" ON public.project_scopes;
CREATE POLICY "project_scopes_all_own" ON public.project_scopes
    FOR ALL USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "project_proposals_all_own" ON public.project_proposals;
CREATE POLICY "project_proposals_all_own" ON public.project_proposals
    FOR ALL USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);
