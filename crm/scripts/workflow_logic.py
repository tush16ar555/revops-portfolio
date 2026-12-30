"""Desk check of the five workflow designs. It runs the same enrollment rules, delays and
branches as workflows/WORKFLOWS.md on made-up records with a fake clock.
It proves the logic is complete. It does NOT prove anything about a HubSpot portal.

Run: python3 workflow_logic.py    (writes ../workflows/logic_test_results.csv)
"""
import csv, itertools, pathlib
from datetime import date, timedelta

TODAY = date(2026, 10, 28)
OPEN = ["S1", "S2", "S3", "S4"]
REQUIRED = ["assigned_seller", "amount", "close_date", "product", "lead_source", "contact_id"]
STALE_DAYS, NOTIFY_WAIT, FIELD_WAIT, LOST_WAIT = 21, 3, 2, 1
TEAM = {"SMB": ["smb1", "smb2", "smb3", "smb4"],
        "Mid-Market": ["mm1", "mm2", "mm3", "mm4"],
        "Enterprise": ["ent1", "ent2", "ent3", "ent4"]}


def d(n):
    return TODAY + timedelta(days=n)


class Run:
    """One record moving through one workflow. `edits` maps a day number to property changes
    a person makes while the workflow waits."""

    def __init__(self, rec, edits=None):
        self.r, self.edits, self.day, self.log = dict(rec), dict(edits or {}), 0, []

    def wait(self, days):
        for k in sorted(k for k in self.edits if self.day < k <= self.day + days):
            self.r.update(self.edits[k])
        self.day += days

    def do(self, what):
        self.log.append(f"day {self.day}: {what}")


_rotor = {k: itertools.cycle(v) for k, v in TEAM.items()}


def wf1_lead_routing(run):
    r = run.r
    if r.get("lifecycle") != "lead" or r.get("assigned_seller") or r.get("routing_status"):
        return False
    if r.get("segment") not in TEAM:
        r["routing_status"] = "Needs review"
        run.do("task for Sales Operations: set the segment")
        return True
    r["assigned_seller"] = next(_rotor[r["segment"]])
    r["routing_status"] = "Routed"
    run.do(f"assign to {r['segment']} team")
    run.do("task for seller: first contact today")
    return True


def is_stale(r, day=0):
    last = r.get("last_activity") or r.get("created")
    return r.get("stage") in OPEN and (d(day) - last).days > STALE_DAYS


def wf2_stale_deal(run):
    if not is_stale(run.r):
        return False
    run.r["activity_check"] = "Needs seller"
    run.do("task for seller: contact the buyer or close the deal")
    run.wait(NOTIFY_WAIT)
    if is_stale(run.r, run.day):
        run.r["activity_check"] = "Needs manager"
        run.do("notify manager")
    else:
        run.r["activity_check"] = "Clean"
        run.do("set status Clean")
    return True


def missing(r):
    return [p for p in REQUIRED if not r.get(p)]


def wf3_missing_field(run):
    r = run.r
    if r.get("stage") not in OPEN or not missing(r):
        return False
    r["field_check"] = "Needs seller"
    run.do("task for " + ("seller" if r.get("assigned_seller") else "Sales Operations") + ": fill in " + ", ".join(missing(r)))
    run.wait(FIELD_WAIT)
    if r["stage"] in OPEN and missing(r):
        r["field_check"] = "Needs manager"
        run.do("notify manager")
    else:
        r["field_check"] = "Clean"
        run.do("set status Clean")
    return True


def wf4_won_handoff(run):
    r = run.r
    if r.get("stage") != "S5" or r.get("handoff_done"):
        return False
    r["company_lifecycle"], r["handoff_done"] = "customer", True
    run.do("set company to customer")
    if r.get("contact_id"):
        run.do("task for Customer Success: book kickoff within 5 days")
    else:
        run.do("task for seller: add the main contact, then hand over")
    return True


def wf5_lost_reason(run):
    r = run.r
    if r.get("stage") != "S6":
        return False
    if not r.get("lost_reason"):
        run.do("task for seller: choose a lost reason")
        run.wait(LOST_WAIT)
        if r["stage"] != "S6":
            run.do("exit: deal reopened")
            return True
        if not r.get("lost_reason"):
            run.do("notify manager")
            return True
    if r["lost_reason"] in ("No decision", "Timing"):
        run.wait(90)
        if r["stage"] == "S6":
            run.do("task for seller: check whether the buyer is ready")
    return True


FULL = dict(stage="S2", assigned_seller="smb1", amount=9000, close_date=d(20), product="P1",
            lead_source="Webinar", contact_id="C1", created=d(-40), last_activity=d(-3))


def full(**k):
    return {**FULL, **k}


