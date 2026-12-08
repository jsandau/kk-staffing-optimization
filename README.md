# Kollege Klub Staffing Optimization | IE 5533

Fall 2026 course project by Jacob Sandau and Brock Foslien.

**Research question:** Can Kollege Klub make better staffing decisions by using historical attendance data and information about upcoming events?

## Run the analysis

From the repository root, in Windows PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src/01_clean_data.py
.\.venv\Scripts\python.exe src/02_understand_demand.py
.\.venv\Scripts\python.exe src/03_predict_demand.py
.\.venv\Scripts\python.exe src/04_optimize_staffing.py
.\.venv\Scripts\python.exe src/05_evaluate_staffing.py
Start-Process demo/staffing_calculator.html
```

Skip virtual environment creation if it already exists. On macOS/Linux use `python3 -m venv .venv` and `.venv/bin/python`. The required input is `data/processed/daily_staffing_with_promotions.csv`; obtain it from the authorized project data if unavailable. The calculator works offline. Generated outputs are recreated locally.

## Project structure

```text
data/raw/                    Original source files and promotion calendar
data/processed/              Joined and enriched input data
src/01_clean_data.py          Audit and select eligible observations
src/02_understand_demand.py   Five exploratory figures
src/03_predict_demand.py      Three forecasts and chronological validation
src/04_optimize_staffing.py   Linear program and seven checks
src/05_evaluate_staffing.py   Three staffing strategies and sensitivity
demo/staffing_calculator.html Interactive calculator
outputs/simplified/          Generated results and eight figures
report/outline.md            Final report outline
README.md                    Methodology and instructions
requirements.txt             Python dependencies
```

The original implementation and data preparation scripts are preserved on the [phases-1-4 branch](https://github.com/jsandau/kk-staffing-optimization/tree/phases-1-4). This streamlined branch reproduces the analysis from the enriched input, not the entire raw-to-enriched collection process. Some external features were collected manually.

## 1. Understand demand

The dataset covers 365 calendar dates, November 1, 2025 through October 31, 2026. Keep the 232 days with positive recorded entries and positive labor hours. Exclude 78 zero/zero days, 54 zero-entry positive-hours days, and one positive-entry zero-hours day. Keep every date in the audit and retain secondary warnings (24 eligible days). The labor document's last column is provisionally interpreted as total worked hours. Positive counts do not guarantee accuracy; the inclusion rule may bias the sample if counting depends on staffing.

Five descriptive figures show attendance by weekday and academic period, daily and monthly attendance over time, home football game Saturdays versus other Saturdays, Senior Thursdays and FAC Fridays versus corresponding weekdays without identified promotions, and attendance versus worked labor hours. These are associations, not causal effects.

## 2. Predict demand

| Model | Development MAE | Holdout MAE | High-demand holdout MAE |
|---|---:|---:|---:|
| Weekday average | 435.16 | 566.77 | 897.19 |
| Weekday and academic period average | 350.04 | 455.91 | 803.40 |
| Ridge regression | 323.24 | 372.39 | 449.33 |

The seasonal baseline falls back to the weekday average if fewer than three matching historical observations exist. Ridge encodes weekday and academic period and incorporates calendar, sports, promotion and patio-season proxy indicators. Numeric predictors are standardized on training data only. Actual same-day labor, occupancy and realized weather are not predictors.

Development comprises 194 eligible dates before September 1, 2026. Expanding validation windows cover March-April, May-June and July-August. Choose ridge alpha from 1, 10, 50 and 100 using pooled chronological validation MAE. Select the model on development data, refit, then evaluate on 38 eligible September-October dates. High demand is at or above the training 75th percentile (793.5 entries on holdout; 17 dates).

Ridge (alpha = 1) reduces holdout MAE by 34.3% versus weekday mean and 18.3% versus seasonal mean, but underpredicts 13 of 17 high-demand dates. The holdout was previously examined descriptively, and promotion information may not have been known at scheduling time. These are retrospective results. The earlier analysis evaluated additional models; the three here form the simplified core.

## 3. Recommend staffing

Choose labor hours h and modeled uncovered entries u to minimize `17*h + p*u`, subject to `k*h + u >= predicted entries`, `10 <= h <= 400`, and `u >= 0`.

Fixed illustrative assumptions: $17 per labor hour and 10-400 daily labor hours. Adjustable assumptions: k (modeled entries served per labor hour, default 6) and p (hypothetical penalty per uncovered entry, default $5).

When k*p > 17, an additional hour avoids more penalty than it costs until demand is covered or the upper bound binds. When k*p < 17, minimum staffing is optimal; at equality, the minimum-hour optimum is used. For 900 forecast entries, default parameters give 150 hours and $2,550 modeled cost. Python uses SciPy's LP solver; the browser uses the equivalent formula.

## 4. Evaluate the decision

Compare historical worked hours, seasonal-forecast staffing and ridge-forecast staffing. Use the same LP for both forecast strategies and evaluate all strategies against actual recorded holdout entries. Historical hours are used as observed, not clipped to planning bounds.

| Strategy | Labor hours | Modeled coverage | Total modeled cost |
|---|---:|---:|---:|
| Historical staffing | 4,471.30 | 81.44% | $102,632.10 |
| Seasonal baseline | 3,066.09 | 51.76% | $121,312.87 |
| Ridge staffing | 4,817.45 | 75.61% | $116,884.50 |

Ridge improves modeled cost relative to seasonal staffing by 3.65%, but costs 13.89% more than historical staffing under default assumptions. Historical worked hours may incorporate information and adjustments unavailable to the forecasts.

Sensitivity: vary k from 3 to 9 and p across $1, $3, $5, $10, $15 (35 scenarios). Historical staffing wins 20, ridge wins four, and the forecast strategies tie for lowest cost in 11 minimum-staffing regimes. These counts are not probabilities. Do not select parameters based on holdout wins.

The model is an illustrative decision-support tool, not evidence of realized savings or actual customer losses. Service capacity, wages, staffing bounds and shortage penalties are not verified management parameters. Daily entries do not measure simultaneous occupancy, and historical productivity does not establish sufficient staffing. Aggregate labor hours do not specify individual shifts.

## Outputs and submission

- `outputs/simplified/figures/`: five descriptive figures, model MAE comparison, staffing cost comparison, and sensitivity heatmap.
- `outputs/simplified/results/`: forecasts, model metrics, selection, daily staffing recommendations, overall and high-demand comparisons, and sensitivity grid.
- `outputs/simplified/date_audit.csv`: all dates and inclusion flags.

Final report: at most six pages excluding references and appendices, 11-point font, single spacing, one-inch margins. Due December 21, 2026 at noon. Include actual team contributions, reproducible code, permitted data or access instructions, and AI assistance.

## Data provenance, confidentiality and AI assistance

Attendance and labor are KK internal records. Calendar information came from the [UMN academic calendar](https://onestop.umn.edu/calendar/academic-calendar); sports schedules from [GopherSports](https://gophersports.com/); weather from [Minnesota DNR](https://www.dnr.state.mn.us/climate/historical/daily-data.html?sid=218450); promotions from supplied [KK Instagram](https://www.instagram.com/thekollegeklub_dinkytown/) posts and screenshots. Promotion recurrence and patio availability are partly inferred, not verified daily records. Weather remains in the dataset but is not used in the final forecast.

Keep internal data and outputs private unless KK authorizes disclosure. Ignore rules do not protect files already tracked by Git. Review visibility and existing history accordingly.

ChatGPT assisted with project planning, preparation, feature engineering, code, visualizations, modeling, optimization, testing and documentation. The team should review these methods and results and disclose actual AI use and member contributions.
