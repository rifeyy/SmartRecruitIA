"""Issue per-workload K3s certificates. No CA private key is uploaded."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

OPENSSL = shutil.which("openssl") or r"C:\Program Files\Git\usr\bin\openssl.exe"
NAMES = ("api", "web", "db", "mail", "probe", "metrics", "alerts", "grafana", "loki", "alloy", "ingress")


def install(ns):
    command = ["kubectl", "-n", ns]
    existing = subprocess.check_output(command + [
        "get", "secrets", "-l", "smartrecruit-pki=true", "-o", "name"
    ], text=True).splitlines()
    expected = {"secret/identity-" + name for name in NAMES} | {"secret/mesh-ca"}
    if set(existing) == expected:
        print("Using existing identities in", ns)
        return
    if existing:
        raise SystemExit("Incomplete PKI. Restore missing Secrets from the same issuance before rollout.")

    with tempfile.TemporaryDirectory() as tmp:
        directory = Path(tmp)

        def openssl(*args):
            subprocess.run([OPENSSL, *args], cwd=directory, check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

        def read(name):
            return (directory / name).read_text(encoding="ascii")

        def secret(name, fields):
            return {"apiVersion": "v1", "kind": "Secret", "metadata": {
                "name": name, "labels": {"smartrecruit-pki": "true"}},
                "type": "kubernetes.io/tls" if "tls.key" in fields else "Opaque",
                "stringData": fields}

        openssl("req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256",
                "-nodes", "-days", "730", "-subj", "/CN=" + ns + "-root",
                "-addext", "basicConstraints=critical,CA:TRUE",
                "-addext", "keyUsage=critical,keyCertSign,cRLSign",
                "-out", "ca.crt", "-keyout", "ca.key")
        ca = read("ca.crt")
        items = [secret("mesh-ca", {"ca.crt": ca})]
        for name in NAMES:
            dns = name + "." + ns + ".svc.cluster.local"
            (directory / "extensions").write_text(
                "basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\n"
                "extendedKeyUsage=serverAuth,clientAuth\nsubjectAltName=DNS:" + dns + "\n",
                encoding="ascii")
            openssl("req", "-new", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256",
                    "-nodes", "-subj", "/CN=" + name, "-out", "req.csr", "-keyout", "tls.key")
            openssl("x509", "-req", "-in", "req.csr", "-CA", "ca.crt", "-CAkey", "ca.key",
                    "-CAcreateserial", "-days", "365", "-extfile", "extensions", "-out", "tls.crt")
            openssl("verify", "-CAfile", "ca.crt", "-verify_hostname", dns, "tls.crt")
            items.append(secret("identity-" + name, {"tls.crt": read("tls.crt"),
                        "tls.key": read("tls.key"), "ca.crt": ca}))
        subprocess.run(command + ["create", "-f", "-"], text=True, check=True,
                       input=json.dumps({"apiVersion": "v1", "kind": "List", "items": items}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("environment", choices=["dev", "recette", "prod"])
    install("sr-" + parser.parse_args().environment)
