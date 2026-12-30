"""Start or check the preinstalled Compose demo without rebuilding or deleting data."""
import argparse
import json
import subprocess as sp
import time
from urllib.request import urlopen

parser = argparse.ArgumentParser()
parser.add_argument("action", nargs="?", choices=["start", "check", "stop"], default="start")
args = parser.parse_args()
project = "smartrecruitia-light"
services = ["db", "mail", "api", "web"]


def docker(*cmd):
    return sp.check_output(["docker", *cmd], text=True, timeout=120).strip()


def read(port, path):
    with urlopen(f"http://127.0.0.1:{port}{path}", timeout=5) as response:
        return response.read()


if args.action == "start" and sp.run(["docker", "info"], stdout=sp.DEVNULL,
                                     stderr=sp.DEVNULL, timeout=30).returncode:
    docker("desktop", "start")
containers = {}
for service in services:
    ids = docker("ps", "-aq", "--filter", f"label=com.docker.compose.project={project}",
                 "--filter", f"label=com.docker.compose.service={service}").splitlines()
    if len(ids) != 1:
        raise SystemExit("Recette locale absente ou ambiguë. Voir docs/SOUTENANCE.md.")
    containers[service] = ids[0]
if args.action == "stop":
    docker("stop", *reversed(list(containers.values())))
    raise SystemExit(0)
if args.action == "start":
    for name, cid in containers.items():
        if docker("inspect", "-f", "{{.State.Running}}", cid) != "true":
            docker("start", cid)
        if name == "db":
            for _ in range(60):
                if docker("inspect", "-f", "{{.State.Health.Status}}", cid) == "healthy":
                    break
                time.sleep(1)
            else:
                raise SystemExit("PostgreSQL indisponible")
deadline = time.monotonic() + (150 if args.action == "start" else 5)
while True:
    try:
        health = json.loads(read(15174, "/api/health"))
        if health.get("service") != "smartrecruit-api" or health.get("status") != "UP":
            raise ValueError("API indisponible")
        if b'id="root"' not in read(15174, "/login"):
            raise ValueError("Page React absente")
        read(18026, "/readyz")
        metrics = docker("exec", containers["web"], "wget", "-qO-", "http://api:9091/actuator/prometheus")
        if not all(metric in metrics for metric in ("jvm_memory_used_bytes", "process_cpu_usage",
                                                     "http_server_requests_seconds")):
            raise ValueError("Métriques incomplètes")
        if docker("port", containers["api"]):
            raise SystemExit("Port API publié sur l’hôte")
        break
    except (OSError, ValueError, sp.CalledProcessError) as error:
        if time.monotonic() >= deadline:
            raise SystemExit(str(error)) from error
        time.sleep(3)
print("OK React + Spring Boot + PostgreSQL    http://127.0.0.1:15174/login")
print("OK Mailpit                             http://127.0.0.1:18026")
print("OK JVM, CPU, HTTP                      port 9091 interne")
