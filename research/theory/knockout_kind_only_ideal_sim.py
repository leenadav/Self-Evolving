import numpy as np
rng=np.random.default_rng(7)
C=300; K=3; per=C//K; LAM=0.5; CLAMP=16.0
kind=np.repeat(np.arange(K),per)
def rank_cost(wk, true_kind, n):
    # wk: kind weights (per-candidate product prior ∝ wk[kind]); mixture with uniform; rank of true candidate (uniform in true kind)
    pk=wk[kind]/ (wk[kind].sum()); p=LAM*pk+(1-LAM)/C
    logp=np.log(p)
    out=np.empty(n)
    for i in range(n):
        g=-np.log(-np.log(rng.random(C)))
        key=logp+g
        t=true_kind[i]*per+rng.integers(per)
        out[i]=1+np.sum(key>key[t])
    return out
def cost_arm(weights_fn, kinds_true, n):
    out=np.empty(n)
    for i in range(n):
        wk=weights_fn(i)
        out[i]=rank_cost(wk,kinds_true[i:i+1],1)[0]
    return out
def draw_kinds(pref,q,n):
    u=rng.random(n); k=np.full(n,pref)
    other=[x for x in range(K) if x!=pref]
    k[u>=q]=np.array(other)[rng.integers(2,size=(u>=q).sum())]
    return k
def converter_weights(obs_kinds, Eperc=50):
    # lift per kind from the converter rule: A = observed accepted kinds (one per prior cycle), E = Eperc evaluated per cycle, ~uniform over kinds
    nA=len(obs_kinds); nE=Eperc*max(nA,1)
    w=np.ones(K)
    if nA==0: return w
    for k in range(K):
        a=sum(1 for x in obs_kinds if x==k); n=nE/K
        b=1.0/K; w[k]=min(CLAMP,max(1/CLAMP,((a+2.0*b)/(nA+2.0))/b))  # shrunk lift, c=2 (converter rev 4)
    return w
N=4000
print("q   m  ideal   conv(K)  ceilingK*  (A2 cycles: ratio of mean candidates to arm 0; mean over cycles with >=1 prior obs)")
for q in (0.6,0.8,0.9,1.0):
  for m in (2,3,4):
    base=[];ide=[];cv=[];ora=[]
    for _ in range(N//m):
        pref=rng.integers(K); ks=draw_kinds(pref,q,m)
        for j in range(1,m):  # cycles with >=1 prior obs in family
            t=ks[j:j+1]
            base.append(rank_cost(np.ones(K),t,1)[0])
            wi=np.array([q if x==pref else (1-q)/2 for x in range(K)]); wi=wi/wi.min(); wi=np.minimum(wi,CLAMP) if q<1 else np.array([CLAMP if x==pref else 1 for x in range(K)])
            ide.append(rank_cost(wi,t,1)[0])
            cv.append(rank_cost(converter_weights(list(ks[:j])),t,1)[0])
            wo=np.ones(K); wo[t[0]]=CLAMP; ora.append(rank_cost(wo,t,1)[0])
    b=np.mean(base)
    print(f"{q:.1f} {m}  {np.mean(ide)/b:.3f}   {np.mean(cv)/b:.3f}    {np.mean(ora)/b:.3f}")
