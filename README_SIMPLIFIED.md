# Kollege Klub staffing: simplified final project

**Research question:** Can Kollege Klub make better staffing decisions by using historical attendance data and information about upcoming events?

## Step 1: Understand demand

Run from the existing repository root in PowerShell:

```powershell
.\.venv\Scripts\python.exe src/01_clean_data.py
.\.venv\Scripts\python.exe src/02_understand_demand.py
```

Both scripts use the existing dataset `data/processed/daily_staffing_with_promotions.csv`. The update does not replace that dataset. Dependencies are pandas and matplotlib, already used in the original project. The cleaned dataset is regenerated at `data/processed/modeling_dataset.csv`. The source data remain unchanged. Outputs are under `outputs/simplified/` to avoid mixing them with old charts.

### Cleaning

Of the 365 dates, keep the 232 with both positive recorded entries and positive labor hours. Exclude 78 zero/zero days (possible closures), 54 zero-entry positive-hours days (possible missing counts or prep shifts), and one positive-entry zero-hours day (possible reporting mismatch). The full audit retains every date. Other quality flags are retained but not used to make further exclusions. Positive counts do not prove accurate counting. 24 eligible records still have auxiliary warnings. Results describe recorded entries, not necessarily unique visitors or true demand. Missing counts may depend on staffing, and exclusion can bias estimates. There are 194 development dates before Sep 1, 2026, and 38 retrospective holdout dates after that cutoff.

### Five figures

| Figure | Main observation |
|---|---|
| 01_weekday_semester.png | Weekday patterns change by academic period; summer Tuesdays stand out. Small groups (e.g. Monday) are not reliable summaries. |
| 02_attendance_over_time.png | Attendance varies over the year. Each dot is an eligible day; the line is the mean of eligible days within each month. |
| 03_football_attendance.png | Eligible Saturdays average 566 entries without a home game and 2,288 with a home game (only five eligible game Saturdays). |
| 04_promotion_attendance.png | Senior Thursdays and FAC Fridays have higher recorded attendance than matching weekdays without identified promotions. These flags are partly inferred and are confounded with academic period. |
| 05_attendance_vs_labor.png | Attendance and historical worked hours are positively associated (r = 0.921). This does not establish the staffing level necessary to provide adequate service. |

Figures are full-year descriptive summaries, including the previously explored holdout. Do not claim a completely untouched test sample or causal effects from these charts.

## Next steps (not part of this update)

2. Predict demand: weekday averages, weekday/academic-period averages, ridge regression with calendar and promotion features. Retain chronological validation.
3. Recommend staffing: a two-variable linear program, with fixed illustrative wages and staffing bounds and two adjustable assumptions (service capacity and shortage penalty).
4. Evaluate the decision: historical staffing, seasonal-baseline staffing, ridge-based staffing; compare modeled costs and coverage under common assumptions.

The previous full implementation is preserved on the existing branch. Do not delete raw data or overwrite the enriched input. This update was tested against the archived 66-column dataset, not a live GitHub checkout. The data and plots are internal business information; share only with authorization.
