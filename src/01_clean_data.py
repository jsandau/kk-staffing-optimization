"""Keep operating days with positive recorded attendance and labor hours."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data' / 'processed'
OUT = ROOT / 'outputs' / 'simplified'


def main():
    df = pd.read_csv(DATA / 'daily_staffing_with_promotions.csv', parse_dates=['date'])
    df = df.sort_values('date').reset_index(drop=True)
    # Check the input covers the expected year, with one record per day.
    assert df.date.tolist() == list(pd.date_range('2025-11-01', '2026-10-31'))
    assert df[['throughput', 'labor_hours']].notna().all().all()
    assert (df[['throughput', 'labor_hours']] >= 0).all().all()

    # A zero count does not necessarily mean zero customers: counters may be off.
    attendance = df.throughput > 0
    labor = df.labor_hours > 0
    df['audit_status'] = 'positive_both'
    df.loc[~attendance & ~labor, 'audit_status'] = 'zero_both'
    df.loc[~attendance & labor, 'audit_status'] = 'zero_entries_positive_hours'
    df.loc[attendance & ~labor, 'audit_status'] = 'positive_entries_zero_hours'
    df['eligible_primary'] = attendance & labor

    # Keep secondary warning flags for transparency; do not exclude them again.
    df['auxiliary_warning'] = (df.exits_exceed_entries | df.stay_over_six_hours |
                               (df.peak_count > df.throughput) |
                               (attendance & df.peak_count.eq(0)))
    # Reserve the last two months for retrospective forecasting evaluation.
    df['split'] = 'development'
    df.loc[df.date >= '2026-09-01', 'split'] = 'holdout'
    df['customers_per_labor_hour'] = df.throughput / df.labor_hours.where(labor)

    OUT.mkdir(parents=True, exist_ok=True)
    audit = df.audit_status.value_counts().rename_axis('status').reset_index(name='days')
    audit.to_csv(OUT / 'cleaning_summary.csv', index=False)
    df.to_csv(OUT / 'date_audit.csv', index=False)
    clean = df.loc[df.eligible_primary].copy()
    clean.to_csv(DATA / 'modeling_dataset.csv', index=False)
    print(audit.to_string(index=False))
    print(f'Eligible days: {len(clean)} / {len(df)}')
    print(clean.split.value_counts().to_string())
    print(f'Auxiliary warnings retained: {clean.auxiliary_warning.sum()}')


if __name__ == '__main__':
    main()
