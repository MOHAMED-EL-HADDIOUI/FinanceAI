export PGPASSWORD=CHANGE-ME-owner-password
docker exec hiravo-postgres psql -U hiravo_owner -d postgres -c "CREATE DATABASE financeai_chain_check" 2>/dev/null || echo exists
cd /mnt/c/Users/asus/OneDrive/Desktop/FinanceAI/backend
DATABASE_URL=postgresql+psycopg2://hiravo_owner:CHANGE-ME-owner-password@localhost:5432/financeai_chain_check EMBEDDING_PROVIDER=hash LLM_PROVIDER=none python3 /mnt/c/Users/asus/OneDrive/Desktop/FinanceAI/scripts/staging_bootstrap.py
for f in 001_initial.sql 002_auth_ingestion_pgvector.sql 003_temporal_typed.sql 004_fix_embedding_columns.sql 005_session_jti.sql 006_unaccent_fts.sql; do
  echo "applying $f"
  docker exec -i hiravo-postgres psql -U hiravo_owner -d financeai_chain_check -v ON_ERROR_STOP=1 < /mnt/c/Users/asus/OneDrive/Desktop/FinanceAI/backend/migrations/versions/$f
done
docker exec hiravo-postgres psql -U hiravo_owner -d financeai_chain_check -At -c "SELECT count(*) FROM pg_tables WHERE schemaname='public'"
docker exec hiravo-postgres psql -U hiravo_owner -d financeai_chain_check -At -c "SELECT extname FROM pg_extension WHERE extname IN ('vector','unaccent')"
echo chain-ok
