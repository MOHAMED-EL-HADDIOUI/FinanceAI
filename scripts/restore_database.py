import shutil,sys,pathlib
src=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else None
assert src and src.exists(), "backup file required"
shutil.copy(src,"financeai.db"); print("restored",src,"— verify with python -m app.audit.verify equivalent (activity_service.verify_chain)")
