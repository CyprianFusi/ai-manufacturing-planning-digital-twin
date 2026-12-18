"""Fictional flexible job shop. No real machining instructions or production data."""
from dataclasses import dataclass
import numpy as np
import pandas as pd
MACHINES=("M0","M1","M2","M3","M4","M5")
POWER=np.array([8.,4.5,7.,3.8,3.,1.7]) # synthetic active kW
IDLE=np.array([.7,.4,.65,.35,.25,.15])
RATE=np.array([.9,.62,.8,.55,.45,.36]) # fictional cost per minute
SPEED=np.array([.74,1.22,.78,1.18,.82,1.24])
FEATURES=["operation","machine","hardness","complexity","batch"]
QUALITY_FLOOR=80.
@dataclass(frozen=True)
class Job:
    id:int
    hardness:float
    complexity:float
    batch:int
    release:int
    due:int
def features(job,op,machine): return [op,machine,job.hardness,job.complexity,job.batch]
def oracle(x):
    op,m,h,c,b=np.atleast_2d(np.asarray(x,float)).T
    m=m.astype(int); op=op.astype(int)
    duration=(np.array([8,11,5])[op]+2.1*b+5*c+4*h+2.5*h*c)*SPEED[m]
    quality=96-7*h-4*c-1.5*(b-3)/3+np.where(m%2==0,3,-2)-2*op/2+1.5*np.sin(4*c)
    return duration,quality
def dataset(n,seed,shift=False):
    r=np.random.default_rng(seed)
    op=r.integers(0,3,n); machine=op*2+r.integers(0,2,n)
    h=r.uniform(.7,1.15,n) if shift else r.uniform(.15,.8,n)
    x=np.column_stack([op,machine,h,r.uniform(.1,.95,n),r.integers(1,7,n)])
    dur,q=oracle(x); df=pd.DataFrame(x,columns=FEATURES)
    df["duration_min"]=np.maximum(1,dur+r.normal(0,1.8 if shift else 1.0,n))
    df["quality"]=q+r.normal(0,1.8 if shift else 1.2,n)
    return df
def jobs(seed,n=8,shift=False):
    r=np.random.default_rng(seed)
    return [Job(i,float(r.uniform(.70,.97) if shift else r.uniform(.18,.69)),float(r.uniform(.15,.88)),
                int(r.integers(1,6)),int(r.integers(0,20)),int(r.integers(92,176))) for i in range(n)]
def carbon_factor(t):
    # periodic fictitious grid mix changes, units kg CO2e/kWh
    return [.38,.17,.49][int(t//60)%3]
def carbon_energy(start,end,kw):
    total=0.; t=float(start)
    while t<end-1e-9:
        next_t=min(end,(int(t//60)+1)*60)
        total+=(next_t-t)*kw/60*carbon_factor(t)
        t=next_t
    return total
