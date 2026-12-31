"""Provision the time-limited SmartRecruitIA environment with Terraform and ARM."""
import argparse
import base64
import datetime as dt
import ipaddress
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PRIVATE = ROOT / ".smartrecruit"
sys.path.insert(0, str(PRIVATE / "azlib"))
import requests
import urllib3.util.connection
from azure.identity import (AuthenticationRecord, InteractiveBrowserCredential,
                            TokenCachePersistenceOptions, DefaultAzureCredential)

urllib3.util.connection.HAS_IPV6 = False
ARM = "https://management.azure.com"
RES = "2022-09-01"
STORAGE = "2023-05-01"
NETWORK = "2024-05-01"
LOGIC = "2019-05-01"
REGION = "spaincentral"
LIMIT = "2027-01-01T08:14:04Z"
PURPOSE = "SmartRecruitIA-student-demo"
TF = shutil.which("terraform") or str(PRIVATE / "tools/terraform.exe")
ALLOWED = {"sr-network", "sr-nic", "sr-ip", "sr-security", "sr-k3s"}


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def login():
    cache = PRIVATE / "az-record.json"
    if cache.exists():
        return InteractiveBrowserCredential(
            redirect_uri="http://localhost:8763",
            cache_persistence_options=TokenCachePersistenceOptions(name="smartrecruit-emsi"),
            authentication_record=AuthenticationRecord.deserialize(cache.read_text()),
            disable_automatic_authentication=True)
    return DefaultAzureCredential()


def now():
    return dt.datetime.now(dt.timezone.utc)


