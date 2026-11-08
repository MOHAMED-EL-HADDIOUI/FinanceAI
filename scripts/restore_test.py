import subprocess

def run(cmd, input_data=None):
    p = subprocess.run(["wsl", "bash", "-lc", cmd], input=input_data, capture_output=True, text=True, timeout=180)
    return p.returncode, p.stdout[-200:] + p.stderr[-500:]

print(run("docker exec -e PGPASSWORD=CHANGE-ME-owner-password hiravo-postgres psql -U hiravo_owner -d postgres -c \"CREATE DATABASE financeai_restore_test\""))
dump = subprocess.run(["wsl", "bash", "-lc", "docker exec -e PGPASSWORD=CHANGE-ME-owner-password hiravo-postgres pg_dump -U hiravo_owner -d financeai_staging -t document_chunks -t documents --no-owner"], capture_output=True, timeout=180)
print("dump bytes:", len(dump.stdout))
restore = subprocess.run(["wsl", "bash", "-lc", "docker exec -i -e PGPASSWORD=CHANGE-ME-owner-password hiravo-postgres psql -U hiravo_owner -d financeai_restore_test"], input=dump.stdout, capture_output=True, timeout=180)
print("restore rc:", restore.returncode, restore.stderr[-300:])
print(run("docker exec -e PGPASSWORD=CHANGE-ME-owner-password hiravo-postgres psql -U hiravo_owner -d financeai_restore_test -At -c \"SELECT count(*) FROM documents\""))
