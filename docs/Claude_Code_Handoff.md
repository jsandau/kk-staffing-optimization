# Claude Code handoff: Kollege Klub staffing optimization

## Your assignment
Implement phases 1–4 of our IE 5533 Operations Research for Data Science project independently. Work in my existing private GitHub repository in a new branch (e.g. `claude-phases-1-4`); inspect its actual structure and `git status` first. Do not overwrite raw files, publish private data, push automatically, or implement phase 5 yet. This brief defines the task rather than prescribing an expected winning model. Make the code readable for undergraduate students, reproducible, and documented. Run tests and report actual results, assumptions, and failures. Use existing files where possible; ask only for genuinely missing inputs. Do not fabricate data, promote inferred events to verified status, or claim realized savings.

## Background and course requirements
- Team: Jacob Sandau and Brock Foslien, University of Minnesota, IE 5533, Fall 2026.
- Decision maker: Kollege Klub (KK) Dinkytown bar manager. Decision: allocate total employee labor hours each operating day before attendance is known, to balance labor cost and modeled service capacity. Daily records are not individual shift schedules; do not claim role or hourly staffing optimization.
- The proposal and preliminary report were graded 5/5 and 10/10. Professor specifically warned that more employees may cause more accurate customer counting, introducing correlation between observed attendance and labor. Discuss both endogenous staffing and measurement bias; correlation is not a productivity or causal service estimate.
- Guidelines emphasize a real decision problem, meaningful baselines, honest validation, sensitivity and interpretability. Final report due December 21, 2026 at noon, <=6 pages excluding references and appendices, 11 pt single spaced, one-inch margins. Include code, data or access instructions, reproducibility instructions, member contributions and precise AI disclosure. Selected teams give 8–10 minute presentations.

## Files to provide or locate
Use the current GitHub clone as the working directory. If anything below is not already in the repo, provide it via authorized local files, not a public link. Data may be gitignored even when locally present.

| File | Purpose |
|---|---|
| `project-guidelines.pdf` | Assignment and evaluation requirements |
| `first_proposal.pdf` | Initial project scope and instructor feedback |
| `Detialed_proposal.pdf` | Preliminary report and instructor feedback (filename misspelling intentional) |
| `KK Daily Capacity Totals 11.1.25 - 10.31.26.csv` / `data/raw/attendance.csv` | Daily counter export |
| `Nov 1, 2025-Dec 31, 2026 Hours Worked.docx` / `data/raw/labor.docx` | Daily payroll table; content ends Oct 31, 2026, despite title; no headers for hours components |
| `Weather data - Sheet1.csv` | MN DNR weather observations |
| `daily_staffing - daily_staffing.csv.csv` | User's original merged / manually annotated data |
| `daily_staffing_enriched.csv` | Weather, schedules, calendar, patio proxy features |
| `daily_staffing_with_promotions.csv` | Main modeling input, 365 rows and 66 original columns; expected `data/processed/` |
| `kk_promotion_calendar.csv` | Source-dated event registry including out-of-range events, expected `data/raw/` |
| `add_kk_promotions.py` | Existing reproducible promotion feature engineering |
| `image.webp`, `image(1).webp` … `image(7).webp` | Instagram story screenshots documenting recurring specials, optional if source review is needed |

Use the most recent final modeling CSV as the input; preserve immutable raw and intermediate files. The existing scripts `01_prepare_data.py`, `02_explore.py`, `03_baseline.py` may be useful context, but do not assume their old focus on four weekdays is the desired final scope. If testing independently against ChatGPT, do not read its newly generated outputs or model code until after your own implementation.

## Source registry
These sources were used during data collection. Verify supplied event flags if possible, especially apparent conflicts. Do not silently replace the existing calendar. Record source, event date vs post date, and any corrections separately.
- 2025 football: https://gophersports.com/sports/football/schedule/2025
- 2026 football: https://gophersports.com/sports/football/schedule/2026
- 2025–26 hockey: https://gophersports.com/sports/mens-ice-hockey/schedule/2025-26
- 2025–26 hockey secondary: https://en.wikipedia.org/wiki/2025%E2%80%9326_Minnesota_Golden_Gophers_men%27s_ice_hockey_season
- 2026–27 hockey: https://gophersports.com/sports/mens-ice-hockey/schedule/2026-27
- MN DNR St. Paul station 218450: https://www.dnr.state.mn.us/climate/historical/daily-data.html?sid=218450&sname=UNIVERSITY%20OF%20MN%20ST.%20PAUL&sdate=por&edate=por
- UMN academic calendar: https://onestop.umn.edu/calendar/academic-calendar
- KK Instagram: https://www.instagram.com/thekollegeklub_dinkytown/ (historical story availability limited; use supplied calendar and screenshots)
- KK website: https://kkminnesota.com/

