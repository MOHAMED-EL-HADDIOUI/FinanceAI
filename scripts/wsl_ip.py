import subprocess
p = subprocess.run(["wsl", "bash", "-lc", "hostname -I"], capture_output=True, text=True)
print(p.stdout.split()[0])
