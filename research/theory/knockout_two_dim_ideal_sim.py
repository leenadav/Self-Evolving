import numpy as np, itertools
rng=np.random.default_rng(11)
LAM=0.5; CL=16.0; SC=2.0
def run(dims,per,q,m,N=2500,Eperc=50):
    D=len(dims); combos=list(itertools.product(*[range(d) for d in dims])); C=len(combos)*per
    cf=np.array([c for c in combos for _ in range(per)])
    uni=np.log(np.full(C,1.0/C))
    def cost(logw, tfeat):
        p=LAM*np.exp(logw-np.logaddexp.reduce(logw))+(1-LAM)/C
        g=-np.log(-np.log(rng.random(C))); key=np.log(p)+g
        idx=np.where((cf==tfeat).all(1))[0]; t=idx[rng.integers(len(idx))]
        return 1+np.sum(key>key[t])
    base=[];ide=[];cv=[]
    for _ in range(N//m):
        pref=[rng.integers(d) for d in dims]
        def draw():
            f=[]
            for d,pf in zip(dims,pref):
                f.append(pf if rng.random()<q else rng.choice([x for x in range(d) if x!=pf]))
            return f
        ks=[draw() for _ in range(m)]
        for j in range(1,m):
            t=np.array(ks[j])
            base.append(cost(uni,t))
            lw=np.zeros(C)
            for k,d in enumerate(dims):
                pk=np.array([q if x==pref[k] else (1-q)/(d-1) for x in range(d)]); w=np.minimum(pk/pk.min(),CL)
                lw+=np.log(w[cf[:,k]])
            ide.append(cost(lw,t))
            lw=np.zeros(C)
            nA=j; nE=Eperc*j
            for k,d in enumerate(dims):
                w=np.ones(d)
                for v in range(d):
                    a=sum(1 for o in ks[:j] if o[k]==v); n=nE/d
                    b=1.0/d; w[v]=min(CL,max(1/CL,((a+SC*b)/(nA+SC))/b))  # shrunk lift, c=2 (converter rev 4)
                lw+=np.log(w[cf[:,k]])
            cv.append(cost(lw,t))
    b=np.mean(base); return np.mean(ide)/b, np.mean(cv)/b, C
print("dims C q m : ideal conv")
for dims,per in (((3,),100),((3,4),25),((3,4,2),12)):
    for q in (0.8,0.9):
        for m in (2,3,4):
            i,c,C=run(dims,per,q,m)
            print(dims,C,q,m,f"{i:.3f} {c:.3f}",flush=True)
