"""Tallowmere Systems data generator. SEALED: contains the planted problems. Usage: generate.py OUT_REVOPS_DIR [seed]"""
import sys, os, json, math, secrets, datetime as dt
from pathlib import Path
import numpy as np, pandas as pd

D0 = dt.date(2024, 10, 1)
def day(d): return (d - D0).days
def date(n): return D0 + dt.timedelta(days=int(n))
QS = []
for i in range(9):
    y, q = 2024 + (3 + i) // 4, (3 + i) % 4 + 1
    s = dt.date(y, 3 * q - 2, 1); e = (dt.date(y + (q == 4), 1 if q == 4 else 3 * q + 1, 1) - dt.timedelta(days=1))
    QS.append((f"{y}Q{q}", day(s), day(e)))
ASOF, END = day(dt.date(2026, 10, 28)), day(dt.date(2026, 12, 31))
WARM = -170
SEGS = ["SMB", "Mid-Market", "Enterprise"]
SRC = ["Organic Search", "Paid Search", "Paid Social", "Webinar", "Content Syndication", "Partner Referral", "Events"]
MIX = np.array([.22, .19, .13, .13, .11, .10, .12])
CONV = dict(zip(SRC, [.28, .25, .19, .25, .17, .43, .27]))
WSRC = dict(zip(SRC, [.2, 0, -.35, 0, -.45, .5, .1])); WSRC["Outbound"] = -.15
CPL = {"Paid Search": 120, "Paid Social": 90, "Webinar": 110, "Content Syndication": 60, "Partner Referral": 150, "Events": 260}
SEGMIX = {"SMB": .56, "Mid-Market": .31, "Enterprise": .13}
MED = {"SMB": [9, 11, 10, 9], "Mid-Market": [17, 22, 19, 17], "Enterprise": [30, 37, 32, 32]}
PRICE = {"SMB": 9500, "Mid-Market": 29000, "Enterprise": 82000}
PROD = [("P1", "Dispatch", .18, .8), ("P2", "Dispatch Plus", .24, 1.1), ("P3", "Fleet Suite", .34, 1.45)]
PMIX = {"SMB": [.6, .32, .08], "Mid-Market": [.3, .45, .25], "Enterprise": [.12, .38, .5]}
WBASE = {"SMB": -.9, "Mid-Market": -1.05, "Enterprise": -1.1}
STG = ["S1", "S2", "S3", "S4"]
CAT = {"S1": "Pipeline", "S2": "Pipeline", "S3": "Best case", "S4": "Commit"}
FIRST = "Ana Ben Carla Dev Elena Farid Grace Hugo Imani Jonas Keiko Liam Mina Noor Oscar Priya Quinn Rosa Samir Tara Umar Vera Wes Ximena Yusuf Zoe Adele Bruno Chloe Diego Esther Felix Gita Hassan Ines Joel Kira Leo Maya Nils".split()
LAST = "Abara Becker Castillo Dahl Eriksen Fofanah Gupta Haddad Ito Jansen Kaplan Lindqvist Moreau Nakamura Okafor Petrov Quiroga Reyes Sato Tanaka Ueda Varga Whitlock Xu Yilmaz Zamora Ashby Brandt Chowdhury Duarte Ellery Fontaine Greer Holm Ivers Juarez Kowal Lund Mbeki Novak".split()
COA = "Alder Birch Cobalt Drift Ember Falcon Granite Harbor Iron Juniper Kestrel Lantern Maple Northgate Orchard Pioneer Quarry Ridge Summit Timber Union Vista Willow Yarrow Zenith Copper Prairie Redwood Silver Tidewater".split()
COB = "Plumbing HVAC Electric Roofing Elevator Pest Landscaping Fire Solar Water Telecom Facilities Glass Refrigeration Security".split()
COC = ["Services", "Group", "Partners", "Co", "Systems", "Works", "Solutions", "Network"]
sig = lambda x: 1 / (1 + math.exp(-x))
def qi(d):
    for i, (_, s, e) in enumerate(QS):
        if s <= d <= e: return i
    return -1

