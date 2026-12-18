<div align="center">
  <img src="https://raw.githubusercontent.com/CyprianFusi/genai-business-advisor/main/assets/binati_logo.png" alt="BINATI AI Logo" width="75"/><strong></strong>

  # AI-Powered Sustainable and Autonomous Manufacturing Planning Digital Twin

  _By **Cyprian Fusi @ BINATI AInalytics**_
</div>

Version 1.0 — CPU-friendly independent AI-assisted research demonstrator tailored to Leibniz University Hannover, IFW, Automatisierte Fertigungsplanung (vacancy 8908). Independent portfolio work, not affiliated with the university. Synthetic data, no real machine control.

# Screenshots
<details>
<summary>Click to view application screenshots</summary>

![FIFO baseline schedule](assets/ui_1.png)

<sub><b>Figure 1.</b> Schedule lab: Gantt chart of the FIFO (first-in-first-out) baseline for recorded scenario 0, showing jobs allocated across machines M0–M5 (makespan ≈ 124 min).</sub>

![SPT dispatching schedule](assets/ui_2.png)

<sub><b>Figure 2.</b> Schedule lab: the same scenario planned with Shortest Processing Time (SPT), a dispatching rule that yields a longer makespan and some tardiness.</sub>

![EDD dispatching schedule](assets/ui_3.png)

<sub><b>Figure 3.</b> Schedule lab: Earliest Due Date (EDD) policy, which prioritises jobs by deadline and avoids tardiness on this scenario.</sub>

![CP-SAT optimal schedule](assets/ui_4.png)

<sub><b>Figure 4.</b> Schedule lab: schedule from the CP-SAT constraint solver, proven optimal with the shortest makespan of all policies (≈ 123 min).</sub>

![NSGA-II multi-objective schedule](assets/ui_5.png)

<sub><b>Figure 5.</b> Schedule lab: schedule from the NSGA-II evolutionary optimiser, which trades makespan against energy, CO₂ and cost.</sub>

![Operation-level results and policy KPI comparison](assets/ui_6.png)

<sub><b>Figure 6.</b> Schedule lab: operation-level table (start, end, duration, predicted and actual quality) above a KPI comparison of all five policies (makespan, energy, CO₂, cost, tardiness, quality violations).</sub>

![New planning scenario and simulation output](assets/ui_7.png)

<sub><b>Figure 7.</b> Schedule lab: generating a new scenario from a job seed and job count, then running <em>Plan and simulate</em> to get a feasible schedule and its KPI summary as JSON.</sub>

![ML evaluation: surrogate model metrics and explanations](assets/ui_8.png)

<sub><b>Figure 8.</b> ML evaluation: forest, boosting and MLP surrogate models for operation duration and quality (RMSE, MAE, interval coverage and width on test versus shifted data), plus per-machine option explanations.</sub>

![Disruption lab: static vs adaptive plan under machine outage](assets/ui_9.png)

<sub><b>Figure 9.</b> Disruption lab: recorded M0 outage; the static CP-SAT plan (top) is pushed out to ≈ 200 min, while the adaptive CP replan (bottom) finishes by ≈ 133 min.</sub>

![Disruption lab: policy comparison and custom outage replanning](assets/ui_10.png)

<sub><b>Figure 10.</b> Disruption lab: KPI table for all policies under the outage, with controls for the failed machine and repair time, and a static-versus-adaptive replan comparison (9 operations frozen).</sub>

</details>

## Windows PowerShell quick start

Python 3.12 recommended.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the local URL printed by Streamlit. The dashboard reads included models/results for seeds 42 and 73. Exact tested direct package versions in requirements-tested.txt; not a full lock. Joblib artifacts are pickle-based, load only from a trusted source or regenerate. No GPU, internet after dependencies installed, cloud API or external datasets needed.

```powershell
$env:OPENBLAS_NUM_THREADS="1"
$env:OMP_NUM_THREADS="1"
.\.venv\Scripts\python.exe run_experiments.py --seed 42 73 --output results
.\.venv\Scripts\python.exe -m pytest -q
```

Linux/macOS: use python3 -m venv and .venv/bin/python. Use a different output folder for new experiments to preserve provided results. Dashboard defaults to results/seed_42 and seed_73.

## Components

- manufacturing/data.py: synthetic flexible shop, machine alternatives, quality and duration oracle, energy and time-dependent carbon accounting.
- manufacturing/learning.py: forest, boosting and MLP, split-conformal uncertainty and quality eligibility gate.
- manufacturing/planning.py: dispatching baseline, CP-SAT, NSGA-II with priority/route encoding.
- manufacturing/simulation.py: SimPy execution, outage, snapshot and adaptive replanning.
- run_experiments.py: full two-seed scientific benchmark, archived predictions, schedules, candidate fronts, traces, figures and metadata.
- app.py: schedule lab, disruption lab, Pareto explorer, ML evaluation and methodology.
- tests/: tests for data, constraints, simulation, freeze semantics, accounting and dashboard.
- docs/METHODS.md and docs/RESULTS.md: assumptions, research alignment, metrics, interpretation and limitations.
- .github/workflows/ci.yml: proposed Windows/Linux verification (not executed on GitHub).

## Scientific scope

This is a synthetic research demonstrator, not a manufacturing control system. It plans alternative machine routes and fixed three-step chains, not real CNC processes or factory layouts. Carbon/cost estimates are fictional proxies. No real safety procedures, production settings or plant deployment. The adaptive control policy assumes a known repair time and nonpreemptive outage behavior. Read the negative results before interpreting improvements.
