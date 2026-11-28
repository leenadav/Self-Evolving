"""Stage 0 coverage split by transport (variant A, unmodified engine). Unit = (protocol, transport) with >=2 flows of that
transport. Same reach and expr rules as analyze.py (pre-registered); expr uses the best direction of that transport."""
import json,sys,collections,math
sys.path.insert(0,'.')
from classify import klass
flows=[json.loads(l) for l in open(sys.argv[1])]
reach=[json.loads(l) for l in open(sys.argv[2])]
byflow=collections.defaultdict(list)
for r in reach: byflow[r['idx']].append(r)
def cp(k,n,a=0.05):
    from math import comb
    def cdf(x,p): return sum(comb(n,i)*p**i*(1-p)**(n-i) for i in range(0,x+1))
    lo=0.0 if k==0 else None; hi=1.0 if k==n else None
    if lo is None:
        a_,b_=0.0,k/n
        for _ in range(100):
            m=(a_+b_)/2
            (b_,a_)=(m,a_) if 1-cdf(k-1,m)>=a/2 else (b_,m)
        lo=b_
    if hi is None:
        a_,b_=k/n,1.0
        for _ in range(100):
            m=(a_+b_)/2
            (a_,b_)=(m,b_) if cdf(k,m)>=a/2 else (a_,m)
        hi=a_
    return lo,hi
def lit(msgs,frac,L=7):
    if not msgs: return False,0
    cnt=collections.Counter()
    for m in msgs:
        cnt.update({m[i:i+L] for i in range(0,max(0,len(m)-L+1))})
    need=math.ceil(frac*len(msgs)); best=max(cnt.values(),default=0)
    return best>=need,best/len(msgs)
def lenrule(msgs,frac=0.9):
    if not msgs: return False
    c=collections.Counter(len(m) for m in msgs)
    return max(c.values())>=math.ceil(frac*len(msgs))

U=collections.defaultdict(lambda:{'flows':0,'reach':0,'msgs':{'c2s':[],'s2c':[]}})
for i,f in enumerate(flows):
    if not f['confidence'].startswith('DPI') or klass(f['label'])!='STRICT': continue
    u=U[(f['label'],f['proto'])]; rs=byflow.get(i,[])
    u['flows']+=1; u['reach']+=any(r['reach'] for r in rs)
    for r in rs:
        if r['reach']: u['msgs'][r['dir']].append(bytes.fromhex(f['c2s'] if r['dir']=='c2s' else f['s2c']))
out={}
for tr in ('tcp','udp'):
    units=[(k,v) for k,v in U.items() if k[1]==tr and v['flows']>=2]
    cov=0;reach_n=0;rows=[]
    for (label,_),v in sorted(units):
        rp=v['reach']/v['flows']>=0.5
        best=False
        for d in ('c2s','s2c'):
            rm=list(set(v['msgs'][d]))
            if len(rm)>=2 and (lit(rm,0.8)[0] or lenrule(rm)): best=True
        c=rp and best; cov+=c; reach_n+=rp
        rows.append({'label':label,'flows':v['flows'],'reach':rp,'covered':c})
    n=len(units); lo,hi=cp(cov,n) if n else (0,0)
    out[tr]={'n_units':n,'reach':reach_n,'covered':cov,'frac':round(cov/n,3) if n else None,'ci95':[round(lo,3),round(hi,3)],'covered_labels':[r['label'] for r in rows if r['covered']]}
json.dump(out,sys.stdout,indent=1)