def settings(r):
    z = lambda p, v: 0.0 if r.random() < p else float(v)
    return dict(
        A_surge=dict(source=str(r.choice(["Paid Social", "Webinar", "Content Syndication", "Events"])), start_q=int(r.choice([5, 6])),
                     volume_x=float(r.uniform(1.8, 3.4)), win_logit=-float(r.uniform(.3, 1.3))),
        B_stage=dict(segment=str(r.choice(SEGS)), stage=int(r.choice([1, 2, 3])), start_q=6, slow_x=1 + z(.2, r.uniform(.2, 1.3)), win_logit=-z(.3, r.uniform(.1, .6))),
        C_response=dict(segment=str(r.choice(SEGS)), start_q=int(r.choice([4, 5, 6])), hours_x=1 + z(.3, r.uniform(.8, 5))),
        D_discount=dict(segment=str(r.choice(SEGS)), start_q=int(r.choice([5, 6])), extra=z(.3, r.uniform(.02, .11))),
        E_departures=dict(segment=str(r.choice(SEGS)), n=int(r.choice([0, 1, 2], p=[.3, .4, .3]))),
        F_retention=dict(source=str(r.choice(SRC)), churn_logit=z(.3, r.uniform(.4, 1.5))),
        G_stale=dict(n_sellers=int(r.choice([1, 2, 3])), lag_days=float(r.uniform(15, 40))))

def make_sellers(r, P):
    names = [f"{a} {b}" for a, b in zip(r.permutation(FIRST), r.permutation(LAST))]
    S = []
    def add(seg, hire, newhire): S.append(dict(name=names[len(S)], seg=seg, hire=hire, end=None, new=newhire, skill=float(r.normal(0, .25)), act=float(np.exp(r.normal(0, .18))), lag=float(r.uniform(2, 6)))); return S[-1]
    for seg in SEGS:
        for _ in range(4): add(seg, WARM - int(r.integers(120, 1100)), False)
    def leave(seg, d):
        c = [s for s in S if s["seg"] == seg and s["end"] is None and s["hire"] < d - 200]
        s = c[r.integers(len(c))]; s["end"] = d; add(seg, d + int(r.integers(35, 75)), True)
    leave(SEGS[r.integers(3)], int(r.integers(120, 330)))
    for _ in range(P["E_departures"]["n"]): leave(P["E_departures"]["segment"], int(r.integers(QS[6][1], QS[6][2] - 15)))
    for s in r.permutation([i for i, s in enumerate(S) if s["end"] is None])[:P["G_stale"]["n_sellers"]]: S[s]["lag"] = P["G_stale"]["lag_days"]
    return S

def active(S, seg, d): return [i for i, s in enumerate(S) if s["seg"] == seg and s["hire"] <= d and (s["end"] is None or d < s["end"])]
def wd(d):  # push weekend to Monday
    k = date(d).weekday(); return d + (7 - k if k > 4 else 0)

