"""Reads every deal back from HubSpot and compares it, field by field, with import/hubspot_clean_deals.csv."""
import csv, pathlib, collections
import hubspot_setup as h
h.SEND = True
want = {r["tallowmere_id"]: r for r in h.rows("hubspot_clean_deals.csv")}
pipe = h.get_pipeline(); stage = {s["id"]: s["label"] for s in pipe["stages"]}
F = [k for k in next(iter(want.values())) if k[0] != "_"]
got, after = {}, ""
while True:
    r = h.call("GET", "/crm/v3/objects/deals?limit=100&associations=companies,contacts&properties=" + ",".join(F) + (f"&after={after}" if after else ""))
    for d in r["results"]: got[d["properties"]["tallowmere_id"]] = d
    after = r.get("paging", {}).get("next", {}).get("after")
    if not after: break
bad = collections.Counter(); ex = {}; links = collections.Counter()
for k, w in want.items():
    p = got[k]["properties"]
    for f in F:
        a, b = p.get(f) or "", w[f]
        if f == "dealstage": a = stage[a]
        if f == "amount": a, b = float(a or 0), float(b)
        if f == "closedate": a, b = a[:10], b[:10]
        if a != b: bad[f] += 1; ex[f] = (k, a, b)
    s = got[k].get("associations", {})
    links[tuple(len({x["id"] for x in s.get(o, {}).get("results", [])}) for o in ("companies", "contacts"))] += 1
print("deals", len(got), "missing", len(set(want) - set(got)), "extra", len(set(got) - set(want)))
print("fields that differ", dict(bad), ex); print("(companies, contacts) linked per deal", dict(links))
