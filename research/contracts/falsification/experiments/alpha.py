import random, math
random.seed(20261128)
def cdf(c,n,p):
    s=0.0; t=(1-p)**n
    for k in range(c+1):
        s+=t; t*= (n-k)/(k+1)*p/(1-p)
    return s
def crit(n,bound,alpha):
    c=-1
    while cdf(c+1,n,bound)<=alpha: c+=1
    return c
def binom(n,p): return sum(random.random()<p for _ in range(n))
n=2000; bound=0.01; true_bad=0.012; trials=1500
print("n=%d bound=%.3f true FP of every candidate=%.3f (violates), %d trials"%(n,bound,true_bad,trials))
print("K  | fixed alpha=.05 reuse | alpha/K Bonferroni")
for K in (1,5,20,100):
    c1=crit(n,bound,0.05); cb=crit(n,bound,0.05/K)
    f=b=0
    for _ in range(trials):
        xs=[binom(n,true_bad) for _ in range(K)]   # K candidates scored on the same holdout; best-of-K ships
        m=min(xs)
        f+= m<=c1; b+= m<=cb
    print("%3d| %.3f (crit %d) | %.3f (crit %d)"%(K,f/trials,c1,b/trials,cb))
print("power: true FP=0.005 candidate passes with prob (K=1, crit alpha=.05):", sum(binom(n,0.005)<=crit(n,bound,0.05) for _ in range(trials))/trials)
for K in (20,100):
    print("power at Bonferroni K=%d:"%K, sum(binom(n,0.005)<=crit(n,bound,0.05/K) for _ in range(trials))/trials)