def simulate(r, P):
    S = make_sellers(r, P); L = []; DL = []
    A, B, C, X = P["A_surge"], P["B_stage"], P["C_response"], P["D_discount"]
    def deal(d, seg, src, seller, lead):
        q = qi(d); e = float(r.normal())
        w = WBASE[seg] + WSRC[src] + S[seller]["skill"] + .6 * e
        if d - S[seller]["hire"] < 180: w -= .35
        if src == A["source"] and q >= A["start_q"]: w += A["win_logit"]
        if seg == B["segment"] and q >= B["start_q"]: w += B["win_logit"]
        won = r.random() < sig(w)
        k = 4 if won else int(r.choice([1, 2, 3, 4], p=[.36, .28, .21, .15]))
        t = d; ent = [d]
        for j in range(k):
            m = MED[seg][j] * math.exp(r.normal(0, .5)) * math.exp(-.08 * e)
            if not won and j == k - 1: m *= 1.7
            if seg == B["segment"] and j == B["stage"] and qi(t) >= B["start_q"]: m *= B["slow_x"]
            t = max(t + 1, wd(t + max(1, round(m)))); ent.append(t)
        # quarter-end pull-in of wins
        pulled = False
        if won:
            for _, s, _e in QS[1:]:
                if s <= t <= s + 12 and r.random() < .4 and s - 2 > ent[-2] + 1:
                    t = s - int(r.integers(1, 6)); t = max(t, ent[-2] + 1); ent[-1] = t; pulled = True
        pi = int(r.choice(3, p=PMIX[seg])); lst = PRICE[seg] * PROD[pi][3] * math.exp(r.normal(0, .42))
        est = round(lst * math.exp(r.normal(.05, .22)), -2); lst = round(lst, -2)
        mu = {"SMB": .07, "Mid-Market": .11, "Enterprise": .15}[seg]
        if seg == X["segment"] and q >= X["start_q"]: mu += X["extra"]
        disc = min(.4, r.beta(mu * 14, (1 - mu) * 14) + (.04 if pulled else 0)); disc = round(disc * 200) / 200
        # owner over time
        own = [(d, seller)]
        en = S[seller]["end"]
        if en is not None and en < t:
            o = [i for i in active(S, seg, en)]; own.append((en, int(o[r.integers(len(o))])))
        lag = lambda x: S[[s for dd, s in own if dd <= x][-1]]["lag"]
        # expected close beliefs
        ex = [(d, wd(d + round(sum(MED[seg]) * .95 * math.exp(r.normal(0, .25)))))]
        ev = {ent[2]: 2} if k >= 3 else {}
        if k >= 4: ev[ent[3]] = 3
        cur = d
        while True:
            nxtpush = ex[-1][1] + 1 + round(r.exponential(lag(cur)))
            es = [x for x in ev if x > cur]
            if es and min(es) <= nxtpush: cur = min(es); rem = sum(MED[seg][ev[cur]:]); new = cur + round(rem * math.exp(r.normal(0, .3)))
            else: cur = nxtpush; new = cur + int(r.integers(12, 42))
            if cur >= t: break
            new = wd(new)
            qq = qi(new)
            if qq >= 0 and r.random() < .25: new = QS[qq][2]
            ex.append((cur, new))
        DL.append(dict(created=d, seg=seg, src=src, own=own, lead=lead, won=won, ent=ent, close=t, pi=pi, est=est, lst=lst, disc=disc, exp=ex, e=e,
                       reason=None if won else str(r.choice(["No decision", "Price", "Competitor", "Poor fit", "Timing"], p=[.34, .2, .2, .12, .14]))))
    for d in range(WARM, END + 1):
        if date(d).weekday() > 4: continue
        g = 1 + .008 * max(d, 0) / 7 * .6; q = qi(d)
        lam = 11.2 * MIX * g
        if q >= A["start_q"]: lam = lam.copy(); lam[SRC.index(A["source"])] *= A["volume_x"]
        for si, src in enumerate(SRC):
            for _ in range(r.poisson(lam[si])):
                seg = str(r.choice(SEGS, p=list(SEGMIX.values()))); o = active(S, seg, d); s = int(o[r.integers(len(o))])
                h = 5 * math.exp(r.normal(0, 1.1))
                if seg == C["segment"] and q >= C["start_q"]: h *= C["hours_x"]
                never = r.random() < .04
                p = CONV[src]; x = math.log(p / (1 - p)) - .28 * math.log(h / 5)
                conv = (not never) and r.random() < sig(x)
                ld = dict(d=d, sec=int(r.integers(8 * 3600, 18 * 3600)), src=src, seg=seg, seller=s, h=None if never else h, conv=False, deal=None)
                mq = d + int(r.integers(0, 6)); ld["mql"] = mq if conv or r.random() < .45 else None
                sq = max(mq, d + math.ceil(h / 24)) + int(r.integers(1, 9)); ld["sql"] = sq if conv or (ld["mql"] is not None and not never and r.random() < .22) else None
                ld["dq"] = d + int(r.integers(10, 60)); L.append(ld)
                if conv:
                    dd = wd(sq + int(r.integers(0, 5)))
                    if dd <= END:
                        o = active(S, seg, dd); s2 = s if s in o else int(o[r.integers(len(o))])
                        ld["conv"] = True; ld["deal"] = len(DL); deal(dd, seg, src, s2, len(L) - 1)
        for _ in range(r.poisson(1.3 * g)):
            seg = str(r.choice(SEGS, p=[.45, .35, .2])); o = active(S, seg, d); deal(d, seg, "Outbound", int(o[r.integers(len(o))]), None)
    return S, L, DL

def famount(x, d=None):
    p = len(x["ent"]) > 3 or (len(x["ent"]) == 4)
    reached = len(x["ent"]) >= 4 and (d is None or d >= x["ent"][2]) # ent[2]=S3 entry when k>=3
    return (x["lst"], x["disc"]) if reached else (x["est"], 0.0)
def amt(x, d=None): l, c = famount(x, d); return round(l * (1 - c), 2)

def try_once(seed):
    r = np.random.default_rng(seed); P = settings(r); S, L, DL = simulate(r, P)
    bk = np.zeros(9); cr = np.zeros(9); op = np.zeros(9)
    for x in DL:
        q = qi(x["close"])
        if x["won"] and q >= 0: bk[q] += amt(x)
        q = qi(x["created"])
        if q >= 0: cr[q] += amt(x)
        for i in range(8):
            m = QS[i][1] + 45
            if x["created"] <= m < x["close"]: op[i] += amt(x, m)
    slope, ic = np.polyfit(np.arange(6), bk[:6], 1); gr = slope / bk[:6].mean()
    if not .015 < gr < .08: return None
    tgt = np.round((ic + slope * np.arange(9)) * r.uniform(.99, 1.03), -4); at = bk / tgt
    ok = cr[7] == cr[:8].max() and op[7] == op[:8].max() and .78 <= at[7] <= .92 and at[:7].min() > .88 and at[:7].max() < 1.15
    return (r, P, S, L, DL, tgt) if ok else None

