# Executed evaluation

Two independent model seeds (42 and 73), 8,200 synthetic observations in total, 2,400 held-out observations. Six paired scheduling scenarios of eight jobs each, 24 operations per scenario; 66 realised policy/condition episodes. All six initial CP-SAT solver calls and six adaptive replans reported OPTIMAL for their estimated-time models (initial plans reused across outage conditions; each row repeats the same status). The MLP issued one maximum-iteration convergence warning. No external production data.

## ML model comparison

Mean of seed-specific metrics. Duration RMSE in synthetic minutes; quality RMSE in fictional score units. Each coverage is empirical for nominal 90% split-conformal interval.

| Target | Model | Ordinary RMSE | Shift RMSE | Ordinary coverage | Shift coverage |
|---|---|---:|---:|---:|---:|
| Duration | Forest | 1.124 | 2.335 | 91.4% | 59.3% |
| Duration | Boosting | 1.088 | 2.152 | 92.2% | 60.5% |
| Duration | MLP | 1.096 | 2.106 | 90.3% | 62.3% |
| Quality | Forest | 1.335 | 2.372 | 88.3% | 62.3% |
| Quality | Boosting | 1.325 | 2.283 | 88.4% | 64.5% |
| Quality | MLP | 1.385 | 3.538 | 90.4% | 54.6% |

Boosting was preselected. Under shift, uncertainty intervals are too narrow; no formal guarantee for the quality gate in novel contexts. No complete scenarios were deferred in this benchmark.

## Normal execution (mean, six matched scenarios)

| Policy | Makespan min | Energy kWh | CO2 kg | Tardiness min |
|---|---:|---:|---:|---:|
| FIFO | 129.54 | 37.50 | 11.02 | 6.29 |
| SPT | 141.85 | 37.78 | 11.08 | 18.13 |
| EDD | 135.27 | 37.99 | 10.94 | 0.00 |
| CP-SAT | 122.54 | 37.32 | 10.74 | 11.09 |
| NSGA-II compromise | 134.98 | 37.56 | 10.77 | 4.32 |

CP-SAT gave shortest mean makespan (5.4% lower than FIFO). EDD produced zero tardiness while CP-SAT did not, showing that makespan is not the only relevant objective. The selected NSGA-II compromises reduced average tardiness compared with CP-SAT but did not beat it on makespan, energy or CO2. NSGA-II generated 149 candidate schedules across six contexts, all checked for constraints; candidate counts depend on solver search and seed. The front is approximate, and predicted and realised objectives differ.

## Disrupted execution

| Policy | Makespan min | Energy kWh | CO2 kg | Tardiness min |
|---|---:|---:|---:|---:|
| FIFO | 201.85 | 40.52 | 14.41 | 147.15 |
| SPT | 220.23 | 41.04 | 14.52 | 180.58 |
| EDD | 213.39 | 41.24 | 14.83 | 131.46 |
| Fixed CP-SAT plan | 195.01 | 40.34 | 14.09 | 121.88 |
| NSGA-II compromise | 215.65 | 40.92 | 14.60 | 172.95 |
| Adaptive CP-SAT | 143.51 | 37.96 | 11.60 | 31.23 |

Against static CP-SAT under same outage: adaptive planning reduced mean makespan 26.4%, total tardiness 74.4%, energy proxy 5.9%, CO2 proxy 17.7% (ratio of group means). No quality-score violations observed in tested executions. This cannot establish quality guarantees, especially with severe undercoverage under material shift. All schedule traces were checked for precedence, release, eligibility of machine family and machine non-overlap. Actual machine safety not represented.

## Limitations

Synthetic shop, data, grid factors, quality score, outage and cost. No real CAD/CAM/CAQ integration, NC toolpath simulation, OPC UA, robot commands, material waste accounting, real plant, causal explanation or LCA. Three fixed steps, two alternatives per step, no sequence-dependent setup/transport or personnel constraints. Outage known at replanning epoch, repair duration assumed known, running work never interrupted. Simulation uses an abstract policy that would not be suitable for real failure handling. Only six small scheduling contexts, no public benchmark suite or statistically substantiated industrial gains. Interval coverage degraded under shift. No claim of research novelty or independently authored work: AI-assisted portfolio prototype. Independently reproduce and understand before presenting. Joblib uses pickle: load only trusted artifact, or regenerate. CPU verified on Linux, Windows not executed; CI is proposed only.

Verification: 11 automated tests passed; MLP convergence and dependency deprecation warnings retained in tests.log.
