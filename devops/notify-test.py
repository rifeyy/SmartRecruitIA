"""Exercise Alertmanager -> Mailpit in the isolated development namespace only."""
import datetime as dt
import json
import secrets
import subprocess
import time
from urllib.request import Request, urlopen

def read(url, data=None):
    req = Request(url, data=json.dumps(data).encode() if data else None,
                  headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=5) as res:
        return res.read()

def forward(name, port):
    return subprocess.Popen(["kubectl", "-n", "sr-dev", "port-forward",
        "svc/" + name, f"1{port}:{port}"], stdout=subprocess.DEVNULL)

config = subprocess.check_output(["kubectl", "-n", "sr-dev", "get", "configmap",
    "monitoring", "-o", "json"])
route = json.loads(config)["data"]["alertmanager.yml"]
if "smarthost: 127.0.0.1:1025" not in route or route.count("smarthost") != 1:
    raise SystemExit("Requires the development Mailpit receiver")
alert = forward("alerts", 9093)
inbox = forward("mail", 8025)
try:
    time.sleep(2)
    if alert.poll() is not None or inbox.poll() is not None:
        raise SystemExit("Local ports unavailable")
    marker = secrets.token_hex(4)
    names = [name + "_" + marker for name in ["ServiceIndisponible", "ApiLente", "ErreursServeur"]]
    now = dt.datetime.now(dt.timezone.utc)
    read("http://127.0.0.1:19093/api/v2/alerts", [
        {"labels": {"alertname": name, "source": "synthetic"},
         "startsAt": now.isoformat(), "endsAt": (now + dt.timedelta(minutes=1)).isoformat()}
        for name in names])
    for _ in range(25):
        time.sleep(2)
        messages = json.loads(read("http://127.0.0.1:18025/api/v1/messages"))["messages"]
        if all(any(n in m["Subject"] for m in messages) for n in names):
            print("PASS: 3 synthetic notifications delivered to Mailpit")
            break
    else:
        raise SystemExit("Missing notification")
finally:
    for p in [alert, inbox]:
        p.terminate()
        p.wait()
