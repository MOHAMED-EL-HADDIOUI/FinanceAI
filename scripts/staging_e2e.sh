#!/bin/bash
set -e
cd /mnt/c/Users/asus/OneDrive/Desktop/FinanceAI/backend
set -a
. /mnt/c/Users/asus/OneDrive/Desktop/FinanceAI/.env
set +a
export DATABASE_URL=postgresql+psycopg2://hiravo_owner:CHANGE-ME-owner-password@localhost:5432/financeai_staging
export EMBEDDING_PROVIDER=nvidia LLM_PROVIDER=nvidia RERANKER_PROVIDER=none REDIS_URL=redis://localhost:6379 ENV=staging SEED_DEMO=true
export STAGING_DB_URL="$DATABASE_URL"
python3 /mnt/c/Users/asus/OneDrive/Desktop/FinanceAI/scripts/staging_walkthrough.py
