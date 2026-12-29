"""Chance that a genuinely better model passes. Market calibrated. True p per deal = market p shifted by info of size s (logit)
only the model partly sees. One-sided t>1.645 on Brier difference. Break rates: measured ~3%."""
import numpy as np
rng=np.random.default_rng(1)
sig=lambda x:1/(1+np.exp(-x)); 
def run(n,br,s,share,sims=3000):
    out=[];nb=[]
    # solve intercept
    z=rng.normal(size=200000); lo,hi=-2,12
    for _ in range(50):
        m=(lo+hi)/2; lo,hi=((m,hi) if (1-sig(m+1.2*z)).mean()>br else (lo,m))
    base=lo
    for _ in range(sims):
        x=base+1.2*rng.normal(size=n); a=s*np.sqrt(share)*rng.normal(size=n); b=s*np.sqrt(1-share)*rng.normal(size=n)
        y=rng.random(n)<sig(x+a+b)
        G=np.array([-1.6,-.8,0,.8,1.6]);W=np.exp(-G**2/2);W/=W.sum()
        mk=sum(w*sig(x+s*g) for g,w in zip(G,W)); md=sum(w*sig(x+a+s*np.sqrt(1-share)*g) for g,w in zip(G,W))
        d=(mk-y)**2-(md-y)**2; out.append(d.mean()/(d.std(ddof=1)/np.sqrt(n))>1.645); nb.append((~y).sum())
    return np.mean(out),np.mean(nb)
for br in(.03,.06):
  for n in(150,300,700,1500):
    print(f'break {br:.0%} test deals {n}:',*[f'skill {lab} {run(n,br,s,.5)[0]:.0%}' for lab,s in(('modest',.7),('strong',1.2),('very strong',1.8))],'none',f'{run(n,br,1e-6 if False else .7,1e-9)[0]:.0%}','avg breaks %.0f'%run(n,br,.7,.5,200)[1])
