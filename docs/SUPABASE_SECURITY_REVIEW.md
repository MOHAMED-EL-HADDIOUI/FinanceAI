# Supabase Security Review (actual advisors)
WARN: public.rls_auto_enable() SECURITY DEFINER executable by anon/authenticated (default Supabase helper — revoke/INVOKER if not needed). No FinanceAI tables yet, so no RLS gaps of ours. When creating tables: enable RLS, policies per user_id, no SECURITY DEFINER exposure, backend RBAC still enforced.
