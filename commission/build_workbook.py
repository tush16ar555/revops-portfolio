"""Builds the commission plan workbook from the project CSVs.
Usage: python3 build_workbook.py <data_dir> <out.xlsx>
All results in the workbook are live formulas; this script only lays them out."""
import sys, pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.formula import ArrayFormula
from openpyxl.formatting.rule import CellIsRule
from openpyxl.chart import BarChart, ScatterChart, Reference, Series

D, OUT = sys.argv[1], sys.argv[2]
rd = lambda t, **k: pd.read_csv(f"{D}/{t}.csv", **k)
q = rd("quarters", parse_dates=["start_date", "end_date"]); q = q[q.status == "closed"].sort_values("start_date")
teams, prods = rd("teams"), rd("products")
sel = rd("sellers", parse_dates=["hire_date", "end_date"])
quo = rd("quotas"); quo = quo[quo.quarter_id.isin(q.quarter_id)].sort_values(["quarter_id", "seller_id"])
deals = rd("deals", parse_dates=["close_date"])
won = deals[(deals.status == "won") & (deals.close_date <= q.end_date.max())].sort_values(["close_date", "deal_id"])

wb = Workbook()
F = "Arial"
BLUE, GREEN = "0000FF", "008000"
HEAD = PatternFill("solid", fgColor="1F3A5F"); INP = PatternFill("solid", fgColor="FFF9DB"); SUB = PatternFill("solid", fgColor="E8EEF5")
USD = '$#,##0;($#,##0);-'; PCT = '0.0%;(0.0%);-'; X = '0.00"x"'; DT = 'yyyy-mm-dd'
line = Border(bottom=Side(style="thin", color="C9D2DC"))

def put(ws, ref, v, fmt=None, color="000000", bold=False, fill=None, wrap=False, size=10, italic=False):
    c = ws[ref]; c.value = v; c.font = Font(name=F, size=size, bold=bold, color=color, italic=italic)
    if fmt: c.number_format = fmt
    if fill: c.fill = fill
    if wrap: c.alignment = Alignment(wrap_text=True, vertical="top")
    return c
def head(ws, row, vals, col=1):
    for i, v in enumerate(vals):
        c = put(ws, f"{L(col+i)}{row}", v, color="FFFFFF", bold=True, fill=HEAD)
        c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="left" if i == 0 else "center")
def title(ws, t, sub):
    put(ws, "A1", t, bold=True, size=14); put(ws, "A2", sub, italic=True, color="555555")
    ws.sheet_view.showGridLines = False
def sec(ws, row, t): put(ws, f"A{row}", t, bold=True, size=11, color="1F3A5F")
def inp(ws, ref, v, fmt=None): put(ws, ref, v, fmt, color=BLUE, fill=INP)
def widths(ws, d):
    for k, v in d.items(): ws.column_dimensions[k].width = v

names = ["Read me", "Summary", "Inputs", "Fairness", "Behavior", "Pivot", "Calc", "Deals", "Quotas", "Lookups", "Checks"]
S = {n: (wb.active if i == 0 else wb.create_sheet()) for i, n in enumerate(names)}
for n, w in S.items(): w.title = n

# ---------- Lookups
w = S["Lookups"]; title(w, "Lookups", "Reference tables copied from the project data. Do not edit.")
head(w, 4, ["quarter_id", "start_date", "end_date"])
for i, r in enumerate(q.itertuples(), 5):
    put(w, f"A{i}", r.quarter_id); put(w, f"B{i}", r.start_date.to_pydatetime(), DT); put(w, f"C{i}", r.end_date.to_pydatetime(), DT)
nq = len(q); Q0, Q1 = 5, 4 + nq
head(w, 4, ["team_id", "team_name", "segment"], 5)
for i, r in enumerate(teams.itertuples(), 5):
    for c, v in zip("EFG", (r.team_id, r.team_name, r.segment)): put(w, f"{c}{i}", v)
nt = len(teams)
head(w, 4, ["product_id", "product_name", "cost_pct_of_list"], 9)
for i, r in enumerate(prods.itertuples(), 5):
    put(w, f"I{i}", r.product_id); put(w, f"J{i}", r.product_name); put(w, f"K{i}", r.cost_pct_of_list, PCT)
np_ = len(prods)
head(w, 4, ["seller_id", "seller_name", "team_id", "hire_date", "end_date", "target_variable_usd"], 13)
for i, r in enumerate(sel.itertuples(), 5):
    put(w, f"M{i}", r.seller_id); put(w, f"N{i}", r.seller_name); put(w, f"O{i}", r.team_id)
    put(w, f"P{i}", r.hire_date.to_pydatetime(), DT)
    if pd.notna(r.end_date): put(w, f"Q{i}", r.end_date.to_pydatetime(), DT)
    put(w, f"R{i}", r.target_variable_usd, USD)
ns = len(sel); SE = 4 + ns
widths(w, {c: 14 for c in "ABCEFGIJKMNOPQR"})
lk = lambda col, key: f"INDEX(Lookups!${col}$5:${col}${SE},MATCH({key},Lookups!$M$5:$M${SE},0))"

