-- FinanceAI Postgres/Supabase initial schema (review before applying remotely)
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS users (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), email text UNIQUE NOT NULL, password_hash text NOT NULL, role text DEFAULT 'USER', created_at timestamptz DEFAULT now());
CREATE TABLE IF NOT EXISTS documents (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), title text NOT NULL, category text, language text, status text DEFAULT 'active', processing_status text DEFAULT 'indexed', checksum text, source_url text, reference_number text, publication_date text, is_demo boolean DEFAULT false, content text, created_at timestamptz DEFAULT now());
CREATE TABLE IF NOT EXISTS document_chunks (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), document_id uuid REFERENCES documents(id) ON DELETE CASCADE, page_number int DEFAULT 1, chunk_index int DEFAULT 0, section_title text, content text, embedding_model text, embedding_dim int, language text, content_hash text);
-- NOTE: add vector column after choosing active model dim (e.g. 2048 NVIDIA): ALTER TABLE document_chunks ADD COLUMN embedding vector(2048);
CREATE TABLE IF NOT EXISTS conversations (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), user_id uuid REFERENCES users(id), title text, created_at timestamptz DEFAULT now());
CREATE TABLE IF NOT EXISTS messages (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), conversation_id uuid REFERENCES conversations(id) ON DELETE CASCADE, role text, content text, language text, confidence double precision, abstained boolean, citations text, created_at timestamptz DEFAULT now());
CREATE TABLE IF NOT EXISTS audit_logs (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), user_id text, action text, detail text, created_at timestamptz DEFAULT now());
CREATE INDEX IF NOT EXISTS idx_chunks_document ON document_chunks(document_id);
