"""Run the 23 workflow scenarios against the real workflows in HubSpot. Build with --waits test first.

  create    make the TEST records          edit     the change a person makes during the wait (within 4 minutes)
  check     compare what HubSpot did       record   check, then write the results into logic_test_results.csv
  cleanup  move the TEST records and their tasks to the recycling bin
Add a workflow number to create to run one group only, for example: create 2
"""
import csv, datetime as dt, json, pathlib, sys
from hubspot_workflows import TEAMS, api

HERE = pathlib.Path(__file__).resolve().parent
STATE = HERE.parent / "workflows" / "hubspot_test_state.json"
OUT = HERE.parent / "workflows" / "logic_test_results.csv"
TODAY = dt.date.today()
d = lambda n: (TODAY + dt.timedelta(days=n)).isoformat()
ST = {}


def stages():
    if not ST:
        p = next(p for p in api("GET", "/crm/v3/pipelines/deals")["results"] if p["label"] == "New Business")
        ST.update({s["label"]: s["id"] for s in p["stages"]}, pipeline=p["id"])
    return ST


FULL = dict(stage="Solution Fit", assigned_seller="Umar Greer", amount=9000, closedate=d(20), product="Dispatch",
            lead_source="Webinar", last_activity_src=d(-3), contact=True)
full = lambda **k: {**FULL, **k}
OLD = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=30)).isoformat()
# id: (record, change during the wait, expected fields, tasks that must exist, text no task may contain)
SELLER_T, OPS_T = "Seller: fill in the missing fields", "Sales Operations: assign a seller"
CONTACTS = {
    "1a": (dict(lifecyclestage="lead", segment="SMB"), {"routing_status": "Routed", "assigned_seller": TEAMS["SMB"]}, ["First contact"]),
    "1b": (dict(lifecyclestage="lead"), {"routing_status": "Needs review", "assigned_seller": None}, ["Sales Operations: set the segment"]),
    "1c": (dict(lifecyclestage="lead", segment="SMB", assigned_seller="Imani Whitlock"), {"routing_status": None, "assigned_seller": "Imani Whitlock"}, []),
    "1d": (dict(lifecyclestage="customer", segment="SMB"), {"routing_status": None, "assigned_seller": None}, [])}
T2 = "Contact the buyer, or close the deal"
DEALS = {
    "2a": (full(last_activity_src=d(-22)), None, {"activity_check": "Needs manager"}, [T2]),
    "2b": (full(last_activity_src=d(-22)), "call", {"activity_check": "Clean"}, [T2]),
    "2c": (full(last_activity_src=d(-21)), None, {"activity_check": None}, []),
    "2d": (full(stage="Closed Lost", lost_reason="Price", last_activity_src=d(-90)), None, {"activity_check": None}, []),
    "2e": (full(last_activity_src=None, createdate=OLD), None, {"activity_check": "Needs manager"}, [T2]),
    "2f": (full(last_activity_src=d(-40)), dict(stage="Closed Lost", lost_reason="Price"), {"activity_check": "Clean"}, [T2]),
    "3a": (full(amount=None), None, {"field_check": "Needs manager"}, [SELLER_T]),
    "3b": (full(amount=None), dict(amount=9000), {"field_check": "Clean"}, [SELLER_T]),
    "3c": (full(amount=None, product=None), dict(amount=9000), {"field_check": "Needs manager"}, [SELLER_T]),
    "3d": (full(assigned_seller=None), None, {"field_check": "Needs manager"}, [OPS_T]),
    "3e": (full(), None, {"field_check": None, "activity_check": None}, []),
    "4a": (full(stage="Closed Won", company=True), None, {"handoff_done": "Yes", "company": "customer"}, ["Customer Success: book the kickoff"]),
    "4b": (full(stage="Closed Won", company=True, contact=False), None, {"handoff_done": "Yes", "company": "customer"}, ["Seller: add the main contact, then hand over"]),
    "4c": (full(stage="Closed Won", company=True, handoff_done="Yes"), None, {"handoff_done": "Yes"}, []),
    "5a": (full(stage="Closed Lost"), None, {}, ["Seller: choose a lost reason"]),
    "5b": (full(stage="Closed Lost", lost_reason="Price"), None, {}, []),
    "5c": (full(stage="Closed Lost", lost_reason="Timing"), None, {}, ["Seller: check whether the buyer is ready"]),
    "5d": (full(stage="Closed Lost"), dict(stage="Proposal"), {}, ["Seller: choose a lost reason"])}


