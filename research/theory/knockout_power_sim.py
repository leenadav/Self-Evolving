import numpy as np, itertools, sys
rng=np.random.default_rng(20261128)
CAP=2000
def power(L,R,ratio,sigma,rho,sims=1500,mu=np.log(300),capsd=0.7,nperm=2000):
    # L cycles per run (positions), R runs. K cost decays linearly in log so that
    # mean(last half)/mean(first half) of cost ~ ratio (on log scale).
    half=L/2.0
    b=-np.log(ratio)/half   # log-slope per position
    pos=np.arange(L); pc=pos-pos.mean()
    rej=0; cens=0.0
    for _ in range(sims):
        ds=[]
        for r in range(R):
            a=mu+capsd*rng.standard_normal(L)           # capability difficulty (shared by arms)
            z=rng.standard_normal(L); e0=np.sqrt(rho)*z+np.sqrt(1-rho)*rng.standard_normal(L)
            e1=np.sqrt(rho)*z+np.sqrt(1-rho)*rng.standard_normal(L)
            l0=np.minimum(a+sigma*e0,np.log(CAP))
            lk=np.minimum(a-b*pc+sigma*e1,np.log(CAP))
            cens+=np.mean(l0>=np.log(CAP))
            d=lk-l0
            ds.append((pc*d).sum()/(pc**2).sum())     # slope of paired difference vs position
        ds=np.array(ds); t=-ds.mean()   # expect negative slope
        sg=rng.choice([-1,1],size=(nperm,R)); null=-(sg*ds).mean(1)
        p=(np.sum(null>=t)+1)/(nperm+1)
        rej+=p<=0.05
    return rej/sims, cens/(sims*R)
if __name__=="__main__":
    for L in (4,8,12):
      for R in (20,40,80):
        row=[]
        for sigma in (0.5,1.0,1.5):
            for rho in (0.0,0.5):
                pw,c=power(L,R,0.70,sigma,rho,sims=300)
                row.append(f"s{sigma}/r{rho}:{pw:.2f}")
        print(f"L={L} R={R} ratio0.70 "+" ".join(row),flush=True)
