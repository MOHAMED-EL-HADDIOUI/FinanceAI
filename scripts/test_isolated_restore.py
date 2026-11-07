"""Isolated restore test: requires RESTORE_TEST_MODE=true + RESTORE_TEST_DATABASE_URL (disposable, != app DB)."""
import os,sys,hashlib,pathlib
assert os.environ.get("RESTORE_TEST_MODE")=="true", "RESTORE_TEST_MODE=true required"
dest=os.environ.get("RESTORE_TEST_DATABASE_URL",""); assert dest and dest!=os.environ.get("DATABASE_URL",""), "destination must be disposable and different"
if "--dry-run" in sys.argv: print("dry-run ok, destination isolated"); sys.exit(0)
# sqlite copy restore for demo; postgres: pg_restore handled via pg_dump/pg_restore externally
src=pathlib.Path("financeai.db")
if src.exists():
    data=src.read_bytes(); pathlib.Path("restored_test.db").write_bytes(data)
    print({"restored":True,"checksum":hashlib.sha256(data).hexdigest()[:16],"dest":"sqlite isolated file"})
else: print({"restored":False,"reason":"no sqlite source; use pg_dump/pg_restore for postgres"})
