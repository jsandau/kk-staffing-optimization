"""Audit recorded attendance and create a provisional operating-day sample."""
from pathlib import Path
import pandas as pd
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data' / 'processed'
OUT = ROOT / 'outputs'

def main():
    OUT.mkdir(exist_ok=True, parents=True)
    df = pd.read_csv(DATA / 'daily_staffing_with_promotions.csv', parse_dates=['date']).sort_values('date')
    assert len(df) == 365 and df.date.is_unique
    assert df.date.tolist() == list(pd.date_range('2025-11-01','2026-10-31'))
    assert df[['throughput','labor_hours']].notna().all().all()
    assert (df[['throughput','labor_hours']] >= 0).all().all()
    a, h = df.throughput.gt(0), df.labor_hours.gt(0)
    df['audit_status'] = np.select([a & h, ~a & h, ~a & ~h], ['positive_both','zero_entries_positive_hours','zero_both'], default='positive_entries_zero_hours')
    df['eligible_primary'] = a & h
    # Auxiliary checks do not establish that the throughput itself is incorrect.
    df['auxiliary_warning'] = df.exits_exceed_entries | df.stay_over_six_hours | (df.peak_count > df.throughput) | (a & df.peak_count.eq(0))
    df['split'] = np.where(df.date < '2026-09-01','development','holdout')
    df['customers_per_labor_hour'] = df.throughput.div(df.labor_hours.where(h))
    df.to_csv(OUT / 'date_audit.csv', index=False)
    clean = df.loc[df.eligible_primary].copy()
    clean.to_csv(DATA / 'modeling_dataset.csv', index=False)
    print(df.audit_status.value_counts().to_string())
    print('Primary sample:',len(clean),'Development:',sum(clean.split=='development'),'Holdout:',sum(clean.split=='holdout'))
    print('Auxiliary warnings in primary sample:',sum(clean.auxiliary_warning))
if __name__=='__main__': main()