# ---------- Inputs
w = S["Inputs"]; title(w, "Inputs", "Blue text on yellow is an input. Change any of these and every tab recalculates.")
sec(w, 4, "Evaluation")
for r, a, v, n in [(5, "First quarter", q.quarter_id.iloc[-4], "Quarters are paid separately, then summed over this window"),
                   (6, "Last quarter", q.quarter_id.iloc[-1], "Must not be before the first quarter"),
                   (7, "Largest discount a scenario may reach", 0.6, "Stops a discount scenario going past a sensible limit"),
                   (8, "Scenario shown on the Fairness tab", "Base", "Pick any scenario from the table below")]:
    put(w, f"A{r}", a); inp(w, f"B{r}", v, PCT if r == 7 else None); put(w, f"C{r}", n, italic=True, color="555555")
sec(w, 10, "Commission rates by team")
head(w, 11, ["Team", "Flat: % of bookings", "Accelerator: base % of bookings", "Margin plan: % of gross profit", "Reference: on-target rate on bookings", "Reference: same, on gross profit after margin bands"])
import json, os
cfg = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "assumptions.json")))
TR0, TR1 = 12, 11 + nt
for i, t in enumerate(teams.itertuples(), 12):
    put(w, f"A{i}", f"=Lookups!F{i-7}", color=GREEN)
    for c, v in zip("BCD", cfg["rates"][t.team_id]): inp(w, f"{c}{i}", v, PCT)
    tid = f"Lookups!$E{i-7}"
    put(w, f"E{i}", f"=IFERROR(SUMIFS(Quotas!$I:$I,Quotas!$E:$E,{tid},Quotas!$J:$J,1,Quotas!$K:$K,1)/SUMIFS(Quotas!$C:$C,Quotas!$E:$E,{tid},Quotas!$J:$J,1,Quotas!$K:$K,1),0)", PCT)
    seg = f"Deals!$E:$E,Lookups!$G{i-7},Deals!$L:$L,1"
    put(w, f"F{i}", f"=IFERROR(E{i}*SUMIFS(Deals!$H:$H,{seg})/SUMIFS(Deals!$P:$P,{seg}),0)", PCT)
r = TR1 + 1
put(w, f"A{r}", "The reference rate pays a fully ramped seller their target commission at exactly 100% of quota. The rates used are rounded from it.", italic=True, color="555555")
T0 = r + 3; sec(w, T0 - 1, "Accelerator tiers (applied within each quarter, to the part of attainment above each threshold)")
head(w, T0, ["Attainment from", "Multiple of base rate", "Step over previous tier"])
for i, (a, m) in enumerate(cfg["tiers"], T0 + 1):
    inp(w, f"A{i}", a, '0%'); inp(w, f"B{i}", m, X); put(w, f"C{i}", f"=B{i}" if i == T0 + 1 else f"=B{i}-B{i-1}", X)
Ta, Tb = T0 + 1, T0 + len(cfg["tiers"]); TH, ST = f"Inputs!$A${Ta}:$A${Tb}", f"Inputs!$C${Ta}:$C${Tb}"
M0 = Tb + 3; sec(w, M0 - 1, "Margin bands (applied to each deal's gross profit)")
head(w, M0, ["Gross margin from", "Multiple of gross profit rate"])
for i, (a, m) in enumerate(cfg["bands"], M0 + 1): inp(w, f"A{i}", a, '0%'); inp(w, f"B{i}", m, X)
Ma, Mb = M0 + 1, M0 + len(cfg["bands"]); BA, BM = f"Inputs!$A${Ma}:$A${Mb}", f"Inputs!$B${Ma}:$B${Mb}"
C0 = Mb + 3; sec(w, C0 - 1, "Scenarios (each column is one scenario; all are calculated at once)")
scen = cfg["scenarios"]; NS = len(scen); SCL = L(1 + NS)
head(w, C0, ["Assumption"] + [""] * NS)
for j, s in enumerate(scen):
    c = L(2 + j); inp(w, f"{c}{C0}", s["name"]); w[f"{c}{C0}"].alignment = Alignment(wrap_text=True, horizontal="center"); w[f"{c}{C0}"].font = Font(name=F, size=10, bold=True, color=BLUE)
    for k, key in enumerate(["volume", "discount", "quota", "cost"], 1): inp(w, f"{c}{C0+k}", s[key], '0.0%')
w["A%d" % C0].value = "Assumption"
for k, t in enumerate(["Number of deals won, change", "Discount, change in points", "Quotas, change", "Product cost, change"], 1): put(w, f"A{C0+k}", t)
put(w, f"A{C0+5}", "Scenarios change what sellers bring in. They do not predict how a plan would change behavior; the Behavior tab shows what each plan rewards.", italic=True, color="555555")
rowV, rowD, rowQ, rowC = (C0 + k for k in (1, 2, 3, 4))
def param(row, n): return f"INDEX(Inputs!$B${row}:${SCL}${row},{n})"
def dv(ref, **k):
    v = DataValidation(allow_blank=False, showErrorMessage=True, **k); v.errorTitle = "Check this input"; v.error = k.get("prompt") or "Value is outside the allowed range"; w.add_data_validation(v)
    for x in ref: v.add(x)
