"""Forward only loopback ports for an existing local K3d lab until Ctrl+C."""
from pathlib import Path
import os
import subprocess as sp
import time
import argparse
from verify_demo import wait_ready

root = Path(__file__).resolve().parents[1]
state = root / ".smartrecruit"
os.environ["PATH"] = str(state / "tools") + os.pathsep + os.environ["PATH"]
parser = argparse.ArgumentParser()
mode = parser.add_mutually_exclusive_group()
mode.add_argument("--serve", action="store_true", help="Keep port forwards open without a terminal")
mode.add_argument("--stop", action="store_true", help="Stop the background port forwards")
args = parser.parse_args()
stop_file = state / "demo.stop"
if args.stop:
    state.mkdir(exist_ok=True)
    stop_file.touch()
    raise SystemExit(0)
started = time.time_ns()
cluster = "sr-emsi"
config = state / "sr-emsi.kubeconfig"
if not config.exists():
    cluster = "smartrecruit-lab"
    config = state / cluster / "kubeconfig"
if not config.exists():
    raise SystemExit("Run python devops/lab.py up first")
os.environ["KUBECONFIG"] = str(config)
if sp.check_output(["kubectl", "config", "current-context"], text=True).strip() != "k3d-" + cluster:
    raise SystemExit("Unexpected Kubernetes context")
if sp.check_output(["docker", "inspect", "-f", "{{.State.Running}}",
                    "k3d-" + cluster + "-server-0"], text=True).strip() != "true":
    sp.run(["k3d", "cluster", "start", cluster], check=True)
ports = [("sr-recette", "web", "15174:8080"), ("sr-recette", "mail", "18026:8025"),
         ("sr-dev", "grafana", "13000:3000"), ("sr-dev", "metrics", "19090:9090"),
         ("sr-dev", "mail", "18025:8025")]
procs = []
try:
    for ns, app, port in ports:
        sp.run(["kubectl", "-n", ns, "rollout", "status", "deployment/" + app, "--timeout=180s"], check=True)
        procs.append(sp.Popen(["kubectl", "-n", ns, "port-forward", "svc/" + app, port],
                              stdout=sp.DEVNULL))
    time.sleep(2)
    if any(p.poll() is not None for p in procs):
        raise SystemExit("Port unavailable")
    wait_ready()
    print("Application http://127.0.0.1:15174/login   Mailpit http://127.0.0.1:18026")
    print("Grafana http://127.0.0.1:13000/d/smartrecruit   Prometheus http://127.0.0.1:19090/alerts")
    print("Notifications http://127.0.0.1:18025")
    if args.serve:
        while not (stop_file.exists() and stop_file.stat().st_mtime_ns >= started):
            if any(proc.poll() is not None for proc in procs):
                raise SystemExit("A port forward stopped. Restart the demo.")
            time.sleep(2)
    else:
        input("Entrée pour fermer les redirections locales ")
finally:
    for proc in procs:
        proc.terminate()
        proc.wait()
