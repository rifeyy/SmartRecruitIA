"""Read-only acceptance test for the public Vercel / Supabase demo."""
import json
import re
from urllib.request import Request, urlopen
from urllib.parse import urljoin
from pathlib import Path
import argparse

parser = argparse.ArgumentParser()
parser.add_argument("--db-only", action="store_true")
args = parser.parse_args()
site = "https://smart-recruit-ia.vercel.app"
source = (Path(__file__).resolve().parents[1] / "frontend/src/pages/DemoOffers.tsx").read_text(encoding="utf8")
endpoint, key = re.findall(r'const (?:endpoint|apikey) = "([^"]+)"', source)
with urlopen(Request(endpoint + "?select=id,title,place,detail&order=id.asc",
                     headers={"apikey": key, "Origin": site}), timeout=20) as response:
    if response.headers.get("access-control-allow-origin") not in ("*", site):
        raise SystemExit("CORS failed")
    rows = json.load(response)
if [row["id"] for row in rows] != [1, 2, 3, 4] or not all(all(row.values()) for row in rows):
    raise SystemExit("Unexpected public dataset")
print("Supabase OK: four offers, draft 99 hidden, CORS allowed")
if not args.db_only:
    with urlopen(site + "/login", timeout=20) as response:
        html = response.read().decode()
    for path in re.findall(r'\bsrc="(/assets/[^"]+\.js)"', html):
        with urlopen(urljoin(site, path), timeout=20) as response:
            bundle = response.read().decode()
        lazy = re.search(r'Login-[\w-]+\.js', bundle)
        if lazy:
            with urlopen(site + "/assets/" + lazy.group(), timeout=20) as chunk:
                bundle = chunk.read().decode()
        if endpoint in bundle and key in bundle:
            print("Vercel OK: /login serves the Supabase client")
            break
    else:
        raise SystemExit("Public build missing the Supabase client")
