"""Read-only smoke checks for the local demo. No credentials or email bodies."""
import json
import time
from urllib.error import URLError
from urllib.request import urlopen


def read(port, path):
    with urlopen(f"http://127.0.0.1:{port}{path}", timeout=4) as response:
        return response.read()


def check():
    if b'id="root"' not in read(15174, "/login"):
        raise ValueError("React login page missing")
    health = json.loads(read(15174, "/api/health"))
    if health.get("service") != "smartrecruit-api" or health.get("status") != "UP":
        raise ValueError("SmartRecruit API unavailable")
    dashboard = json.loads(read(13000, "/api/dashboards/uid/smartrecruit"))["dashboard"]
    if dashboard["uid"] != "smartrecruit" or not dashboard["panels"]:
        raise ValueError("Dashboard missing")
    for port in (18025, 18026):
        read(port, "/readyz")
    for query, label, expected in (
        ("probe_success", "service", {"API", "Web"}),
        ("up%7Bjob%3D%22spring%22%7D", "job", {"spring"}),
    ):
        series = json.loads(read(19090, "/api/v1/query?query=" + query))["data"]["result"]
        ready = {s["metric"].get(label) for s in series if s["value"][1] == "1"}
        if not expected <= ready:
            raise ValueError(f"Waiting for Prometheus: {sorted(expected - ready)}")
    print(f"OK: login, API, {len(dashboard['panels'])} Grafana panels, 2 Mailpit services, Web/API probes and Spring metrics")


def wait_ready(timeout=120):
    deadline = time.monotonic() + timeout
    while True:
        try:
            check()
            return
        except (URLError, OSError, ValueError, KeyError) as error:
            if time.monotonic() >= deadline:
                raise SystemExit(f"Demo unavailable: {error}") from error
            time.sleep(3)


if __name__ == "__main__":
    wait_ready(10)
