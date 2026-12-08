"""Step 4: compare staffing decisions using actual holdout attendance."""
from pathlib import Path
from importlib import import_module
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm

# Import the Step 3 solver without duplicating the optimization logic.
solver = import_module('04_optimize_staffing')
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs' / 'simplified' / 'results'
FIG = ROOT / 'outputs' / 'simplified' / 'figures'
STRATEGIES = ['Historical staffing', 'Seasonal baseline', 'Ridge staffing']
CAPACITIES = range(3, 10)
PENALTIES = [1, 3, 5, 10, 15]
DEFAULT_K, DEFAULT_P = 6, 5


def load_predictions():
    """Make one row per date, with both forecasts and actual measurements."""
    rows = pd.read_csv(OUT / 'holdout_predictions.csv', parse_dates=['date'])
    assert not rows.duplicated(['date', 'model']).any()
    cols = ['actual', 'historical_labor_hours', 'high_demand']
    assert rows.groupby('date')[cols].nunique().eq(1).all().all()
    actual = rows.drop_duplicates('date').set_index('date')[cols]
    forecasts = rows.pivot(index='date', columns='model', values='predicted')
    days = actual.join(forecasts[['weekday_period_mean', 'ridge_promotions']]).sort_index()
    assert days.notna().all().all() and len(days) > 0
    assert (days[['actual', 'historical_labor_hours']] > 0).all().all()
    assert (days[['weekday_period_mean', 'ridge_promotions']] >= 0).all().all()
    return days


def evaluate(days, capacity, penalty):
    """Choose hours from forecasts only; score against actual recorded entries."""
    records = []
    for date, row in days.iterrows():
        choices = [row.historical_labor_hours,
                   solver.optimize_staffing(row.weekday_period_mean, capacity, penalty)['labor_hours'],
                   solver.optimize_staffing(row.ridge_promotions, capacity, penalty)['labor_hours']]
        for strategy, hours in zip(STRATEGIES, choices):
            # Actual hours are not clipped to the assumed planning bounds.
            # These are observed decisions, not recommendations from the LP.
            uncovered = max(0, row.actual - capacity * hours)
            labor_cost = solver.HOURLY_COST * hours
            records.append(dict(date=date, strategy=strategy, high_demand=row.high_demand,
                                actual_entries=row.actual, labor_hours=hours,
                                uncovered_entries=uncovered, covered_entries=row.actual-uncovered,
                                labor_cost=labor_cost, shortage_cost=penalty*uncovered,
                                total_cost=labor_cost+penalty*uncovered))
    return pd.DataFrame(records)


def summarize(daily):
    """Aggregate costs and volume-weighted coverage, overall and on busy nights."""
    records = []
    for subset, group in [('all', daily), ('high_demand', daily[daily.high_demand])]:
        for strategy in STRATEGIES:
            g = group[group.strategy == strategy]
            records.append(dict(subset=subset, strategy=strategy, days=len(g),
                                labor_hours=g.labor_hours.sum(), labor_cost=g.labor_cost.sum(),
                                uncovered_entries=g.uncovered_entries.sum(),
                                coverage_pct=100*g.covered_entries.sum()/g.actual_entries.sum(),
                                shortage_days=int((g.uncovered_entries > 1e-8).sum()),
                                shortage_cost=g.shortage_cost.sum(), total_cost=g.total_cost.sum()))
    return pd.DataFrame(records)


def sensitivity(days):
    """Change only two assumptions; do not tune them to the holdout outcomes."""
    records = []
    for k in CAPACITIES:
        for p in PENALTIES:
            summary = summarize(evaluate(days, k, p))
            costs = summary[summary.subset == 'all'].set_index('strategy').total_cost
            best = costs.min()
            winners = ' / '.join(costs.index[np.isclose(costs, best, atol=1e-6, rtol=0)])
            records.append(dict(capacity=k, penalty=p,
                                historical_cost=costs.iloc[0], seasonal_cost=costs.iloc[1],
                                ridge_cost=costs.iloc[2],
                                ridge_vs_historical_pct=100*(costs.iloc[2]/costs.iloc[0]-1),
                                ridge_vs_seasonal_pct=100*(costs.iloc[2]/costs.iloc[1]-1),
                                minimum_staffing_regime=k*p < solver.HOURLY_COST,
                                winner=winners))
    return pd.DataFrame(records)