dv(["B5:B6"], type="list", formula1=f"Lookups!$A${Q0}:$A${Q1}")
dv(["B8"], type="list", formula1=f"$B${C0}:${SCL}${C0}")
dv(["B7", f"B{TR0}:D{TR1}", f"A{Ma}:A{Mb}"], type="decimal", operator="between", formula1="0", formula2="1")
dv([f"A{Ta}:A{Tb}", f"B{Ta}:B{Tb}", f"B{Ma}:B{Mb}"], type="decimal", operator="between", formula1="0", formula2="5")
dv([f"B{rowV}:{SCL}{rowV}", f"B{rowQ}:{SCL}{rowC}"], type="decimal", operator="between", formula1="-0.9", formula2="3")
dv([f"B{rowD}:{SCL}{rowD}"], type="decimal", operator="between", formula1="-0.5", formula2="0.5")
widths(w, {"A": 38, **{L(i): 17 for i in range(2, 2 + max(NS, 6))}}); w.row_dimensions[11].height = 44; w.row_dimensions[C0].height = 32
w.freeze_panes = "A4"
QS = f"INDEX(Lookups!$B${Q0}:$B${Q1},MATCH(Inputs!$B$5,Lookups!$A${Q0}:$A${Q1},0))"
QE = f"INDEX(Lookups!$C${Q0}:$C${Q1},MATCH(Inputs!$B$6,Lookups!$A${Q0}:$A${Q1},0))"

# ---------- Deals
w = S["Deals"]; base = ["deal_id", "seller_id", "close_date", "product_id", "segment", "list_price_usd", "discount_pct", "amount_usd", "cost_usd", "source"]
hd = base + ["Quarter", "In window", "Gross margin", "Product"]
for s in scen: hd += [f"Bookings: {s['name']}", f"Margin credit: {s['name']}"]
head(w, 1, hd); w.row_dimensions[1].height = 58
for i, r in enumerate(won[base].itertuples(index=False), 2):
    for j, v in enumerate(r, 1):
        put(w, f"{L(j)}{i}", v.to_pydatetime() if j == 3 else v, {3: DT, 6: USD, 7: PCT, 8: USD, 9: USD}.get(j))
    put(w, f"K{i}", f"=INDEX(Lookups!$A${Q0}:$A${Q1},MATCH(C{i},Lookups!$B${Q0}:$B${Q1},1))")
    put(w, f"L{i}", f"=IF(AND(C{i}>={QS},C{i}<={QE}),1,0)")
    put(w, f"M{i}", f"=IF(H{i}=0,0,(H{i}-I{i})/H{i})", PCT)
    put(w, f"N{i}", f"=VLOOKUP(D{i},Lookups!$I$5:$K${4+np_},2,FALSE)")
    for n in range(1, NS + 1):
        a, b = L(13 + 2 * n), L(14 + 2 * n); sc = L(1 + n)
        put(w, f"{a}{i}", f"=H{i}-F{i}*(MEDIAN(0,G{i}+Inputs!${sc}${rowD},MAX(Inputs!$B$7,G{i}))-G{i})", USD)
        gp = f"({a}{i}-I{i}*(1+Inputs!${sc}${rowC}))"
        put(w, f"{b}{i}", f"=IF({a}{i}<=0,0,MAX(0,{gp})*LOOKUP(MAX(0,{gp}/{a}{i}),{BA},{BM}))", USD)
DE = 1 + len(won)
for j in range(1, 15 + 2 * NS): w.column_dimensions[L(j)].width = 14
w.freeze_panes = "B2"; w.auto_filter.ref = f"A1:{L(14+2*NS)}{DE}"

# ---------- Quotas
w = S["Quotas"]
head(w, 1, ["seller_id", "quarter_id", "quota_usd", "ramp_factor", "Team", "Quarter start", "Quarter end", "Share of quarter employed", "Target commission for the quarter", "Fully ramped", "In window"]); w.row_dimensions[1].height = 44
for i, r in enumerate(quo.itertuples(), 2):
    put(w, f"A{i}", r.seller_id); put(w, f"B{i}", r.quarter_id); put(w, f"C{i}", r.quota_usd, USD); put(w, f"D{i}", r.ramp_factor, '0.00')
    put(w, f"E{i}", "=" + lk("O", f"A{i}"))
    put(w, f"F{i}", f"=VLOOKUP(B{i},Lookups!$A${Q0}:$C${Q1},2,FALSE)", DT); put(w, f"G{i}", f"=VLOOKUP(B{i},Lookups!$A${Q0}:$C${Q1},3,FALSE)", DT)
    en = lk("Q", f"A{i}")
    put(w, f"H{i}", f"=MAX(0,MIN(G{i},IF({en}=0,G{i},{en}))-MAX(F{i},{lk('P', f'A{i}')})+1)/(G{i}-F{i}+1)", PCT)
    put(w, f"I{i}", f"={lk('R', f'A{i}')}/4*H{i}", USD)
    put(w, f"J{i}", f"=IF(D{i}>=1,1,0)"); put(w, f"K{i}", f"=IF(AND(F{i}>={QS},G{i}<={QE}),1,0)")
QN = 1 + len(quo); w.freeze_panes = "A2"
for j in range(1, 12): w.column_dimensions[L(j)].width = 15

