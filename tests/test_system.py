from pathlib import Path
import numpy as np
import pytest
from manufacturing.data import *
from manufacturing.learning import Predictor
from manufacturing.planning import *
from manufacturing.simulation import *
@pytest.fixture(scope="module")
def setup():
    m=Predictor(42).fit(dataset(1500,42),dataset(300,43));js=jobs(142,6);return m,js,m.options(js)
def test_data():
    a=dataset(50,1);assert a.equals(dataset(50,1))
    assert (a.machine//2==a.operation).all()
    assert dataset(50,2,True).hardness.mean()>a.hardness.mean()
def test_model(setup):
    m,js,opts=setup;assert len(opts)==len(js)*3
    assert all(q>=QUALITY_FLOOR for a in opts.values() for _,_,q in a)
    assert m.interval("quality",features(js[0],0,0))[0].shape==(1,)
def test_serial(setup):
    _,js,opts=setup
    for p in ("FIFO","SPT","EDD"): check_schedule(serial(js,opts,p),js)
def test_cp(setup):
    _,js,opts=setup;p,status=cp_schedule(js,opts,42)
    check_schedule(p,js);assert status in ("OPTIMAL","FEASIBLE") or status.startswith("FALLBACK")
def test_pareto(setup):
    _,js,opts=setup;f,s,i=pareto(js,opts,pop=12,gens=5)
    assert len(f)==len(s) and 0<=i<len(f)
    for p in s:check_schedule(p,js)
def test_simulation(setup):
    _,js,opts=setup;p=serial(js,opts)
    a=execute(p,js,81);b=execute(p,js,81)
    assert a.equals(b);check_schedule(a,js)
def test_outage_and_replan(setup):
    _,js,opts=setup;p,_=cp_schedule(js,opts);event=(0,40,135)
    a=execute(p,js,83,outage=event);b,status,frozen=adaptive(p,js,opts,83,event)
    for df in (a,b):
        check_schedule(df,js);assert not ((df.machine==0)&(df.start>=40)&(df.start<135)).any()
    seen=execute(p,js,83,cutoff=40)
    for r in seen.itertuples():
        row=b[(b.job==r.job)&(b.op==r.op)].iloc[0]
        assert row.start==pytest.approx(r.start) and row.machine==r.machine
    assert frozen==len(seen)
def test_carbon():
    assert carbon_energy(0,60,1)==pytest.approx(.38)
    assert carbon_energy(30,90,1)==pytest.approx(.275)
def test_energy(setup):
    _,js,opts=setup;p=serial(js,opts);a=metrics(p,js)
    assert a["energy"]>=a["active_energy"]>0 and a["co2"]>0
def test_dashboard():
    from streamlit.testing.v1 import AppTest
    a=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py")).run(timeout=30)
    assert not a.exception
    for p in ["Disruption lab","Pareto explorer","ML evaluation","Methods"]:
        a.sidebar.radio[0].set_value(p).run(timeout=30);assert not a.exception
def test_dashboard_actions():
    from streamlit.testing.v1 import AppTest
    a=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py")).run(timeout=30)
    next(w for w in a.selectbox if w.label=="Planning policy").set_value("CP_SAT").run(timeout=30)
    a.button[0].click().run(timeout=30)
    assert not a.exception
    a.sidebar.radio[0].set_value("Disruption lab").run(timeout=30)
    a.button[0].click().run(timeout=30)
    assert not a.exception
