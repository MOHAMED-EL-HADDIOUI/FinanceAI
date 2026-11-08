.PHONY: install dev migrate test lint typecheck seed worker docker-up docker-down docker-build prod-validate demo-check demo-start demo-seed demo-test demo-stop

install:
	pip install -r backend/requirements.txt
	cd frontend && npm install

dev:
	uvicorn app.main:app --app-dir backend --port 8000
	bash -c "cd frontend && NEXT_PUBLIC_API_URL=http://localhost:8000 npm run dev -- -p 3001"

migrate:
	psql "$$DATABASE_URL" -f backend/migrations/versions/001_initial.sql
	psql "$$DATABASE_URL" -f backend/migrations/versions/002_auth_ingestion_pgvector.sql

test:
	python -m pytest backend/tests -q

lint:
	ruff check backend/app

typecheck:
	mypy backend/app --ignore-missing-imports

seed:
	SEED_DEMO=true uvicorn app.main:app --app-dir backend --port 8000

worker:
	python -m app.activity.outbox_worker

docker-build:
	docker compose build

docker-up:
	docker compose up -d

docker-down:
	docker compose down

prod-validate:
	ENV=production SECRET_KEY=$${SECRET_KEY:-short} EMBEDDING_PROVIDER=hash LLM_PROVIDER=none python -c "from app.core.config import validate_production; print(validate_production())"

demo-check:
	python backend/app/diagnostics.py

demo-start:
	uvicorn app.main:app --app-dir backend --port 8000

demo-seed:
	python -c "from backend.app.main import app; print('app ready, seed runs on lifespan (SEED_DEMO=true)')"

demo-test:
	python -m pytest backend/tests -q

demo-stop:
	docker compose down
	taskkill /F /IM uvicorn.exe 2>/dev/null || true
