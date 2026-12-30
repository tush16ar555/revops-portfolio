"""Build the five Tallowmere workflows in HubSpot through the workflows API (beta, version 2027-03).

  python3 hubspot_workflows.py build                 create or update the five drafts, then validate them
  python3 hubspot_workflows.py build --waits test    same, with every wait cut to a few minutes
  python3 hubspot_workflows.py publish               turn the current drafts on
  python3 hubspot_workflows.py status                list them

Needs HUBSPOT_SERVICE_KEY with workflows.all.read, .write and .publish, and crm.objects.owners.read.

Guard: every start rule also needs "Tallowmere ID is unknown". All imported records have one, so the
workflows only act on records added after the import. A live company would remove GUARD.

Workflow 4 updates the deal's company. HubSpot keeps that link inside the draft and the API cannot
create it, so workflow 4 must exist first: make a deal workflow on screen with an "Edit record" step
on "All associated companies", and give it the name below. The script reuses the link it finds.
"""
import argparse, json, os, sys, time, urllib.error, urllib.request

BASE = "https://api.hubapi.com"
W = "/automation/workflows/2027-03-beta/workflows"
NAMES = {1: "Tallowmere 1 Lead routing", 2: "Tallowmere 2 Stale-deal alert", 3: "Tallowmere 3 Missing-field task",
         4: "Tallowmere 4 Stage-change handoff", 5: "Tallowmere 5 Closed-lost reason"}
TEAMS = {"SMB": ["Umar Greer", "Imani Whitlock", "Rosa Zamora", "Quinn Novak"],
         "Mid-Market": ["Oscar Varga", "Chloe Okafor", "Bruno Sato", "Jonas Abara"],
         "Enterprise": ["Samir Nakamura", "Wes Fontaine", "Felix Kowal", "Kira Kaplan"]}
WAITS = {"real": {"stale": (3, "DAYS"), "field": (2, "DAYS"), "lost": (1, "DAYS"), "later": (90, "DAYS")},
         "test": {k: (4, "MINUTES") for k in ("stale", "field", "lost", "later")}}
STALE_DAYS = 21


def api(method, path, body=None):
    req = urllib.request.Request(BASE + path, method=method, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Authorization": "Bearer " + os.environ["HUBSPOT_SERVICE_KEY"],
                                          "Content-Type": "application/json"})
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                raw = r.read()
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as e:
            text = e.read().decode(errors="replace")
            if e.code in (429, 502, 503) and attempt < 5:
                time.sleep(2 ** attempt)
                continue
            raise SystemExit(f"{method} {path} -> {e.code}: {text[:600]}")


# ---- filters
def f(prop, op, typ, **k):
    return {"filterType": "PROPERTY", "property": prop,
            "operation": {"operationType": typ, "operator": op, "includeObjectsWithNoValueSet": False, **k}}


def AND(*fs): return {"filterBranchType": "AND", "filterBranchOperator": "AND", "filterBranches": [], "filters": list(fs)}
def OR(*bs): return {"filterBranchType": "OR", "filterBranchOperator": "OR", "filterBranches": list(bs), "filters": []}
def unknown(p): return f(p, "IS_UNKNOWN", "ALL_PROPERTY")
def known(p): return f(p, "IS_KNOWN", "ALL_PROPERTY")
def is_in(p, *v): return f(p, "IS_ANY_OF", "ENUMERATION", values=list(v))


def older(p, days=STALE_DAYS):
    # UTC on purpose: HubSpot stores date fields at midnight UTC. With US/Eastern, a deal at exactly 21 days enrolled.
    return f(p, "IS_BEFORE", "TIME_POINT", endpointBehavior="EXCLUSIVE",
             timePoint={"timeType": "INDEXED", "timezoneSource": "CUSTOM", "zoneId": "UTC",
                        "indexReference": {"referenceType": "TODAY"}, "offset": {"days": -days}})


GUARD = unknown("tallowmere_id")

