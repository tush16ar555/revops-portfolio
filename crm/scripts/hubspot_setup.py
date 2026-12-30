"""Builds the Tallowmere CRM in a HubSpot test account through the API.

  python3 hubspot_setup.py <step> [--send]

Without --send it only prints what it would do. With --send it needs a service key
in the environment variable HUBSPOT_SERVICE_KEY. Steps, in order:

  check          read-only: is the key valid, and what exists already
  properties     create the custom fields in config/crm_config.json
  pipeline       create the New Business pipeline
  import-messy   load import/hubspot_messy_*.csv (the "before" state)
  apply-fixes    load import/hubspot_clean_*.csv over it, and archive duplicates
  verify         read the deals back and count hygiene failures in HubSpot itself

Every step can be run twice without creating anything twice.
Endpoints: https://developers.hubspot.com/docs/api-reference/legacy/crm/pipelines/guide
"""
import argparse, csv, json, os, pathlib, sys, time, urllib.error, urllib.request
from datetime import date, timedelta

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = os.environ.get("HUBSPOT_BASE", "https://api.hubapi.com")
CFG = json.loads((ROOT / "config" / "crm_config.json").read_text())
SEND = False
AS_OF = date(2026, 10, 28)


def call(method, path, body=None, ok404=False):
    if not SEND:
        size = f" ({len(body['inputs'])} records)" if body and "inputs" in body else ""
        print(f"  would {method} {path}{size}")
        return {}
    req = urllib.request.Request(BASE + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": "Bearer " + os.environ["HUBSPOT_SERVICE_KEY"], "Content-Type": "application/json"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                raw = r.read()
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as e:
            if e.code == 404 and ok404:
                return None
            if e.code == 429 or e.code >= 500:
                time.sleep(2 ** attempt)
                continue
            sys.exit(f"{method} {path} failed: {e.code} {e.read().decode()[:800]}")
    sys.exit(f"{method} {path} kept failing")


def rows(name):
    p = ROOT / "import" / name
    return list(csv.DictReader(p.open(encoding="utf-8"))) if p.exists() else []


def lookup(kind):
    data = ROOT.parent / "data"
    f, col = {"@sellers": ("sellers.csv", "seller_name"), "@products": ("products.csv", "product_name")}[kind]
    return [r[col] for r in csv.DictReader((data / f).open(encoding="utf-8"))]


def step_check():
    for obj in ("contacts", "companies", "deals"):
        r = call("GET", f"/crm/v3/objects/{obj}?limit=1")
        print(f"  {obj}: readable" if SEND else "", r.get("total", "") if r else "")
    p = call("GET", "/crm/v3/pipelines/deals")
    print("  pipelines:", [x["label"] for x in p.get("results", [])])


def step_properties():
    for obj, props in CFG["properties"].items():
        have = {p["name"] for p in call("GET", f"/crm/v3/properties/{obj}").get("results", [])}
        groups = {g["name"] for g in call("GET", f"/crm/v3/properties/{obj}/groups").get("results", [])}
        if CFG["group"]["name"] not in groups:
            call("POST", f"/crm/v3/properties/{obj}/groups", CFG["group"])
        for p in props:
            if p["name"] in have:
                continue
            body = {**p, "groupName": CFG["group"]["name"]}
            if "options" in p:
                vals = lookup(p["options"]) if isinstance(p["options"], str) else p["options"]
                body["options"] = [{"label": v, "value": v, "displayOrder": i, "hidden": False} for i, v in enumerate(vals)]
            call("POST", f"/crm/v3/properties/{obj}", body)
            print("  created" if SEND else "  (field)", obj, p["name"])


def get_pipeline():
    for p in call("GET", "/crm/v3/pipelines/deals").get("results", []):
        if p["label"] == CFG["pipeline"]["label"]:
            return p
    return None


def step_pipeline():
    if get_pipeline():
        return print("  pipeline already exists")
    probs = {r["stage_id"]: r["probability"] for r in csv.DictReader((ROOT / "design" / "stage_probabilities.csv").open())}
    call("POST", "/crm/v3/pipelines/deals", {"label": CFG["pipeline"]["label"], "displayOrder": 0, "stages": [
        {"label": s["label"], "displayOrder": i, "metadata": {"probability": probs[s["id"]]}}
        for i, s in enumerate(CFG["pipeline"]["stages"])]})


def upsert(obj, records):
    ids = {}
    for i in range(0, len(records), 100):
        r = call("POST", f"/crm/v3/objects/{obj}/batch/upsert", {"inputs": [
            {"idProperty": "tallowmere_id", "id": x["tallowmere_id"], "properties": {k: v for k, v in x.items() if not k.startswith("_")}}
            for x in records[i:i + 100]]})
        for x in r.get("results", []):
            ids[x["properties"]["tallowmere_id"]] = x["id"]
    return ids


def load(prefix):
    pipe = get_pipeline() if SEND else None
    if SEND and not pipe:
        sys.exit("run the pipeline step first")
    stage = {s["label"]: s["id"] for s in pipe["stages"]} if pipe else {}
    comps, conts, deals = (rows(f"{prefix}_{o}.csv") for o in ("companies", "contacts", "deals"))
    if not deals:
        sys.exit(f"import/{prefix}_deals.csv is missing")
    for c in conts:  # HubSpot refuses .example addresses, so send them under example.com, which is also reserved
        if c["email"].endswith(".example"):
            c["email"] += ".com"
    links = [(d["tallowmere_id"], d.pop("_company"), d.pop("_contact")) for d in deals]
    for d in deals:
        d["pipeline"], d["dealstage"] = (pipe["id"], stage[d["dealstage"]]) if pipe else ("", d["dealstage"])
    ci, ki, di = upsert("companies", comps), upsert("contacts", conts), upsert("deals", deals)
    for obj, ids, pos in (("companies", ci, 1), ("contacts", ki, 2)):
        pairs = [{"from": {"id": di.get(l[0], "?")}, "to": {"id": ids.get(l[pos], "?")}} for l in links if l[pos]]
        for i in range(0, len(pairs), 100):
            call("POST", f"/crm/v4/associations/deals/{obj}/batch/associate/default", {"inputs": pairs[i:i + 100]})
    print(f"  {len(comps)} companies, {len(conts)} contacts, {len(deals)} deals")


def find(obj, key):
    r = call("GET", f"/crm/v3/objects/{obj}/{key}?idProperty=tallowmere_id", ok404=True)
    return r["id"] if r else None


def step_apply_fixes():
    load("hubspot_clean")
    for r in rows("hubspot_archive.csv"):  # duplicates merged away by the audit
        i = find(r["object"], r["tallowmere_id"]) if SEND else "?"
        if i:
            call("DELETE", f"/crm/v3/objects/{r['object']}/{i}")  # goes to the recycle bin


def step_verify():
    pipe = get_pipeline()
    if not SEND:
        return
    closed = {s["id"] for s in pipe["stages"] if s["label"].startswith("Closed")}
    props = "amount,closedate,dealstage,pipeline,assigned_seller,last_activity_src,source_created_date,notes_last_updated,hygiene_issue,dealname"
    after, deals = "", []
    while True:
        r = call("GET", f"/crm/v3/objects/deals?limit=100&associations=companies&properties={props}" + (f"&after={after}" if after else ""))
        deals += [d for d in r["results"] if d["properties"]["pipeline"] == pipe["id"] and d["properties"]["dealstage"] not in closed]
        after = r.get("paging", {}).get("next", {}).get("after")
        if not after:
            break
    fail = {}
    for d in deals:
        p = d["properties"]
        why = []
        if not p.get("assigned_seller"): why.append("no owner")
        if float(p.get("amount") or 0) <= 0: why.append("no amount")
        if not p.get("closedate") or p["closedate"][:10] < AS_OF.isoformat(): why.append("close date")
        last = max((p.get("last_activity_src") or "")[:10], (p.get("notes_last_updated") or "")[:10]) or (p.get("source_created_date") or "")[:10]  # a new deal gets 30 days
        if last < (AS_OF - timedelta(days=CFG["hygiene"]["no_activity_days"])).isoformat(): why.append("no activity")
        if "stage not in the pipeline" in (p.get("hygiene_issue") or "") or "stage missing" in (p.get("hygiene_issue") or ""): why.append("stage")
        if why: fail[d["id"]] = why
    print(f"  {len(deals)} open deals, {len(fail)} fail ({len(fail)/max(len(deals),1):.1%}). Duplicates are checked in the audit, not here.")


STEPS = {"check": step_check, "properties": step_properties, "pipeline": step_pipeline,
         "import-messy": lambda: load("hubspot_messy"), "apply-fixes": step_apply_fixes, "verify": step_verify}

if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("step", choices=STEPS)
    a.add_argument("--send", action="store_true")
    a = a.parse_args()
    SEND = a.send
    if SEND and not os.environ.get("HUBSPOT_SERVICE_KEY"):
        sys.exit("HUBSPOT_SERVICE_KEY is not set")
    print(a.step, "(sending)" if SEND else "(dry run)")
    STEPS[a.step]()
