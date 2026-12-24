"""Restore a previous Helm revision and verify health within five minutes."""
import argparse
import subprocess
import time

parser = argparse.ArgumentParser()
parser.add_argument("environment", choices=["dev", "recette", "prod"])
parser.add_argument("revision", type=int)
args = parser.parse_args()
if args.revision < 1:
    parser.error("Specify a previous revision")
ns = "sr-" + args.environment
start = time.monotonic()
subprocess.run(["helm", "rollback", "sr", str(args.revision), "-n", ns,
                "--wait", "--timeout", "240s"], timeout=260, check=True)
for service in ["api", "web"]:
    subprocess.run(["kubectl", "-n", ns, "rollout", "status", "deploy/" + service,
                    "--timeout=15s"], timeout=17, check=True)
response = subprocess.check_output(["kubectl", "-n", ns, "exec", "deploy/web", "--",
    "wget", "-qO-", "http://127.0.0.1:8080/api/health"], timeout=5)
if b"smartrecruit-api" not in response or b"UP" not in response:
    raise SystemExit("Health probe failed")
print(f"Rollback {ns} OK: {time.monotonic() - start:.1f}s")