# ---------- Calc (long form: scenario x seller x quarter)
w = S["Calc"]
CH = ["Scenario", "Scenario no", "seller_id", "Seller", "Team", "Quarter", "In window", "Ramp factor", "Target commission", "Quota", "Bookings", "Gross profit", "Margin credit", "Attainment", "Flat", "Accelerator", "Margin plan", "Accelerator, cost-matched", "Margin plan, cost-matched", "Flat in window", "Accelerator in window", "Margin plan in window", "Base bookings"]
head(w, 1, CH); w.row_dimensions[1].height = 32
r = 2
rate = lambda col, e: f"INDEX(Inputs!${col}${TR0}:${col}${TR1},MATCH({e},Inputs!$A${TR0}:$A${TR1},0))"
for n in range(1, NS + 1):
    a, b = L(13 + 2 * n), L(14 + 2 * n)
    for i in range(2, QN + 1):
        crit = f"Deals!$B$2:$B${DE},$C{r},Deals!$K$2:$K${DE},$F{r})"
        put(w, f"A{r}", f"=INDEX(Inputs!$B${C0}:${SCL}${C0},B{r})"); put(w, f"B{r}", n)
        put(w, f"C{r}", f"=Quotas!A{i}"); put(w, f"D{r}", "=" + lk("N", f"C{r}"))
        put(w, f"E{r}", f"=INDEX(Lookups!$F$5:$F${4+nt},MATCH(Quotas!E{i},Lookups!$E$5:$E${4+nt},0))")
        put(w, f"F{r}", f"=Quotas!B{i}"); put(w, f"G{r}", f"=Quotas!K{i}"); put(w, f"H{r}", f"=Quotas!D{i}", '0.00'); put(w, f"I{r}", f"=Quotas!I{i}", USD)
        put(w, f"J{r}", f"=Quotas!C{i}*(1+{param(rowQ, f'B{r}')})", USD)
        vol = f"(1+{param(rowV, f'B{r}')})"
        put(w, f"K{r}", f"={vol}*SUMIFS(Deals!${a}$2:${a}${DE},{crit}", USD)
        put(w, f"L{r}", f"=K{r}-{vol}*(1+{param(rowC, f'B{r}')})*SUMIFS(Deals!$I$2:$I${DE},{crit}", USD)
        put(w, f"M{r}", f"={vol}*SUMIFS(Deals!${b}$2:${b}${DE},{crit}", USD)
        put(w, f"N{r}", f"=IF(J{r}<=0,0,K{r}/J{r})", '0%')
        put(w, f"O{r}", f"={rate('B', f'E{r}')}*K{r}", USD)
        put(w, f"P{r}", f"={rate('C', f'E{r}')}*J{r}*SUMPRODUCT((N{r}>{TH})*(N{r}-{TH})*{ST})", USD)
        put(w, f"Q{r}", f"={rate('D', f'E{r}')}*M{r}", USD)
        put(w, f"R{r}", f"=P{r}*Summary!$C$13", USD); put(w, f"S{r}", f"=Q{r}*Summary!$D$13", USD)
        for x, c in zip('TUV', 'OPQ'): put(w, f"{x}{r}", f"={c}{r}*G{r}", USD)
        put(w, f"W{r}", f"=IF(B{r}=1,K{r},0)", USD)
        r += 1
CE = r - 1; w.freeze_panes = "B2"; w.auto_filter.ref = f"A1:W{CE}"
for j in range(1, 24): w.column_dimensions[L(j)].width = 15
cr = lambda c: f"Calc!${c}$2:${c}${CE}"
def tot(col, n, extra=""): return f"SUMIFS({cr(col)},{cr('B')},{n},{cr('G')},1{extra})"

# ---------- Summary
w = S["Summary"]; title(w, "Commission plan comparison", "Tallowmere Systems, a simulated company. Every figure is a live formula driven by the Inputs tab.")
put(w, "A3", '="Window: "&Inputs!B5&" to "&Inputs!B6&". Base scenario unless stated."', italic=True, color="555555")
sec(w, 5, "What each plan costs, before any adjustment")
head(w, 6, ["", "Flat", "Accelerator", "Margin plan"])
rows = [(7, "Total commission", lambda c: tot(c, 1), USD), (8, "Share of bookings", lambda c: f"{{x}}7/{tot('K',1)}", '0.00%'),
        (9, "Share of gross profit", lambda c: f"{{x}}7/{tot('L',1)}", PCT), (10, "Against target commission", lambda c: f"{{x}}7/{tot('I',1)}", PCT),
        (11, "Difference from flat", lambda c: "{x}7-$B$7", USD)]
for rr, t, fn, fm in rows:
    put(w, f"A{rr}", t)
    for x, c in zip("BCD", "OPQ"): put(w, f"{x}{rr}", "=" + fn(c).replace("{x}", x), fm)
sec(w, 12, "Same budget, different shape: scaling factor that makes each plan cost the same as flat in the Base scenario")
put(w, "A13", "Scaling factor")
for x in "BCD": put(w, f"{x}13", f"=IF({x}7=0,0,$B$7/{x}7)", '0.000')
sec(w, 15, "Fairness and incentives, at the same budget")
head(w, 16, ["", "Flat", "Accelerator", "Margin plan", "How to read it"])
# rows filled after Fairness/Behavior are laid out
sec(w, 26, "Commission by scenario, rates as entered")
hdr = ["Scenario", "Flat", "Accelerator", "Margin plan", "Bookings", "Gross profit", "Attainment"]
head(w, 27, hdr)
sec(w, 28 + NS + 1, "Change from Base, at the same Base budget")
R2 = 28 + NS + 2; head(w, R2, ["Scenario", "Flat", "Accelerator", "Margin plan", "Gross profit"])
for n in range(1, NS + 1):
    i = 27 + n; put(w, f"A{i}", f"=INDEX(Inputs!$B${C0}:${SCL}${C0},{n})")
    for x, c in zip("BCDEF", "OPQKL"): put(w, f"{x}{i}", "=" + tot(c, n), USD)
    put(w, f"G{i}", f"=E{i}/{tot('J', n)}", PCT)
    k = R2 + n; put(w, f"A{k}", f"=A{i}")
    for x, y in zip("BCDE", "BCDF"): put(w, f"{x}{k}", f"=IF({y}$28=0,0,{y}{i}/{y}$28-1)", '+0.0%;-0.0%;0.0%')