class Azure:
    def __init__(self):
        sub = os.getenv("ARM_SUBSCRIPTION_ID")
        if not sub:
            sub = (PRIVATE / "subscription.txt").read_text().strip()
        require(re.fullmatch(r"[0-9a-f-]{36}", sub), "Invalid subscription ID")
        self.sub = sub
        self.auth = login()
        self.base = "/subscriptions/" + sub
        self.rg = self.base + "/resourceGroups/sr-emsi-" + sub[:7] + "-demo"
        self.net = self.rg + "/providers/Microsoft.Network/"
        self.vm = self.rg + "/providers/Microsoft.Compute/virtualMachines/sr-k3s"
        self.flow = self.rg + "/providers/Microsoft.Logic/workflows/expire-demo"
        self.account = "srstate" + sub.replace("-", "")[:15]
        self.storage = self.rg + "/providers/Microsoft.Storage/storageAccounts/" + self.account
        self.deployment = self.rg + "/providers/Microsoft.Resources/deployments/sr-terraform"

    def call(self, path, ver=RES, method="GET", data=None, missing=False, poll=False):
        require(path.startswith(self.base), "Wrong subscription")
        url = ARM + path + "?api-version=" + ver
        token = self.auth.get_token(ARM + "/.default").token
        for _ in range(200):
            require(urlparse(url).scheme == "https" and urlparse(url).netloc == "management.azure.com", "Unexpected ARM endpoint")
            r = requests.request(method, url, json=data, timeout=90, allow_redirects=False,
                                 headers={"Authorization": "Bearer " + token})
            if missing and r.status_code == 404:
                return None
            if not 200 <= r.status_code < 300:
                err = r.json().get("error", {})
                raise RuntimeError(f"{r.status_code} {err.get('code')} {str(err.get('message'))[:240]}")
            if poll and r.status_code == 202:
                url = r.headers.get("Azure-AsyncOperation") or r.headers.get("Location") or url
                method, data = "GET", None
                time.sleep(4)
                continue
            result = r.json() if r.content else {}
            if poll and result.get("status") in ("InProgress", "Running", "Accepted"):
                time.sleep(5)
                continue
            return result
        raise TimeoutError(path)

    def cluster(self):
        play = base64.b64encode((HERE.parent / "ansible/site.yml").read_bytes()).decode()
        script = """set -eu
export PATH=/usr/local/bin:$PATH
if ! command -v k3s >/dev/null; then
  cloud-init status --wait
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq
  apt-get install -y ansible-core
  play=$(mktemp)
  trap 'rm -f "$play"' EXIT
  echo PLAYBOOK | base64 -d > "$play"
  ansible-playbook -i localhost, -c local "$play"
fi
k3s kubectl wait --for=condition=Ready node --all --timeout=180s
if k3s kubectl get namespace sr-recette >/dev/null 2>&1; then
  k3s kubectl -n sr-recette wait --for=condition=Available deployment --all --timeout=180s
  echo RECETTE_AVAILABLE
fi
echo SR_K3S_READY""".replace("PLAYBOOK", play)
        result = self.call(self.vm + "/runCommand", "2024-07-01", "POST",
                           {"commandId": "RunShellScript", "script": script.splitlines()}, poll=True)
        messages = result.get("properties", {}).get("output", result).get("value", [])
        stdout = "\n".join(m["message"] for m in messages if m["code"].startswith(("ComponentStatus/StdOut", "ProvisioningState/succeeded")))
        require("SR_K3S_READY" in stdout.splitlines(), "Check Azure Run Command and K3s readiness")
        print("K3s Ready", "and sr-recette deployments Available" if "RECETTE_AVAILABLE" in stdout else "")

    def guard(self):
        sub = self.call(self.base, "2022-12-01")
        require(sub["displayName"] == "Azure for Students" and sub["state"] == "Enabled"
                and sub["subscriptionPolicies"]["spendingLimit"] == "On", "Student limit required")
        group = self.call(self.rg)
        require(group["location"] == REGION and group["tags"]["purpose"] == PURPOSE
                and group["tags"]["expiresUTC"] == LIMIT, "Unexpected demo group")
        left = (dt.datetime.fromisoformat(LIMIT.replace("Z", "+00:00")) - now()).total_seconds()/3600
        require(1 < left <= 36, "Demo window closed")
        flow = self.call(self.flow, LOGIC)
        props = flow["properties"]
        expire = props["definition"]["actions"]["expiry"]
        require(props["state"] == "Enabled" and LIMIT in str(expire["expression"])
                and expire["actions"]["removeDemo"]["inputs"]["method"] == "DELETE"
                and expire["actions"]["removeDemo"]["inputs"]["uri"] == ARM + self.rg + "?api-version=" + RES,
                "Missing expiry guard")
        history = self.call(self.flow + "/runs", LOGIC)["value"]
        require(history and history[0]["properties"]["status"] == "Succeeded", "Check cleanup job")
        resources = self.call(self.rg + "/resources")["value"]
        require(all(r["name"] in ALLOWED | {"sr-disk", "expire-demo", self.account}
                    for r in resources), "Unexpected resources in group")
        print(f"Student limit ON, expiry {LIMIT}, {left:.2f} h remaining", flush=True)

    def backend(self):
        # A single private container, in the same expiring resource group.
        obj = self.call(self.storage, STORAGE, missing=True)
        if not obj:
            self.call(self.storage, STORAGE, "PUT", {
                "sku": {"name": "Standard_LRS"}, "kind": "StorageV2", "location": REGION,
                "tags": {"expiresUTC": LIMIT, "purpose": PURPOSE},
                "properties": {"minimumTlsVersion": "TLS1_2", "allowBlobPublicAccess": False,
                               "supportsHttpsTrafficOnly": True, "allowCrossTenantReplication": False}})
        for _ in range(90):
            obj = self.call(self.storage, STORAGE, missing=True)
            if obj and obj["properties"]["provisioningState"] == "Succeeded":
                break
            time.sleep(3)
        else:
            raise TimeoutError("Storage account")
        require(obj["tags"]["purpose"] == PURPOSE and not obj["properties"]["allowBlobPublicAccess"]
                and obj["sku"]["name"] == "Standard_LRS", "Unexpected state account")
        container = self.storage + "/blobServices/default/containers/tfstate"
        if not self.call(container, STORAGE, missing=True):
            self.call(container, STORAGE, "PUT", {"properties": {"publicAccess": "None"}})
        expiry = (now() + dt.timedelta(minutes=50)).strftime("%Y-%m-%dT%H:%M:%SZ")
        return self.call(self.storage + "/listServiceSas", STORAGE, "POST", {
            "canonicalizedResource": f"/blob/{self.account}/tfstate", "signedResource": "c",
            "signedProtocol": "https", "signedPermission": "racwdl", "signedExpiry": expiry
        })["serviceSasToken"]

    def preview(self, template):
        body = {"properties": {"mode": "Incremental", "template": template}}
        response = self.call(self.deployment + "/whatIf", RES, "POST", body, poll=True)
        require(response.get("status") == "Succeeded", "What-if failed: " + str(response.get("error",{}))[:240])
        changes = response["properties"]["changes"]
        require({x["resourceId"].split("/")[-1] for x in changes if x["changeType"] != "Ignore"} == ALLOWED, "Incomplete ARM preview")
        for change in changes:
            action = change["changeType"]
            if action == "Ignore":
                continue
            name = change["resourceId"].split("/")[-1]
            delta = [x["path"] for x in change.get("delta", [])]
            print(action, name, delta, flush=True)
            require(name in ALLOWED and action in ("NoChange", "Modify", "Create"),
                    "Unsafe change: " + name)
        return changes

    @staticmethod
    def review(name, delta):
        # ARM omits computed values on PUT. Permit only the observed network defaults.
        defaults = {
            ("sr-nic", "properties.allowPort25Out"): False,
            ("sr-network", "properties.privateEndpointVNetPolicies"): "Disabled",
            ("sr-nic", "properties.privateIPAddress"): "10.45.0.4",
        }
        for d in delta:
            path = d["path"]
            if (name == "sr-k3s" and path == "properties.storageProfile.osDisk.managedDisk.storageAccountType"
                    and d["propertyChangeType"] == "NoEffect" and d.get("after") == "StandardSSD_LRS"):
                continue
            if path == "tags.managedBy" and d.get("after") == "Terraform":
                continue
            if name == "sr-nic" and path == "properties.ipConfigurations":
                rows = d.get("children", [])
                require(len(rows) == 1 and rows[0]["path"] == "0"
                        and rows[0]["propertyChangeType"] == "Modify", "Unexpected NIC update")
                Azure.review(name, rows[0]["children"])
                continue
            require((name,path) in defaults and d["propertyChangeType"] == "Delete"
                    and d.get("before") == defaults[name,path], "Review Azure delta: " + path)

    def submit(self, template):
        self.guard()
        changes = self.preview(template)
        for change in changes:
            if change["changeType"] == "Modify":
                self.review(change["resourceId"].split("/")[-1], change["delta"])
        self.call(self.deployment, RES, "PUT", {"properties":{"mode":"Incremental","template":template}})
        for _ in range(120):
            result = self.call(self.deployment)["properties"]["provisioningState"]
            if result == "Succeeded":
                print("Azure ARM deployment Succeeded")
                return
            require(result not in ("Canceled","Failed"), "Deployment " + result)
            time.sleep(5)
        raise TimeoutError("Azure deployment")


