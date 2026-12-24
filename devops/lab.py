"""Reproducible, local-only K3s demo. CI reuses the two verified images."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import time

os.chdir(Path(__file__).resolve().parents[1])
parser = argparse.ArgumentParser()
parser.add_argument("action", choices=["up", "ci", "down"])
parser.add_argument("--confirm-delete", action="store_true")
args = parser.parse_args()
ci = args.action == "ci"
cluster = "smartrecruit-ci" if ci else "smartrecruit-lab"
state = Path(".smartrecruit") / cluster
state.mkdir(parents=True, exist_ok=True, mode=0o700)
config = state.resolve() / "kubeconfig"
os.environ["KUBECONFIG"] = str(config)

def run(*cmd, **kwargs):
    return subprocess.run(cmd, check=True, **kwargs)

if args.action == "down":
    if not args.confirm_delete or not config.exists():
        parser.error("Local data will be lost. Check the lab and pass --confirm-delete")
    run("k3d", "cluster", "delete", cluster)
    config.unlink()
    sys.exit()

if ci:
    tag = "check"
else:
    wrapper = [str(Path("backend/mvnw.cmd").resolve())] if os.name == "nt" else ["bash", "./mvnw"]
    run(*wrapper, "-B", "-ntp", "verify", cwd="backend")
    npm = "npm.cmd" if os.name == "nt" else "npm"
    run(npm, "ci", cwd="frontend")
    run(npm, "run", "build", cwd="frontend")
    tag = "lab-" + os.urandom(5).hex()
    for name, folder in [("api", "backend"), ("web", "frontend")]:
        run("docker", "build", "-t", f"smartrecruitia-{name}:{tag}", folder)
if not config.exists():
    run("k3d", "cluster", "create", cluster, "--image", "rancher/k3s:v1.33.5-k3s1",
        "--no-lb", "--api-port", "127.0.0.1:16551", "--kubeconfig-update-default=false",
        "--kubeconfig-switch-context=false", "--timeout", "240s")
    data = run("k3d", "kubeconfig", "get", cluster, stdout=subprocess.PIPE).stdout
    config.write_bytes(data)
    config.chmod(0o600)
context = run("kubectl", "config", "current-context", stdout=subprocess.PIPE, text=True).stdout.strip()
if context != "k3d-" + cluster:
    sys.exit("Unexpected Kubernetes context")
run("k3d", "image", "import", "smartrecruitia-api:" + tag, "smartrecruitia-web:" + tag, "-c", cluster)
# K3s installs the Traefik CRDs asynchronously on a fresh cluster.
for attempt in range(90):
    if subprocess.run(["kubectl", "get", "crd", "serverstransports.traefik.io"],
                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
        break
    time.sleep(3)
else:
    sys.exit("Traefik CRDs did not become ready")
for env in (["recette"] if ci else ["dev", "recette"]):
    ns = "sr-" + env
    run(sys.executable, "devops/bootstrap.py", env)
    run("helm", "upgrade", "--install", "sr", "devops", "-n", ns, "--wait", "--timeout", "15m",
        "--set", f"environment={env},host={env}.smartrecruit.test,tag={tag},monitoring={'true' if env == 'dev' else 'false'}")
    run(sys.executable, "devops/verify_mtls.py", env)
print("KUBECONFIG:", config)
