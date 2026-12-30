"""Audits data/crm_import_messy.csv, fixes it, and writes the files HubSpot will load.

Two passes, kept apart on purpose:
  1. Detect. Uses only the import file and the seller list. No other table is opened.
  2. Fix. Uses the file first (reformatting, or the twin row of a duplicate). Only what
     the file cannot answer is looked up in the source system by deal ID.
Nothing is guessed. If neither source has a valid answer, the deal goes on the seller list.

Run: python3 audit.py     Output: ../import/
"""
import csv, pathlib, re
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA, OUT = ROOT.parent / "data", ROOT / "import"
AS_OF = date(2026, 10, 28)
NO_ACTIVITY_DAYS = 30
STAGES = {"S1": "Discovery", "S2": "Solution Fit", "S3": "Proposal", "S4": "Negotiation"}
SOURCES = ["Organic Search", "Paid Search", "Paid Social", "Webinar", "Content Syndication", "Partner Referral", "Events", "Outbound"]


def read(name):
    with (DATA / f"{name}.csv").open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(name, rows, cols):
    with (OUT / name).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def squash(s):
    return re.sub(r"\s+", " ", s).strip()


def norm_company(s):
    return re.sub(r"[,.]?\s*(inc|llc|ltd)\.?$", "", squash(s).lower())


def parse_date(s):
    for f in ("%Y-%m-%d", "%m/%d/%Y"):
        try:
            return datetime.strptime(s.strip(), f).date()
        except ValueError:
            pass


def parse_money(s):
    try:
        return float(re.sub(r"[$,\s]", "", s))
    except ValueError:
        return None


EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]+$")
messy = read("crm_import_messy")
sellers = {s["seller_name"]: s for s in read("sellers")}
log = []
issues = defaultdict(dict)  # source_row -> field -> issue


def flag(r, field, issue, breaks_rule=""):
    issues[r["source_row"]][field] = (issue, breaks_rule)


# ---------- pass 1: detect, from the file alone ----------
groups = defaultdict(list)
for r in messy:
    groups[(r["domain"].lower().strip(), norm_company(r["company"]), squash(r["deal_name"]).lower())].append(r)
twin = {}
for g in groups.values():
    if len(g) > 1:
        g.sort(key=lambda r: (r["deal_ref"] == "", int(r["source_row"])))
        for extra in g[1:]:
            twin[extra["source_row"]] = g[0]
            twin.setdefault("of" + g[0]["source_row"], extra)

for r in messy:
    if r["source_row"] in twin:
        flag(r, "deal", "duplicate deal", "duplicate")
    elif not r["deal_ref"]:
        flag(r, "deal_ref", "no deal ID and no matching row")
    if squash(r["company"]) != r["company"] or r["company"].isupper() or re.search(r"\b(Inc|LLC|Ltd)\.?$", r["company"]):
        flag(r, "company", "company name variant")
    if not r["contact_email"].strip():
        flag(r, "contact_email", "email missing")
    elif not EMAIL.match(r["contact_email"].lower()):
        flag(r, "contact_email", "email invalid")
    elif r["contact_email"] != r["contact_email"].lower():
        flag(r, "contact_email", "email in capitals")
    o = squash(r["owner"])
    if not o:
        flag(r, "owner", "owner missing", "owner")
    elif o not in sellers or sellers[o]["end_date"]:
        flag(r, "owner", "owner unknown or has left", "owner")
    if r["stage"] not in STAGES.values():
        flag(r, "stage", "stage missing" if not r["stage"].strip() else "stage not in the pipeline", "stage")
    v = parse_money(r["amount"])
    if not v or v <= 0:
        flag(r, "amount", "amount missing" if v is None else "amount is zero", "amount")
    elif not re.fullmatch(r"\d+(\.\d+)?", r["amount"]):
        flag(r, "amount", "amount stored as text")
    for c in ("create_date", "close_date"):
        p = parse_date(r[c])
        if p is None:
            flag(r, c, "date missing or unreadable", "close date" if c == "close_date" else "")
        elif c == "close_date" and p < AS_OF:
            flag(r, c, "close date in the past", "close date")
        elif not re.fullmatch(r"\d{4}-\d\d-\d\d", r[c]):
            flag(r, c, "date in US format")
    if r["lead_source"] not in SOURCES:
        ok = squash(r["lead_source"].replace("_", " ")).title() in SOURCES
        flag(r, "lead_source", "lead source spelled differently" if ok else "lead source unknown")