def met(a): return try_once(list(a)) is not None

def build(seed, out):
    from multiprocessing import Pool
    n = 0
    with Pool(4) as pool_:
        for a in range(1, 4000, 16):
            ok = pool_.map(met, [(seed, k) for k in range(a, a + 16)], chunksize=1)
            if any(ok): n = a + ok.index(True); break
    if not n: sys.exit("no draw met the premise")
    r, P, S, L, DL, tgt = try_once([seed, n])
    # keep window: carried-over deals only if open at window start
    keep = [i for i, x in enumerate(DL) if x["created"] >= 0 or x["close"] > 0]
    keep.sort(key=lambda i: (DL[i]["created"], i)); did = {i: f"D{k+1:05d}" for k, i in enumerate(keep)}
    kl = [i for i, l in enumerate(L) if l["d"] >= 0 or (l["deal"] in did)]; kl.sort(key=lambda i: (L[i]["d"], L[i]["sec"]))
    lid = {i: f"L{k+1:05d}" for k, i in enumerate(kl)}
    order = sorted(range(len(S)), key=lambda i: S[i]["hire"]); sid = {i: f"R{k+1:02d}" for k, i in enumerate(order)}
    # accounts
    combos = [f"{a} {b} {c}" for a in COA for b in COB for c in COC]; combos = list(r.permutation(combos))
    AC = []; CT = []; regs = ["North America", "EMEA", "APAC"]
    def acct(seg, d):
        nm = combos.pop(); emp = int({"SMB": r.integers(8, 100), "Mid-Market": r.integers(100, 1000), "Enterprise": r.integers(1000, 12000)}[seg])
        a = dict(name=nm, seg=seg, emp=emp, reg=str(r.choice(regs, p=[.62, .25, .13])), d=d, dom=nm.lower().replace(" ", "") + ".example", ind=nm.split()[1], busy=-10**6, ct=[]); AC.append(a)
        used = set()
        for _ in range(int(r.choice([1, 2, 3], p=[.35, .4, .25]))):
            while True:
                f, l = str(r.choice(FIRST)), str(r.choice(LAST))
                if (f, l) not in used: break
            used.add((f, l)); a["ct"].append(len(CT))
            CT.append(dict(a=len(AC) - 1, f=f, l=l, d=d, ph=f"+1-555-{r.integers(100,999)}-{r.integers(1000,9999)}", t=str(r.choice(["Operations Manager", "Owner", "IT Director", "Field Service Manager", "COO", "Finance Manager"]))))
        return len(AC) - 1
    legacy = [(acct(str(r.choice(SEGS, p=[.5, .33, .17])), -int(r.integers(180, 1200))), int(r.integers(0, 365))) for _ in range(255)]
    pool = {s: [] for s in SEGS}
    for i in keep:
        x = DL[i]; c = [a for a in pool[x["seg"]] if AC[a]["busy"] < x["created"]]
        if c and r.random() < .3: a = c[r.integers(len(c))]
        else: a = acct(x["seg"], x["created"]); pool[x["seg"]].append(a)
        AC[a]["busy"] = 10**9 if x["won"] else x["close"] + 20; x["a"] = a; x["c"] = int(r.choice(AC[a]["ct"]))
        if x["lead"] is not None: L[x["lead"]]["a"] = a; L[x["lead"]]["c"] = x["c"]
    ao = sorted(range(len(AC)), key=lambda i: AC[i]["d"]); aid = {i: f"A{k+1:05d}" for k, i in enumerate(ao)}
    co = sorted(range(len(CT)), key=lambda i: (CT[i]["d"], i)); cid = {i: f"C{k+1:05d}" for k, i in enumerate(co)}
    # renewals
    RN = []; F = P["F_retention"]
    def renew(a, src, deal, due, arr):
        while due <= END:
            seg = AC[a]["seg"]; p = {"SMB": .17, "Mid-Market": .11, "Enterprise": .07}[seg]; x = math.log(p / (1 - p)) + (F["churn_logit"] if src == F["source"] else 0)
            u = r.random(); ch = sig(x)
            o, m = ("churned", 0) if u < ch else ("contracted", r.uniform(.6, .95)) if u < ch + .08 else ("expanded", r.uniform(1.05, 1.5)) if u < ch + .32 else ("renewed", 1)
            aft = round(arr * m, 2); RN.append(dict(a=a, src=src, deal=deal, due=due, b=arr, aft=aft, o=o))
            if not aft: break
            arr = aft; due += 365
    for a, off in legacy: renew(a, str(r.choice(SRC + ["Outbound"], p=[.2, .15, .1, .1, .08, .14, .1, .13])), None, off, round(PRICE[AC[a]["seg"]] * math.exp(r.normal(0, .45)), -2))
    for i in keep:
        if DL[i]["won"]: renew(DL[i]["a"], DL[i]["src"], i, DL[i]["close"] + 365, amt(DL[i]))
    RN.sort(key=lambda x: x["due"])
    # campaigns
    CP = {}; 
    for i in kl:
        l = L[i]; q = qi(l["d"])
        if l["src"] == "Organic Search" or q < 0: l["cp"] = None; continue
        k = (l["src"], q, int(r.integers(1, 3))); l["cp"] = k; CP.setdefault(k, float(np.exp(r.normal(0, .15))))
    cps = sorted(CP, key=lambda k: (k[1], k[0], k[2])); cpid = {k: f"M{j+1:03d}" for j, k in enumerate(cps)}
    # activities
    ACT = []
    def stamp(d): return dt.datetime.combine(date(d), dt.time()) + dt.timedelta(seconds=int(r.integers(8 * 3600, 18 * 3600)))
    for i in keep:
        x = DL[i]; life = max(1, x["close"] - x["created"])
        rate = 1.25 / 7 * math.exp(.4 * x["e"])
        for d in range(max(0, x["created"]), min(x["close"], END) + 1):
            if date(d).weekday() > 4: continue
            o = [s for dd, s in x["own"] if dd <= d][-1]
            f = 1.4 * S[o]["act"] * (.45 if (not x["won"] and d > x["created"] + .6 * life) else 1)
            for _ in range(r.poisson(rate * f)): ACT.append((stamp(d), o, str(r.choice(["call", "email", "meeting"], p=[.34, .48, .18])), None, i))
    for i in kl:
        l = L[i]
        if l["h"] is None or l["d"] < 0: continue
        t0 = dt.datetime.combine(date(l["d"]), dt.time()) + dt.timedelta(seconds=l["sec"] + int(l["h"] * 3600)); ACT.append((t0, l["seller"], str(r.choice(["call", "email"])), i, None))
        for _ in range(r.poisson(.35)): ACT.append((t0 + dt.timedelta(hours=float(r.uniform(20, 160))), l["seller"], str(r.choice(["call", "email"])), i, None))
    ACT.sort(key=lambda a: (a[0], str(a[3]), str(a[4])))
    # applicants
    hires = [i for i in order if S[i]["new"]]; AP = []
    for i in hires:
        st = S[i]["hire"]; acc = st - int(r.integers(12, 22)); off = acc - int(r.integers(1, 5)); iv = off - int(r.integers(4, 12)); sc = iv - int(r.integers(4, 10))
        AP.append(dict(d=sc - int(r.integers(2, 9)), t=S[i]["seg"], src=str(r.choice(["Referral", "Recruiter", "Job Board", "Careers Page"], p=[.4, .3, .15, .15])), sc=sc, iv=iv, of=off, ac=acc, st=st, s=i))
    pa = {"Referral": (.55, .10), "Recruiter": (.5, .07), "Job Board": (.2, .04), "Careers Page": (.25, .04)}
    while len(AP) < 600:
        src = str(r.choice(["Job Board", "Careers Page", "Recruiter", "Referral"], p=[.52, .23, .14, .11])); d = int(r.integers(0, ASOF - 1)); a = dict(d=d, t=str(r.choice(SEGS)), src=src, sc=None, iv=None, of=None, ac=None, st=None, s=None)
        if r.random() < pa[src][0]:
            a["sc"] = d + int(r.integers(2, 12))
            if r.random() < .4:
                a["iv"] = a["sc"] + int(r.integers(4, 14))
                if r.random() < pa[src][1]: a["of"] = a["iv"] + int(r.integers(4, 14))
        AP.append(a)
    AP.sort(key=lambda a: a["d"])
    apid = {id(a): f"T{k+1:04d}" for k, a in enumerate(AP)}
    share = {s: sum(amt(x) for x in DL if x["won"] and x["seg"] == s and 0 <= x["close"] <= QS[3][2]) for s in SEGS}; tot = sum(share.values())
    TM = {"SMB": "T1", "Mid-Market": "T2", "Enterprise": "T3"}
    mg = [f"{a} {b}" for a, b in zip(["Rowan", "Sasha", "Morgan"], ["Teller", "Okonjo", "Brandvold"])]
    PAY = {"SMB": (52000, 48000), "Mid-Market": (72000, 68000), "Enterprise": (98000, 95000)}

    def dump(cut, path):
        path.mkdir(parents=True, exist_ok=True); T = {}
        ds = lambda d: None if d is None or d > cut else str(date(d))
        ts = lambda t: str(t.replace(microsecond=0))
        T["quarters"] = [dict(quarter_id=q, start_date=str(date(s)), end_date=str(date(e)), status="live" if i == 8 else "closed", company_target_usd=float(tgt[i])) for i, (q, s, e) in enumerate(QS)]
        T["teams"] = [dict(team_id=TM[s], team_name=f"{s} Sales", segment=s, manager_name=m) for s, m in zip(SEGS, mg)]
        T["products"] = [dict(product_id=a, product_name=b, cost_pct_of_list=c) for a, b, c, _ in PROD]
        ap = []
        for a in AP:
            if a["d"] > cut: continue
            g = {k: a[k] if a[k] is not None and a[k] <= cut else None for k in ("sc", "iv", "of", "ac", "st")}
            if g["ac"] is not None: fs = "hired"
            elif g["of"] is not None: fs = "offer_declined" if a["ac"] is None and a["of"] + 7 <= cut else "in_process"
            elif g["iv"] is not None: fs = "rejected_interview" if a["of"] is None and a["iv"] + 10 <= cut else "in_process"
            elif g["sc"] is not None: fs = "rejected_interview" if False else ("rejected_screen" if a["iv"] is None else "in_process")
            else: fs = "rejected_screen" if a["sc"] is None and a["d"] + 14 <= cut else "in_process"
            ap.append(dict(applicant_id=apid[id(a)], applied_date=str(date(a["d"])), team_id=TM[a["t"]], source=a["src"], screened_date=ds(g["sc"]), interviewed_date=ds(g["iv"]), offered_date=ds(g["of"]), accepted_date=ds(g["ac"]), start_date=ds(g["st"]), final_status=fs))
        T["applicants"] = ap
        sa = {a["s"]: apid[id(a)] for a in AP if a["s"] is not None}
        T["sellers"] = [dict(seller_id=sid[i], seller_name=S[i]["name"], team_id=TM[S[i]["seg"]], hire_date=str(date(S[i]["hire"])), end_date=ds(S[i]["end"]), base_salary_usd=PAY[S[i]["seg"]][0], target_variable_usd=PAY[S[i]["seg"]][1], applicant_id=sa.get(i)) for i in order if S[i]["hire"] <= cut]
        qt = []
        for i in order:
            s = S[i]
            for k, (q, a, b) in enumerate(QS):
                st, en = max(a, s["hire"]), min(b + 1, s["end"] if s["end"] is not None else b + 1)
                if en <= st or s["hire"] > cut: continue
                n = k - qi(s["hire"]) if s["new"] else 9; rf = {0: .5, 1: .75}.get(n, 1.0)
                qt.append(dict(seller_id=sid[i], quarter_id=q, quota_usd=round(tgt[k] * share[s["seg"]] / tot * 1.12 / 4 * rf * (en - st) / (b + 1 - a), -3), ramp_factor=rf))
        T["quotas"] = [x for x in qt if x["quota_usd"] > 0]
        LV = [i for i in kl if L[i]["d"] <= cut]; cnt = {}
        for i in LV: cnt[L[i]["cp"]] = cnt.get(L[i]["cp"], 0) + 1
        T["campaigns"] = [dict(campaign_id=cpid[k], campaign_name=f"{k[0]} {QS[k[1]][0]} {'AB'[k[2]-1]}", source=k[0], quarter_id=QS[k[1]][0], cost_usd=round(CPL[k[0]] * CP[k] * cnt[k], -1)) for k in cps if k in cnt]
        T["accounts"] = [dict(account_id=aid[i], account_name=AC[i]["name"], domain=AC[i]["dom"], segment=AC[i]["seg"], industry=AC[i]["ind"], employees=AC[i]["emp"], region=AC[i]["reg"], created_date=str(date(AC[i]["d"]))) for i in ao if AC[i]["d"] <= cut]
        T["contacts"] = [dict(contact_id=cid[i], account_id=aid[CT[i]["a"]], first_name=CT[i]["f"], last_name=CT[i]["l"], email=f"{CT[i]['f']}.{CT[i]['l']}@{AC[CT[i]['a']]['dom']}".lower(), phone=CT[i]["ph"], job_title=CT[i]["t"], created_date=str(date(CT[i]["d"]))) for i in co if CT[i]["d"] <= cut]
        ls = []; cutdt = dt.datetime.combine(date(cut + 1), dt.time())
        rr = np.random.default_rng(seed + 7); lr = rr.choice(regs, size=len(L), p=[.62, .25, .13])
        for i in LV:
            l = L[i]; t0 = dt.datetime.combine(date(l["d"]), dt.time()) + dt.timedelta(seconds=l["sec"]); fr = None if l["h"] is None else t0 + dt.timedelta(seconds=int(l["h"] * 3600))
            fr = fr if fr and fr < cutdt else None; cv = l["conv"] and DL[l["deal"]]["created"] <= cut
            st = "converted" if cv else "disqualified" if not l["conv"] and l["dq"] <= cut else "working" if fr else "new"
            ls.append(dict(lead_id=lid[i], created_at=ts(t0), source=l["src"], campaign_id=cpid.get(l["cp"]), segment=l["seg"], region=AC[l["a"]]["reg"] if cv else lr[i], seller_id=sid[l["seller"]], first_response_at=ts(fr) if fr else None, mql_date=ds(l["mql"]), sql_date=ds(l["sql"]), status=st, account_id=aid[l["a"]] if cv else None, contact_id=cid[l["c"]] if cv else None))
        T["leads"] = ls
        dd = []; hh = []; DV = [i for i in keep if DL[i]["created"] <= cut]
        for i in DV:
            x = DL[i]; cl = x["close"] <= cut; stat = ("won" if x["won"] else "lost") if cl else "open"; at = min(cut, x["close"])
            path_ = [(STG[j], e) for j, e in enumerate(x["ent"][:-1])] + [("S5" if x["won"] else "S6", x["close"])]; path_ = [p for p in path_ if p[1] <= cut]
            l, c = famount(x, at); am = round(l * (1 - c), 2); co_ = round(l * PROD[x["pi"]][2], 2)
            cd = x["close"] if cl else [e for d, e in x["exp"] if d <= cut][-1]; own = [s for d, s in x["own"] if d <= at][-1]
            dd.append(dict(deal_id=did[i], deal_name=f"{AC[x['a']]['name']} - {PROD[x['pi']][1]}", account_id=aid[x["a"]], contact_id=cid[x["c"]], lead_id=lid.get(x["lead"]), seller_id=sid[own], segment=x["seg"], source=x["src"], product_id=PROD[x["pi"]][0], created_date=str(date(x["created"])), close_date=str(date(cd)), stage_id=path_[-1][0], status=stat, list_price_usd=l, discount_pct=c, amount_usd=am, cost_usd=co_, gross_margin_pct=round((am - co_) / am, 4), lost_reason=x["reason"] if stat == "lost" else None))
            for j, (s, e) in enumerate(path_): hh.append(dict(deal_id=did[i], stage_seq=j + 1, stage_id=s, entered_date=str(date(e)), exited_date=str(date(path_[j + 1][1])) if j + 1 < len(path_) else None))
        T["deals"] = dd; T["deal_stage_history"] = hh; sn = []
        for q, a, b in QS:
            for w in range(1, 14):
                d = min(a + 7 * w - 1, b)
                if d > cut: continue
                for i in DV:
                    x = DL[i]
                    if x["created"] <= d < x["close"]:
                        stg = STG[max(j for j, e in enumerate(x["ent"][:-1]) if e <= d)]
                        sn.append(dict(snapshot_date=str(date(d)), quarter_id=q, week_of_quarter=w, deal_id=did[i], seller_id=sid[[s for y, s in x["own"] if y <= d][-1]], stage_id=stg, forecast_category=CAT[stg], amount_usd=amt(x, d), expected_close_date=str(date([e for y, e in x["exp"] if y <= d][-1]))))
        T["pipeline_snapshots"] = sn
        T["activities"] = [dict(activity_id=f"V{k+1:06d}", activity_at=ts(a[0]), seller_id=sid[a[1]], activity_type=a[2], lead_id=lid[a[3]] if a[3] is not None else None, deal_id=did[a[4]] if a[4] is not None else None) for k, a in enumerate(ACT) if a[0] < cutdt]
        T["renewals"] = [dict(renewal_id=f"N{k+1:04d}", account_id=aid[x["a"]], deal_id=did[x["deal"]] if x["deal"] is not None else None, original_source=x["src"], due_date=str(date(x["due"])), arr_before_usd=x["b"], arr_after_usd=x["aft"], outcome=x["o"]) for k, x in enumerate(RN) if x["due"] <= cut]
        for k, v in T.items(): pd.DataFrame(v).to_csv(path / f"{k}.csv", index=False)
        return T
    T = dump(ASOF, out / "data")
    for nm, d in [("week05", QS[8][1] + 34), ("week06", QS[8][1] + 41), ("final", END)]: dump(d, out / "foundation/sealed/live_quarter" / nm)
    messy(r, T, out)
    sealed = out / "foundation/sealed"
    (sealed / "settings.json").write_text(json.dumps(dict(seed=seed, attempt=n, planted=P, sellers={sid[i]: dict(skill=S[i]["skill"], close_date_lag=S[i]["lag"]) for i in order}), indent=1))
    print("done; draws tried:", n)

