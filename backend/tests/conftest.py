"""Test configuration: creates a clean temporary SQLite database per test session."""
import os
import sys
import tempfile
import pytest

# Ensure backend directory is in sys.path
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

_temp_dir = tempfile.mkdtemp(prefix="test_fai_")
_temp_db_path = os.path.join(_temp_dir, "test_session.db")

os.environ["DATABASE_URL"] = f"sqlite:///{_temp_db_path}"
os.environ["EMBEDDING_PROVIDER"] = "hash"
os.environ["LLM_PROVIDER"] = "none"

@pytest.fixture(autouse=True)
def reset_rate_limiter_per_test():
    from app.core.ratelimit import reset as rl_reset

    rl_reset()
    yield
    rl_reset()


@pytest.fixture(scope="session", autouse=True)
def clean_test_session():
    yield
    import gc
    gc.collect()
    try:
        if os.path.exists(_temp_db_path):
            os.remove(_temp_db_path)
        if os.path.exists(_temp_dir):
            os.rmdir(_temp_dir)
    except Exception:
        pass