# ---------- pass 2: fix ----------
deals = {d["deal_id"]: d for d in read("deals")}
accounts = {a["account_id"]: a for a in read("accounts")}
contacts = {c["contact_id"]: c for c in read("contacts")}
products = {p["product_id"]: p["product_name"] for p in read("products")}
seller_name = {s["seller_id"]: s["seller_name"] for s in sellers.values()}
last_act = {}
for a in read("activities"):
    if a["deal_id"]:
        last_act[a["deal_id"]] = max(last_act.get(a["deal_id"], ""), a["activity_at"][:10])

clean, todo = {}, defaultdict(list)


def fixed(r, field, value, how, note=""):
    raw = r.get(field, "")
    log.append({"source_row": r["source_row"], "deal_id": r["deal_ref"] or twin[r["source_row"]]["deal_ref"], "field": field,
                "issue": issues[r["source_row"]][field][0], "hygiene_rule": issues[r["source_row"]][field][1],
                "before": raw, "after": value, "fixed_from": how, "note": note})
    return value


for r in messy:
    iss = issues[r["source_row"]]
    if "deal" in iss:
        other = "; ".join(x[0] for f, x in iss.items() if f not in ("deal", "deal_ref"))
        fixed(r, "deal", "merged", "file", f"same company, domain and deal name as row {twin[r['source_row']]['source_row']}" + (f". Also on this row: {other}" if other else ""))
        continue
    src, c = deals[r["deal_ref"]], dict(r)
    t = twin.get("of" + r["source_row"])
    seg = src["segment"]
    for f, (issue, _) in iss.items():
        if f == "company":
            n = re.sub(r"[,.]?\s*(Inc|LLC|Ltd)\.?$", "", squash(r["company"]))
            c[f] = fixed(r, f, n.title() if n.isupper() else n, "file")
        elif f == "contact_email":
            e = r["contact_email"].lower().strip().replace(" at ", "@")
            if EMAIL.match(e):
                c[f] = fixed(r, f, e, "file")
            else:
                c[f] = fixed(r, f, contacts[src["contact_id"]]["email"], "source system")
        elif f in ("owner", "stage", "close_date", "amount"):
            if f == "amount" and issue == "amount stored as text":
                c[f] = fixed(r, f, f"{parse_money(r[f]):.2f}", "file")
                continue
            if t is not None and f not in issues[t["source_row"]]:
                c[f] = fixed(r, f, t[f], "file", f"copied from its duplicate, row {t['source_row']}")
                continue
            v = {"owner": seller_name[src["seller_id"]], "stage": STAGES[src["stage_id"]],
                 "close_date": src["close_date"], "amount": f"{float(src['amount_usd']):.2f}"}[f]
            if f == "close_date" and date.fromisoformat(v) < AS_OF:
                c[f] = v
                fixed(r, f, v, "not fixed", "the source system also has a past date; the seller must set it")
                continue
            c[f] = fixed(r, f, v, "source system")
        elif f == "create_date":
            c[f] = fixed(r, f, parse_date(r[f]).isoformat(), "file")
        elif f == "lead_source":
            n = squash(r[f].replace("_", " ")).title()
            c[f] = fixed(r, f, n if n in SOURCES else src["source"], "file" if n in SOURCES else "source system")
    c.update(segment=seg, product=products[src["product_id"]], contact_id=src["contact_id"], account_id=src["account_id"],
             last_activity=last_act.get(r["deal_ref"], ""), amount=f"{float(c['amount']):.2f}")
    clean[r["source_row"]] = c