## Data dictionary and caveats
`date` (business-day boundaries unconfirmed), `throughput` (recorded entries, not unique people or latent demand), `peak_count` (simultaneous recorded occupancy), `peak_time`, `avg_stay_seconds`, `total_exits`, `labor_hours` (last numeric column in headerless payroll table), `hours_component_1`, `hours_component_2` (meaning unconfirmed), `weekday`, `month`. Existing flags include `zero_throughput_positive_labor`, `positive_throughput_zero_labor`, `exits_exceed_entries`, `stay_over_six_hours`, `hours_sum_difference`. Academic columns: `academic_period`, `spring_break`, `thanksgiving_break`, `finals_study_period`, `commencement_day`, `winter_break`, `summer_period`, `semester_start`, `semester_end`, `university_closed_flag`. Sports: `home_football_game`, `football_opponent`, `home_hockey_game`, `hockey_opponent`, `hockey_start_time_ct`. Weather: `temp_max_f`, `temp_min_f`, `temp_mean_f`, `precip_inches`, `snow_inches`, `snow_depth_inches`, trace flags. Trace values encoded as zero plus a trace indicator. Patio: `patio_open` all unknown, `patio_season_proxy` May–Oct, `patio_extended_season_proxy` Mar 28–Oct 31, `patio_open_proxy` and `patio_extended_open_proxy` combine assumed season and actual weather thresholds (max >=60°F, precip <0.1 in, no snowfall). `patio_event_advertised` is an announcement, not proof of opening. Promotions: `fac`, `senior_thursday`, `breakfast_klub`, `hockey_pregame`, `live_music`, `giveaway`, `watch_party`, `special_event`, `graduation_special`, `power_hour`, `summer_tuesday`, `promotion_evidence`, `promotion_evidence_count`, `bar_promotions`, `promotion_confirmed`. Zero promotion flag means not identified/inferred, not proof of absence. Never infer actual patio capacity or service quality from throughput.

### Promotion context
FAC = school-year Friday 2–8 PM. Senior Thursdays: fall 2025 through Dec 11 (start inferred); spring 2026 Jan 22–May 7; fall 2026 starting Sep 10. Thanksgiving and spring break excluded provisionally. September 2026 stories show Tuesday–Thursday early grilled cheese special, daily late specials, Thursday senior discount and Friday FAC. Exact prices not assumed constant historically. Key events: Nov 22 2025 Northwestern away-game watch party; Jan 22 VIP giveaways; Mar 19 Wild watch party; Mar 28 Après Ski patio party; Apr 9 Glenny Balls tour; Apr 11 Wild watch party; Apr 30 senior ticket discount; May 9 senior send-off; May 15–18 graduation specials; Jun 19–20 patio music; Sep 5 Breakfast Klub despite home-football flag 0; Sep 12 and 19 game-day promotions; Sep 18, 25, Oct 2, 10 weather-permitting music; Sep 19 patio party; Oct 13 men's hockey pregame program announced. Nov 21 2026 event outside dataset. January 28 post suggests winter patio closure. March 28 shows earlier potential use, not continuous spring opening. Summer Tuesday demand anomaly remains unexplained. Use source evidence and calendar, not unsupported extrapolation.

## Phase 1: clean and audit
1. Verify exact one-to-one dates Nov 1 2025–Oct 31 2026, numeric types, no duplicate or missing dates, data integrity, retained features, and counts. Preserve all 365 dates in a date audit with transparent reason flags.
2. User explicitly wants all reliably recorded operating days first, separately evaluate busy nights. Provisional primary sample: positive throughput AND positive labor (expected 232). Other records: 54 zero entries with positive labor, 78 zero both, 1 positive entries zero labor. These may indicate closure, prep shift or tracking failure. No automatic imputation. If source data changes, report counts and explain. Include tiny positive values; keep auxiliary flags unless throughput definitively invalid. Add strict sensitivity excluding exit-over-entry, stay >6h, peak > entries and positive entries with zero peak (expected 24 flags among primary rows). Check October 3 2026: high labor but zero entries; don't treat as real zero demand. This is a retrospective eligibility rule, not a future opening-day classifier; sample selection bias must be stated.
3. Save `modeling_dataset.csv` separately, with diagnostics. Retain input. Do not use target-derived diagnostics or labor as forecast features.

## Phase 2: exploratory visualizations
Produce readable PNGs with units, group sizes, titles, and explicit caveats. Create scripts or a notebook that regenerates all charts. Separate descriptive full-year EDA from development-only choices. Required charts:
1. Daily recorded attendance time series, with flagged/excluded dates and holdout boundary.
2. Weekday × academic period heatmap of mean attendance (include sample sizes and empty cells).
3. Saturday home-football vs non-home-game boxplots, avoid all-days confounding.
4. Thursday Senior Thursday vs not identified boxplots.
5. Friday FAC vs not identified boxplots.
6. Temperature vs attendance colored by academic period.
7. Estimated patio open vs closed comparison (explicitly proxy).
8. Attendance vs historical labor scatter, optionally color game days.
9. Recorded entries per worked hour, highlight outliers, not a service capacity estimate.
10. Audit by weekday. Add numeric summaries and short grounded interpretations. Do not claim causal effects.

