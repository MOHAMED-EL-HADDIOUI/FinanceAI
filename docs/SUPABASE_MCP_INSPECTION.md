# Supabase MCP Inspection (ACTUAL, 2026-11-06)
Connected: opencode mcp list ✓ supabase connected (after user OAuth). Via MCP tools/list: 13 read-only tools (search_docs, list_tables, list_extensions, list_migrations, execute_sql, query_logs, get_advisors, get_project_url, get_publishable_keys, generate_typescript_types, list_edge_functions, get_edge_function, list_branches).
Inspected (read-only, no mutations):
- list_tables public: [] (empty — no FinanceAI tables yet)
- list_migrations: []
- get_project_url: https://mpddbpmiwzwzahwcjnpd.supabase.co
- pg_available_extensions vector: available, installed_version null (not installed)
- pg_extension: plpgsql, pg_stat_statements, uuid-ossp, pgcrypto, supabase_vault (no vector)
- get_advisors security: WARN anon/authenticated SECURITY DEFINER executable on public.rls_auto_enable() (default Supabase function, not FinanceAI)
- list_tables all schemas: only auth/storage defaults, 0 rows user data
Conclusion: Supabase project is empty/fresh; pgvector can be enabled via migration (local artifact in SUPABASE_INTEGRATION_PLAN.md, not executed remotely). FinanceAI schema not yet created remotely.
