import numpy as np, itertools, sys
rng=np.random.default_rng(7)
LAM=.5;CL=16.;SC=2.
dims=(3,4);per=25;q=.9
combos=list(itertools.product(*[range(d) for d in dims])); C=len(combos)*per
cf=np.array([c for c in combos for _ in range(per)])
def cost(logw,t):
    p=LAM*np.exp(logw-np.logaddexp.reduce(logw))+(1-LAM)/C
    key=np.log(p)-np.log(-np.log(rng.random(C)))
    idx=np.where((cf==t).all(1))[0]; tt=idx[rng.integers(len(idx))]
    return 1+np.sum(key>key[tt])
def wfun(a,n,nA,nE):
    b=n/nE; return min(CL,max(1/CL,((a+SC*b)/(nA+SC))/b))
def run(mode,R=1500,E=50):
    base=[];kk=[]
    for _ in range(R):
        fams=[0,1,2,3]*3; rng.shuffle(fams)
        pref={f:[rng.integers(d) for d in dims] for f in range(4)}
        acc=[]; evals=[]   # per earlier cycle: (family, accepted feature list, evaluated sample features)
        for pos,f in enumerate(fams):
            t=np.array([ (pref[f][k] if rng.random()<q else rng.choice([x for x in range(d) if x!=pref[f][k]])) for k,d in enumerate(dims)])
            first=(f not in fams[:pos])
            if not first:
                lw=np.zeros(C)
                for k,d in enumerate(dims):
                    w=np.ones(d)
                    for v in range(d):
                        # features are family-keyed: fam F value v
                        n=sum(1 for (ff,samp) in evals if ff==f for s in samp if s[k]==v)
                        a=sum(1 for (ff,ac) in acc if ff==f and ac[k]==v)
                        if mode=="run": nA=len(acc); nE=sum(len(samp) for _,samp in evals)
                        else: nA=sum(1 for (ff,_) in acc if ff==f); nE=sum(len(samp) for ff,samp in evals if ff==f)
                        if n>0: w[v]=wfun(a,n,nA,nE)
                    lw+=np.log(w[cf[:,k]])
                base.append(cost(np.zeros(C),t)); kk.append(cost(lw,t))
            samp=cf[rng.integers(C,size=E)]
            evals.append((f,samp)); acc.append((f,t))
    return np.mean(kk)/np.mean(base)
for mode in ("family","run"):
    print(mode,"K/0 on A2 cycles:",round(run(mode),3))
