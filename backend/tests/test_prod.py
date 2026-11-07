import os,sys,pathlib
sys.path.insert(0,os.path.join(os.path.dirname(__file__),".."))
def test_config_validation():
    from app.core.config import validate_production
    assert isinstance(validate_production(),list)
def test_no_secrets_in_repo():
    root=pathlib.Path(__file__).resolve().parents[2]
    bad=[]
    for f in root.rglob("*"):
        if f.is_file() and f.suffix in (".py",".md",".json",".yaml",".tsx",".example",".txt") and ".git" not in str(f) and "__pycache__" not in str(f):
            if f.name==".env": continue
            t=f.read_text(errors="ignore")
            if "test_prod.py" in str(f): continue
            if "nvapi-G" in t or "sb_secret_l" in t or "sb_publishable_5" in t: bad.append(str(f))
    assert bad==[]
def test_env_example_placeholders():
    ex=(pathlib.Path(__file__).resolve().parents[2]/".env.example").read_text()
    assert "nvapi-" not in ex and "sb_secret_" not in ex
def test_gitignore():
    gi=(pathlib.Path(__file__).resolve().parents[2]/".gitignore").read_text(); assert ".env" in gi
