"""Exercise the normal route, then check TLS with the public CA and no client identity."""
import argparse
import base64
import json
import socket
import ssl
import subprocess
from contextlib import contextmanager


@contextmanager
def forward(ns, port):
    process = subprocess.Popen(["kubectl", "-n", ns, "port-forward", "--address", "127.0.0.1",
                                "svc/api", ":" + str(port)], stdout=subprocess.PIPE, text=True)
    try:
        message = process.stdout.readline()
        if not message.startswith("Forwarding from 127.0.0.1:"):
            raise RuntimeError("Could not forward API service")
        yield int(message.split(" ->")[0].rsplit(":", 1)[1])
    finally:
        process.terminate()
        process.wait()


def check(ns):
    def kube(*args):
        return subprocess.check_output(["kubectl", "-n", ns, *args], text=True, timeout=20)

    response = json.loads(kube("exec", "deploy/web", "-c", "web", "--", "wget",
                               "-qO-", "http://127.0.0.1:8080/api/health"))
    if response.get("status") != "UP" or response.get("service") != "smartrecruit-api":
        raise RuntimeError("Application health check failed")
    ca = json.loads(kube("get", "secret", "mesh-ca", "-o", "json"))["data"]["ca.crt"]
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.load_verify_locations(cadata=base64.b64decode(ca).decode("ascii"))
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    with forward(ns, 38080) as port:
        with socket.create_connection(("127.0.0.1", port), timeout=6) as raw:
            with context.wrap_socket(raw, server_hostname=f"api.{ns}.svc.cluster.local") as channel:
                if not channel.getpeercert():
                    raise RuntimeError("Server identity missing")
                try:
                    channel.sendall(b"GET /api/health HTTP/1.1\r\nHost: api\r\nConnection: close\r\n\r\n")
                    if channel.recv(256):
                        raise RuntimeError("Unexpected application response without a client certificate")
                except ssl.SSLError as error:
                    if error.reason != "TLSV13_ALERT_CERTIFICATE_REQUIRED":
                        raise
    print(ns, "OK: healthy app, trusted TLS 1.3 server, no anonymous application access")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("environment", choices=["dev", "recette", "prod"])
    check("sr-" + parser.parse_args().environment)