widths(w, {"A": 62, "B": 16, "C": 16, "D": 16, "E": 16, "F": 16, "G": 14}); w.freeze_panes = "A4"
PAL = ["2A78D6", "EB6834", "1BAF7A"]
def style(ch, t, xt, yt):
    ch.title = t; ch.x_axis.title = xt; ch.y_axis.title = yt; ch.roundedCorners = False; ch.legend.position = "b"
    for o in (ch.title, ch.legend, ch.x_axis.title, ch.y_axis.title):
        if o is not None: o.overlay = False
    ch.x_axis.delete = ch.y_axis.delete = False; ch.height, ch.width = 9, 22
bc = BarChart(); bc.type = "col"; bc.add_data(Reference(w, min_col=2, max_col=4, min_row=27, max_row=27 + NS), titles_from_data=True)
bc.set_categories(Reference(w, min_col=1, min_row=28, max_row=27 + NS)); style(bc, "Commission by scenario, rates as entered", None, "USD")
bc.y_axis.number_format = '$#,##0'; bc.gapWidth = 60
for s_, p in zip(bc.series, PAL): s_.graphicalProperties.solidFill = p
w.add_chart(bc, f"A{R2+NS+2}")

# ---------- Fairness
w = S["Fairness"]; title(w, "Fairness", "Do sellers with similar results get similar pay? All pay figures use the same total budget.")
put(w, "A3", '="Scenario: "&Inputs!B8&". Change it on the Inputs tab."', italic=True, color="555555")
put(w, "A4", "Scenario number"); put(w, "B4", f"=MATCH(Inputs!B8,Inputs!$B${C0}:${SCL}${C0},0)")
FQ = f"{cr('B')},$B$4,{cr('G')},1"
head(w, 6, ["Seller", "Team", "Quota", "Bookings", "Attainment", "Target commission", "Pay: flat", "Pay: accelerator", "Pay: margin", "Flat, % of target", "Accelerator, % of target", "Margin, % of target", "Rank: attainment", "Rank: flat", "Rank: accelerator", "Rank: margin", "Above-quota premium, accelerator"]); w.row_dimensions[6].height = 44
f0, f1 = 7, 6 + ns
for i, s in enumerate(sel.itertuples(), f0):
    k = i - 2
    put(w, f"A{i}", f"=Lookups!N{k}"); put(w, f"B{i}", f"=INDEX(Lookups!$F$5:$F${4+nt},MATCH(Lookups!O{k},Lookups!$E$5:$E${4+nt},0))")
    for x, c in zip("CDFGHI", "JKIORS"): put(w, f"{x}{i}", f"=SUMIFS({cr(c)},{FQ},{cr('C')},Lookups!$M{k})", USD)
    put(w, f"E{i}", f'=IF(C{i}>0,D{i}/C{i},"")', '0%')
    for x, c in zip("JKL", "GHI"): put(w, f"{x}{i}", f'=IF($F{i}>0,{c}{i}/$F{i},"")', '0%')
    for x, c in zip("MNOP", "EJKL"): put(w, f"{x}{i}", f'=IF({c}{i}="","",RANK({c}{i},{c}${f0}:{c}${f1}))', '0')
    put(w, f"Q{i}", f"=SUMIFS({cr('P')},{FQ},{cr('C')},Lookups!$M{k})-{rate('C', f'B{i}')}*D{i}", USD)
g = f1 + 2; sec(w, g, "By team"); head(w, g + 1, ["Team", "Quota", "Bookings", "Attainment", "Target commission", "Flat, % of target", "Accelerator, % of target", "Margin, % of target"])
for t in range(nt):
    i = g + 2 + t; put(w, f"A{i}", f"=Lookups!F{5+t}")
    for x, c in zip("BCE", "CDF"): put(w, f"{x}{i}", f"=SUMIFS(${c}${f0}:${c}${f1},$B${f0}:$B${f1},$A{i})", USD)
    put(w, f"D{i}", f"=IF(B{i}>0,C{i}/B{i},0)", '0%')
    for x, c in zip("FGH", "GHI"): put(w, f"{x}{i}", f"=IF($E{i}>0,SUMIFS(${c}${f0}:${c}${f1},$B${f0}:$B${f1},$A{i})/$E{i},0)", '0%')
tg0, tg1 = g + 2, g + 1 + nt
m = tg1 + 2; sec(w, m, "Fairness measures"); head(w, m + 1, ["Measure", "Flat", "Accelerator", "Margin plan"])
fm = {}
def fr(k, label, fs, fmt):
    global m2; fm[k] = m2; put(w, f"A{m2}", label)
    for x, f in zip("BCD", fs):
        if f.startswith("{"): w[f"{x}{m2}"] = ArrayFormula(f"{x}{m2}", f[1:-1]); w[f"{x}{m2}"].number_format = fmt; w[f"{x}{m2}"].font = Font(name=F, size=10)
        else: put(w, f"{x}{m2}", f, fmt)
    m2 += 1
