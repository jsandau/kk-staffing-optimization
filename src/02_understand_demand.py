"""Five descriptive charts: when KK is busy and how it historically staffs."""
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.ticker import StrMethodFormatter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs' / 'simplified'
FIG = OUT / 'figures'
MAROON, GRAY, GOLD = '#7A2337', '#A4AFBA', '#C28C35'
DAYS = ['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday']
PERIODS = ['fall_semester','winter_break','spring_semester','summer_period']
plt.rcParams.update({'font.size': 12, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.titleweight': 'bold', 'axes.titlesize': 17, 'savefig.dpi': 180})


def save(fig, filename, note):
    fig.text(.02, .015, note, fontsize=9, color='#475569')
    fig.tight_layout(rect=[0, .065, 1, 1])
    fig.savefig(FIG / filename, bbox_inches='tight', facecolor='white')
    plt.close(fig)


def mean_bars(ax, groups, labels):
    """Display sample means and group sizes, not causal effects."""
    means = [g.throughput.mean() for g in groups]
    bars = ax.bar(labels, means, color=[GRAY, MAROON], width=.58)
    ax.set_ylim(0, max(means) * 1.25)
    for bar, g, mean in zip(bars, groups, means):
        ax.text(bar.get_x()+bar.get_width()/2, mean+max(means)*.035,
                f'{mean:,.0f}\n(n={len(g)})', ha='center', va='bottom', fontsize=11)
    ax.yaxis.set_major_formatter(StrMethodFormatter('{x:,.0f}'))
    ax.grid(axis='y', alpha=.18)
    ax.set_axisbelow(True)
    return means


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    d = pd.read_csv(ROOT / 'data' / 'processed' / 'modeling_dataset.csv', parse_dates=['date'])
    assert d.eligible_primary.all()

    # 1. Mean entries for each weekday and academic period.
    means = d.pivot_table(index='weekday', columns='academic_period', values='throughput').reindex(index=DAYS, columns=PERIODS)
    counts = d.pivot_table(index='weekday', columns='academic_period', values='throughput', aggfunc='size').reindex(index=DAYS, columns=PERIODS)
    fig, ax = plt.subplots(figsize=(9, 5.8))
    cmap = plt.get_cmap('YlOrRd').copy(); cmap.set_bad('#ECEFF2')
    im = ax.imshow(means, cmap=cmap, aspect='auto', vmin=0)
    ax.set_xticks(range(4), ['Fall semester','Winter break','Spring semester','Summer'])
    ax.set_yticks(range(7), DAYS)
    ax.set_title('When is KK busiest?', loc='left', pad=15)
    for i in range(7):
        for j in range(4):
            v = means.iloc[i,j]
            label = 'No data' if pd.isna(v) else f'{v:,.0f}\n(n={counts.iloc[i,j]:.0f})'
            ax.text(j,i,label,ha='center',va='center',fontsize=11,
                    color='white' if pd.notna(v) and v > 850 else '#24313c')
    fig.colorbar(im, ax=ax, label='Mean recorded entries')
    save(fig, '01_weekday_semester.png', 'Positive attendance and labor only. n = eligible days; no data does not mean zero demand.')
    d.groupby(['weekday','academic_period']).throughput.agg(['size','mean']).to_csv(OUT/'weekday_period_summary.csv')

    # 2. Individual eligible days plus the monthly mean (no invented zeros).
    fig, ax = plt.subplots(figsize=(10.5,4.8))
    ax.scatter(d.date,d.throughput,color=GRAY,s=18,alpha=.75,label='Recorded daily entries')
    monthly = d.groupby(d.date.dt.to_period('M')).throughput.mean()
    ax.plot(monthly.index.to_timestamp()+pd.Timedelta(days=14),monthly.values,
            color=MAROON,linewidth=2.4,marker='o',label='Monthly mean')
    ax.set_title('Attendance changes throughout the year',loc='left')
    ax.set_ylabel('Recorded entries'); ax.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%b %Y'))
    ax.yaxis.set_major_formatter(StrMethodFormatter('{x:,.0f}'))
    ax.legend(frameon=False,loc='upper left'); ax.grid(axis='y',alpha=.2)
    save(fig,'02_attendance_over_time.png','Monthly means use eligible days only; unrecorded or excluded dates are not plotted as zeros.')

    # 3. Compare Saturdays only, so weekday does not drive the comparison.
    sat = d[d.weekday.eq('Saturday')]
    groups = [sat[sat.home_football_game.eq(i)] for i in (0,1)]
    fig, ax = plt.subplots(figsize=(7.5,4.8))
    mean_bars(ax, groups, ['No home game','Home game'])
    ax.set_ylabel('Mean recorded entries'); ax.set_title('Saturday football game days',loc='left')
    save(fig,'03_football_attendance.png','Saturday comparison only; small game-day sample and other event/season differences remain.')

    # 4. Two promotion comparisons in one figure; compare like weekdays.
    fig, axes = plt.subplots(1,2,figsize=(10,4.8),sharey=True)
    promo_stats = []
    for ax, day, flag, label in [(axes[0],'Thursday','senior_thursday','Senior Thursday'),(axes[1],'Friday','fac','FAC')]:
        sub = d[d.weekday.eq(day)]
        groups = [sub[sub[flag].eq(i)] for i in (0,1)]
        values = mean_bars(ax, groups, ['Not identified',label])
        ax.set_title(day+' attendance',fontsize=14)
        for i,g in enumerate(groups):
            promo_stats.append({'promotion':label,'identified':i,'days':len(g),'mean_entries':values[i]})
    axes[0].set_ylim(0, max(row['mean_entries'] for row in promo_stats) * 1.3)
    axes[0].set_ylabel('Mean recorded entries')
    fig.suptitle('Attendance and recurring promotions',x=.07,ha='left',fontsize=17,fontweight='bold')
    save(fig,'04_promotion_attendance.png','Promotion flags are partly inferred; school-year effects may explain some of the differences.')
    pd.DataFrame(promo_stats).to_csv(OUT/'promotion_summary.csv',index=False)

    # 5. Historical hours vs. recorded entries; not a service capacity estimate.
    fig, ax = plt.subplots(figsize=(8,5))
    game = d.home_football_game.eq(1)
    ax.scatter(d.loc[~game,'throughput'],d.loc[~game,'labor_hours'],s=23,color=MAROON,alpha=.65,label='Other eligible days')
    ax.scatter(d.loc[game,'throughput'],d.loc[game,'labor_hours'],s=42,color=GOLD,edgecolor='#744C13',label='Home football days')
    ax.set(xlabel='Recorded entries',ylabel='Total employee labor hours')
    ax.set_title('How staffing changes with attendance',loc='left')
    ax.xaxis.set_major_formatter(StrMethodFormatter('{x:,.0f}'))
    ax.legend(frameon=False); ax.grid(alpha=.18)
    save(fig,'05_attendance_vs_labor.png','Historical worked hours are not proof of adequate staffing or maximum service capacity.')
    print(f'Created five figures in {FIG}')
    print(f'Attendance / labor correlation: {d.throughput.corr(d.labor_hours):.3f}')


if __name__ == '__main__':
    main()