def run(mode):
    PRIVATE.mkdir(exist_ok=True,mode=0o700)
    a = Azure()
    if mode == "submit":
        a.submit(json.loads(os.environ["SR_TEMPLATE"]))
        return
    a.guard()
    vm = a.call(a.vm, "2024-07-01", missing=True)
    keyfile = Path(os.environ.get("SR_PUBLIC_KEY", PRIVATE / "sr-az-key.pub"))
    key = keyfile.read_text().strip()
    if vm:
        cfg = vm["properties"]
        require(cfg["storageProfile"]["osDisk"]["managedDisk"]["storageAccountType"] == "StandardSSD_LRS", "Disk mismatch")
        require(cfg["hardwareProfile"]["vmSize"] == "Standard_B2as_v2" and
                cfg["osProfile"]["linuxConfiguration"]["ssh"]["publicKeys"][0]["keyData"].strip() == key,
                "VM size or key mismatch")
    else:
        require(not a.call(a.rg + "/providers/Microsoft.Compute/disks/sr-disk", "2024-03-02", missing=True),
                "Orphaned disk: restore it first")
    rule = a.call(a.net+"networkSecurityGroups/sr-security/securityRules/port-22",NETWORK,missing=True)
    cidr = rule["properties"]["sourceAddressPrefix"] if rule else os.environ["SR_ADMIN_CIDR"]
    require(ipaddress.IPv4Network(cidr).prefixlen == 32, "Unsafe SSH rule")
    env = {k:v for k,v in os.environ.items() if not k.startswith(("TF_","ARM_"))}
    env.update(ARM_SAS_TOKEN=a.backend(), ARM_SUBSCRIPTION_ID=a.sub, TF_VAR_subscription=a.sub,
               TF_VAR_python=sys.executable, TF_VAR_ssh_key=key, TF_VAR_expiry=LIMIT,
               TF_VAR_admin_cidr=cidr, CHECKPOINT_DISABLE="1", TF_IN_AUTOMATION="1")
    def tf(*args, capture=False):
        return subprocess.run([TF,*args],cwd=HERE,env=env,check=True,
                              stdout=subprocess.PIPE if capture else None).stdout
    tf("init","-input=false","-no-color","-reconfigure",
       "-backend-config=storage_account_name="+a.account,
       "-backend-config=container_name=tfstate","-backend-config=key=recette.tfstate")
    tf("validate","-no-color")
    plan = PRIVATE / "azure.tfplan"
    try:
        tf("plan","-no-color","-input=false","-lock-timeout=60s","-out="+str(plan),capture=True)
        data = json.loads(tf("show","-json",str(plan),capture=True))
        template = data["planned_values"]["root_module"]["resources"][0]["values"]["input"]
        actions = data["resource_changes"][0]["change"]["actions"]
        print("terraform_data.azure",actions)
        if mode == "plan" or actions == ["no-op"]:
            preview = a.preview(template)
            if mode == "apply":
                if any(c["changeType"] == "Create" for c in preview):
                    tf("plan", "-replace=terraform_data.azure", "-input=false",
                       "-lock-timeout=60s", "-out="+str(plan), capture=True)
                for c in preview:
                    if c["changeType"] == "Modify":
                        a.review(c["resourceId"].split("/")[-1], c["delta"])
        if mode == "apply":
            tf("apply","-no-color","-lock-timeout=60s","-input=false",str(plan))
            a.cluster()
    finally:
        plan.unlink(missing_ok=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("mode",nargs="?",choices=("apply","plan","submit"),default="apply")
    run(cli.parse_args().mode)
