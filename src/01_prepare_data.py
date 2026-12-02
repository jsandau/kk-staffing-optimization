from pathlib import Path
import pandas as pd
from docx import Document

ROOT = Path(__file__).resolve().parents[1]
raw = ROOT / 'data/raw'
out = ROOT / 'data/processed'
out.mkdir(parents=True, exist_ok=True)
attendance = pd.read_csv(raw / 'attendance.csv').rename(columns={
    'Total throughput': 'throughput', 'Peak count': 'peak_count',
    'Peak time': 'peak_time', 'Average stay length (seconds)': 'avg_stay_seconds',
    'Total exits': 'total_exits'
})
attendance['date'] = pd.to_datetime(attendance['date'], format='%m/%d/%Y')
# The source table has no headers. Do not assume the components are regular/overtime.
rows = [[cell.text.strip() for cell in row.cells]
        for row in Document(raw / 'labor.docx').tables[0].rows]
labor = pd.DataFrame(rows, columns=['date', 'source_weekday', 'hours_component_1',
                                    'hours_component_2', 'labor_hours'])
labor['date'] = pd.to_datetime(labor['date'], format='%b %d, %Y')
for col in ['hours_component_1', 'hours_component_2', 'labor_hours']:
    labor[col] = pd.to_numeric(labor[col], errors='raise')
assert attendance['date'].is_unique and labor['date'].is_unique
assert set(attendance['date']) == set(labor['date']), 'Unmatched source dates'
df = attendance.merge(labor, on='date', validate='one_to_one').sort_values('date')
assert df['date'].diff().dropna().eq(pd.Timedelta(days=1)).all()
assert df['source_weekday'].eq(df['date'].dt.day_name().str[:3]).all()
df['weekday'] = df['date'].dt.day_name()
df['month'] = df['date'].dt.month
df['zero_throughput'] = df['throughput'].eq(0)
df['zero_throughput_positive_labor'] = df['zero_throughput'] & df['labor_hours'].gt(0)
df['positive_throughput_zero_labor'] = df['throughput'].gt(0) & df['labor_hours'].eq(0)
df['exits_exceed_entries'] = df['total_exits'].gt(df['throughput'])
# Diagnostic threshold only, not evidence of an error.
df['stay_over_six_hours'] = df['avg_stay_seconds'].gt(21600)
df['hours_sum_difference'] = (df['labor_hours'] - df['hours_component_1'] - df['hours_component_2']).round(2)
df.to_csv(out / 'daily_staffing.csv', index=False)
print(f'{len(df)} matched days: {df.date.min().date()} to {df.date.max().date()}')
print(df[['zero_throughput', 'zero_throughput_positive_labor',
          'positive_throughput_zero_labor', 'exits_exceed_entries', 'stay_over_six_hours']].sum())
