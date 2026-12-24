"""Create namespace and runtime secrets once. Never pass passwords on the CLI."""
import argparse
from mtls import install
import json
import os
import secrets
import subprocess

parser = argparse.ArgumentParser()
parser.add_argument("environment", choices=["dev", "recette", "prod"])
args = parser.parse_args()
ns = "sr-" + args.environment

def kube(*cmd, data=None):
    return subprocess.run(["kubectl", "-n", ns, *cmd], input=data, text=True,
                          check=True, stdout=subprocess.PIPE).stdout.strip()

def create(kind, name, **fields):
    if not kube("get", kind, name, "--ignore-not-found", "-o", "name"):
        obj = dict(apiVersion="v1", kind=kind, metadata={"name": name}, **fields)
        kube("create", "-f", "-", data=json.dumps(obj))

create("Namespace", ns)
install(ns)
values = {"DB_PASSWORD": secrets.token_hex(32), "JWT_SECRET": secrets.token_urlsafe(64)}
if args.environment == "prod":
    for key in ["SMTP_HOST", "SMTP_PORT", "SMTP_FROM", "SMTP_USER", "SMTP_PASSWORD"]:
        if not os.getenv(key):
            parser.error("Missing " + key)
        values[key] = os.environ[key]
    if not os.getenv("ALERT_EMAIL"):
        parser.error("Missing ALERT_EMAIL")
    create("Secret", "notification", stringData={"password": values["SMTP_PASSWORD"]})
create("Secret", "runtime", stringData=values)
print("Namespace ready:", ns)