def figures(summary, grid):
    """Two simple figures: default costs and sensitivity to assumptions."""
    g = summary[summary.subset == 'all']
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    x = np.arange(3)
    ax.bar(x, g.labor_cost, color='#7A2337', width=.58, label='Labor cost')
    ax.bar(x, g.shortage_cost, bottom=g.labor_cost, color='#C6A56A', width=.58, label='Modeled shortage penalty')
    for i, cost in enumerate(g.total_cost):
        ax.text(i, cost+2500, f'${cost:,.0f}', ha='center', fontweight='bold')
    ax.set_xticks(x, STRATEGIES)
    ax.set_ylabel('Total modeled cost ($)')
    ax.set_ylim(0, g.total_cost.max()*1.25)
    ax.set_title('Which staffing strategy has the lowest modeled cost?', loc='left', fontweight='bold')
    ax.legend(frameon=False, loc='upper left')
    ax.spines[['top','right']].set_visible(False)
    ax.grid(axis='y', alpha=.2); ax.set_axisbelow(True)
    fig.text(.02,.015,'38 eligible holdout dates. Assumed $17/hour, 6 entries/hour, $5 per uncovered entry. Not actual business costs.',fontsize=8.5,color='#475569')
    fig.tight_layout(rect=[0,.055,1,1]); fig.savefig(FIG / '07_staffing_comparison.png',dpi=180,facecolor='white'); plt.close(fig)

    values = grid.pivot(index='capacity', columns='penalty', values='ridge_vs_historical_pct')
    fig, ax = plt.subplots(figsize=(8,5.8))
    vmax = max(abs(values.to_numpy()).max(), 1)
    im = ax.imshow(values, cmap='RdBu_r', norm=TwoSlopeNorm(vmin=-vmax,vcenter=0,vmax=vmax), aspect='auto')
    for i,k in enumerate(values.index):
        for j,p in enumerate(values.columns):
            v = values.loc[k,p]
            ax.text(j,i,f'{v:+.0f}%'+('*' if k*p < solver.HOURLY_COST else ''),ha='center',va='center',fontsize=10,color='white' if abs(v)>vmax*.55 else '#222222')
    ax.set_xticks(range(len(values.columns)), [f'${p}' for p in values.columns]); ax.set_yticks(range(len(values.index)), values.index)
    ax.set_xlabel('Penalty per uncovered entry'); ax.set_ylabel('Entries served per labor hour')
    ax.set_title('How sensitive is ridge staffing to our assumptions?',loc='left',fontweight='bold')
    ax.add_patch(plt.Rectangle((list(values.columns).index(DEFAULT_P)-.5,list(values.index).index(DEFAULT_K)-.5),1,1,fill=False,edgecolor='#222222',linewidth=2.5))
    fig.colorbar(im,ax=ax,label='Ridge cost relative to historical (%)',shrink=.85)
    fig.text(.02,.035,'Negative = ridge cheaper; positive = historical cheaper. Box = default assumptions.',fontsize=9)
    fig.text(.02,.013,'* Additional labor costs more than the penalty avoided: both forecast policies select minimum hours.',fontsize=8.5)
    fig.tight_layout(rect=[0,.075,1,1]); fig.savefig(FIG / '08_staffing_sensitivity.png',dpi=180,facecolor='white'); plt.close(fig)


def main():
    days = load_predictions()
    daily = evaluate(days, DEFAULT_K, DEFAULT_P)
    summary = summarize(daily)
    grid = sensitivity(days)
    assert len(grid) == 35 and len(daily) == 3*len(days)
    assert np.allclose(daily.covered_entries+daily.uncovered_entries,daily.actual_entries)
    assert np.allclose(daily.labor_cost+daily.shortage_cost,daily.total_cost)
    default = grid[(grid.capacity == DEFAULT_K) & (grid.penalty == DEFAULT_P)].iloc[0]
    costs = summary[summary.subset == 'all'].set_index('strategy').total_cost
    assert np.allclose([default.historical_cost,default.seasonal_cost,default.ridge_cost],costs)
    OUT.mkdir(parents=True,exist_ok=True); FIG.mkdir(parents=True,exist_ok=True)
    daily.to_csv(OUT/'staffing_daily.csv',index=False)
    summary.to_csv(OUT/'staffing_summary.csv',index=False)
    grid.to_csv(OUT/'staffing_sensitivity.csv',index=False)
    figures(summary,grid)
    print('Default assumptions: $17/hour, 6 entries/hour, $5 per uncovered entry, 10–400 hours.')
    print(summary.round(2).to_string(index=False))
    print('\nSensitivity: 35 scenarios; lowest-cost strategies (ties retained):')
    print(grid.winner.value_counts().to_string())
    print(f'Minimum staffing regimes: {grid.minimum_staffing_regime.sum()} of {len(grid)}')
    print('Evaluation consistency checks passed. Created two figures.')


if __name__ == '__main__':
    main()
