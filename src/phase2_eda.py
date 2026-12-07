"""Descriptive plots only. Use development data for feature decisions."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs'/'figures'; OUT.mkdir(parents=True,exist_ok=True)
DAYS=['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday']
PERIODS=['fall_semester','winter_break','spring_semester','summer_period']
MAROON='#7A2337'; GOLD='#D6A84D'; BLUE='#496D89'; GRAY='#697786'
plt.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False,'axes.titleweight':'bold','figure.facecolor':'white','axes.labelcolor':'#24313c','axes.titlesize':15,'savefig.dpi':170})

def save(fig,name,note):
    fig.text(.02,.015,note,fontsize=8.5,color=GRAY,wrap=True)
    fig.tight_layout(rect=[0,.055,1,1]); fig.savefig(OUT/f'{name}.png',bbox_inches='tight'); plt.close(fig)

def boxes(df,group,labels,title,name,note):
    fig,ax=plt.subplots(figsize=(8,4.7)); vals=[df.loc[df[group]==k,'throughput'].values for k in labels]
    ax.boxplot(vals,patch_artist=True,boxprops={'facecolor':'#ECD9B1'},medianprops={'color':MAROON,'linewidth':2})
    ax.set_xticks(range(1,len(labels)+1),[f'{v}\n(n={len(x)})' for v,x in zip(labels,vals)]); ax.set_ylabel('Recorded entries'); ax.set_title(title,loc='left'); ax.grid(axis='y',alpha=.2); save(fig,name,note)

def main():
    all_=pd.read_csv(ROOT/'outputs'/'date_audit.csv',parse_dates=['date']); d=all_.loc[all_.eligible_primary].copy(); dev=d.loc[d.split=='development'];
    note='Full-year descriptive sample: positive entries and labor. Associations are not causal.'
    fig,ax=plt.subplots(figsize=(11,4.7)); ax.scatter(d.date,d.throughput,s=13,c=MAROON,alpha=.65,label='Eligible day'); bad=all_.loc[~all_.eligible_primary]; ax.scatter(bad.date,bad.throughput,s=10,c=GRAY,marker='x',alpha=.5,label='Excluded / ambiguous'); ax.axvline(pd.Timestamp('2026-09-01'),ls='--',c=BLUE,label='Holdout begins'); ax.set_title('Recorded daily customer entries',loc='left'); ax.set_ylabel('Recorded entries'); ax.legend(loc='upper left',frameon=False,ncol=3,fontsize=9); save(fig,'01_attendance_time_series','Zeros are retained in the audit, not treated as confirmed zero demand.')
    pivot=d.pivot_table(index='weekday',columns='academic_period',values='throughput',aggfunc='mean').reindex(index=DAYS,columns=PERIODS); counts=d.pivot_table(index='weekday',columns='academic_period',values='throughput',aggfunc='size').reindex(index=DAYS,columns=PERIODS)
    fig,ax=plt.subplots(figsize=(9,5.5)); im=ax.imshow(pivot,cmap='YlOrRd',aspect='auto'); ax.set_xticks(range(4),[x.replace('_','\n') for x in PERIODS]); ax.set_yticks(range(7),DAYS); ax.set_title('Average entries by weekday and academic period',loc='left');
    for i in range(7):
        for j in range(4):
            v=pivot.iloc[i,j]; ax.text(j,i,'No data' if pd.isna(v) else f'{v:,.0f}\n(n={counts.iloc[i,j]:.0f})',ha='center',va='center',fontsize=9,color='white' if pd.notna(v) and v>pivot.max().max()*.6 else '#24313c')
    fig.colorbar(im,ax=ax,label='Mean entries'); save(fig,'02_weekday_academic_heatmap',note+' Empty cells have no eligible observations.')
    sat=d.loc[d.weekday=='Saturday'].assign(game=lambda x:np.where(x.home_football_game==1,'Home game','No home game')); boxes(sat,'game',['No home game','Home game'],'Saturday attendance and home football','03_football_saturdays',note+' Excludes non-Saturday games.')
    th=d.loc[d.weekday=='Thursday'].assign(promo=lambda x:np.where(x.senior_thursday==1,'Senior Thursday','Not identified')); boxes(th,'promo',['Not identified','Senior Thursday'],'Thursday attendance and Senior Thursday','04_senior_thursday',note+' Recurrence partly inferred; semester confounding.')
    fri=d.loc[d.weekday=='Friday'].assign(promo=lambda x:np.where(x.fac==1,'FAC','Not identified')); boxes(fri,'promo',['Not identified','FAC'],'Friday attendance and Friday After Class','05_fac',note+' FAC is inferred from the school calendar; not an isolated promotion effect.')
    fig,ax=plt.subplots(figsize=(8.5,5));
    for period,color in zip(PERIODS,[MAROON,BLUE,GOLD,'#408674']):
        s=d.loc[d.academic_period==period]; ax.scatter(s.temp_max_f,s.throughput,s=23,alpha=.65,label=period.replace('_',' '),color=color)
    ax.set(xlabel='Daily maximum temperature (°F)',ylabel='Recorded entries'); ax.set_title('Attendance and temperature by academic period',loc='left'); ax.legend(frameon=False); save(fig,'06_temperature',note+' Realized temperature is not an advance forecast.')
    p=d.assign(patio=lambda x:np.where(x.patio_extended_open_proxy==1,'Proxy open','Proxy closed')); boxes(p,'patio',['Proxy closed','Proxy open'],'Attendance and estimated patio availability','07_patio_proxy',note+' Proxy combines assumed season and realized weather; actual status unknown.')
    fig,ax=plt.subplots(figsize=(8.5,5)); ax.scatter(d.throughput,d.labor_hours,c=np.where(d.home_football_game==1,GOLD,BLUE),alpha=.7,s=24); ax.set(xlabel='Recorded entries',ylabel='Total worked hours'); ax.set_title('Historical staffing and recorded attendance',loc='left'); save(fig,'08_attendance_labor',note+' Worked hours are not proof of adequate staffing; gold = home football.')
    fig,ax=plt.subplots(figsize=(10,4.7)); ax.scatter(d.date,d.customers_per_labor_hour,s=18,c=BLUE,alpha=.7); ax.axhline(dev.customers_per_labor_hour.median(),c=MAROON,ls='--',label='Development median'); ax.set_ylabel('Recorded entries / worked hour'); ax.set_title('Historical labor utilization proxy',loc='left'); ax.legend(frameon=False); save(fig,'09_entries_per_hour','Ratios measure recorded entries per worked hour, not true service capacity.')
    fig,ax=plt.subplots(figsize=(9,4.8)); quality=pd.crosstab(all_.weekday,all_.audit_status).reindex(DAYS); quality.plot.bar(stacked=True,ax=ax,color=[BLUE,GOLD,'#A1AAB3',MAROON][:len(quality.columns)]); ax.set_title('Attendance and labor audit by weekday',loc='left'); ax.set_ylabel('Calendar days'); ax.set_xlabel(''); ax.tick_params(axis='x',rotation=25); ax.legend([x.replace('_',' ') for x in quality.columns],frameon=False,fontsize=8); save(fig,'10_data_quality','All 365 dates. Positive hours with zero entries may be closures, prep shifts or missing records.')
    d.groupby(['weekday','academic_period']).agg(days=('throughput','size'),mean_entries=('throughput','mean'),median_entries=('throughput','median'),mean_hours=('labor_hours','mean')).to_csv(ROOT/'outputs'/'weekday_period_summary.csv')
    print('Created 10 figures in',OUT)
if __name__=='__main__':main()
