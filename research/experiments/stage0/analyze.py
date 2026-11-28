"""Stage 0 analysis, exactly as pre-registered (PREREGISTRATION.md). Inputs: labelled flows (flows.jsonl, hex payloads),
reach.jsonl from the Go probe, frame.json. Output: results JSON on stdout."""
import json,sys,collections,hashlib,math
sys.path.insert(0,'.')
from classify import klass
flows=[json.loads(l) for l in open(sys.argv[1])]
reach=[json.loads(l) for l in open(sys.argv[2])]
frame={r['label']:r for r in json.load(open('frame.json'))}
byflow=collections.defaultdict(list)
for r in reach: byflow[r['idx']].append(r)
def dpi(f): return f['confidence'].startswith('DPI')
# per protocol aggregates
P=collections.defaultdict(lambda:{'flows':[], 'msgs':{'c2s':[],'s2c':[]}})
for i,f in enumerate(flows):
    if not dpi(f): continue
    p=P[f['label']]; rs=byflow.get(i,[])
    p['flows'].append({'idx':i,'reach':any(r['reach'] for r in rs),'proto':f['proto'],'strata':[r['stratum'] for r in rs]})
    for r in rs:
        data=bytes.fromhex(f['c2s'] if r['dir']=='c2s' else f['s2c'])
        p['msgs'][r['dir']].append({'data':data,'reach':r['reach'],'stratum':r['stratum'],'proto':f['proto']})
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
rows=[]
for label,p in sorted(P.items()):
    cls=klass(label)
    if cls not in ('STRICT','BROAD'): continue
    nf=len(p['flows'])
    if nf<2: continue
    freach=sum(f['reach'] for f in p['flows'])/nf
    reach_p=freach>=0.5
    row={'label':label,'class':cls,'flows':nf,'pcaps':frame[label]['pcaps'],'flow_reach_frac':round(freach,3),'reach':reach_p}
    allmsgs=[m['data'] for d in p['msgs'].values() for m in d]
    row['distinct_payloads']=len(set(allmsgs))
    row['sufficient']=row['distinct_payloads']>=2
    best=None
    for d in ('c2s','s2c'):
        rm=list({m['data'] for m in p['msgs'][d] if m['reach']})
        res={'dir':d,'reaching_distinct':len(rm)}
        if len(rm)>=2:
            l80,fr=lit(rm,0.8); l100,_=lit(rm,1.0); ln=lenrule(rm)
            res.update(literal80=l80,literal100=l100,length=ln,best_frac=round(fr,3))
        else: res.update(literal80=False,literal100=False,length=False,best_frac=0)
        if best is None or res['reaching_distinct']>best['reaching_distinct']: best=res
        row['res_'+d]=res
    row['primary_dir']=best['dir']
    row['literal80']=best['literal80']; row['literal100']=best['literal100']; row['length']=best['length']
    row['expr']=best['literal80'] or best['length']
    row['expr_any_dir']=any(row['res_'+d]['literal80'] or row['res_'+d]['length'] for d in ('c2s','s2c'))
    row['covered']=reach_p and row['expr'] and row['sufficient']
    row['covered_literal_only']=reach_p and row['literal80'] and row['sufficient']
    row['covered_any_dir']=reach_p and row['expr_any_dir'] and row['sufficient']
    # strata of the flows' messages
    row['strata']=dict(collections.Counter(s for f in p['flows'] for s in f['strata']))
    rows.append(row)
def summarize(sel,name):
    T=[r for r in rows if sel(r)]
    n=len(T)
    out={'set':name,'n':n}
    for key in ('reach','covered','covered_literal_only','covered_any_dir'):
        k=sum(1 for r in T if r[key]); lo,hi=cp(k,n)
        out[key]={'k':k,'frac':round(k/n,3),'ci95':[round(lo,3),round(hi,3)]}
    sufficient=[r for r in T if r['sufficient']]
    out['sufficient_n']=len(sufficient)
    out['flow_weighted_covered']=round(sum(r['flows'] for r in T if r['covered'])/sum(r['flows'] for r in T),3)
    out['multi_pcap_subset']={'n':sum(1 for r in T if r['pcaps']>=2),'covered':sum(1 for r in T if r['pcaps']>=2 and r['covered'])}
    return out
res={'primary_T_strict':summarize(lambda r:r['class']=='STRICT','T_strict'),
     'T_broad':summarize(lambda r:True,'T_broad'),
     'protocols':rows}
# strata of first messages in T_strict, by direction-agnostic message count
st=collections.Counter()
for label,p in P.items():
    if klass(label)!='STRICT' or len(p['flows'])<2: continue
    for d in p['msgs'].values():
        for m in d: st[m['stratum']]+=1
res['strata_messages_T_strict']=dict(st)
# sanity: IMPL flows the engine identifies by profile must not reach
sane=collections.Counter()
for i,f in enumerate(flows):
    if not dpi(f) or klass(f['label'])!='IMPL': continue
    for r in byflow.get(i,[]):
        if r['base_status']=='identified' and r['base_scope']!='signature_match':
            sane['identified']+=1
            if r['reach']: sane['identified_but_reach']+=1
        if r['reach']: sane['impl_reach_any']+=1
        sane['impl_msgs']+=1
res['sanity_impl']=dict(sane)
json.dump(res,sys.stdout,indent=1)
