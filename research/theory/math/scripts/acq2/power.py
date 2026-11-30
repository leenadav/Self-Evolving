"""ACQ-2 power simulation (math lane, 30 Nov). Seeds: 1 (arm comparison), 2 (prior test). Reads research/rnd/qm27/results/test_eval.json (public).
Usage: python3 -B power.py   (from any directory)
Model: H drawn from the 84 Q-M-27 tasks; active calls = site rank (rho-scaled) + H per missed value sweep (hit prob pi);
passive calls geometric with P(<=64) = 0.17 (ACQ-1 seed 11). Value hits independent across arms, so power is conservative."""
import os as _os
ROOT = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
import json,random,math
H=[t["H"] for t in json.load(open(ROOT+"/research/rnd/qm27/results/test_eval.json"))["tasks"]]
def active_calls(h,rho,pi,rng):
    # site rank: uniform for rho=1; for rho<1 use r=ceil(h*U^g) with E[r]/E_unif = rho
    g=(1/rho)-1 if rho<1 else 0.0  # E[U^(1+g)]=1/(2+g) ; ratio = 2/(2+g) -> g=2/rho-2
    g=2/rho-2
    r=max(1,math.ceil(h*rng.random()**(1+g)))
    calls=r
    while rng.random()>pi:  # missed the gap value: one more sweep
        calls+=h
        if calls>10**4: break
    return calls
def passive_calls(p,rng):
    return int(math.log(1-rng.random())/math.log(1-p))+1
def sign_p(w,l):
    m=w+l
    return sum(math.comb(m,k) for k in range(w,m+1))/2**m if m else 1.0
def mcnemar_p(b,c): return sign_p(b,c)
def run(n=30,reps=3000,rho=0.887,pi=0.667,pP=None,Hpool=H,seed=1):
    rng=random.Random(seed)
    p=1-(1-0.17)**(1/64) if pP is None else pP
    res={}
    for rep in range(reps):
        hs=[rng.choice(Hpool) for _ in range(n)]
        A=[active_calls(h,rho,pi,rng) for h in hs];P=[passive_calls(p,rng) for _ in hs]
        for cap in (64,128,256):
            w=sum(min(a,cap+1)<min(b,cap+1) for a,b in zip(A,P));l=sum(min(a,cap+1)>min(b,cap+1) for a,b in zip(A,P))
            res.setdefault("sign cap %d"%cap,[]).append(sign_p(w,l)<0.05)
        for name,ks in (("McNemar k=8",[8]*n),("McNemar k=32",[32]*n),("McNemar k=64",[64]*n),("McNemar k_t=H_t",hs),("McNemar k_t=ceil(H_t/2)",[math.ceil(h/2) for h in hs])):
            b=sum(a<=k and q>k for a,q,k in zip(A,P,ks));c=sum(a>k and q<=k for a,q,k in zip(A,P,ks))
            res.setdefault(name,[]).append(mcnemar_p(b,c)<0.05)
    return {k:round(sum(v)/len(v),3) for k,v in res.items()}
for lab,kw in (("seed-11-like: hand prior rho .887, pi .667",{}),("A-rand rho 1",{"rho":1.0}),("weak: pi .5, passive p doubled",{"pi":0.5,"pP":2*(1-0.83**(1/64))}),("high-H pool (H>=50 only)",{"Hpool":[h for h in H if h>=50]})):
    print(lab, run(**kw))
def prior_power(rho,n,reps=2000,pi=0.667,cap=128,seed=2):
    rng=random.Random(seed);ok=0
    for _ in range(reps):
        w=l=0
        for _ in range(n):
            h=rng.choice(H);a=min(active_calls(h,rho,pi,rng),cap+1);b=min(active_calls(h,1.0,pi,rng),cap+1)
            w+=a<b;l+=a>b
        ok+=sign_p(w,l)<0.05
    return ok/reps
print("prior vs A-rand, unpaired value draws:")
for rho in (0.887,0.7,0.525):
    print(rho,[ (n,round(prior_power(rho,n),2)) for n in (30,90,300)])
