import sqlite3, shutil, datetime, pathlib, hashlib
src=pathlib.Path("financeai.db")
if src.exists():
    out=pathlib.Path(f"backup-{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}.db"); shutil.copy(src,out)
    print(out, hashlib.sha256(out.read_bytes()).hexdigest()[:16])
else: print("sqlite db not found (postgres: use pg_dump $DATABASE_URL > backup.sql)")
