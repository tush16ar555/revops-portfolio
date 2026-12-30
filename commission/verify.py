"""Recomputes every scenario total from the CSVs with pandas, reading only the Inputs tab, and compares with the workbook.
Usage: python3 verify.py <data_dir> <workbook.xlsx>"""
import sys, numpy as np, pandas as pd
from openpyxl import load_workbook
D, X = sys.argv[1:]; wb = load_workbook(X, data_only=True); I, S = wb["Inputs"], wb["Summary"]
def block(label):
    r = next(c.row for c in I["A"] if c.value == label) + 1; o = []
    while isinstance(I.cell(r, 1).value, (int, float)): o.append((I.cell(r, 1).value, I.cell(r, 2).value)); r += 1
    return o
tiers, bands = block("Attainment from"), block("Gross margin from")
team = pd.read_csv(f"{D}/teams.csv").set_index("team_id").team_name
rates = {}; r = 12
while I.cell(r, 2).value is not None: rates[I.cell(r, 1).value] = [I.cell(r, c).value for c in (2, 3, 4)]; r += 1
h = next(c.row for c in I["A"] if c.value == "Assumption")
d = pd.read_csv(f"{D}/deals.csv"); d = d[d.status == "won"].copy(); d["q"] = pd.PeriodIndex(d.close_date, freq="Q").astype(str)
q = pd.read_csv(f"{D}/quotas.csv").merge(pd.read_csv(f"{D}/sellers.csv")[["seller_id", "team_id"]]); q["team"] = q.team_id.map(team)
lo, hi, cap = I["B5"].value, I["B6"].value, I["B7"].value
q = q[q.quarter_id.between(lo, hi)]; d = d[d.q.between(lo, hi)]
worst = 0; row = next(c.row for c in S["A"] if c.value == "Scenario") + 1
for c in range(2, 20):
    if I.cell(h, c).value is None: break
    vol, dd, dq, dc = (I.cell(h + k, c).value for k in (1, 2, 3, 4))
    nd = np.where(d.discount_pct > cap, np.maximum(d.discount_pct + min(dd, 0), 0), np.clip(d.discount_pct + dd, 0, cap))
    a = d.amount_usd - d.list_price_usd * (nd - d.discount_pct); gp = a - d.cost_usd * (1 + dc)
    mult = pd.Series(1.0, index=d.index)
    for t, m in bands: mult[(gp / a).clip(lower=0) >= t] = m
    g = pd.DataFrame(dict(seller_id=d.seller_id, quarter_id=d.q, a=a, gp=gp, cr=gp.clip(lower=0) * mult)).groupby(["seller_id", "quarter_id"]).sum().mul(1 + vol).reset_index()
    m = q.merge(g, how="left").fillna(0); quota = m.quota_usd * (1 + dq)
    R = np.array([rates[t] for t in m.team]); acc = 0
    for i, (t, k) in enumerate(tiers):
        top = tiers[i + 1][0] if i + 1 < len(tiers) else 1e9
        acc = acc + k * (np.minimum(m.a, top * quota) - t * quota).clip(lower=0)
    mine = [(R[:, 0] * m.a).sum(), (R[:, 1] * acc).sum(), (R[:, 2] * m.cr).sum(), m.a.sum(), m.gp.sum()]
    book = [S.cell(row, k).value for k in range(2, 7)]
    diff = max(abs(x - y) for x, y in zip(mine, book)); worst = max(worst, diff)
    print(f"{I.cell(h, c).value:20s}", *[f"{x:13,.0f}" for x in mine], f"max diff {diff:.2f}"); row += 1
print("PASS" if worst < 1 else "FAIL")
