# Supabase Integration Plan (LOCAL ARTIFACT — not executed remotely)
-- Proposal (review manually before applying):
-- CREATE EXTENSION IF NOT EXISTS vector;
-- CREATE TABLE public.documents (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), title text NOT NULL, category text, language text, status text DEFAULT 'active', is_demo boolean DEFAULT false, created_at timestamptz DEFAULT now());
-- CREATE TABLE public.document_chunks (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), document_id uuid REFERENCES public.documents(id) ON DELETE CASCADE, page_number int, chunk_index int, content text, embedding vector(2048), embedding_model text, language text, content_hash text);
-- CREATE INDEX document_chunks_embedding_idx ON public.document_chunks USING ivfflat (embedding vector_cosine_ops);
-- Enable RLS + per-user policies for conversations/messages.
Runtime: DATABASE_URL=postgresql://... (server-side, pooler), never service-role in frontend. MCP remains dev read-only.