## Phase 3: predictive models and evaluation
Target = recorded daily throughput on provisional operating days. Use nonnegative predictions. Baselines: historical weekday mean; weekday × academic period mean with >=3 observations else fallback to weekday, then overall mean. Build ridge regression (calendar and sports, then add promotion flags) and regularized random forest with calendar + promotions. Include weekday/academic categorical features, summer Tuesday interaction, break/finals/commencement, home football/hockey, assumed patio season. Consider selected nonredundant promotion flags (FAC, senior Thursday, special event, live music, graduation special, Breakfast Klub, hockey pregame). Model weather separately as retrospective observed-weather scenario (temp max, precipitation, snowfall, weather-adjusted patio proxy); actual weather is not known at scheduling. Promotion schedule lead time and recurrence also uncertain; document. Use explicit allowlist. Never use same-day labor hours, peak occupancy, exits, stay length, recorded counts or reliability flags as predictors.
- Development Nov 2025–Aug 2026, expanding chronological validation: train through Feb then validate Mar–Apr, train through Apr validate May–Jun, train through Jun validate Jul–Aug. Holdout Sep–Oct 2026. Fit all preprocessing on training only. Use modest tuning grids, deterministic seed 5533. Compare pooled development MAE, select core model without looking at holdout scores. Refit on all development and calculate holdout metrics. Holdout is retrospective, previously viewed descriptively, not a pristine prospective test.
- High-demand definition: >= development 75th percentile of observed throughput, recomputed on each fold's training subset for validation. Use actual high-demand label only for retrospective evaluation, never as a predictor. Report count, MAE, RMSE, underprediction rate, signed bias and mean positive shortfall. Also report strict-sample sensitivity. Export date-level predictions, selection metadata, tuning table, all/ high-demand metrics, model comparison chart and predicted vs observed plot. Do not claim complexity improves results unless supported. Keep model performance separate from policy evaluation.

## Phase 4: linear program + interactive presentation demo
Implement a Python function using `scipy.optimize.linprog` with HiGHS. Variables h = continuous daily labor-hour budget; u = modeled uncovered entries. Inputs D = predicted entries, k = assumed entries per labor-hour, c = hourly labor cost, p = hypothetical penalty per uncovered entry, L/U = minimum/maximum total labor hours. Minimize c*h + p*u subject to k*h + u >= D, L <= h <= U, u >= 0. Validate inputs (nonnegative, k>0, finite, L<=U), handle solver failure, return h, modeled capacity, shortage, labor cost, penalty cost, objective, and break-even p=c/k. No integer headcount conversion unless clearly illustrative. Use unit tests for normal demand, low penalty, min binding, max binding, invalid bounds and equality/tie. At p*k>c, h=clip(D/k,L,U); when p*k<c choose L; equality may allow multiple optima. The demo may use the exact closed-form equivalent for offline operation, with consistent units and tests; minimum-hour optimum on ties is fine.
- Build a standalone HTML with six sliders (D, c, k, p, min hours, max hours), preset examples, immediate recomputation, display of hours, costs and shortages, and an objective-versus-hours chart highlighting feasible interval and optimum. Illustrative defaults D=800, c=$17/hr, k=6, p=$5/entry, min=30, max=250. These are not KK verified values. Demo should work locally in browser offline; link from presentation rather than promise PDF/PowerPoint embeds. No private data in demo. Include instructions for using the model forecast as D; optional scenarios or sensitivity, but do not calculate historical policy savings yet.

## Phase 5 is explicitly deferred
Later: compare historical worked hours, weekday baseline and model-based recommended hours using same costs and service proxy; realized demand for scoring only; sensitivity to capacity, wage, shortage penalty and minimum bounds; consider stochastic demand scenarios and service risk. Need management input on average loaded wage, minimum/maximum staffing, productivity, shift structure, opening and patio status, scheduling lead time, counting process, actual capacity, and unusual zero-count days. Do not claim actual savings, actual lost sales, queue lengths, legal capacity compliance, or causal effects.

## Deliverables and completion criteria
- Clean scripts/notebooks; audit and modeling CSV; 10 EDA figures plus model charts; chronological prediction/metric CSVs, reproducible selection metadata; LP with tests; offline HTML demo; concise README with exact Windows PowerShell setup and run commands and package versions. Add new files without overwriting team members' work. Keep private derived outputs gitignored unless explicit permission.
- Run all code; check outputs and tests; report unresolved blockers and assumptions. Use a separate branch for independent comparison. Report which files were created/changed. Include AI contribution notes for the course. Do not commit/push unless requested. Stop before phase 5.
