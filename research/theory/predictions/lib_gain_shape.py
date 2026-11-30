#!/usr/bin/env python3
"""Shape of the per-covered-task gains of pools 5 and 6 (key holder's release 2026-11-30T11:47:35Z, sha256 of the compact JSON 2ec9f9aa...), and a predictive for the pooled median of pools 7 and 8. Python 3.9, stdlib only."""
import math, random, statistics
sys_p5=[-0.337035,0.0,2.38281,3.12208,3.144469,3.311232,3.334867,3.354098,3.38773,4.456841,5.733957,5.746701,5.774348,5.930737]
sys_p6=[-0.115477,-0.115477,-0.071995,-0.069963,-0.019172,-0.001676,0.0,0.022026,0.415037,0.415037,0.671377,2.545113,2.633269,2.983294,3.07198,3.094768,3.113626,3.127112,3.227112]
def lchoose(n,k): return math.lgamma(n+1)-math.lgamma(k+1)-math.lgamma(n-k+1)
def fisher(a,b,c,d):
    n=a+b+c+d; r1=a+b; c1=a+c; p0=lchoose(r1,a)+lchoose(n-r1,c1-a)-lchoose(n,c1); t=0.0
    for x in range(max(0,c1-(n-r1)),min(r1,c1)+1):
        p=lchoose(r1,x)+lchoose(n-r1,c1-x)-lchoose(n,c1)
        if p<=p0+1e-12: t+=math.exp(p)
    return t
def cls(g): return 'low' if g<0.2 else ('mid' if g<2.0 else 'high')
for name,L in (('pool5',sys_p5),('pool6',sys_p6)):
    c={k:sum(1 for g in L if cls(g)==k) for k in ('low','mid','high')}; print(name,len(L),c,'median %.2f mean %.2f max %.2f'%(statistics.median(L),statistics.mean(L),max(L)))
print('low share (gain<0.2): 2/14 vs 8/19 Fisher p=%.3f'%fisher(2,12,8,11))
print('top gains >=4: pool5 4/14 vs pool6 0/19 Fisher p=%.3f'%fisher(4,10,0,19))
# predictive for the pooled median over two new pools: low share q ~ Beta(1+10,1+23) (10 low of 33), covered m_i ~ Bin(~70,0.22); high/mid gains resampled from the 33-4... pooled non-low values
allg=sys_p5+sys_p6; low=[g for g in allg if g<0.2]; nonlow=[g for g in allg if g>=0.2]
rng=random.Random(78); meds=[]; pm=[]
for _ in range(20000):
    q=rng.betavariate(1+len(low),1+len(nonlow)); gs=[]
    for _p in range(2):
        pq=min(max(rng.betavariate(0.9*q*4+0.1,0.9*(1-q)*4+0.1),0),1) if False else q
        m=sum(1 for _ in range(rng.randint(60,80)) if rng.random()<0.22)
        for _ in range(m): gs.append(rng.choice(low) if rng.random()<pq else rng.choice(nonlow))
    meds.append(statistics.median(gs))
meds.sort(); q=lambda x:meds[int(x*len(meds))]
print('pooled median predictive 5/25/50/75/95: %.2f %.2f %.2f %.2f %.2f ; P(>=2)=%.2f P(<=1)=%.2f'%(q(.05),q(.25),q(.5),q(.75),q(.95),sum(1 for m in meds if m>=2)/len(meds),sum(1 for m in meds if m<=1)/len(meds)))
