import subprocess, json
p = subprocess.run(["wsl", "bash", "-lc", "bash /mnt/c/Users/asus/OneDrive/Desktop/FinanceAI/scripts/staging_e2e.sh"], capture_output=True, text=True, timeout=600)
out = p.stdout.strip()
start = out.find('{"summary"')
if start == -1:
    start = out.rfind('{"step": 0')
        # fallback: last json blob
    print(out[-3000:])
else:
    data = json.loads(out[start:])
    print(json.dumps(data["summary"]))
    for r in data["results"]:
        print(r["step"], r["label"], r["ok"], r["detail"][:120])
if p.stderr:
    print("stderr:", p.stderr[-500:])