def activity_fail(last, created):
    """30 days with nothing logged. A deal younger than that has not had 30 days yet."""
    return date.fromisoformat(last or created) < AS_OF - timedelta(days=NO_ACTIVITY_DAYS)


def rules_messy(r):
    out = {x[1] for x in issues[r["source_row"]].values() if x[1]}
    ref = r["deal_ref"] or twin[r["source_row"]]["deal_ref"]
    if activity_fail(last_act.get(ref, ""), parse_date(r["create_date"]).isoformat()):
        out.add("activity")
    return out


def rules_clean(c):
    out = set()
    if c["owner"] not in sellers: out.add("owner")
    if float(c["amount"]) <= 0: out.add("amount")
    if date.fromisoformat(c["close_date"]) < AS_OF: out.add("close date")
    if c["stage"] not in STAGES.values(): out.add("stage")
    if activity_fail(c["last_activity"], c["create_date"]): out.add("activity")
    return out


before = {r["source_row"]: rules_messy(r) for r in messy}
after = {k: rules_clean(c) for k, c in clean.items()}
RULES = [("duplicate", "Duplicate of another open deal"), ("owner", "No owner, or owner has left"), ("amount", "No amount, or zero"),
         ("close date", "Close date missing or in the past"), ("stage", "Stage missing or not in the pipeline"),
         ("activity", "No activity in the last 30 days")]
ba = [{"rule": lab, "before_rows": sum(k in v for v in before.values()), "after_deals": sum(k in v for v in after.values())} for k, lab in RULES]
bf, af = sum(bool(v) for v in before.values()), sum(bool(v) for v in after.values())
ba.append({"rule": "Fails at least one rule", "before_rows": bf, "after_deals": af})
ba.append({"rule": "Open deals checked", "before_rows": len(messy), "after_deals": len(clean)})
ba.append({"rule": "Failure rate", "before_rows": f"{bf/len(messy):.1%}", "after_deals": f"{af/len(clean):.1%}"})
write("before_after.csv", ba, ["rule", "before_rows", "after_deals"])

log.sort(key=lambda x: int(x["source_row"]))
write("audit_log.csv", log, ["source_row", "deal_id", "field", "issue", "hygiene_rule", "before", "after", "fixed_from", "note"])

ASK = {"close date": "Agree a new close date with the buyer, or close the deal", "activity": "Contact the buyer and log it, or close the deal"}
act = [{"seller": c["owner"], "deal_id": c["deal_ref"], "deal_name": c["deal_name"], "stage": c["stage"], "amount": c["amount"],
        "close_date": c["close_date"], "last_activity": c["last_activity"] or "none", "what_to_do": "; ".join(ASK[x] for x in sorted(after[k]))}
       for k, c in clean.items() if after[k]]
act.sort(key=lambda a: (a["seller"], -float(a["amount"])))
write("seller_action_list.csv", act, ["seller", "deal_id", "deal_name", "stage", "amount", "close_date", "last_activity", "what_to_do"])


# ---------- files for HubSpot ----------
def contact_rows(source, email_of):
    seen = {}
    for c in source:
        cid = deals[c["deal_ref"] or twin[c["source_row"]]["deal_ref"]]["contact_id"]
        if cid not in seen:
            seen[cid] = {"tallowmere_id": cid, "firstname": c["contact_first"], "lastname": c["contact_last"], "email": email_of(c), "phone": c["contact_phone"]}
    return list(seen.values())


def rid(r):
    return r["deal_ref"] or "ROW-" + r["source_row"]


DEAL = ["tallowmere_id", "dealname", "dealstage", "amount", "closedate", "assigned_seller", "segment", "lead_source", "product",
        "source_created_date", "last_activity_src", "hygiene_issue", "_company", "_contact"]
