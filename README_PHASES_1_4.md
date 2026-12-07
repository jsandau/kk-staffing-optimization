# KK staffing optimization | Phases 1–4

This is a local add-on to the existing repository, not a replacement for the source collection pipeline. Use the latest enriched input `data/processed/daily_staffing_with_promotions.csv` (365 dates, 66 original columns). All generated files are derived from it. No remote Git changes were made. Keep private data and derived plots/outputs local unless KK permits sharing.

## Run in VS Code PowerShell, from repository root

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-phases.txt
.\.venv\Scripts\python.exe src/phase1_clean.py
.\.venv\Scripts\python.exe src/phase2_eda.py
.\.venv\Scripts\python.exe src/phase3_models.py
.\.venv\Scripts\python.exe src/test_optimization.py
.\.venv\Scripts\python.exe src/phase4_optimization.py --demand 800 --wage 17 --productivity 6 --penalty 5 --minimum-hours 30 --maximum-hours 250
```

Open `demo/staffing_optimizer.html` directly in a browser. It is self-contained, works offline, and has no private data. Link it from a slide or switch to the browser during the presentation; embedded HTML is not guaranteed to work in PowerPoint or PDF. `outputs/eda_gallery.html` contains all twelve figures as a portable private gallery. Individual PNGs are in `outputs/figures`. The gallery is a generated snapshot; rerun the scripts to refresh PNGs. Forecast metrics, tuning, development/holdout predictions and selection metadata are in `outputs/models`.

## Method and limitations

- All calendar dates audited, primary sample = positive recorded entries and positive labor. Zero records are ambiguous, not imputed. Auxiliary flags retained in primary; strict sensitivity drops them. Eligibility is retrospective and conditions on positive demand and labor, so forecasts do not determine opening or capture genuinely zero-demand days.
- Development Nov 2025–Aug 2026, rolling validation windows Mar–Apr, May–Jun, Jul–Aug. Holdout Sep–Oct; previously viewed descriptively. Select by pooled development MAE, freeze parameters before holdout. High-demand subset defined by training 75th percentile. All prediction features are allowlisted; no same-day attendance-derived variables or labor. Weather uses actual observations and is separate retrospective scenario; promotions may not be known when scheduling, and seasonal proxies are unconfirmed. Football/hockey flags taken as supplied; resolve schedule discrepancies separately. No causal claims.
- Primary model selected: ridge with promotions (alpha=1). Development MAE 323.24, holdout MAE 372.39 (n=38). High-demand holdout MAE 449.33 (n=17, threshold 793.5). Strict sensitivity: n=208 total; holdout n=31, ridge promotions MAE 377.65. The primary holdout was already viewed descriptively; do not tune further on it.
- LP: min c*h+p*u subject to k*h+u>=D, lower<=h<=upper, u>=0. Hours continuous; k, wage, penalty, staffing bounds unverified. At p*k=c, multiple optima can exist; HTML uses lowest-hour optimum. The single-scenario LP is intentionally simple; use forecast-error scenarios in phase 5 if agreed. Historical worked hours cannot establish true service capacity. No claimed savings or measured service level.
- Phase 5 (historical vs baseline vs optimized policy evaluation) intentionally not implemented. Freeze staffing assumptions or run transparent sensitivity analysis before comparison.
- Tested with Python libraries numpy 2.3.5, pandas 2.2.3, matplotlib 3.10.8, sklearn 1.8.0, scipy 1.17.0. Six LP unit tests passed. ChatGPT generated analysis code, charts, LP and demo; authors should review, rerun and document actual AI contributions per course policy.
