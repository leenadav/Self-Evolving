#!/usr/bin/env python3
"""Toy for the pre-registered cycle-3 carry-over prediction (theorist). Not data: no cycle-2 arm result is used.
Cycle-2 space (frozen, space_c2): body kinds none 1, fixed 6, bounded-opaque 4, list 2 of 13 bodies; field=length on 12 of 13.
Cycle-3 space (rule in CYCLE3_K_BUNDLE_SPEC.md): 6 type sets x 3 closures x 3 attribute policies = 54 candidates.
K from ONE accepted cycle-2 candidate (shrunk lift, c = 2), lambda 0.5, Gumbel order, cost = rank of the true candidate."""
import numpy as np, itertools
rng=np.random.default_rng(3)
LAM=0.5; C2=2.0; CL=16.0
c2_kind={'no-data':1/13,'fixed-length':6/13,'bounded-opaque':4/13,'list':2/13}; b_len=12/13
def lift(a,b): return min(CL,max(1/CL,((a+C2*b)/(1+C2))/b))
cands=[(t,cl,at) for t in range(6) for cl in ('exact','mod4','none') for at in ('walk-all','no-attrs','fixed-attr')]
kindof={'walk-all':'list','no-attrs':'no-data','fixed-attr':'fixed-length'}
def weights(k2):
    w=np.ones(len(cands))
    for i,(t,cl,at) in enumerate(cands):
        kd=kindof[at]; w[i]*=lift(1.0 if kd==k2 else 0.0, c2_kind[kd])
        if cl!='none': w[i]*=lift(0.0 if k2=='no-data' else 1.0, b_len)
    return w
def ranks(w,true,n=40000):
    p=LAM*w/w.sum()+(1-LAM)/len(w); lp=np.log(p); r=np.empty(n)
    for i in range(n):
        key=lp-np.log(-np.log(rng.random(len(w)))); r[i]=1+np.sum(key>key[true])
    return r.mean()
true_prob={'walk-all':0.8,'no-attrs':0.1,'fixed-attr':0.1}   # [G]: the real fix keeps the old attribute walk
k2_prior={'no-data':0.30,'fixed-length':0.35,'list':0.10,'bounded-opaque':0.25}   # [G]
print("accepted cycle-2 body kind -> K/0 expected-rank ratio for the true cycle-3 candidate (type set 0, closure exact)")
tab={}
for k2 in k2_prior:
    row={}
    for at in true_prob:
        true=cands.index((0,'exact',at)); row[at]=ranks(weights(k2),true)/ranks(np.ones(len(cands)),true)
    tab[k2]=row; print(f"{k2:15s}", *(f"{at}={row[at]:.3f}" for at in row))
exp=sum(k2_prior[k]*true_prob[a]*tab[k][a] for k in k2_prior for a in true_prob)
print(f"[G] marginal expected ratio: {exp:.3f}")