m2 = m + 2
fr("corr", "Correlation of pay (% of target) with attainment, by seller", [f"=CORREL($E${f0}:$E${f1},{c}${f0}:{c}${f1})" for c in "JKL"], '0.00')
fr("rank", "Average gap between pay rank and attainment rank (places)", [f'{{=AVERAGE(IFERROR(ABS($M${f0}:$M${f1}-{c}${f0}:{c}${f1}),""))}}' for c in "NOP"], '0.0')
fr("gap", "Largest gap between teams in pay (% of target) per point of attainment", [f"{{=MAX({c}{tg0}:{c}{tg1}/$D{tg0}:$D{tg1})-MIN({c}{tg0}:{c}{tg1}/$D{tg0}:$D{tg1})}}" for c in "FGH"], '0.00')
W = f"({cr('B')}=$B$4)*({cr('G')}=1)*({cr('I')}>0)"
fr("low", "Seller-quarters paid under half of target", [f"=SUMPRODUCT({W}*({cr(c)}<0.5*{cr('I')}))" for c in "ORS"], '0')
fr("n", "Seller-quarters in the window", [f"=SUMPRODUCT({W})"] * 3, '0')
fr("med", "Median seller-quarter pay, % of target", [f"{{=MEDIAN(IF({W}=1,{cr(c)}/{cr('I')}))}}" for c in "ORS"], '0%')
ramp = f"SUMIFS({cr('I')},{FQ},{cr('H')},\"<1\")"
fr("ramp", "Pay of sellers still ramping, % of target", [f'=IF({ramp}=0,"none in window",SUMIFS({cr(c)},{FQ},{cr("H")},"<1")/{ramp})' for c in "ORS"], '0%')
fr("prem", "Above-quota premium paid to sellers who finished the window under quota", ["n/a", f'=IF(SUM(Q{f0}:Q{f1})=0,0,SUMPRODUCT((E{f0}:E{f1}<1)*Q{f0}:Q{f1})/SUM(Q{f0}:Q{f1}))', "n/a"], '0%')
fr("top", "Share of all commission paid to the top three sellers", [f"{{=SUM(LARGE({c}{f0}:{c}{f1},{{1,2,3}}))/SUM({c}{f0}:{c}{f1})}}" for c in "GHI"], '0%')
widths(w, {"A": 66, **{L(i): 15 for i in range(2, 18)}}); w.freeze_panes = "B7"

# ---------- Behavior
w = S["Behavior"]; title(w, "Behavior", "What a seller gains or loses from one decision under each plan, at the same total budget.")
sec(w, 4, "Test deal")
put(w, "A5", "Team"); inp(w, "B5", cfg["test"]["team"]); put(w, "A6", "Product"); inp(w, "B6", cfg["test"]["product"])
put(w, "A7", "List price"); inp(w, "B7", cfg["test"]["list"], USD); put(w, "A8", "Discount already agreed"); inp(w, "B8", cfg["test"]["disc"], PCT)
put(w, "A9", "Extra discount being considered"); inp(w, "B9", 0.10, PCT)
put(w, "A10", "Quarterly quota"); inp(w, "B10", cfg["test"]["quota"], USD)
put(w, "A11", "Attainment in a weak quarter"); inp(w, "B11", 0.7, '0%'); put(w, "A12", "Attainment in a strong quarter"); inp(w, "B12", 1.1, '0%')
put(w, "C5", "The deals below are added on top of the attainment shown", italic=True, color="555555")
v = DataValidation(type="list", formula1=f"Lookups!$F$5:$F${4+nt}"); w.add_data_validation(v); v.add("B5")
v = DataValidation(type="list", formula1=f"Lookups!$J$5:$J${4+np_}"); w.add_data_validation(v); v.add("B6")
v = DataValidation(type="decimal", operator="between", formula1="0", formula2="0.6", showErrorMessage=True); w.add_data_validation(v); v.add("B8:B9")
sec(w, 14, "Workings"); head(w, 15, ["", "At current discount", "With extra discount"])
put(w, "A16", "Deal value"); put(w, "B16", "=B7*(1-B8)", USD); put(w, "C16", "=B7*(1-B8-B9)", USD)
put(w, "A17", "Product cost"); put(w, "B17", f"=B7*INDEX(Lookups!$K$5:$K${4+np_},MATCH(B6,Lookups!$J$5:$J${4+np_},0))", USD); put(w, "C17", "=B17", USD)
put(w, "A18", "Gross profit"); put(w, "A19", "Gross margin"); put(w, "A20", "Margin band multiple")
for x in "BC":
    put(w, f"{x}18", f"={x}16-{x}17", USD); put(w, f"{x}19", f"=IF({x}16=0,0,{x}18/{x}16)", PCT); put(w, f"{x}20", f"=LOOKUP(MAX(0,{x}19),{BA},{BM})", X)
rt = lambda c: f"INDEX(Inputs!${c}${TR0}:${c}${TR1},MATCH($B$5,Inputs!$A${TR0}:$A${TR1},0))"
curve = lambda att: f"SUMPRODUCT((({att})>{TH})*(({att})-{TH})*{ST})"
def pay(att, x):  # pay for one extra deal at attainment `att`, deal column x
    return (f"{rt('B')}*{x}16", f"Summary!$C$13*{rt('C')}*$B$10*({curve(f'{att}+{x}16/$B$10')}-{curve(att)})", f"Summary!$D$13*{rt('D')}*MAX(0,{x}18)*{x}20")
sec(w, 22, "What each plan pays"); head(w, 23, ["", "Flat", "Accelerator", "Margin plan", "Company gross profit"])
br = {}
def b(row, key, t, fs, fmt):
    br[key] = row; put(w, f"A{row}", t)
    for x, f in zip("BCDE", fs): put(w, f"{x}{row}", "=" + f, fmt)
