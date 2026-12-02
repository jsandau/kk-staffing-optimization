from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
df = pd.read_csv(ROOT / 'data/processed/daily_staffing.csv', parse_dates=['date'])
out = ROOT / 'outputs'
out.mkdir(exist_ok=True)
order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
summary = df.groupby('weekday').agg(days=('date', 'size'),
    mean_throughput=('throughput', 'mean'), median_throughput=('throughput', 'median'),
    mean_labor_hours=('labor_hours', 'mean'), zero_counts=('zero_throughput', 'sum'),
    zero_count_positive_labor=('zero_throughput_positive_labor', 'sum')).reindex(order)
summary.to_csv(out / 'weekday_summary.csv')
print(summary.round(2).to_string())
print(df[['throughput', 'peak_count', 'labor_hours']].corr().round(3))
for column in ['throughput', 'labor_hours']:
    fig, ax = plt.subplots(figsize=(9, 4))
    df.boxplot(column=column, by='weekday', ax=ax, grid=False)
    ax.set_title(f'Daily {column.replace("_", " ")}'); fig.suptitle('')
    ax.tick_params(axis='x', rotation=30); fig.tight_layout()
    fig.savefig(out / f'{column}_weekday.png', dpi=150); plt.close(fig)
fig, ax = plt.subplots(figsize=(7, 5))
for day in order:
    part = df[df.weekday == day]
    ax.scatter(part.throughput, part.labor_hours, label=day, alpha=.65, s=20)
ax.set(xlabel='Recorded entries', ylabel='Total labor hours', title='Historical attendance and labor')
ax.legend(fontsize=8); fig.tight_layout(); fig.savefig(out / 'attendance_vs_labor.png', dpi=150); plt.close(fig)
monthly = df.assign(month_start=df.date.dt.to_period('M').dt.to_timestamp()).pivot_table(index='month_start', columns='weekday', values='throughput')
ax = monthly[order].plot(figsize=(10, 5), marker='o')
ax.set(ylabel='Mean recorded entries', title='Attendance by month and weekday'); ax.figure.tight_layout()
ax.figure.savefig(out / 'monthly_weekday_attendance.png', dpi=150); plt.close(ax.figure)
