#!/usr/bin/env python3
"""Pool heterogeneity of the library result and predictions for pools 7 and 8. Python 3.9, stdlib only. python3 -B lib_hetero.py
Inputs are ONLY the released totals: demo 13/68; pool 5 14/74; pool 6 19/69 (covered/n_open); freq better/worse 12/1 and 12/6; median gains 3.35, 0.42."""
import math, random, sys
def lchoose(n,k): return math.lgamma(n+1)-math.lgamma(k+1)-math.lgamma(n-k+1)
def fisher2(a,b,c,d):
    n=a+b+c+d; r1=a+b; c1=a+c; p0=lchoose(r1,a)+lchoose(n-r1,c1-a)-lchoose(n,c1); tot=0.0
    for x in range(max(0,c1-(n-r1)),min(r1,c1)+1):
        p=lchoose(r1,x)+lchoose(n-r1,c1-x)-lchoose(n,c1)
        if p<=p0+1e-12: tot+=math.exp(p)
    return tot
def betaln(a,b): return math.lgamma(a)+math.lgamma(b)-math.lgamma(a+b)
def bb_ll(k,n,mu,rho):
    a=mu*(1/rho-1); b=(1-mu)*(1/rho-1)
    return sum(lchoose(n_,k_)+betaln(k_+a,n_-k_+b)-betaln(a,b) for k_,n_ in zip(k,n))
def main():
    k=[13,14,19]; n=[68,74,69]
    print('coverage p-hat per pool',[round(a/b,3) for a,b in zip(k,n)],'pooled',round(sum(k)/sum(n),3))
    print('Fisher coverage pool5 vs pool6 p=%.3f'%fisher2(14,60,19,50))
    print('Fisher better:worse pool5 12:1 vs pool6 12:6 p=%.3f'%fisher2(12,1,12,6))
    best=None
    for rho in [i/200 for i in range(1,100)]:
        for mu in [i/200 for i in range(10,70)]:
            ll=bb_ll(k,n,mu,rho)
            if best is None or ll>best[0]: best=(ll,mu,rho)
    ll0=max(bb_ll(k,n,mu,1e-4) for mu in [i/200 for i in range(10,70)])
    print('beta-binomial MLE mu=%.3f rho=%.3f; LR vs binomial %.2f (rho at grid edge means weak evidence)'%(best[1],best[2],2*(best[0]-ll0)))
    rho=max(best[2],0.03); mu=best[1]; a=mu*(1/rho-1); b=(1-mu)*(1/rho-1)
    rng=random.Random(78); res=[]; pooled=[]
    for _ in range(20000):
        cov=[];op=[]
        for _p in range(2):
            nn=rng.randint(60,80); p=rng.betavariate(a,b); c=sum(1 for _ in range(nn) if rng.random()<p); cov.append(c/nn); op.append((c,nn))
        res+=cov; pooled.append(sum(c for c,_ in op)/sum(nn for _,nn in op))
    res.sort(); pooled.sort(); q=lambda L,x:L[int(x*len(L))]
    print('predicted per-pool coverage 5/50/95%%: %.2f %.2f %.2f ; pooled over 7+8: %.2f %.2f %.2f'%(q(res,.05),q(res,.5),q(res,.95),q(pooled,.05),q(pooled,.5),q(pooled,.95)))
    print('P(pooled >=0.08)=%.3f P(pooled in [0.10,0.30])=%.3f P(pooled<0.04)=%.4f'%(sum(1 for x in pooled if x>=.08)/len(pooled),sum(1 for x in pooled if .10<=x<=.30)/len(pooled),sum(1 for x in pooled if x<.04)/len(pooled)))
    # gain: pool-level medians 3.36 (demo), 3.35, 0.42 -> pooled median of two new pools
    med=[3.36,3.35,0.42]; print('P(pool median >= 2 bits) by Laplace rule on 3 pools = %.2f'%((2+1)/(3+2)))
    # better share
    print('freq-better share of (better+worse): pool5 %.2f pool6 %.2f pooled %.2f'%(12/13,12/18,24/31))
if __name__=='__main__': main()
