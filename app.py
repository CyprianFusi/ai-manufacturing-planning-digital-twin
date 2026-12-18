from pathlib import Path
import numpy as np
import pandas as pd
import streamlit as st
import joblib
import altair as alt
from manufacturing.data import jobs,features,FEATURES
from manufacturing.planning import serial,cp_schedule,pareto
from manufacturing.simulation import execute,adaptive,realised_metrics
ROOT=Path(__file__).parent
st.set_page_config(page_title="Manufacturing Planning Digital Twin",layout="wide")
st.title("Sustainable Manufacturing Planning Digital Twin")
st.warning("Synthetic research simulator. No machine commands, industrial safety validation or measured CO₂ savings.")
seed=st.sidebar.selectbox("Model seed",[42,73])
@st.cache_resource
def model(seed): return joblib.load(ROOT/f"results/seed_{seed}/model.joblib")
@st.cache_data
def data(seed,name): return pd.read_csv(ROOT/f"results/seed_{seed}/{name}.csv")
def gantt(df):
    df=df.copy();df["job_label"]="Job "+df.job.astype(str);df["machine_label"]="M"+df.machine.astype(str)
    st.altair_chart(alt.Chart(df).mark_bar().encode(x=alt.X("start:Q",title="Minutes"),x2="end:Q",y="machine_label:N",color="job_label:N",tooltip=["job","op","start","end","machine"]),use_container_width=True)
page=st.sidebar.radio("Workspace",["Schedule lab","Disruption lab","Pareto explorer","ML evaluation","Methods"])
m=model(seed)
if page=="Schedule lab":
    scenario=st.selectbox("Recorded scenario",[0,1,2])
    policy=st.selectbox("Planning policy",["FIFO","SPT","EDD","CP_SAT","NSGA_II"])
    tr=data(seed,"execution_traces");df=tr[(tr.scenario==scenario)&(tr.policy==policy)&(~tr.disruption)]
    if df.empty:st.warning("Scenario deferred: no model-feasible alternatives.")
    else:
        gantt(df);st.dataframe(df,hide_index=True)
        st.dataframe(data(seed,"schedule_metrics").query("scenario==@scenario and disruption==False"),hide_index=True)
    st.subheader("New planning scenario")
    custom=st.number_input("Job seed",0,99999,101,step=1)
    n=st.slider("Job count",4,12,8)
    if st.button("Plan and simulate"):
        js=jobs(int(custom),n)
        try:
            opts=m.options(js)
            if policy=="CP_SAT": plan,status=cp_schedule(js,opts,int(custom));st.write("Solver:",status)
            elif policy=="NSGA_II": f,s,i=pareto(js,opts,int(custom));plan=s[i]
            else: plan=serial(js,opts,policy)
            df=execute(plan,js,int(custom)+1000);gantt(df);st.json(realised_metrics(df,js))
        except ValueError as e:st.error(str(e))
elif page=="Disruption lab":
    scenario=st.selectbox("Recorded scenario",[0,1,2])
    tr=data(seed,"execution_traces")
    for policy in ("CP_SAT","ADAPTIVE_CP"):
        st.subheader(policy);df=tr[(tr.scenario==scenario)&(tr.policy==policy)&tr.disruption]
        if not df.empty:gantt(df)
    st.dataframe(data(seed,"schedule_metrics").query("scenario==@scenario and disruption==True"),hide_index=True)
    st.caption("An M0 outage begins at minute 40 and lasts to 135. Nonpreemptive work in progress finishes; no new start on M0 during outage.")
    machine=st.selectbox("Custom failed machine",list(range(6)))
    repair=st.slider("Repair completion (minutes)",65,180,135)
    if st.button("Simulate outage and replan"):
        js=jobs(seed+100,8)
        try:
            opts=m.options(js);p,_=cp_schedule(js,opts,seed);event=(machine,40,repair)
            a=execute(p,js,seed+200,outage=event);b,status,frozen=adaptive(p,js,opts,seed+200,event)
            st.write(f"Replan status: {status}; frozen operations: {frozen}")
            st.dataframe(pd.DataFrame([{"policy":"static",**realised_metrics(a,js)},{"policy":"adaptive",**realised_metrics(b,js)}]));gantt(b)
        except ValueError as e:st.error(str(e))
elif page=="Pareto explorer":
    sc=st.selectbox("Scenario",[0,1,2]);f=data(seed,"pareto");f=f[f.scenario==sc]
    if f.empty:st.warning("No front for deferred scenario.")
    else:
        st.scatter_chart(f,x="makespan",y="co2",color="chosen");st.dataframe(f,hide_index=True)
        candidate=st.selectbox("Candidate",f.candidate.tolist());s=data(seed,"pareto_schedules")
        gantt(s[(s.scenario==sc)&(s.candidate==candidate)])
        st.download_button("Download front",f.to_csv(index=False),"pareto.csv")
    st.caption("Predicted objectives and separately realised objectives. Selected before seeing actual outcomes.")
elif page=="ML evaluation":
    st.dataframe(pd.read_csv(ROOT/"results/prediction_all.csv"),hide_index=True)
    st.subheader("Machine option explanation")
    j=jobs(seed+100)[0];op=st.selectbox("Operation",list(range(3)))
    x=[features(j,op,k) for k in (2*op,2*op+1)]
    for i,k in enumerate((2*op,2*op+1)):
        lo,hi=m.interval("quality",x[i]);d=m.predict("duration_min",x[i])[0]
        st.write(f"M{k}: estimated {d:.1f} min, quality interval [{lo[0]:.1f}, {hi[0]:.1f}], "+("eligible" if lo[0]>=80 else "deferred"))
    st.caption("Explanation exposes measured-context features, predicted duration and quality gate, not causal attribution.")
else:
    st.markdown((ROOT/"docs/METHODS.md").read_text())
    st.markdown((ROOT/"docs/RESULTS.md").read_text())
