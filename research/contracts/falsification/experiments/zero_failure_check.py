import random, math
random.seed(7)
n=1000; T=100; delta=0.05; trials=3000
def accepted_any(p):
    # T independent candidates, each truly failing at rate p per unit; accepted if zero observed failures; stop at first accept
    return any(all(random.random()>=p for _ in range(n)) for _ in range(T))
p_thy=(T*math.log(2)+math.log(1/delta))/n      # Prop. 5.1 (union over 2^T transcripts)
p_stop=math.log(T/delta)/n                      # union over T submitted candidates
p_one=math.log(1/delta)/n
for name,p in (("single test ln(1/d)/n",p_one),("T candidates ln(T/d)/n",p_stop),("theory (Tln2+ln(1/d))/n",p_thy)):
    r=sum(accepted_any(p) for _ in range(trials))/trials
    print("%-26s p=%.5f  P(some bad candidate accepted in T=100 tries)=%.3f"%(name,p,r))
print("ratio theory/single = %.1f ; ratio T-candidates/single = %.1f"%(p_thy/p_one,p_stop/p_one))
