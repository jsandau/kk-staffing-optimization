from pathlib import Path
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error

ROOT = Path(__file__).resolve().parents[1]
df = pd.read_csv(ROOT / 'data/processed/daily_staffing.csv', parse_dates=['date'])
# Provisional scope: recurring Tue/Thu/Fri/Sat shifts. Retain zeros pending audit.
# Final evaluation remains untouched by this script.
df = df[df.weekday.isin(['Tuesday', 'Thursday', 'Friday', 'Saturday'])].copy()
train = df[df.date < '2026-06-01'].copy()
valid = df[(df.date >= '2026-06-01') & (df.date < '2026-09-01')].copy()
weekday_mean = train.groupby('weekday').throughput.mean()
valid['predicted_throughput'] = valid.weekday.map(weekday_mean)
valid['error'] = valid.predicted_throughput - valid.throughput
print('Provisional development baseline (June-August 2026, not final test):')
print('Train / validation days:', len(train), '/', len(valid))
print('MAE:', round(mean_absolute_error(valid.throughput, valid.predicted_throughput), 2))
print('RMSE:', round(mean_squared_error(valid.throughput, valid.predicted_throughput)**.5, 2))
print('Underprediction rate:', round((valid.error < 0).mean(), 3))
valid.to_csv(ROOT / 'outputs/baseline_validation.csv', index=False)
# TODO: Add features known before scheduling; compare on development periods.
# TODO: Freeze model, refit on pre-September data, then evaluate Sep-Oct once.