def deal_props(r):
    p = {k: str(v) for k, v in r.items() if k not in ("stage", "contact", "company") and v is not None}
    if "stage" in r:
        p.update(dealstage=stages()[r["stage"]], pipeline=stages()["pipeline"])
    return p


link = lambda i, t: {"to": {"id": i}, "types": [{"associationCategory": "HUBSPOT_DEFINED", "associationTypeId": t}]}


def create(group=""):
    for table in (DEALS, CONTACTS):
        for t in [t for t in table if not t.startswith(group)]:
            del table[t]
    if STATE.exists():
        raise SystemExit("TEST records already exist. Run cleanup first.")
    buyer = api("POST", "/crm/v3/objects/contacts", {"properties": {"firstname": "TEST", "lastname": "TEST Buyer", "lifecyclestage": "opportunity"}})["id"]
    st = {"buyer": buyer, "companies": {}, "deals": {}, "contacts": {}}
    STATE.write_text(json.dumps(st))
    for t, (r, *_ ) in DEALS.items():
        if r.get("company"):
            st["companies"][t] = api("POST", "/crm/v3/objects/companies", {"properties": {"name": f"TEST {t} Company", "lifecyclestage": "opportunity"}})["id"]
    body = []
    for t, (r, *_ ) in DEALS.items():
        a = ([link(buyer, 3)] if r["contact"] else []) + ([link(st["companies"][t], 5)] if t in st["companies"] else [])
        body.append({"properties": {"dealname": f"TEST {t}", **deal_props(r)}, "associations": a})
    for x in api("POST", "/crm/v3/objects/deals/batch/create", {"inputs": body})["results"]:
        st["deals"][x["properties"]["dealname"].split()[1]] = x["id"]
    people = [(t, r) for t, (r, *_ ) in CONTACTS.items()] + [
        (f"1e-{i:02d}", dict(lifecyclestage="lead", segment="Enterprise")) for i in range(1, 41) if group in ("", "1")]
    for x in people and api("POST", "/crm/v3/objects/contacts/batch/create", {"inputs": [{"properties": {"firstname": "TEST", "lastname": f"TEST {t}", **r}} for t, r in people]})["results"]:
        st["contacts"][x["properties"]["lastname"].split()[1]] = x["id"]
    STATE.write_text(json.dumps(st, indent=1))
    print(len(st["deals"]), "deals,", len(st["contacts"]) + 1, "contacts,", len(st["companies"]), "companies created", dt.datetime.now().strftime("%H:%M:%S"))


def edit():
    st = json.loads(STATE.read_text())
    for t, (r, e, *_ ) in DEALS.items():
        if t not in st["deals"]:
            continue
        if e == "call":
            now = dt.datetime.now(dt.timezone.utc).isoformat()
            st["call"] = api("POST", "/crm/v3/objects/calls", {"properties": {"hs_timestamp": now, "hs_call_title": "TEST call", "hs_call_status": "COMPLETED", "hs_call_direction": "OUTBOUND"},
                             "associations": [link(st["deals"][t], 206)]})["id"]
        elif e:
            api("PATCH", f"/crm/v3/objects/deals/{st['deals'][t]}", {"properties": deal_props(e)})
    STATE.write_text(json.dumps(st, indent=1))
    print("edits made", dt.datetime.now().strftime("%H:%M:%S"))


def read(obj, ids, props):
    out, ids = {}, list(ids)
    for i in range(0, len(ids), 100):
        for x in api("POST", f"/crm/v3/objects/{obj}/batch/read", {"properties": props, "inputs": [{"id": j} for j in ids[i:i + 100]]})["results"]:
            out[x["id"]] = x["properties"]
    return out


