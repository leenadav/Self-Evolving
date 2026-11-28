import numpy as np
rng=np.random.default_rng(5)
def power(ratio,R,sigma,rho,ncyc=8,tau=0.3,sims=1500,nperm=1500):
    mu=np.log(ratio); sd=np.sqrt(2*sigma**2*(1-rho)/ncyc+tau**2)
    rej=0
    for _ in range(sims):
        d=mu+sd*rng.standard_normal(R)
        t=-d.mean(); sg=rng.choice([-1,1],size=(nperm,R)); null=-(sg*d).mean(1)
        rej+=(np.sum(null>=t)+1)/(nperm+1)<=0.05
    return rej/sims
print("ratio R: sigma1 rho0 | sigma1 rho.5 | sigma1.5 rho0")
for ratio in (0.60,0.70,0.76,0.85):
    for R in (20,40,80):
        print(ratio,R,*(f"{power(ratio,R,s,r):.2f}" for s,r in ((1,0),(1,.5),(1.5,0))),flush=True)
