# Scientific methodology and IFW research alignment

Independent AI-assisted portfolio demonstrator for Leibniz University Hannover, IFW, Automatisierte Fertigungsplanung, vacancy 8908. Not affiliated with or endorsed by IFW.

The group's published focus includes adaptive process-chain planning, digital twins, CAx integration, quality feedback, energy and resource efficiency. This prototype addresses the scheduling, simulation and data-driven planning subset, not CAD/CAM or NC toolpath simulation.

## Synthetic environment

Six abstract machine IDs, two interchangeable machine alternatives per operation family. Each job has three ordered operations (abstract machining, finishing, inspection), a release time, due date, hardness, complexity and batch size. Alternative machine assignments produce alternative routes through the process chain (operation sequence itself is fixed). No real process parameters, material specs or CNC instructions. Input context and fictional parameters are in manufacturing/data.py. Synthetic processing times and quality scores derive from simple nonlinear functions plus noise; quality threshold 80 is an arbitrary score, not a manufacturing standard. Machine power (active/idle), variable cost and periodic grid CO2 intensity are fictional accounting factors, not plant data or a lifecycle assessment.

Per model seed (42,73), generate independent training 2,400, calibration 500, ordinary held-out 600, shifted held-out 600 observations; shift increases hardness and observation noise. Features operation, machine, hardness, complexity, batch. Random forest, histogram gradient boosting and MLP fitted separately for duration and quality. Fixed hyperparameters; MLP early stopping from training. Calibrated absolute residual quantile at ceil((n+1)*.9) supplies marginal split-conformal intervals. Models benchmarked on holdout sets with RMSE, MAE, coverage and width. Boosting preselected for scheduling rather than chosen from held-out scores. Estimate integer duration rounded upward and use quality lower 90% bound >=80 as eligibility gate; if a task has no eligible machine then defer whole case. Not conditional or OOD guarantees.

## Planning

FIFO, SPT and EDD priority baselines use serial schedule generation over precedence-ready operations, picking the alternative yielding earliest predicted completion. CP-SAT uses optional intervals for alternatives, exactly one selected, machine no-overlap, releases and precedences. Minimise makespan with one worker, 1-second limit, solver seed; if no solution, explicit EDD fallback. Report solver status, not false global optimality. CP-SAT optimal status applies to estimated-duration problem only. The NSGA-II chromosome has two continuous keys per operation: priority and machine-alternative choice. Serial decoding yields a feasible schedule; objectives are predicted makespan, active+idle energy, time-varying CO2 and total cost (active machine operating costs + energy cost + tardiness penalty). Population 28 for 22 generations. Choose compromise using equal-weight min-max normalised objectives within the returned front, prior to simulator evaluation. No claim of global Pareto optimality or fair algorithm runtime comparison. Carbon proxy is operational electricity only; no embodied emissions or material-waste data.

Energy = integrated power for active intervals plus standby power for all non-busy time over the episode; all machines assumed powered including outage. CO2 uses piecewise-constant fictional grid factors at 60-minute boundaries. Cost indicators in arbitrary units. Predicted quality is only a filter; realised synthetic quality checked after execution.

## Execution and autonomous replanning

SimPy executes tasks nonpreemptively in order constrained by job precedence and planned machine sequence. If elapsed times differ from predictions, operation may start earlier/later than planned while preserving dependency order. Releases enforced. Random processing and quality noise is reproducible per (scenario seed, job, operation, machine), so alternative policies share the same counterfactual random draw for any common assignment. Six matched scenarios (three job contexts per model seed, one shifted). Eight jobs × three operations each.

Outage on M0 from minute 40 until 135: running operation finishes, new starts wait for repair; no preemption, repair logistics or actual safety behavior modelled. Static strategies wait using original machine assignments. Adaptive CP-SAT begins from same CP-SAT initial plan, takes snapshot at minute 40, freezes every observed start and completed operation; for in-progress operation availability uses observed start plus predicted duration, capped below by epoch+1. No future realised completion fed to planner. Replan unstarted operations with updated releases, machine availability and known outage end; replay frozen history and execute remaining plan in dependency order. Repair completion is assumed known, a strong assumption. No external APIs or machines.

Realised outcomes: makespan, total tardiness, energy, grid CO2 proxy, cost and number of quality-score violations. Static CP vs adaptive CP paired comparison isolates replan policy conditional on same initial schedule and simulated disturbances. Also compare all static policies under normal and disrupted conditions. Approximate Pareto points independently simulated in ordinary execution (shifted job context still uses shifted noise). No real plant validation, no statistical generalisation from six scenarios. Full CSVs permit per-scenario analysis. Dashboard explanations report predicted durations, quality intervals and eligibility rather than causal feature attribution.

## References

- IFW automated planning: https://www.ifw.uni-hannover.de/angebote/auftragsforschung/automatisierte-fertigungsplanung
- IFW production systems: https://www.ifw.uni-hannover.de/institut/forschungsbereiche/produktionssysteme
- OR-Tools job shop scheduling: https://developers.google.com/optimization/scheduling/job_shop
- SimPy docs: https://simpy.readthedocs.io/en/stable/
- NSGA-II: https://pymoo.org/algorithms/moo/nsga2.html (Deb et al., 2002, doi:10.1109/4235.996017)
- Angelopoulos & Bates, conformal prediction: https://arxiv.org/abs/2107.07511
