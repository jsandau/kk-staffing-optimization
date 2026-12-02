# Kollege Klub Staffing Optimization | IE 5533

Starter repository for the two-person fall 2026 course project. The goal is to recommend daily labor-hour budgets based on predicted recorded attendance, and compare simulated costs and coverage against simple weekday policies and historical worked hours.

## Quick start (Windows PowerShell)

Open this folder in VS Code, then in its terminal run:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src/01_prepare_data.py
.\.venv\Scripts\python.exe src/02_explore.py
.\.venv\Scripts\python.exe src/03_baseline.py
```

On macOS/Linux, use `python3 -m venv .venv` and `.venv/bin/python` in place of the Windows executable.

## Data and scope

- `data/raw/attendance.csv`: supplied daily counter export.
- `data/raw/labor.docx`: supplied labor table. It is headerless; the last column is provisionally interpreted as total hours. Confirm meaning of the other columns.
- `data/processed/daily_staffing.csv`: reproducible one-to-one date join, all 365 dates, with diagnostic flags. No dates are discarded or imputed.
- `outputs/`: descriptive summaries, plots, and development-only weekday baseline predictions.

The dates in both actual files are November 1, 2025 through October 31, 2026. The labor document title suggests a longer period, but its contents do not. Treat counts as recorded entries, not unique people or unconstrained demand. Validate the operational-day cutoff and clock convention. Confirm zero counts, possible closures, inconsistent exit totals, and whether reported peaks refer to one or multiple zones.

The baseline script provisionally focuses on Tuesday/Thursday/Friday/Saturday, based on the observed recurring patterns. It retains zero counts. Confirm scope with management and document any changes before evaluating the final model. Development train: Nov-May; validation: June-Aug; final evaluation: Sep-Oct. Use chronological validation and no same-day realized labor, peak or exit features to predict demand. The initial full-year data audit is descriptive; final metrics have not been calculated.

## Next tasks

1. Confirm data definitions, opening calendar, events/promotions, labor minimums and capacity assumptions with manager.
2. Add calendar features known before scheduling (semester, breaks, known home events, promotion schedule). Weather forecasts only if available as of scheduling; realized weather is a retrospective scenario.
3. Compare weekday baseline with an interpretable regression including weekday-by-semester or promotion interactions. Optionally compare a small regularized tree model.
4. Set up a labor allocation rule using plausible throughput per labor hour, minimum hours, wage and shortage penalty. Test sensitivity; do not claim actual cost savings or service quality without validation.
5. Freeze choices, evaluate on final holdout, compare baseline decision and actual hours under identical assumptions, and write the report.

## Confidentiality and reproducibility

Raw and processed data and generated outputs are ignored by Git. Keep the repository private unless management approves disclosure; the local ZIP includes the supplied source data. Share only with authorized team members. The submitted report must document assumptions, contributions and AI assistance. This starter was generated using ChatGPT for project planning, initial audit, source extraction, and baseline/EDA code; review and validate all code and outputs yourselves.
