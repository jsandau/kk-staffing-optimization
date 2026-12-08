# Phase 5: staffing policy evaluation

Copy these files into the existing KK project root. This is an additive update, not a replacement repository. Run from the root after Phases 1–4:

```powershell
.\.venv\Scripts\python.exe src/phase5_evaluation.py
.\.venv\Scripts\python.exe src/test_phase5.py
Start-Process demo/staffing_policy_demo.html
```

No additional Python packages beyond `requirements-phases.txt` are needed. The script consumes the primary and strict holdout predictions and selection JSONs in `outputs/models/`. The strict sample excludes auxiliary data warnings. If these are missing, rerun phase3_models.py after preparing the data. The original Phase 4 optimizer remains unchanged. Six tests verify the analytical LP against SciPy, invalid inputs, absence of outcome leakage into the allocation, accounting, buffer monotonicity and strict-sample dates.

## Method and assumptions

The seasonal baseline uses the existing weekday + academic-period forecast; the forecast strategy uses the development-selected model (ridge_promotions in both archived samples); the buffered strategy multiplies the selected forecast by 1.20. The historical comparator uses actual labor hours. The proposed strategies solve min(c h + p u) subject to k h + u >= forecast target, minimum <= h <= maximum, and u >= 0. The code uses the mathematically equivalent analytical solution for the full grid, cross-checking the default against the existing SciPy solver. At equality p*k=c the lowest-hour optimum is selected. Each policy is scored against the same recorded throughput, which is never used to choose proposed hours. Historical hours are not artificially clipped to the assumed bounds (the count of days outside bounds is reported). The forecast buffer is an illustrative heuristic, not a calibrated prediction interval. High-demand dates are defined retrospectively from actual throughput using the development-derived threshold, 793.5 in the primary sample.

Default parameters: wage $17/hour; productivity 6 entries/hour; shortage penalty $5/entry; 10–400 labor hours; 20% buffer. These are not observed KK policies or measured service capacity. Development median entries per labor hour is 4.17 (descriptive, not a service-capacity estimate). Full factorial sensitivity: wages 12,15,17,18,21,25; productivity 3–9; penalty 1,3,5,10,15; buffer 0,10,20,30,40%; 1,050 parameter combinations. Bounds fixed for the grid and adjustable in the demo. Grid frequencies are not probabilities and should not be used to select the most favorable holdout scenario. Low penalties can mechanically favor minimum staffing regardless of forecasting quality.

## Results (archived Phase 1–4 predictions)

Primary: 38 holdout dates, 17 high-demand. Historical / seasonal baseline / ridge / buffered objective totals approximately $102,632 / $121,313 / $116,885 / $120,245. Historical staffing has the lowest objective at the default assumptions. Ridge beats the seasonal baseline in modeled objective by about $4,428 and in modeled coverage (75.6% vs 51.8%), but not historical staffing (81.4%). Buffered coverage is 82.4%, with higher hours and costs. On high-demand dates buffering reduces uncovered entries by 9.9% versus historical while increasing hours by 10.8%. Strict sample (31 holdout dates) also favors historical staffing at the default. Of 1,050 scenarios, buffered forecasts beat historical objective in 486, including 365 minimum-hours scenarios and 121 of the 685 non-minimum-hours scenarios. Do not characterize the 486 as a probability of savings.

## Outputs

- `outputs/phase5/primary_daily_policies.csv` and `strict_daily_policies.csv`: date-level allocations and post-decision scores.
- `primary_summary.csv`, `strict_summary.csv`: aggregate results for all and high-demand subsets.
- `sensitivity_grid.csv`: full primary-sample factorial evaluation, 8,400 rows (four policies, two subsets).
- `sensitivity_win_counts.csv`, `assumptions.json`.
- `figures/`: six PNG figures, including hours, cost-coverage tradeoff, parameter sensitivity, high-demand comparisons, objective components, buffer tradeoff.
- `demo/staffing_policy_demo.html`: standalone generated demo with embedded holdout attendance, forecasts and hours; keep local/private unless KK authorizes sharing. `demo/phase5_template.html` is source without private records.

## Limitations and next steps

Recorded entries are not unique customers or unconstrained demand. The capacity proxy is not occupancy, wait time, employee role coverage or actual lost sales. Actual hours worked may differ from planned staffing, and counter accuracy may be associated with staffing. Historical management can have access to additional information; the comparison is retrospective, not a causal test, and the holdout was previously viewed descriptively. All comparisons condition on reliably recorded operating dates, not all future operating days. The true staffing cost, productivity, shortage penalty and bounds remain unknown. Results support a conditional decision-support tool, not a recommendation to cut staff or claim actual savings. The next step is writing the final report and selecting presentation figures. Disclose AI assistance as required by course guidelines.

Commit only the new source files and README by default. Generated CSVs and HTML include internal KK information; do not publish without authorization.
