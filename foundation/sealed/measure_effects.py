import sys,copy,json;sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)));sys.dont_write_bytecode=True
import generate as g,numpy as np
from multiprocessing import Pool
s=json.load(open(sys.path[0]+'/settings.json'))
r0=np.random.default_rng([s['seed'],s['attempt']]);P0=g.settings(r0);assert json.loads(json.dumps(P0))==s['planted']
S0=g.make_sellers(r0,P0); g.make_sellers=lambda r,P:copy.deepcopy(S0)
g.END=g.QS[7][2]; g.WARM=g.QS[7][1]-420
def v(**k):
    P=copy.deepcopy(P0)
    for a,b in k.items(): P[a].update(b)
    return P
A=dict(volume_x=1.,win_logit=0.);B=dict(slow_x=1.,win_logit=0.);C=dict(hours_x=1.);D=dict(extra=0.)
SC=dict(base=P0,A_all=v(A_surge=A),A_quality=v(A_surge=dict(win_logit=0.)),B_all=v(B_stage=B),B_slow=v(B_stage=dict(slow_x=1.)),C=v(C_response=C),D=v(D_discount=D),none=v(A_surge=A,B_stage=B,C_response=C,D_discount=D))
def run(a):
    n,i=a;_,_,DL=g.simulate(np.random.default_rng([99,list(SC).index(n),i]),SC[n]);o=dict.fromkeys(g.SEGS,0.)
    for x in DL:
        if x['won'] and g.qi(x['close'])==7:o[x['seg']]+=g.amt(x)
    return n,o
if __name__=='__main__':
    N=int(sys.argv[1]);res={k:[] for k in SC}
    with Pool(4) as p:
        for n,o in p.imap_unordered(run,[(k,i) for i in range(N) for k in SC],chunksize=16):res[n].append([sum(o.values())]+list(o.values()))
    b=np.array(res['base']);print('base',b.mean(0).round(-3),b[:,0].std().round(-3))
    for k in SC:
        x=np.array(res[k]);print(k,'gain',(x.mean(0)-b.mean(0)).round(-3),'se',round(((x[:,0].var()+b[:,0].var())/N)**.5))
