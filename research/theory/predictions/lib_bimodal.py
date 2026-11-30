#!/usr/bin/env python3
"""Why the library gain is bimodal: model, and a predictive for the share of covered tasks that are NOT frequency-better in pools 9 and 10.
Only released totals (pools 5 to 8: covered, freq_better) and the CF-released sorted gain lists of pools 5 and 6. Python 3.9, stdlib only.

MODEL. Candidates are ordered by plain position; the frequency order is (-count, plain position). For the winning candidate with count c_w:
  r_f = r_p + U - D,  U = #candidates with count > c_w that were AFTER it in plain order,  D = #candidates with count < c_w that were BEFORE it,
  gain = log2(r_p / r_f).  A winner whose atom is popular (many other chains) has D >> U and a large gain; a winner in the lowest-count class has D = 0, U >= 0,
  so gain <= 0, tiny if U << r_p.  The gain distribution is a mixture: P(low-count winner) = q (gain ~ 0, sometimes slightly negative) versus a popular winner (gain = log2(r_p / (r_p + U - D)) > 2).
  The pool median switches between the clusters when q crosses about one half (middle mass is small)."""
import random, statistics, math
cov=[14,19,18,14]; better=[12,12,16,14]            # pools 5..8 released
nb=[c-b for c,b in zip(cov,better)]                  # not frequency-better = worse + ties
print('not-better per pool',nb,[round(a/b,2) for a,b in zip(nb,cov)],'pooled %.3f'%(sum(nb)/sum(cov)))
# gain lists pools 5,6: check the model's signature: negative gains are tiny relative to rank (|g|<0.4) and the low cluster is separated from the high one
p5=[-0.337035,0.0,2.38281,3.12208,3.144469,3.311232,3.334867,3.354098,3.38773,4.456841,5.733957,5.746701,5.774348,5.930737]
p6=[-0.115477,-0.115477,-0.071995,-0.069963,-0.019172,-0.001676,0.0,0.022026,0.415037,0.415037,0.671377,2.545113,2.633269,2.983294,3.07198,3.094768,3.113626,3.127112,3.227112]
allg=p5+p6; print('negatives: n=%d min=%.3f; gains in (0.7,2.3): %d of %d (gap in the middle)'%(sum(1 for g in allg if g<0),min(allg),sum(1 for g in allg if 0.7<g<2.3),len(allg)))
# implied rank ratios for the small negatives: r_f/r_p = 2^-g
print('implied r_f/r_p for the negatives:',[round(2**-g,3) for g in allg if g<0])
# predictive: pool-level not-better share q ~ Beta with mean mu, rho fitted by crude moment match
mu=sum(nb)/sum(cov); sh=[a/b for a,b in zip(nb,cov)]; var=statistics.pvariance(sh); n_bar=sum(cov)/4
rho=max(0.02,(var-mu*(1-mu)/n_bar)/(mu*(1-mu)-mu*(1-mu)/n_bar)); print('mu %.3f var %.4f rho(moment) %.3f'%(mu,var,rho))
rho=max(rho,0.10); a=mu*(1/rho-1); b=(1-mu)*(1/rho-1)
rng=random.Random(910); pool_nb=[]; pooled=[]; lowmed=0; N=20000
for _ in range(N):
    tot_nb=0; tot_c=0
    for _p in range(2):
        q=rng.betavariate(a,b); c=sum(1 for _ in range(rng.randint(65,85)) if rng.random()<0.22); k=sum(1 for _ in range(c) if rng.random()<q)
        pool_nb.append(k/max(c,1)); tot_nb+=k; tot_c+=c
        # pool median < 1 bit when the not-better share plus ~5% middle exceeds one half
        if (k+0.05*c)/max(c,1)>0.5: lowmed+=1
    pooled.append(tot_nb/max(tot_c,1))
pooled.sort(); pool_nb.sort(); Q=lambda L,x:L[int(x*len(L))]
print('predictive not-better share: pooled 5/50/95%% %.2f %.2f %.2f ; per pool 5/50/95%% %.2f %.2f %.2f'%(Q(pooled,.05),Q(pooled,.5),Q(pooled,.95),Q(pool_nb,.05),Q(pool_nb,.5),Q(pool_nb,.95)))
print('P(pooled not-better >= 0.25)=%.2f  P(a pool has not-better share >= 0.30)=%.2f  P(a pool median < 1 bit)=%.2f'%(sum(1 for x in pooled if x>=.25)/N,sum(1 for x in pool_nb if x>=.30)/len(pool_nb),lowmed/(2*N)))