# ---- actions
S = lambda v: {"value": {"type": "STATIC_VALUE", "value": v}}
ENROLLED = {"type": "SINGLE_OBJECT_COORDINATES", "coordinatesToken": "enrolled_object"}


class Flow:
    """Actions are added with a readable key; keys become numeric ids at the end."""

    def __init__(self, obj, owner):
        self.obj, self.owner, self.a, self.ids = obj, owner, [], {}

    def _add(self, key, d):
        self.ids[key] = str(len(self.ids) + 1)
        self.a.append({"id": key, **d})

    def set(self, key, prop, value, nxt=None, target=ENROLLED):
        self._add(key, {"type": "SINGLE_CONNECTION", "actionTypeId": "0-5", "nextId": nxt, "fields": {
            "targetObjectsInputField": {"value": target}, "propertyName": S(prop), "value": S(value)}})

    def task(self, key, subject, body, due_days, nxt=None):
        self._add(key, {"type": "CREATE_TASK", "actionTypeId": "0-3", "nextId": nxt,
                        "fields": {"subject": S(subject), "body": S(body), "taskType": S("TODO"),
                                   "dueTime": {"value": {"type": "RELATIVE_DATETIME", "timeDelay": {"delta": due_days, "timeUnit": "DAYS"}}}},
                        "associations": [{"targetSpec": self.obj, "value": {"type": "ENROLLED_OBJECT"}}],
                        "ownerAssignment": {"type": "CUSTOM", "ownerId": self.owner["id"]}})

    def wait(self, key, w, nxt):
        self._add(key, {"type": "SINGLE_CONNECTION", "actionTypeId": "0-1", "nextId": nxt, "fields": {
            "delay": {"value": {"type": "RELATIVE_DATETIME", "timeDelay": {"delta": w[0], "timeUnit": w[1]}}}}})

    def notify(self, key, subject, body, nxt=None):
        self._add(key, {"type": "SINGLE_CONNECTION", "actionTypeId": "0-9", "nextId": nxt, "fields": {
            "deliveryMethod": S("APP"), "subject": S(subject), "body": S(body),
            "userIds": {"value": {"type": "LIST_INPUT_VALUE", "values": [{"type": "STATIC_VALUE", "value": str(self.owner["userId"])}]}}}})

    def branch(self, key, branches, default=None, default_name="Otherwise"):
        self._add(key, {"type": "CRITERIA_BRANCH", "actionTypeId": "0-39", "defaultNextId": default, "defaultBranchName": default_name,
                        "branches": [{"branchName": n, "nextId": nxt, "criteriaGroups": [
                            {"filterCriteria": [{"targetObject": ENROLLED, "filterBranch": flt}]}]} for n, flt, nxt in branches]})

    def split(self, key, branches):
        self._add(key, {"type": "AB_TEST_BRANCH", "actionTypeId": "0-37",
                        "branches": [{"branchName": n, "percentage": 100 // len(branches), "nextId": nxt} for n, nxt in branches]})

    def done(self):
        def fix(x):
            if isinstance(x, dict):
                return {k: (self.ids[v] if k in ("id", "nextId", "defaultNextId") and v in self.ids else fix(v)) for k, v in x.items()}
            return [fix(v) for v in x] if isinstance(x, list) else x
        # ownerId is not an action id, so it is never touched by fix()
        return fix(self.a)


def stale(open_f):
    # The seller's last contact is the later of HubSpot's own "last contacted" and the imported date.
    # "Last activity date" is not used: a task created by this workflow could count as activity.
    hs, src = "notes_last_contacted", "last_activity_src"
    return OR(AND(open_f, older(hs), older(src)), AND(open_f, older(hs), unknown(src)), AND(open_f, unknown(hs), older(src)),
              AND(open_f, unknown(hs), unknown(src), older("createdate")))


def missing(open_f):
    return OR(*[AND(open_f, x) for x in (unknown("assigned_seller"), unknown("amount"), f("amount", "IS_EQUAL_TO", "NUMBER", value=0),
              unknown("closedate"), unknown("product"), unknown("lead_source"),
              unknown("num_associated_contacts"), f("num_associated_contacts", "IS_EQUAL_TO", "NUMBER", value=0))])


def guarded(flt):
    if flt["filterBranchType"] == "AND":
        return {**flt, "filters": flt["filters"] + [GUARD]}
    return {**flt, "filterBranches": [guarded(b) for b in flt["filterBranches"]]}


def definitions(stages, owner, w, company_target):
    OPEN = is_in("dealstage", *[stages[s] for s in ("Discovery", "Solution Fit", "Proposal", "Negotiation")])
    WON, LOST = is_in("dealstage", stages["Closed Won"]), is_in("dealstage", stages["Closed Lost"])
    out = {}

    x = Flow("0-1", owner)
    x.branch("seg", [(s, AND(is_in("segment", s)), "split " + s) for s in TEAMS], "review", "No segment")
    for s, people in TEAMS.items():
        x.split("split " + s, [(p, "to " + p) for p in people])
        for p in people:
            x.set("to " + p, "assigned_seller", p, "routed")
    x.set("routed", "routing_status", "Routed", "first")
    x.task("first", "First contact", "New lead. The assigned seller contacts them today.", 0)
    x.set("review", "routing_status", "Needs review", "ops")
    x.task("ops", "Sales Operations: set the segment", "This lead has no segment. Set it, then clear Routing status.", 0)
    out[1] = ("0-1", AND(is_in("lifecyclestage", "lead"), unknown("assigned_seller"), unknown("routing_status")), "EVERY_TIME", x)

    x = Flow("0-3", owner)
    x.set("s1", "activity_check", "Needs seller", "t1")
    x.task("t1", "Contact the buyer, or close the deal", "No contact with the buyer for more than 21 days.", 2, "w1")
    x.wait("w1", w["stale"], "b1")
    x.branch("b1", [("Still no contact", stale(OPEN), "s2")], "s3", "Contacted or closed")
    x.set("s2", "activity_check", "Needs manager", "n1")
    x.notify("n1", "Deal still has no buyer contact", "The seller was asked 3 days ago and nothing has been logged.")
    x.set("s3", "activity_check", "Clean")
    out[2] = ("0-3", stale(OPEN), "EVERY_TIME", x)

    x = Flow("0-3", owner)
    x.set("s1", "field_check", "Needs seller", "who")
    x.branch("who", [("Has a seller", AND(known("assigned_seller")), "t1")], "t2", "No seller")
    fields = "Check assigned seller, amount, close date, product, lead source and main contact. An amount of 0 counts as missing."
    x.task("t1", "Seller: fill in the missing fields", fields, 1, "w1")
    x.task("t2", "Sales Operations: assign a seller", fields, 1, "w1")
    x.wait("w1", w["field"], "b1")
    x.branch("b1", [("Still missing", missing(OPEN), "s2")], "s3", "Complete or closed")
    x.set("s2", "field_check", "Needs manager", "n1")
    x.notify("n1", "Deal still has missing fields", "The task was created 2 days ago and a required field is still empty.")
    x.set("s3", "field_check", "Clean")
    out[3] = ("0-3", missing(OPEN), "EVERY_TIME", x)

    x = Flow("0-3", owner)
    x.set("c", "lifecyclestage", "customer", "h", target=company_target)
    x.set("h", "handoff_done", "Yes", "b")
    x.branch("b", [("Has a contact", AND(f("num_associated_contacts", "IS_GREATER_THAN", "NUMBER", value=0)), "t1")], "t2", "No contact")
    x.task("t1", "Customer Success: book the kickoff", "New customer. Product, amount and contact are on the deal.", 5)
    x.task("t2", "Seller: add the main contact, then hand over", "The deal was won without a contact.", 1)
    out[4] = ("0-3", AND(WON, unknown("handoff_done")), "ONCE", x)

    x = Flow("0-3", owner)
    x.branch("b1", [("No reason", AND(unknown("lost_reason")), "t1")], "b3", "Has a reason")
    x.task("t1", "Seller: choose a lost reason", "The deal was closed as lost without a reason.", 1, "w1")
    x.wait("w1", w["lost"], "b2")
    x.branch("b2", [("Still no reason", AND(LOST, unknown("lost_reason")), "n1"), ("Reason added", AND(LOST, known("lost_reason")), "b3")],
             None, "Reopened")
    x.notify("n1", "Lost deal still has no reason", "The seller was asked yesterday and the reason is still empty.")
    x.branch("b3", [("No decision or Timing", AND(is_in("lost_reason", "No decision", "Timing")), "w2")], None, "Other reason")
    x.wait("w2", w["later"], "b4")
    x.branch("b4", [("Still lost", AND(LOST), "t2")], None, "Reopened")
    x.task("t2", "Seller: check whether the buyer is ready", "Lost 90 days ago on timing or no decision.", 1)
    out[5] = ("0-3", AND(LOST), "EVERY_TIME", x)
    return out


def existing():
    return {r["name"]: r["id"] for r in api("GET", W + "?limit=100")["results"] if not r.get("archived")}


def find_company_target(wid):
    for a in api("GET", f"{W}/{wid}")["actions"]:
        t = (a.get("fields", {}).get("targetObjectsInputField") or {}).get("value", {})
        if t.get("coordinatesToken", "").startswith("fetched_objects."):
            return {"type": t["type"], "coordinatesToken": t["coordinatesToken"]}
    raise SystemExit("Workflow 4 has no link to the company. See the note at the top of this file.")


def build(waits):
    have = existing()
    if NAMES[4] not in have:
        raise SystemExit(f"Create a draft called '{NAMES[4]}' on screen first. See the note at the top of this file.")
    pipe = next(p for p in api("GET", "/crm/v3/pipelines/deals")["results"] if p["label"] == "New Business")
    owner = api("GET", "/crm/v3/owners")["results"][0]
    defs = definitions({s["label"]: s["id"] for s in pipe["stages"]}, owner, WAITS[waits], find_company_target(have[NAMES[4]]))
    bad = 0
    for n, (obj, flt, behaviour, flow) in defs.items():
        body = {"name": NAMES[n], "actions": flow.done(), "startActionId": "1", "triggerCriteria": {
            "objectTypeId": obj, "runSettings": {"runBehavior": behaviour}, "triggers": [{
                "triggerTypeIdentifier": "filter_criteria_met", "objectTypeId": obj,
                "requiredFilter": AND(f("subTriggerType", "IS_EQUAL_TO", "STRING", value="custom_criteria")), "additionalFilter": guarded(flt)}]}}
        r = api("PUT", f"{W}/{have[NAMES[n]]}", body) if NAMES[n] in have else api("POST", W, body)
        # HubSpot drops fields it does not know without an error, so compare what it kept
        lost = [(a["id"], k) for a, b in zip(body["actions"], r["actions"]) for k in a.get("fields", {}) if k not in b.get("fields", {})]
        v = api("POST", f"{W}/{r['id']}/validate", {})
        errs = v["workflowErrors"] + v["actionErrors"] + v["orphanedActionErrors"]
        bad += bool(errs or lost or len(r["actions"]) != len(body["actions"]))
        print(f"{r['id']}  {NAMES[n]}: {len(r['actions'])} steps, waits={waits},", "valid" if v["valid"] and not lost else f"PROBLEM {errs} dropped={lost}")
    return bad


def publish():
    for name, wid in sorted(existing().items()):
        if name in NAMES.values():
            print(name, json.dumps(api("POST", W + "/publish/async", {"flowId": wid, "requestType": "PUBLISH"})))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("step", choices=["build", "publish", "status"])
    p.add_argument("--waits", choices=["real", "test"], default="real")
    a = p.parse_args()
    if a.step == "build":
        sys.exit(build(a.waits))
    if a.step == "publish":
        publish()
    else:
        for name, wid in sorted(existing().items()):
            d = api("GET", f"{W}/{wid}")
            print(wid, name, "published" if d["published"] else "draft", "revision", d["revisionNumber"])