b(24, "weak", "Test deal closed in a weak quarter", list(pay("$B$11", "$B")) + ["$B$18"], USD)
b(25, "strong", "Test deal closed in a strong quarter", list(pay("$B$12", "$B")) + ["$B$18"], USD)
b(26, "wdisc", "Same deal in the weak quarter, with the extra discount", list(pay("$B$11", "$C")) + ["$C$18"], USD)
sec(w, 28, "What that rewards"); head(w, 29, ["", "Flat", "Accelerator", "Margin plan", "Company gross profit"])
b(30, "loss", "Lost by giving the extra discount", [f"IF({x}24=0,0,1-{x}26/{x}24)" for x in "BCDE"], PCT)
b(31, "win", "Rise in win chance that would make the discount worthwhile", [f"IF({x}26<=0,0,{x}24/{x}26-1)" for x in "BCDE"], PCT)
b(32, "wait", "Gain from closing in the strong quarter instead of the weak one", [f"IF({x}24=0,0,{x}25/{x}24-1)" for x in "BCDE"], PCT)
put(w, "A33", "Rise in win chance is relative: 25% means, for example, from 40% to 50%. When the seller's figure is below the company's, the seller gains from discounts that cost the company money.", italic=True, color="555555")
sec(w, 35, "Pay by product for the same deal value (current discount)")
head(w, 36, ["Product", "Flat", "Margin plan", "Gross margin"])
for i in range(np_):
    k = 37 + i; put(w, f"A{k}", f"=Lookups!J{5+i}"); put(w, f"D{k}", f"=1-Lookups!K{5+i}/(1-$B$8)", PCT)
    put(w, f"B{k}", f"={rt('B')}*$B$16", USD); put(w, f"C{k}", f"=Summary!$D$13*{rt('D')}*$B$16*MAX(0,D{k})*LOOKUP(MAX(0,D{k}),{BA},{BM})", USD)
P0 = 37 + np_ + 2; sec(w, P0, "Quarterly pay by attainment, for the test team and quota"); head(w, P0 + 1, ["Attainment", "Flat", "Accelerator", "Margin plan"])
for j in range(0, 9):
    k = P0 + 2 + j; put(w, f"A{k}", j * 0.25, '0%'); w[f"A{k}"].alignment = Alignment(horizontal="left")
    put(w, f"B{k}", f"={rt('B')}*$B$10*A{k}", USD); put(w, f"C{k}", f"=Summary!$C$13*{rt('C')}*$B$10*{curve(f'A{k}')}", USD)
    put(w, f"D{k}", f"=Summary!$D$13*{rt('D')}*$B$10*A{k}*MAX(0,$B$19)*$B$20", USD)
sc = ScatterChart(); sc.style = 13
for c, p in zip((2, 3, 4), PAL):
    s_ = Series(Reference(w, min_col=c, min_row=P0 + 2, max_row=P0 + 10), Reference(w, min_col=1, min_row=P0 + 2, max_row=P0 + 10), title=["Flat", "Accelerator", "Margin plan"][c - 2])
    s_.graphicalProperties.line.solidFill = p; s_.graphicalProperties.line.width = 22000; s_.marker.symbol = "none"; s_.smooth = False; sc.series.append(s_)
style(sc, "Quarterly pay by attainment", "Attainment", "USD"); sc.x_axis.number_format = '0%'; sc.y_axis.number_format = '$#,##0'; sc.x_axis.scaling.min = 0; sc.x_axis.scaling.max = 2
w.add_chart(sc, "G4"); widths(w, {"A": 58, "B": 17, "C": 17, "D": 17, "E": 20})

# ---------- Summary rows that quote the other tabs
w = S["Summary"]
for i, (t, sh, row, fmt, note) in enumerate([
    ("Pay tracks attainment (correlation, 1 is perfect)", "Fairness", fm["corr"], '0.00', "Flat scores 1 by design: each team rate is set from quota"),
    ("Largest gap between teams, pay per point of attainment", "Fairness", fm["gap"], '0.00', "Lower is fairer between teams"),
    ("Seller-quarters paid under half of target", "Fairness", fm["low"], '0', "Lower means steadier income"),
    ("Above-quota premium that goes to sellers under quota for the window", "Fairness", fm["prem"], '0%', "High means it rewards timing, not results"),
    ("Pay lost by giving the extra test discount", "Behavior", br["loss"], PCT, None),
    ("Win-chance rise at which the seller prefers to discount", "Behavior", br["win"], PCT, None),
    ("Gain from holding a deal for a stronger quarter", "Behavior", br["wait"], PCT, "Zero means no reason to delay a deal")], 17):
    put(w, f"A{i}", t)
    for x in "BCD": put(w, f"{x}{i}", f"={sh}!{x}{row}", fmt, color=GREEN)
    if note is None:
        note = f'="  Company gross profit: "&TEXT(Behavior!E{row},"0.0%")'
    put(w, f"E{i}", note, italic=True, color="555555")