def messy(r, T, out):
    A = {a["account_id"]: a for a in T["accounts"]}; C = {c["contact_id"]: c for c in T["contacts"]}; S = {s["seller_id"]: s["seller_name"] for s in T["sellers"]}
    SN = dict(S1="Discovery", S2="Solution Fit", S3="Proposal", S4="Negotiation"); rows = []; key = []
    for d in [d for d in T["deals"] if d["status"] == "open"]:
        a, c = A[d["account_id"]], C[d["contact_id"]]
        rows.append(dict(deal_ref=d["deal_id"], deal_name=d["deal_name"], company=a["account_name"], domain=a["domain"], industry=a["industry"], region=a["region"], contact_first=c["first_name"], contact_last=c["last_name"], contact_email=c["email"], contact_phone=c["phone"], owner=S[d["seller_id"]], stage=SN[d["stage_id"]], amount=f"{d['amount_usd']:.2f}", create_date=d["created_date"], close_date=d["close_date"], lead_source=d["source"]))
    n = len(rows); dup = []
    for i in r.choice(n, round(n * r.uniform(.05, .1)), replace=False):
        x = dict(rows[i]); x["company"] = str(r.choice([x["company"].upper(), x["company"] + " Inc.", x["company"].replace(" ", "  ", 1)])); x["contact_email"] = x["contact_email"].upper() if r.random() < .5 else x["contact_email"]; x["deal_ref"] = ""; x["_e"] = [("duplicate", rows[i]["deal_ref"])]; dup.append(x)
    def hit(lo, hi, name, f):
        for i in r.choice(n, round(n * r.uniform(lo, hi)), replace=False):
            old = dict(rows[i]); f(rows[i]); rows[i].setdefault("_e", []).append((name, json.dumps({k: old[k] for k in old if k != "_e" and old[k] != rows[i][k]})))
    hit(.06, .12, "missing_owner", lambda x: x.update(owner=""))
    hit(.03, .08, "missing_amount", lambda x: x.update(amount=str(r.choice(["", "0"]))))
    hit(.05, .12, "stale_close_date", lambda x: x.update(close_date=str(date(ASOF - int(r.integers(20, 150))))))
    hit(.04, .09, "bad_stage_label", lambda x: x.update(stage=str(r.choice(["Demo", "Qualified", "contract sent", "PROPOSAL ", "Negociation", ""]))))
    hit(.05, .1, "date_format", lambda x: x.update(create_date=dt.date.fromisoformat(x["create_date"]).strftime("%m/%d/%Y")))
    hit(.05, .1, "amount_format", lambda x: x.update(amount=f"${float(x['amount'] or 0):,.0f}" if x["amount"] not in ("", "0") else x["amount"]))
    hit(.03, .07, "bad_email", lambda x: x.update(contact_email=str(r.choice(["", x["contact_email"].replace("@", " at "), x["contact_email"].split("@")[0]]))))
    hit(.05, .1, "source_label", lambda x: x.update(lead_source=str(r.choice([x["lead_source"].lower(), x["lead_source"].replace(" ", "_"), "unknown"]))))
    rows += dup; rows = [rows[i] for i in r.permutation(len(rows))]
    for k, x in enumerate(rows): 
        for e, v in x.pop("_e", []): key.append(dict(source_row=k + 1, error=e, original=v))
    df = pd.DataFrame(rows); df.insert(0, "source_row", range(1, len(df) + 1)); df.to_csv(out / "data/crm_import_messy.csv", index=False)
    pd.DataFrame(key).sort_values("source_row").to_csv(out / "foundation/sealed/crm_import_error_key.csv", index=False)

if __name__ == "__main__":
    build(int(sys.argv[2]) if len(sys.argv) > 2 else secrets.randbits(48), Path(sys.argv[1]))