T = [  # id, workflow, what is tested, record, edits, enrolled?, text that must appear, text that must not
 ("1a", wf1_lead_routing, "New SMB lead goes to the SMB team", dict(lifecycle="lead", segment="SMB"), None, True, ["assign to SMB", "first contact"], []),
 ("1b", wf1_lead_routing, "Lead with no segment goes to Sales Operations", dict(lifecycle="lead", segment=None), None, True, ["set the segment"], ["assign to"]),
 ("1c", wf1_lead_routing, "Lead that already has a seller is left alone", dict(lifecycle="lead", segment="SMB", assigned_seller="smb2"), None, False, [], []),
 ("1d", wf1_lead_routing, "Customer record is not routed", dict(lifecycle="customer", segment="SMB"), None, False, [], []),
 ("2a", wf2_stale_deal, "22 days without activity, nobody acts", full(last_activity=d(-22)), None, True, ["task for seller", "day 3: notify manager"], ["Clean"]),
 ("2b", wf2_stale_deal, "Seller logs a call on day 2", full(last_activity=d(-22)), {2: dict(last_activity=d(2))}, True, ["set status Clean"], ["notify manager"]),
 ("2c", wf2_stale_deal, "Exactly 21 days does not trigger", full(last_activity=d(-21)), None, False, [], []),
 ("2d", wf2_stale_deal, "Closed deal is ignored", full(stage="S6", last_activity=d(-90)), None, False, [], []),
 ("2e", wf2_stale_deal, "No activity ever, created 30 days ago", full(last_activity=None, created=d(-30)), None, True, ["task for seller"], []),
 ("2f", wf2_stale_deal, "Seller closes the deal on day 1", full(last_activity=d(-40)), {1: dict(stage="S6")}, True, ["set status Clean"], ["notify manager"]),
 ("3a", wf3_missing_field, "Amount missing, nobody acts", full(amount=None), None, True, ["fill in amount", "day 2: notify manager"], []),
 ("3b", wf3_missing_field, "Amount filled in on day 1", full(amount=None), {1: dict(amount=9000)}, True, ["set status Clean"], ["notify manager"]),
 ("3c", wf3_missing_field, "Two fields missing, only one fixed", full(amount=None, product=None), {1: dict(amount=9000)}, True, ["fill in amount, product", "notify manager"], []),
 ("3d", wf3_missing_field, "Owner missing goes to Sales Operations", full(assigned_seller=None), None, True, ["task for Sales Operations"], ["task for seller"]),
 ("3e", wf3_missing_field, "Complete deal is ignored", full(), None, False, [], []),
 ("4a", wf4_won_handoff, "Won deal is handed to Customer Success", full(stage="S5"), None, True, ["set company to customer", "book kickoff"], []),
 ("4b", wf4_won_handoff, "Won deal with no contact goes back to the seller", full(stage="S5", contact_id=None), None, True, ["add the main contact"], ["book kickoff"]),
 ("4c", wf4_won_handoff, "Reopened and won again does not hand over twice", full(stage="S5", handoff_done=True), None, False, [], []),
 ("5a", wf5_lost_reason, "No reason given, nobody acts", full(stage="S6"), None, True, ["choose a lost reason", "day 1: notify manager"], []),
 ("5b", wf5_lost_reason, "Reason is Price: nothing to do", full(stage="S6", lost_reason="Price"), None, True, [], ["task", "notify"]),
 ("5c", wf5_lost_reason, "Reason is Timing: follow up after 90 days", full(stage="S6", lost_reason="Timing"), None, True, ["day 90: task for seller"], ["notify"]),
 ("5d", wf5_lost_reason, "Deal reopened before the check", full(stage="S6"), {1: dict(stage="S3")}, True, ["exit: deal reopened"], ["notify"]),
]


def main():
    rows, bad = [], 0
    for tid, fn, name, rec, edits, enrolled, must, mustnot in T:
        run = Run(rec, edits)
        got = fn(run)
        log = "; ".join(run.log)
        ok = got == enrolled and all(m in log for m in must) and not any(m in log for m in mustnot)
        bad += not ok
        rows.append([tid, name, "enrolls" if enrolled else "does not enroll", log or "no actions", "pass" if ok else "FAIL", "not run"])
    # rotation is even
    n = [next(_rotor["Enterprise"]) for _ in range(40)]
    even = all(n.count(s) == 10 for s in TEAM["Enterprise"])
    bad += not even
    rows.append(["1e", "40 Enterprise leads split evenly across 4 sellers", "enrolls", "10 each" if even else str(n), "pass" if even else "FAIL", "not run"])
    rows.sort(key=lambda r: r[0])
    out = pathlib.Path(__file__).resolve().parent.parent / "workflows" / "logic_test_results.csv"
    with out.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["test", "scenario", "expected enrollment", "actions produced", "logic check", "HubSpot test"])
        w.writerows(rows)
    print(f"{len(rows)-bad} of {len(rows)} logic checks pass; 0 run in HubSpot")
    return bad


if __name__ == "__main__":
    raise SystemExit(main())
