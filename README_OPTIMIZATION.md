# Step 3: Recommend staffing

This step converts an attendance forecast into a daily labor-hour budget. It is independent of Step 2's choice of forecast; Step 4 will apply the same optimization to the seasonal and ridge forecasts and compare them with actual historical labor hours.

## Run

```powershell
.\.venv\Scripts\python.exe src/04_optimize_staffing.py
start demo/staffing_calculator.html
```

No new Python dependencies are needed if SciPy was installed for the prior implementation. The HTML demo works offline and contains no internal KK data.

## Linear program

Given expected recorded entries D, choose labor hours h and modeled uncovered entries u.

Minimize `17*h + p*u`, subject to `k*h + u >= D`, `10 <= h <= 400`, and `u >= 0`.

Here k is assumed entries per labor hour (default 6), and p is the hypothetical penalty per uncovered entry (default $5). The $17/hour wage and 10–400 hour bounds are fixed illustrative assumptions, not confirmed management parameters.

One additional labor hour costs $17 and, while demand is uncovered, avoids k*p dollars of penalty. If k*p > 17, the optimal hours are D/k, clipped to the staffing bounds. If k*p < 17, minimum staffing is optimal. If equal, the minimum-hour solution is one of the optima. The Python code uses SciPy's linear programming solver; the browser uses the equivalent exact formula.

Example: D=900, k=6, p=$5 gives h=150 hours, u=0 and $2,550 total modeled cost. The script runs seven representative checks before printing this example.

## Interpretation

The two sliders for assumptions are k and p. Expected attendance is the forecast input, not a third staffing assumption. No uncertainty buffer or individual employee shift schedule is included in the simplified core. Step 4 will evaluate all policies using actual recorded entries, not the predictions used to make staffing decisions, and vary k and p to assess sensitivity.

Daily throughput is not simultaneous occupancy, a count of unique customers, or independently measured service demand. The linear service-capacity assumption and shortage penalty cannot be validated with the available data; modeled shortages are not actual turned-away customers or realized lost revenue. Historical labor productivity should not be interpreted as maximum service capacity. This is an illustrative decision-support model, not an automatic staffing recommendation.
