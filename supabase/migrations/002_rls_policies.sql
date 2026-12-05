-- BRIEFREADY Row Level Security Policies
-- Migration 002: Enable RLS and enforce strict per-user ownership isolation (idempotent)

ALTER TABLE public.users ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.projects ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.requirements ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.questions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.decisions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.brief_versions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.audit_logs ENABLE ROW LEVEL SECURITY;

-- Users: users can read, insert, and update only their own profile
DROP POLICY IF EXISTS "users_select_own" ON public.users;
CREATE POLICY "users_select_own" ON public.users
    FOR SELECT USING (auth.uid() = id);

DROP POLICY IF EXISTS "users_insert_own" ON public.users;
CREATE POLICY "users_insert_own" ON public.users
    FOR INSERT WITH CHECK (auth.uid() = id);

DROP POLICY IF EXISTS "users_update_own" ON public.users;
CREATE POLICY "users_update_own" ON public.users
    FOR UPDATE USING (auth.uid() = id);

-- Projects: strict ownership isolation
DROP POLICY IF EXISTS "projects_all_own" ON public.projects;
CREATE POLICY "projects_all_own" ON public.projects
    FOR ALL USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

-- Documents: strict ownership isolation
DROP POLICY IF EXISTS "documents_all_own" ON public.documents;
CREATE POLICY "documents_all_own" ON public.documents
    FOR ALL USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

-- Requirements: strict ownership isolation
DROP POLICY IF EXISTS "requirements_all_own" ON public.requirements;
CREATE POLICY "requirements_all_own" ON public.requirements
    FOR ALL USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

-- Questions: strict ownership isolation
DROP POLICY IF EXISTS "questions_all_own" ON public.questions;
CREATE POLICY "questions_all_own" ON public.questions
    FOR ALL USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

-- Decisions: strict ownership isolation
DROP POLICY IF EXISTS "decisions_all_own" ON public.decisions;
CREATE POLICY "decisions_all_own" ON public.decisions
    FOR ALL USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

-- Brief Versions: strict ownership isolation
DROP POLICY IF EXISTS "brief_versions_all_own" ON public.brief_versions;
CREATE POLICY "brief_versions_all_own" ON public.brief_versions
    FOR ALL USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

-- Audit Logs: strict ownership isolation
DROP POLICY IF EXISTS "audit_logs_all_own" ON public.audit_logs;
CREATE POLICY "audit_logs_all_own" ON public.audit_logs
    FOR ALL USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);
