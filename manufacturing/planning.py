"""Planning uses estimated processing times only, not simulated realisations."""
import numpy as np
import pandas as pd
from ortools.sat.python import cp_model
from pymoo.core.problem import Problem
from pymoo.algorithms.moo.nsga2 import NSGA2
from pymoo.optimize import minimize
from .data import POWER,IDLE,RATE,carbon_energy
COLS=["job","op","machine","start","end","duration","quality_lower"]
def table(rows): return pd.DataFrame(rows,columns=COLS).sort_values(["start","job","op"]).reset_index(drop=True)
def serial(jobs,opts,rule="FIFO",priorities=None,choices=None,start_at=0,done=None,available=None,outage=None):
    done={} if done is None else dict(done)
    available=np.zeros(6) if available is None else np.array(available,float).copy()
    js={j.id:j for j in jobs}; pending=set(opts)-set(done); rows=[]
    def feasible_start(t,m):
        if outage and m==outage[0] and outage[1]<=t<outage[2]: return outage[2]
        return t
    while pending:
        ready=[k for k in pending if k[1]==0 or (k[0],k[1]-1) in done]
        def score(k):
            j,o=k; release=max(start_at,js[j].release,done.get((j,o-1),0))
            if priorities is not None: return (priorities[k],j,o)
            if rule=="SPT": return (min(d for _,d,_ in opts[k]),release,j,o)
            if rule=="EDD": return (js[j].due,release,j,o)
            return (release,j,o)
        k=min(ready,key=score); j,o=k; release=max(start_at,js[j].release,done.get((j,o-1),0))
        options=opts[k]
        if choices is not None: m,d,q=options[min(len(options)-1,int(choices[k]*len(options)))]
        else:
            m,d,q=min(options,key=lambda a:(feasible_start(max(available[a[0]],release),a[0])+a[1],a[0]))
        t=feasible_start(max(available[m],release),m)
        rows.append([j,o,m,t,t+d,d,q]); available[m]=t+d; done[k]=t+d; pending.remove(k)
    return table(rows)
def cp_schedule(jobs,opts,seed=42,start_at=0,done=None,available=None,outage=None,limit=1.0):
    done={} if done is None else dict(done)
    available=np.zeros(6) if available is None else np.asarray(available,float)
    js={j.id:j for j in jobs}; pending=sorted(set(opts)-set(done))
    if not pending: return table([]),"EMPTY"
    horizon=int(max([start_at,*available,*done.values(),*(j.release for j in jobs),outage[2] if outage else 0])+sum(max(d for _,d,_ in opts[k]) for k in pending)+10)
    model=cp_model.CpModel(); starts={}; ends={}; selections={}; intervals=[[] for _ in range(6)]
    for k in pending:
        j,o=k
        starts[k]=model.new_int_var(max(start_at,js[j].release),horizon,f"s{k}")
        ends[k]=model.new_int_var(0,horizon,f"e{k}")
        selections[k]=[]
        for m,d,q in opts[k]:
            p=model.new_bool_var(f"x{k}_{m}")
            intervals[m].append(model.new_optional_interval_var(starts[k],d,ends[k],p,f"i{k}_{m}"))
            model.add(starts[k]>=int(np.ceil(available[m]))).only_enforce_if(p)
            if outage and m==outage[0]:
                # At replanning epoch outage already started: no new work on failed machine before restart.
                model.add(starts[k]>=int(outage[2])).only_enforce_if(p)
            selections[k].append((m,d,q,p))
        model.add_exactly_one([p for _,_,_,p in selections[k]])
        prev=(j,o-1)
        if prev in ends: model.add(starts[k]>=ends[prev])
        elif prev in done: model.add(starts[k]>=int(np.ceil(done[prev])))
    for i in intervals: model.add_no_overlap(i)
    makespan=model.new_int_var(0,horizon,"makespan"); model.add_max_equality(makespan,list(ends.values()))
    model.minimize(makespan)
    solver=cp_model.CpSolver(); solver.parameters.max_time_in_seconds=limit
    solver.parameters.num_search_workers=1; solver.parameters.random_seed=seed
    status=solver.solve(model)
    if status not in (cp_model.OPTIMAL,cp_model.FEASIBLE):
        return serial(jobs,opts,"EDD",start_at=start_at,done=done,available=available,outage=outage),"FALLBACK_"+solver.status_name(status)
    rows=[]
    for k in pending:
        m,d,q=next((m,d,q) for m,d,q,p in selections[k] if solver.value(p))
        rows.append([*k,m,solver.value(starts[k]),solver.value(ends[k]),d,q])
    return table(rows),solver.status_name(status)
def metrics(schedule,jobs):
    if schedule.empty: return dict(makespan=0,energy=0,co2=0,cost=0,tardiness=0,active_energy=0)
    end=float(schedule.end.max()); busy=np.zeros(6); active=co2_active=cost=0.
    for r in schedule.itertuples():
        m=int(r.machine); d=r.end-r.start; busy[m]+=d
        active+=d*POWER[m]/60; co2_active+=carbon_energy(r.start,r.end,POWER[m]-IDLE[m]); cost+=d*RATE[m]
    energy=active+float(np.dot(end-busy,IDLE))/60
    co2=co2_active+sum(carbon_energy(0,end,p) for p in IDLE)
    ends=schedule.groupby("job").end.max()
    tardiness=sum(max(0,ends.get(j.id,0)-j.due) for j in jobs)
    cost+=.18*energy+.25*tardiness
    return dict(makespan=end,energy=energy,co2=co2,cost=cost,tardiness=tardiness,active_energy=active)
class FrontProblem(Problem):
    def __init__(self,jobs,opts):
        self.jobs=jobs; self.opts=opts; self.keys=sorted(opts); self.n=len(self.keys)
        super().__init__(n_var=2*self.n,n_obj=4,xl=0,xu=1)
    def decode(self,x):
        return serial(self.jobs,self.opts,priorities=dict(zip(self.keys,x[:self.n])),
                      choices=dict(zip(self.keys,x[self.n:])))
    def _evaluate(self,X,out,*args,**kwargs):
        objectives=[]
        for x in X:
            m=metrics(self.decode(x),self.jobs)
            objectives.append([m[k] for k in ("makespan","energy","co2","cost")])
        out["F"]=np.array(objectives)
def pareto(jobs,opts,seed=42,pop=28,gens=22):
    p=FrontProblem(jobs,opts); r=minimize(p,NSGA2(pop_size=pop),("n_gen",gens),seed=seed,verbose=False)
    fronts=[p.decode(x) for x in np.atleast_2d(r.X)]
    f=pd.DataFrame([metrics(s,jobs) for s in fronts])
    f.insert(0,"candidate",range(len(f)))
    a=f[["makespan","energy","co2","cost"]].to_numpy()
    choice=int(np.argmin(((a-a.min(0))/np.maximum(a.max(0)-a.min(0),1e-9)).mean(1)))
    return f,fronts,choice
