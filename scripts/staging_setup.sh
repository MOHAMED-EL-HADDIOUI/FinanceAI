#!/bin/bash
set -e
export PGPASSWORD=CHANGE-ME-owner-password
docker exec hiravo-postgres psql -U hiravo_owner -d postgres -c "CREATE DATABASE financeai_staging" 2>/dev/null || echo "db exists"
for f in 001_initial.sql 002_auth_ingestion_pgvector.sql 003_temporal_typed.sql 004_fix_embedding_columns.sql; do
  echo "applying $f"
  docker exec -i hiravo-postgres psql -U hiravo_owner -d financeai_staging -v ON_ERROR_STOP=1 < /mnt/c/Users/asus/OneDrive/Desktop/FinanceAI/backend/migrations/versions/$f
done
echo "staging db ready"
