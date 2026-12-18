"""SimPy execution; disturbances are synthetic and not sent to real equipment."""
import numpy as np
import pandas as pd
import simpy
from .data import features,oracle,QUALITY_FLOOR
from .planning import COLS,table,cp_schedule,metrics
def actual(job,op,m,seed,shift=False):
    rng=np.random.default_rng(np.random.SeedSequence([seed,job.id,op,m]))
    d,q=oracle(features(job,op,m))
    return max(1.,float(d[0]+rng.normal(0,2.2 if shift else 1.2))),float(q[0]+rng.normal(0,2.0 if shift else 1.2))
def execute(plan,jobs,seed,outage=None,cutoff=None,fixed=None,shift=False):
    """Nonpreemptive execution. On failure, already-running work finishes; new starts wait."""
    env=simpy.Environment(); js={j.id:j for j in jobs}; rows=[]; fixed=fixed or {}
    pred={}; prev={}
    for m,g in plan.groupby("machine"):
        keys=[(int(r.job),int(r.op)) for r in g.sort_values(["start","job","op"]).itertuples()]
        for a,b in zip(keys,keys[1:]): prev[b]=a
    for r in plan.itertuples(): pred[(int(r.job),int(r.op))]=env.event()
    def task(r):
        j,o,m=int(r.job),int(r.op),int(r.machine); k=(j,o)
        deps=[pred[p] for p in [(j,o-1),prev.get(k)] if p in pred]
        if deps: yield env.all_of(deps)
        earliest=max(js[j].release,fixed.get(k,0))
        if env.now<earliest: yield env.timeout(earliest-env.now)
        if outage and m==outage[0] and outage[1]<=env.now<outage[2]:
            yield env.timeout(outage[2]-env.now)
        start=env.now; d,q=actual(js[j],o,m,seed,shift)
        rows.append([j,o,m,start,start+d,d,r.quality_lower,q])
        yield env.timeout(d); pred[k].succeed()
    for r in plan.itertuples(): env.process(task(r))
    if cutoff is None: env.run()
    else: env.run(until=cutoff)
    return pd.DataFrame(rows,columns=COLS+["actual_quality"]).sort_values(["start","job","op"]).reset_index(drop=True)
def adaptive(initial,jobs,opts,seed,outage,shift=False):
    epoch=outage[1]
    seen=execute(initial,jobs,seed,cutoff=epoch,shift=shift)
    estimates={}; avail=np.full(6,float(epoch)); fixed={}
    for r in seen.itertuples():
        k=(int(r.job),int(r.op)); m=int(r.machine); fixed[k]=r.start
        if r.end<=epoch: predicted_end=r.end # observed completion
        else:
            duration=next(d for mm,d,_ in opts[k] if mm==m)
            predicted_end=max(epoch+1,r.start+duration) # not future oracle completion
        estimates[k]=predicted_end; avail[m]=max(avail[m],predicted_end)
    rest,status=cp_schedule(jobs,opts,seed,start_at=epoch,done=estimates,available=avail,outage=outage)
    # Preserve frozen starts; remaining schedule earliest release is epoch, even if dependencies finish earlier.
    merged=pd.concat([seen[COLS],rest],ignore_index=True)
    fixed.update({(int(r.job),int(r.op)):epoch for r in rest.itertuples()})
    actual_df=execute(merged,jobs,seed,outage=outage,fixed=fixed,shift=shift)
    return actual_df,status,len(seen)
def realised_metrics(df,jobs):
    a=metrics(df,jobs)
    a["quality_violations"]=int((df.actual_quality<QUALITY_FLOOR).sum())
    a["operations"]=len(df)
    return a
def check_schedule(df,jobs,expected=True):
    if expected:
        assert len(df)==3*len(jobs) and len(df[["job","op"]].drop_duplicates())==len(df)
    assert (df.end>df.start).all()
    assert all(int(r.machine)//2==int(r.op) for r in df.itertuples())
    for _,g in df.groupby("machine"):
        g=g.sort_values("start"); assert np.all(g.start.to_numpy()[1:]>=g.end.to_numpy()[:-1]-1e-8)
    for j in jobs:
        g=df[df.job==j.id].sort_values("op")
        if len(g):
            assert g.start.iloc[0]>=j.release-1e-8
            assert np.all(g.start.to_numpy()[1:]>=g.end.to_numpy()[:-1]-1e-8)
