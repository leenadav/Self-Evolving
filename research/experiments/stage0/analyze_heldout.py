"""Stage 0 follow-up (3): expressibility measured on messages other than those the rule was mined from, with a specificity count.
For each STRICT protocol with >=2 flows and reach (>=50% of flows): choose the direction with most distinct reaching messages;
mine the single 7-byte string present in the most TRAIN messages (ties: smallest bytes); test it on HELD-OUT messages.
Split: leave-one-capture-out when the protocol has >=2 capture files (held-out recall = pooled over folds); otherwise a fixed
within-capture split (flows ordered by a hash of their endpoints, even/odd). Negatives: every reaching message of another label
in the same transport (all classes). Nothing here is tuned; thresholds are reported as a sweep."""
import json,sys,collections,hashlib
sys.path.insert(0,'.')
from classify import klass
fl=[json.loads(l) for l in open(sys.argv[1])]; rs=[json.loads(l) for l in open(sys.argv[2])]
second=json.load(open(sys.argv[3])) if len(sys.argv)>3 else {}
byflow=collections.defaultdict(list)
for r in rs: byflow[r['idx']].append(r)
L=7
def grams(m): return {m[i:i+L] for i in range(max(0,len(m)-L+1))}
msgs=collections.defaultdict(lambda:{'flows':set(),'reach':set(),'m':{'c2s':[],'s2c':[]}})
neg=collections.defaultdict(list) # transport -> [(label, bytes, pool)]
pool_of=lambda pcap:int(hashlib.sha256(pcap.encode()).hexdigest(),16)%2  # 0: selection pool, 1: evaluation pool
for i,f in enumerate(fl):
    if not f['confidence'].startswith('DPI') or f['label']=='Unknown': continue
    for r in byflow.get(i,[]):
        d=bytes.fromhex(f['c2s'] if r['dir']=='c2s' else f['s2c'])
        if r['reach']: neg[f['proto']].append((f['label'],d,pool_of(f['pcap'])))
    if klass(f['label'])!='STRICT': continue
    p=msgs[f['label']]; p['flows'].add(i)
    if any(r['reach'] for r in byflow.get(i,[])): p['reach'].add(i)
    for r in byflow.get(i,[]):
        if r['reach']:
            d=bytes.fromhex(f['c2s'] if r['dir']=='c2s' else f['s2c'])
            p['m'][r['dir']].append((f['pcap'],f['client']+f['server'],f['proto'],d))
def best_gram(train,aware=None,label=None,trans=None):
    cnt=collections.Counter()
    for m in train: cnt.update(grams(m))
    if not cnt: return None,0
    if aware is None:
        g,c=min(cnt.items(),key=lambda kv:(-kv[1],kv[0]))
        return g,c/len(train)
    ok=[(g,c) for g,c in cnt.items() if c/len(train)>=0.8] or [min(cnt.items(),key=lambda kv:(-kv[1],kv[0]))]
    pool=[b for (lab,b,pl) in neg[trans] if lab!=label and pl==0]
    g,c=min(ok,key=lambda kv:(sum(1 for b in pool if kv[0] in b),-kv[1],kv[0]))
    return g,c/len(train)
rows=[]
for label,p in sorted(msgs.items()):
    if len(p['flows'])<2: continue
    reach=len(p['reach'])/len(p['flows'])>=0.5
    d=max(('c2s','s2c'),key=lambda k:len({x[3] for x in p['m'][k]}))
    M=p['m'][d]
    pcs=sorted({x[0] for x in M})
    row={'label':label,'flows':len(p['flows']),'captures':len(pcs),'reach':reach,'dir':d,'distinct':len({x[3] for x in M})}
    if not reach or len({x[3] for x in M})<2:
        row.update(split='none',covered=False,note='no reach or <2 distinct'); rows.append(row); continue
    tests=[]; 
    if len(pcs)>=2:
        row['split']='leave-one-capture-out'
        folds=[([x[3] for x in M if x[0]!=c],[x[3] for x in M if x[0]==c]) for c in pcs]
    else:
        row['split']='within-capture'
        key=lambda x:int(hashlib.sha256(x[1].encode()).hexdigest(),16)%2
        folds=[([x[3] for x in M if key(x)==0],[x[3] for x in M if key(x)==1]),([x[3] for x in M if key(x)==1],[x[3] for x in M if key(x)==0])]
    hit=n=0; grams_used=[]
    for train,test in folds:
        train=list(set(train)); test=list(set(test))
        if len(train)<1 or not test: continue
        g,tc=best_gram(train)
        if g is None: continue
        grams_used.append((g,tc)); n+=len(test); hit+=sum(1 for t in test if g in t)
    row['heldout_n']=n; row['heldout_recall']=round(hit/n,3) if n else None
    # specificity of the rule mined from ALL reaching messages (the deployable rule), on negatives of same transport
    trans=M[0][2]; g,tc=best_gram(list({x[3] for x in M}))
    row['rule_train_cover']=round(tc,3)
    nf=[1 for (lab,b,pl) in neg[trans] if lab!=label and g in b]
    row['neg_hits']=len(nf); row['neg_n']=sum(1 for (lab,b,pl) in neg[trans] if lab!=label)
    # specificity-aware miner: selection on pool 0 negatives, evaluation on pool 1 negatives only
    hit2=n2=0
    for train,test in folds:
        train=list(set(train)); test=list(set(test))
        if not train or not test: continue
        g2,_=best_gram(train,aware=True,label=label,trans=trans)
        if g2 is None: continue
        n2+=len(test); hit2+=sum(1 for t in test if g2 in t)
    gA,tcA=best_gram(list({x[3] for x in M}),aware=True,label=label,trans=trans)
    ev=[b for (lab,b,pl) in neg[trans] if lab!=label and pl==1]
    row['aware_heldout_recall']=round(hit2/n2,3) if n2 else None
    row['aware_neg_hits_eval']=sum(1 for b in ev if gA in b); row['aware_neg_n_eval']=len(ev)
    row['covered_aware']=bool(n2 and hit2/n2>=0.8)
    row['covered_ho']=bool(n and hit/n>=0.8)
    rows.append(row)
def summ(sel,fp_limit):
    T=[r for r in rows if sel(r)]
    k=sum(1 for r in T if r.get('covered_ho') and r['neg_hits']<=fp_limit*r['neg_n'])
    k2=sum(1 for r in T if r.get('covered_aware') and r['aware_neg_hits_eval']<=fp_limit*r['aware_neg_n_eval'])
    return {'n':len(T),'covered_naive_miner':k,'covered_specificity_aware_miner':k2,'frac_naive':round(k/len(T),3) if T else None,'frac_aware':round(k2/len(T),3) if T else None}
out={'protocols':rows}
unc={k for k,v in second.items() if v['frac']<0.5 and k not in ('HART-IP','KNXnet_IP','NAT-PMP','HAProxy')}
for name,sel in (('all',lambda r:True),('multi_capture',lambda r:r['captures']>=2),('single_capture',lambda r:r['captures']<2),('without_label_uncertain',lambda r:r['label'] not in unc)):
    out[name]={str(fp):summ(sel,fp) for fp in (0,0.001,0.01,1.0)}
out['label_uncertain_by_second_labeller']=sorted(unc)
json.dump(out,sys.stdout,indent=1)
