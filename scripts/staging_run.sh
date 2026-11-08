#!/bin/bash
set -e
cd /mnt/c/Users/asus/OneDrive/Desktop/FinanceAI/backend
DATABASE_URL=postgresql+psycopg2://hiravo_owner:CHANGE-ME-owner-password@localhost:5432/financeai_staging EMBEDDING_PROVIDER=hash LLM_PROVIDER=none python3 /mnt/c/Users/asus/OneDrive/Desktop/FinanceAI/scripts/staging_bootstrap.py
for f in 002_auth_ingestion_pgvector.sql 003_temporal_typed.sql 004_fix_embedding_columns.sql; do
  echo "applying $f"
  docker exec -i -e PGPASSWORD=CHANGE-ME-owner-password hiravo-postgres psql -U hiravo_owner -d financeai_staging -v ON_ERROR_STOP=1 < /mnt/c/Users/asus/OneDrive/Desktop/FinanceAI/backend/migrations/versions/$f
done
echo "staging migrations ok"
