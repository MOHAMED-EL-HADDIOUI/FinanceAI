.PHONY: demo-check demo-start demo-seed demo-test demo-stop
demo-check:
	python backend/app/diagnostics.py 2>/dev/null || python -m app.diagnostics
demo-start:
	uvicorn app.main:app --app-dir backend --port 8000
demo-seed:
	python -c "from fastapi.testclient import TestClient; from backend.app.main import app; c=TestClient(app); c.__enter__()"
demo-test:
	python -m pytest backend/tests -q
demo-stop:
	@echo "Tasks started with demo-start are run in foreground; Ctrl+C stops them."
