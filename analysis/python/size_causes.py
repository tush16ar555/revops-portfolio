"""Size each candidate cause in 2026Q3 bookings, with 90% bootstrap ranges. Run after sql/10. Usage: python size_causes.py [out.json]"""
import sys, json, numpy as np, pandas as pd, psycopg2, warnings
from scipy.stats import fisher_exact, mannwhitneyu
warnings.filterwarnings('ignore')
c = psycopg2.connect(host='localhost', user='postgres', dbname='revops')
q = lambda s: pd.read_sql(s, c)
rng = np.random.default_rng(7); B = 4000
S, E = pd.Timestamp('2026-07-01'), pd.Timestamp('2026-09-30'); ASOF = pd.Timestamp('2026-10-28')
D = q("select * from revops.deals"); H = q("select * from revops.deal_stage_history"); L = q("select * from revops.leads")
for t, cs in ((D, ['created_date', 'close_date']), (H, ['entered_date', 'exited_date']), (L, ['created_at', 'first_response_at'])):
    for k in cs: t[k] = pd.to_datetime(t[k])
rngof = lambda a: [float(np.percentile(a, 5)), float(np.percentile(a, 95))]
out = {}
# 1 Events: wins missing in Q3 if recent Events deals had won at the earlier Events rate
x = D[(D.created_date >= '2024-10-01') & (D.status != 'open')]; ev = x[x.source == 'Events']
old, new = ev[ev.created_date < '2026-04-01'], ev[ev.created_date >= '2026-04-01']
oth = x[(x.source != 'Events') & (x.created_date >= '2026-04-01')]
nq = new[(new.close_date >= S) & (new.close_date <= E)]; avg = ev[ev.status == 'won'].amount_usd.mean()
w = lambda t: (t.status == 'won').to_numpy().astype(float)
est = lambda a, b: (a.mean() - b.mean()) * len(nq) * avg
bs = [est(rng.choice(w(old), len(old)), rng.choice(w(new), len(new))) for _ in range(B)]
out['events'] = dict(n_old=len(old), wr_old=w(old).mean(), n_new=len(new), wr_new=w(new).mean(), n_other=len(oth), wr_other=w(oth).mean(),
    p_vs_old=fisher_exact([[w(old).sum(), len(old)-w(old).sum()], [w(new).sum(), len(new)-w(new).sum()]])[1],
    p_vs_other=fisher_exact([[w(oth).sum(), len(oth)-w(oth).sum()], [w(new).sum(), len(new)-w(new).sum()]])[1],
    closed_q3=len(nq), avg_deal=avg, q3_usd=est(w(old), w(new)), range=rngof(bs))
# 2 SMB response: leads that would have become deals and closed by quarter end
m = L[(L.segment == 'SMB') & (L.created_at >= '2024-10-01')].merge(D[['lead_id', 'created_date', 'close_date', 'status', 'amount_usd']], on='lead_id', how='left', suffixes=('', '_d'))
m['win_days'] = np.where(m.status_d == 'won', (m.close_date - m.created_at).dt.days, np.inf); m['amt'] = m.amount_usd.fillna(0)
base = m[(m.created_at < '2025-12-01')]            # every lead has had 7+ months, before the change
rec = m[(m.created_at >= '2026-01-01') & (m.created_at <= '2026-09-30')]
actual = rec[(rec.status_d == 'won') & rec.close_date.between(S, E)].amt.sum()
lo = (S - rec.created_at).dt.days.to_numpy(); hi = (E - rec.created_at).dt.days.to_numpy()
def expected(b, lo, hi):                            # value per entrant falling due between lo and hi days, from the earlier curve
    g = b[np.isfinite(b.win_days)]; d = np.sort(g.win_days.to_numpy()); cs = np.r_[0, np.cumsum(g.sort_values('win_days').amt.to_numpy())]
    return ((cs[np.searchsorted(d, hi, 'right')] - cs[np.searchsorted(d, lo - 1, 'right')]) / len(b)).sum()
e = expected(base, lo, hi); bs = []
for _ in range(1500):
    i = rng.integers(0, len(base), len(base)); j = rng.integers(0, len(rec), len(rec)); r = rec.iloc[j]
    bs.append(expected(base.iloc[i], lo[j], hi[j]) - r[(r.status_d == 'won') & r.close_date.between(S, E)].amt.sum())
