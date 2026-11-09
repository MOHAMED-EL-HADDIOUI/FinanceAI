import os, sys, pathlib, re

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

SECRET_PATTERNS = [
    re.compile(r"nvapi-[A-Za-z0-9_-]{30,}"),
    re.compile(r"sb_secret_[A-Za-z0-9_-]{20,}"),
    re.compile(r"sb_publishable_[A-Za-z0-9_-]{20,}"),
]

def test_config_validation():
    from app.core.config import settings, validate_production
    orig_env = settings.ENV
    orig_cors = settings.CORS_ORIGINS
    try:
        settings.ENV = "production"
        settings.CORS_ORIGINS = "http://insecure.site,https://secure.site,*"
        issues = validate_production()
        assert any("Insecure HTTP origin" in i for i in issues)
        assert any("Wildcard CORS" in i for i in issues)
    finally:
        settings.ENV = orig_env
        settings.CORS_ORIGINS = orig_cors

def test_no_secrets_in_repo():
    root = pathlib.Path(__file__).resolve().parents[2]
    bad = []
    ignored_dirs = {".git", "node_modules", ".next", "__pycache__", ".pytest_cache", ".mypy_cache"}
    for f in root.rglob("*"):
        if not f.is_file():
            continue
        if any(part in ignored_dirs for part in f.parts):
            continue
        if f.suffix not in (".py", ".md", ".json", ".yaml", ".yml", ".tsx", ".ts", ".example", ".txt"):
            continue
        if f.name.startswith(".env") and f.name != ".env.example":
            continue
        if f.name == "test_prod.py":
            continue
        t = f.read_text(errors="ignore")
        for pat in SECRET_PATTERNS:
            if pat.search(t):
                bad.append(str(f))
                break
    assert bad == [], f"Found potential secrets in files: {bad}"
def test_env_example_placeholders():
    ex=(pathlib.Path(__file__).resolve().parents[2]/".env.example").read_text()
    assert "nvapi-" not in ex and "sb_secret_" not in ex
def test_gitignore():
    gi=(pathlib.Path(__file__).resolve().parents[2]/".gitignore").read_text(); assert ".env" in gi

def test_gitignore_env_variants():
    """Ensure .env.* variants (like .env.local) are also ignored."""
    gi = (pathlib.Path(__file__).resolve().parents[2] / ".gitignore").read_text()
    assert ".env.*" in gi, ".gitignore must cover .env.* variants"
    assert "!.env.example" in gi, ".env.example must be explicitly un-ignored"

def test_no_hardcoded_passwords_in_frontend():
    root = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "src"
    leaks = []
    for f in root.rglob("*.tsx"):
        text = f.read_text(encoding="utf-8", errors="ignore")
        for bad in ["Admin123!", "Reviewer123!", "User123!", "Manager123!"]:
            if bad in text:
                leaks.append(f"{f.name}: contains {bad}")
    assert leaks == [], f"Found hardcoded credentials in frontend: {leaks}"

def test_seed_disabled_in_production(monkeypatch):
    from unittest.mock import MagicMock
    from app.core.config import settings
    from app.main import seed
    monkeypatch.setattr(settings, "ENV", "production")
    mock_db = MagicMock()
    seed(mock_db)
    mock_db.query.assert_not_called()
    mock_db.add.assert_not_called()