COMP, CONT = ["tallowmere_id", "name", "domain", "segment"], ["tallowmere_id", "firstname", "lastname", "email", "phone"]
noon = "T12:00:00Z"
mk = dict(comp=[], deal=[])
for r in messy:
    src = deals[r["deal_ref"] or twin[r["source_row"]]["deal_ref"]]
    dup = r["source_row"] in twin
    cid = f"ROW-{r['source_row']}" if dup else src["account_id"]
    mk["comp"].append({"tallowmere_id": cid, "name": r["company"], "domain": r["domain"], "segment": src["segment"]})
    iss = issues[r["source_row"]]
    mk["deal"].append({"tallowmere_id": rid(r), "dealname": r["deal_name"], "dealstage": r["stage"] if "stage" not in iss else "Discovery",
                       "amount": "" if parse_money(r["amount"]) is None else parse_money(r["amount"]), "closedate": parse_date(r["close_date"]).isoformat() + noon,
                       "assigned_seller": r["owner"], "segment": src["segment"], "lead_source": r["lead_source"] if "lead_source" not in iss else "",
                       "product": products[src["product_id"]], "source_created_date": parse_date(r["create_date"]).isoformat(),
                       "last_activity_src": last_act.get(src["deal_id"], ""),
                       "hygiene_issue": "; ".join(x[0] + (f" ({r['stage'].strip()})" if f == "stage" and r["stage"].strip() else "") for f, x in iss.items()),
                       "_company": cid, "_contact": src["contact_id"]})
write("hubspot_messy_companies.csv", mk["comp"], COMP)
write("hubspot_messy_contacts.csv", contact_rows(messy, lambda r: r["contact_email"].lower() if EMAIL.match(r["contact_email"].lower()) else ""), CONT)
write("hubspot_messy_deals.csv", mk["deal"], DEAL)
cl = list(clean.values())
write("hubspot_clean_companies.csv", list({c["account_id"]: {"tallowmere_id": c["account_id"], "name": c["company"], "domain": c["domain"], "segment": c["segment"]} for c in cl}.values()), COMP)
write("hubspot_clean_contacts.csv", contact_rows(cl, lambda c: c["contact_email"]), CONT)
write("hubspot_clean_deals.csv", [{"tallowmere_id": c["deal_ref"], "dealname": c["deal_name"], "dealstage": c["stage"], "amount": c["amount"],
      "closedate": c["close_date"] + noon, "assigned_seller": c["owner"], "segment": c["segment"], "lead_source": c["lead_source"], "product": c["product"],
      "source_created_date": c["create_date"], "last_activity_src": c["last_activity"], "hygiene_issue": "; ".join(sorted(after[k])),
      "_company": c["account_id"], "_contact": c["contact_id"]} for k, c in clean.items()], DEAL)
write("hubspot_archive.csv", [{"object": o, "tallowmere_id": f"ROW-{r['source_row']}"} for o in ("deals", "companies") for r in messy if r["source_row"] in twin], ["object", "tallowmere_id"])

# ---------- check the result against the source tables ----------
wrong = Counter()
for c in cl:
    s = deals[c["deal_ref"]]
    for f, v in {"owner": seller_name[s["seller_id"]], "stage": STAGES[s["stage_id"]], "amount": f"{float(s['amount_usd']):.2f}", "close_date": s["close_date"],
                 "create_date": s["created_date"], "lead_source": s["source"], "company": accounts[s["account_id"]]["account_name"],
                 "contact_email": contacts[s["contact_id"]]["email"], "domain": accounts[s["account_id"]]["domain"]}.items():
        wrong[f] += c[f] != v

if __name__ == "__main__":
    for b in ba: print(b)
    print("issues", len(log), Counter(x["issue"] for x in log))
    print("fixed from", Counter(x["fixed_from"] for x in log))
    print("rows with any issue", len({x["source_row"] for x in log}))
    print("cells that differ from source after the fix", dict(wrong))
    lab = {"PROPOSAL": "Proposal", "Qualified": "Discovery", "Demo": "Solution Fit", "contract sent": "Negotiation", "Negociation": "Negotiation"}
    s = [x for x in log if x["field"] == "stage" and x["before"].strip()]
    print("stage labels whose obvious mapping is right:", sum(lab[x["before"].strip()] == x["after"] for x in s), "of", len(s))
    print("sellers to act", len(act), sum(float(a["amount"]) for a in act))