conv = lambda t: (t.created_date <= t.created_at + pd.Timedelta(days=45)).mean()
mat = rec[rec.created_at <= ASOF - pd.Timedelta(days=45)]; preq = m[m.created_at < '2026-01-01']
med = lambda t: float(((t.first_response_at - t.created_at).dt.total_seconds() / 3600).median())
k = lambda t: int((t.created_date <= t.created_at + pd.Timedelta(days=45)).sum())
q3l = rec[rec.created_at >= S - pd.Timedelta(days=0)]
out['smb_response'] = dict(hours_before=med(preq), hours_after=med(rec), n_before=len(preq), conv_before=conv(preq), n_after=len(mat), conv_after=conv(mat),
    p=fisher_exact([[k(preq), len(preq)-k(preq)], [k(mat), len(mat)-k(mat)]])[1], expected_q3=e, actual_q3=float(actual), q3_usd=e-actual, range=rngof(bs),
    missing_deals_since_jan=(conv(preq)-conv(mat))*len(mat))
# 3 Enterprise Solution Fit stall: Q3 wins expected from recent entrants at the earlier pace
s2 = H[H.stage_id == 'S2'].merge(D[D.segment == 'Enterprise'], on='deal_id')
s2['win_days'] = np.where(s2.status == 'won', (s2.close_date - s2.entered_date).dt.days, np.inf); s2['amt'] = s2.amount_usd
b3 = s2[(s2.entered_date >= '2024-10-01') & (s2.entered_date < '2026-01-01')]
r3 = s2[(s2.entered_date >= '2026-04-01') & (s2.entered_date <= E)]
act = lambda t: t[(t.status == 'won') & t.close_date.between(S, E)].amt.sum()
l3 = (S - r3.entered_date).dt.days.to_numpy(); h3 = (E - r3.entered_date).dt.days.to_numpy()
e3 = expected(b3, l3, h3); bs = []
for _ in range(2000):
    i = rng.integers(0, len(b3), len(b3)); j = rng.integers(0, len(r3), len(r3)); bs.append(expected(b3.iloc[i], l3[j], h3[j]) - act(r3.iloc[j]))
def km(t):                                          # Kaplan-Meier median days in stage, counting deals still there
    d = (t.exited_date.fillna(ASOF) - t.entered_date).dt.days; o = t.exited_date.notna(); s = 1
    for v in sorted(d[o].unique()):
        s *= 1 - ((d == v) & o).sum() / (d >= v).sum()
        if s <= .5: return int(v)
pre3 = s2[(s2.entered_date >= '2024-10-01') & (s2.entered_date < '2026-04-01')]; now3 = s2[s2.entered_date >= '2026-04-01']
lg = lambda t: ((t.exited_date.fillna(ASOF) - t.entered_date).dt.days > 50); m3 = now3[now3.entered_date <= ASOF - pd.Timedelta(days=50)]
out['ent_stall'] = dict(median_before=km(pre3), median_after=km(now3), n_before=len(pre3), long_before=lg(pre3).mean(), n_after=len(m3), long_after=lg(m3).mean(),
    p=fisher_exact([[lg(pre3).sum(), (~lg(pre3)).sum()], [lg(m3).sum(), (~lg(m3)).sum()]])[1], expected_q3=e3, actual_q3=float(act(r3)), q3_usd=e3-act(r3), range=rngof(bs),
    by_seller={k: [int(len(g)), float(lg(g).mean())] for k, g in m3.groupby('seller_id')}, open_s2_now=int((now3.exited_date.isna()).sum()), open_s2_usd=float(now3[now3.exited_date.isna()].amt.sum()))
# 4 Discount on deals priced since July
p = H[H.stage_id == 'S3'].merge(D, on='deal_id'); a = p[(p.entered_date >= '2024-10-01') & (p.entered_date < '2026-07-01')]; b = p[p.entered_date >= '2026-07-01']
t = b[(b.status == 'won') & b.close_date.between(S, E)]
f = lambda a, t: ((t.discount_pct - t.segment.map(a.groupby('segment').discount_pct.mean())) * t.list_price_usd).sum()
bs = [f(a.sample(frac=1, replace=True, random_state=i), t.sample(frac=1, replace=True, random_state=i + 1)) for i in range(1000)]
out['discount'] = dict(n_before=len(a), before=a.discount_pct.mean(), n_after=len(b), after=b.discount_pct.mean(), p=mannwhitneyu(a.discount_pct, b.discount_pct)[1],
    by_segment={s: [float(a[a.segment == s].discount_pct.mean()), float(b[b.segment == s].discount_pct.mean())] for s in a.segment.unique()},
    won_q3=len(t), q3_usd=f(a, t), range=rngof(bs),
    open_and_live_usd=f(a, b[(b.status == 'open') | (b.close_date > E) & (b.status == 'won')]))
js = json.dumps(out, indent=1, default=float); print(js)
if len(sys.argv) > 1: open(sys.argv[1], 'w').write(js)