def tasks_for(obj, ids):
    if not ids:
        return {}, {}
    r = api("POST", f"/crm/v4/associations/{obj}/tasks/batch/read", {"inputs": [{"id": i} for i in ids]}).get("results", [])
    by = {str(x["from"]["id"]): [str(t["toObjectId"]) for t in x["to"]] for x in r}
    subj = read("tasks", {t for v in by.values() for t in v}, ["hs_task_subject", "hs_timestamp", "hs_createdate", "hubspot_owner_id"]) if by else {}
    return {i: sorted(subj[t]["hs_task_subject"] for t in v if t in subj) for i, v in by.items()}, by


def gather():
    st = json.loads(STATE.read_text())
    dp = read("deals", st["deals"].values(), ["dealname", "dealstage", "activity_check", "field_check", "handoff_done", "lost_reason", "num_associated_contacts", "notes_last_updated", "notes_last_contacted"])
    cp = read("contacts", st["contacts"].values(), ["lastname", "routing_status", "assigned_seller"])
    co = read("companies", st["companies"].values(), ["lifecyclestage"])
    return st, dp, cp, co, tasks_for("deals", st["deals"].values()), tasks_for("contacts", st["contacts"].values())


def check():
    st, dp, cp, co, (dt_, _), (ct, _) = gather()
    res = {}
    for t, (r, exp, tk) in CONTACTS.items():
        if t not in st["contacts"]:
            continue
        p, got = cp[st["contacts"][t]], ct.get(st["contacts"][t], [])
        ok = all((p.get(k) or None) in v if isinstance(v, list) else (p.get(k) or None) == v for k, v in exp.items()) and got == sorted(tk)
        res[t] = (ok, f"routing_status={p.get('routing_status')}, seller={p.get('assigned_seller')}, tasks={got}")
    for t, (r, e, exp, tk) in DEALS.items():
        if t not in st["deals"]:
            continue
        i = st["deals"][t]
        p, got = dict(dp[i]), dt_.get(i, [])
        if t in st["companies"]:
            p["company"] = co[st["companies"][t]].get("lifecyclestage")
        ok = all((p.get(k) or None) == v for k, v in exp.items()) and got == sorted(tk)
        res[t] = (ok, ", ".join(f"{k}={p.get(k)}" for k in ("activity_check", "field_check", "handoff_done", "company") if p.get(k)) + f" tasks={got}")
    ent = [cp[v].get("assigned_seller") for k, v in st["contacts"].items() if k.startswith("1e")]
    n = {s: ent.count(s) for s in TEAMS["Enterprise"]}
    if ent:
        res["1e"] = (sum(n.values()) == 40 and min(n.values()) > 0, f"all routed: {sum(n.values())} of 40, split {n}")
    for t in sorted(res):
        print("pass" if res[t][0] else "FAIL", t, res[t][1])
    print(sum(v[0] for v in res.values()), "of", len(res), "pass", dt.datetime.now().strftime("%H:%M:%S"))
    return res


def record():
    """Write the results into logic_test_results.csv. Only run it once the waits have finished."""
    res, rows = check(), list(csv.DictReader(OUT.open()))
    for r in rows:
        if r["test"] not in res:
            continue
        ok, seen = res[r["test"]]
        r["HubSpot test"] = f"{'pass' if ok else 'FAIL'} {TODAY.isoformat()}: {seen}"
    with OUT.open("w", newline="") as fh:
        w = csv.DictWriter(fh, rows[0].keys())
        w.writeheader()
        w.writerows(rows)


def cleanup():
    st, _, _, _, (_, a), (_, b) = gather()
    tasks = {t for m in (a, b) for v in m.values() for t in v}
    for obj, ids in (("tasks", tasks), ("calls", [st["call"]] if st.get("call") else []), ("deals", st["deals"].values()),
                     ("contacts", [st["buyer"], *st["contacts"].values()]), ("companies", st["companies"].values())):
        ids = list(ids)
        for i in range(0, len(ids), 100):
            api("POST", f"/crm/v3/objects/{obj}/batch/archive", {"inputs": [{"id": x} for x in ids[i:i + 100]]})
        print("archived", len(ids), obj)
    STATE.unlink()


if __name__ == "__main__":
    {"create": create, "edit": edit, "check": check, "record": record, "cleanup": cleanup}[sys.argv[1]](*sys.argv[2:])