# ---------- Checks
w = S["Checks"]; title(w, "Checks", "Every line should read OK. Differences are in USD unless stated.")
head(w, 4, ["Check", "Expected", "Found", "Difference", "Result"])
chk = [
 ("Won bookings in the deal list match the Calc tab, all quarters", f"=SUM(Deals!H2:H{DE})", f"=SUMIFS({cr('K')},{cr('B')},1)/(1+Inputs!B{rowV})", 1),
 ("Bookings in the source file match the Deals tab", float(won.amount_usd.sum().round(2)), f"=SUM(Deals!H2:H{DE})", 1),
 ("Quotas in the source file match the Quotas tab", float(quo.quota_usd.sum().round(2)), f"=SUM(Quotas!C2:C{QN})", 1),
 ("Seller and quarter pairs with a won deal but no quota", 0, f"=SUMPRODUCT(--(COUNTIFS(Quotas!A2:A{QN},Deals!B2:B{DE},Quotas!B2:B{QN},Deals!K2:K{DE})=0))", 0),
 ("Deal amount equals list price less discount (deals that do not)", 0, f"=SUMPRODUCT(--(ABS(Deals!F2:F{DE}*(1-Deals!G2:G{DE})-Deals!H2:H{DE})>1))", 0),
 ("Accelerator cost equals flat after matching", "=Summary!B7", f"=SUMIFS({cr('R')},{cr('B')},1,{cr('G')},1)", 1),
 ("Margin plan cost equals flat after matching", "=Summary!B7", f"=SUMIFS({cr('S')},{cr('B')},1,{cr('G')},1)", 1),
 ("Seller view adds up to total flat pay for the chosen scenario", f"=SUM(Fairness!G{f0}:G{f1})", f"=SUMIFS({cr('O')},{cr('B')},Fairness!B4,{cr('G')},1)", 1),
 ("First quarter is not after last quarter", 0, f"=IF({QS}>{QE},1,0)", 0),
 ("Tiers and margin bands start at zero and rise", 0, f"=IF(OR(Inputs!A{Ta}<>0,Inputs!A{Ma}<>0," + ",".join(f"Inputs!A{i}<=Inputs!A{i-1}" for i in [*range(Ta+1, Tb+1), *range(Ma+1, Mb+1)]) + "),1,0)", 0),
 ("Base scenario has no changes", 0, f"=SUMPRODUCT(--(Inputs!B{rowV}:B{rowC}<>0))", 0)]
for i, (t, e, f_, tol) in enumerate(chk, 5):
    put(w, f"A{i}", t); put(w, f"B{i}", e, '#,##0.00'); put(w, f"C{i}", f_, '#,##0.00'); put(w, f"D{i}", f"=C{i}-B{i}", '#,##0.00'); put(w, f"E{i}", f'=IF(ABS(D{i})<={tol},"OK","CHECK")', bold=True)
ce = 4 + len(chk)
w.conditional_formatting.add(f"E5:E{ce}", CellIsRule(operator="equal", formula=['"CHECK"'], font=Font(color="FFFFFF"), fill=PatternFill("solid", bgColor="C0392B")))
widths(w, {"A": 66, "B": 18, "C": 18, "D": 14, "E": 10})
put(S["Summary"], "F3", f'=IF(COUNTIF(Checks!E5:E{ce},"OK")={len(chk)},"All checks pass","Look at the Checks tab")', bold=True)

# ---------- Read me
w = S["Read me"]; title(w, "Commission plan model", "Tallowmere Systems is a simulated company, and all data here is generated.")
rows = [("What it answers", "Should sellers be paid a flat rate, an accelerator above quota, or a rate on gross profit? The Summary tab compares the three on cost, fairness and the behavior each rewards."),
 ("How to use it", "Change the blue cells on yellow, on the Inputs tab and at the top of the Behavior tab. Every scenario and tab recalculates. Example: set the flat rate for one team to 9.0% and watch the Summary."),
 ("Flat", "A fixed share of bookings, set for each team."),
 ("Accelerator", "The same base rate up to quota, then a higher multiple on the part above each threshold. Measured each quarter."),
 ("Margin plan", "A share of each deal's gross profit, with a higher or lower multiple by margin band. Discounts cut the seller's pay faster than they cut deal value."),
 ("Same budget", "Plans that spend different amounts are hard to compare on fairness, so those figures scale the accelerator and margin plans to cost exactly what flat costs in the Base scenario."),
 ("Pivot tab", "Two pivot tables built on the Calc tab. In Google Sheets they update by themselves. In Excel, use Data > Refresh All after changing an input."),
 ("Main limits", "The model replays deals already won and does not predict how sellers would react to a new plan. It leaves out base salary, manager overrides, clawbacks and renewals."),
 ("Rates and terms", "The commission rates, tiers, margin bands and scenario values are assumptions made for this project, not company policy. The Inputs tab shows the on-target rate each one was rounded from."),
 ("Tabs", "Summary, Inputs, Fairness, Behavior and Pivot are for reading. Calc holds one row per scenario, seller and quarter. Deals, Quotas and Lookups hold the source data. Checks reconciles them.")]
for i, (a, t) in enumerate(rows, 4): put(w, f"A{i}", a, bold=True, wrap=True); put(w, f"B{i}", t, wrap=True); w.row_dimensions[i].height = 32
widths(w, {"A": 20, "B": 118})

for n in ("Summary", "Fairness"):
    for row_ in S[n].iter_rows(min_col=2, max_col=4):
        for c in row_:
            if c.value == "n/a" or (isinstance(c.value, str) and (c.value.startswith("=Fairness!") or "none in window" in c.value)): c.alignment = Alignment(horizontal="right")
for n in ("Summary", "Inputs", "Fairness", "Behavior"): S[n].sheet_properties.tabColor = "1F3A5F"
S["Inputs"].sheet_properties.tabColor = "F2C200"
for n, w in S.items():
    w.page_setup.orientation = "landscape"; w.page_setup.fitToWidth = 1; w.page_setup.fitToHeight = 0; w.sheet_properties.pageSetUpPr.fitToPage = True
wb.active = 1
for w in S.values(): w.sheet_view.tabSelected = (w.title == "Summary")
wb.save(OUT)
print("won deals", len(won), "quota rows", len(quo), "calc rows", CE - 1)
