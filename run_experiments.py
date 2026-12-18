from pathlib import Path
import argparse,json,time,platform
import numpy as np
import pandas as pd
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from dataclasses import asdict
from manufacturing.data import dataset,jobs,FEATURES
from manufacturing.learning import Predictor
from manufacturing.planning import serial,cp_schedule,pareto,metrics
from manufacturing.simulation import execute,adaptive,realised_metrics,check_schedule

def plot_gantt(df,path,title):
    fig,ax=plt.subplots(figsize=(10,4.2),layout="constrained")
    for r in df.itertuples():
        ax.barh(r.machine,r.end-r.start,left=r.start,color=plt.cm.tab10(int(r.job)%10),edgecolor="white")
        ax.text((r.start+r.end)/2,r.machine,f"J{r.job}",ha="center",va="center",fontsize=7)
    ax.set(xlabel="Synthetic minutes",ylabel="Machine",title=title,yticks=list(range(6)))
    fig.savefig(path,dpi=130);plt.close(fig)
def run(seed,out):
    out.mkdir(parents=True,exist_ok=True)
    d={k:dataset(n,seed+i,k=="shift") for i,(k,n) in enumerate([("train",2400),("cal",500),("test",600),("shift",600)])}
    predictor=Predictor(seed).fit(d["train"],d["cal"]); joblib.dump(predictor,out/"model.joblib",compress=3)
    for k,v in d.items():v.to_csv(out/f"{k}.csv",index=False)
    pm=[]; preds=[]
    for split in ("test","shift"):
        f=d[split]; x=f[FEATURES].to_numpy()
        for target in ("duration_min","quality"):
            y=f[target].to_numpy()
            for model in ("forest","boosting","mlp"):
                p=predictor.predict(target,x,model); lo,hi=predictor.interval(target,x,model)
                pm.append(dict(seed=seed,split=split,target=target,model=model,rmse=np.sqrt(np.mean((y-p)**2)),
                               mae=np.mean(abs(y-p)),coverage=np.mean((y>=lo)&(y<=hi)),width=np.mean(hi-lo)))
                preds.append(pd.DataFrame(dict(split=split,target=target,model=model,actual=y,predicted=p,lower=lo,upper=hi)))
    pd.DataFrame(pm).to_csv(out/"prediction_metrics.csv",index=False);pd.concat(preds).to_csv(out/"predictions.csv",index=False)
    rows=[]; traces=[]; fronts=[]; front_schedules=[]; job_records=[]; plan_records=[]
    for scenario in range(3):
        js=jobs(seed+100+scenario,8,shift=scenario==2)
        job_records.extend(dict(scenario=scenario,**asdict(j)) for j in js)
        try: opts=predictor.options(js)
        except ValueError as e:
            rows.append(dict(seed=seed,scenario=scenario,policy="NO_FEASIBLE_OPTIONS",status=str(e)));continue
        plans={p:serial(js,opts,p) for p in ("FIFO","SPT","EDD")}
        cp,status=cp_schedule(js,opts,seed); plans["CP_SAT"]=cp
        front,schedules,choice=pareto(js,opts,seed+scenario); front.insert(0,"scenario",scenario)
        front["chosen"]=front.candidate==choice
        for i,s in enumerate(schedules):
            check_schedule(s,js)
            realised=execute(s,js,seed+200+scenario,shift=scenario==2);check_schedule(realised,js)
            a=realised_metrics(realised,js)
            for k,v in a.items():front.loc[front.candidate==i,f"realised_{k}"]=v
            front_schedules.append(s.assign(scenario=scenario,candidate=i))
        fronts.append(front);plans["NSGA_II"]=schedules[choice]
        outage=(0,40,135)
        simseed=seed+200+scenario
        for name,plan in plans.items():
            check_schedule(plan,js);plan_records.append(plan.assign(scenario=scenario,policy=name))
            for disruption in (False,True):
                df=execute(plan,js,simseed,outage=outage if disruption else None,shift=scenario==2);check_schedule(df,js)
                a=realised_metrics(df,js)
                rows.append(dict(seed=seed,scenario=scenario,policy=name,disruption=disruption,status=status if name=="CP_SAT" else "HEURISTIC",**a))
                traces.append(df.assign(scenario=scenario,policy=name,disruption=disruption))
        df,rstatus,frozen=adaptive(cp,js,opts,simseed,outage,shift=scenario==2);check_schedule(df,js)
        rows.append(dict(seed=seed,scenario=scenario,policy="ADAPTIVE_CP",disruption=True,status=rstatus,frozen=frozen,**realised_metrics(df,js)))
        traces.append(df.assign(scenario=scenario,policy="ADAPTIVE_CP",disruption=True))
    pd.DataFrame(job_records).to_csv(out/"jobs.csv",index=False)
    pd.concat(plan_records).to_csv(out/"planned_schedules.csv",index=False)
    pd.concat(front_schedules).to_csv(out/"pareto_schedules.csv",index=False)
    f=pd.DataFrame(rows);f.to_csv(out/"schedule_metrics.csv",index=False)
    tr=pd.concat(traces);tr.to_csv(out/"execution_traces.csv",index=False)
    fr=pd.concat(fronts);fr.to_csv(out/"pareto.csv",index=False)
    for name in ("CP_SAT","ADAPTIVE_CP"):
        plot_gantt(tr[(tr.scenario==0)&(tr.policy==name)&(tr.disruption==True)],out/f"{name.lower()}.png",f"{name} — disruption scenario")
    fig,ax=plt.subplots(figsize=(7,4),layout="constrained")
    for sc,g in fr.groupby("scenario"): ax.scatter(g.makespan,g.co2,label=f"Scenario {sc}")
    ax.set(xlabel="Planned makespan (min)",ylabel="Planned CO2 proxy (kg)",title="Approximate Pareto candidates");ax.legend();fig.savefig(out/"pareto.png",dpi=130);plt.close(fig)
    return pd.DataFrame(pm),f,fr
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--seed",type=int,nargs="+",default=[42,73]);p.add_argument("--output",default="results");a=p.parse_args()
    t=time.perf_counter();root=Path(a.output);m=[];s=[];f=[]
    for seed in a.seed:
        x,y,z=run(seed,root/f"seed_{seed}");m.append(x);s.append(y);f.append(z.assign(seed=seed))
    for name,parts in [("prediction_all",m),("schedule_all",s),("pareto_all",f)]:pd.concat(parts).to_csv(root/f"{name}.csv",index=False)
    (root/"metadata.json").write_text(json.dumps(dict(python=platform.python_version(),platform=platform.platform(),seeds=a.seed,seconds=time.perf_counter()-t),indent=2))
    print(pd.concat(m).groupby(["split","target","model"])[["rmse","coverage"]].mean().round(3))
    print(pd.concat(s).groupby(["disruption","policy"])[["makespan","energy","co2","cost","tardiness","quality_violations"]].mean().round(3))
    print(pd.concat(s).groupby(["seed","scenario"]).size())
