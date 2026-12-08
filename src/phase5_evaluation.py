"""Retrospective policy evaluation; all service and cost parameters are scenarios."""
from pathlib import Path
from itertools import product
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from phase4_optimization import solve_staffing

ROOT=Path(__file__).resolve().parents[1]
MODELS=ROOT/'outputs/models'
OUT=ROOT/'outputs/phase5'
FIG=OUT/'figures'
DEFAULT=dict(wage=17.,productivity=6.,penalty=5.,minimum_hours=10.,maximum_hours=400.,buffer=.20)
NAMES=['Historical','Seasonal baseline','Ridge forecast','Buffered forecast']
COLORS=['#64748b','#c58b3a','#3479a0','#268476']

def read_sample(tag):
    info=json.loads((MODELS/f'{tag}_selection.json').read_text())
    pred=pd.read_csv(MODELS/f'{tag}_holdout_predictions.csv',parse_dates=['date'])
    winner=info['selected_model']
    cols=['date','actual','predicted','historical_labor_hours','high_demand','weekday','home_football_game']
    a=pred.loc[pred.model==winner,cols].rename(columns={'predicted':'forecast'}).copy()
    b=pred.loc[pred.model=='weekday_period_mean',['date','actual','predicted','historical_labor_hours']].rename(columns={'predicted':'baseline'})
    d=a.merge(b,on=['date','actual','historical_labor_hours'],validate='one_to_one').sort_values('date').reset_index(drop=True)
    assert len(d)==info['holdout_days'] and d.date.is_unique and len(a)==len(b)==len(d)
    assert (d[['actual','forecast','baseline','historical_labor_hours']]>=0).all().all()
    assert np.isfinite(d[['actual','forecast','baseline','historical_labor_hours']]).all().all()
    assert (d.high_demand==(d.actual>=info['holdout_high_demand_threshold'])).all()
    return d,info

def optimal_hours(demand,wage,productivity,penalty,minimum_hours,maximum_hours):
    """Analytical solution of same two-variable LP, lowest-hours tie break."""
    demand=np.asarray(demand,float)
    if not np.isfinite(demand).all() or not np.isfinite([wage,productivity,penalty,minimum_hours,maximum_hours]).all() or (demand<0).any() or min(wage,penalty,minimum_hours)<0 or productivity<=0 or maximum_hours<minimum_hours: raise ValueError('Invalid LP parameters')
    return np.clip(demand/productivity,minimum_hours,maximum_hours) if penalty*productivity>wage else np.full(demand.shape,minimum_hours,dtype=float)

def evaluate(d, params, verify=False):
    c,k,p,lo,hi,b=(params[x] for x in DEFAULT)
    actual=d.actual.to_numpy(float); hist=d.historical_labor_hours.to_numpy(float)
    targets=[np.full(len(d),np.nan),d.baseline.to_numpy(),d.forecast.to_numpy(),d.forecast.to_numpy()*(1+b)]
    hours=[hist]+[optimal_hours(t,c,k,p,lo,hi) for t in targets[1:]]
    if verify:
        for t,h in zip(targets[1:],hours[1:]):
            for x,y in zip(t,h):
                sol=solve_staffing(x,c,k,p,lo,hi)
                assert np.isclose(sol['objective'],c*y+p*max(x-k*y,0),atol=1e-6)
    results=[]
    for name,t,h in zip(NAMES,targets,hours):
        shortage=np.maximum(actual-k*h,0)
        results.append(pd.DataFrame({'date':d.date,'weekday':d.weekday,'home_football_game':d.home_football_game,'high_demand':d.high_demand,'strategy':name,'actual_entries':actual,'forecast_target':t,'historical_hours':hist,'labor_hours':h,'labor_cost':c*h,'modeled_capacity':k*h,'uncovered_entries':shortage,'covered_entries':actual-shortage,'shortage_penalty':p*shortage,'objective':c*h+p*shortage,'outside_assumed_bounds':(h<lo-1e-8)|(h>hi+1e-8)}))
    return pd.concat(results,ignore_index=True)

def summarize(result):
    rows=[]
    for subset,part in [('all',result),('high_demand',result[result.high_demand])]:
        for name,g in part.groupby('strategy',sort=False):
            hours=g.labor_hours.sum(); actual=g.actual_entries.sum(); covered=g.covered_entries.sum()
            rows.append(dict(subset=subset,strategy=name,days=len(g),labor_hours=hours,labor_cost=g.labor_cost.sum(),uncovered_entries=g.uncovered_entries.sum(),coverage=covered/actual if actual else np.nan,shortage_days=int((g.uncovered_entries>1e-8).sum()),shortage_day_rate=(g.uncovered_entries>1e-8).mean(),shortage_penalty=g.shortage_penalty.sum(),objective=g.objective.sum(),outside_assumed_bounds_days=int(g.outside_assumed_bounds.sum())))
    s=pd.DataFrame(rows)
    for col in ['labor_hours','labor_cost','uncovered_entries','objective']:
        ref=s[s.strategy=='Historical'].set_index('subset')[col]
        s[col+'_delta_vs_historical']=s[col]-s.subset.map(ref)
    return s

def sensitivity(d):
    # Full factorial grid, including the default wage as an extra scenario.
    rows=[]
    for c,k,p,b in product([12,15,17,18,21,25],[3,4,5,6,7,8,9],[1,3,5,10,15],[0,.1,.2,.3,.4]):
        par=dict(DEFAULT,wage=c,productivity=k,penalty=p,buffer=b)
        # Vectorized totals; do not call linprog thousands of times for the same LP.
        actual=d.actual.to_numpy(float); hist=d.historical_labor_hours.to_numpy(float)
        hours=np.vstack([hist,optimal_hours(d.baseline,c,k,p,10,400),optimal_hours(d.forecast,c,k,p,10,400),optimal_hours(d.forecast*(1+b),c,k,p,10,400)])
        for subset,mask in [('all',np.ones(len(d),bool)),('high_demand',d.high_demand.to_numpy(bool))]:
            hh=hours[:,mask]; aa=actual[mask]; short=np.maximum(aa-k*hh,0); labor=c*hh.sum(axis=1); uncovered=short.sum(axis=1); obj=labor+p*uncovered
            for i,name in enumerate(NAMES):
                rows.append(dict(**par,subset=subset,strategy=name,days=len(aa),labor_hours=hh[i].sum(),labor_cost=labor[i],uncovered_entries=uncovered[i],coverage=1-uncovered[i]/aa.sum(),shortage_days=(short[i]>1e-8).sum(),objective=obj[i],objective_delta_vs_historical=obj[i]-obj[0],labor_cost_delta_vs_historical=labor[i]-labor[0],uncovered_delta_vs_historical=uncovered[i]-uncovered[0]))
    return pd.DataFrame(rows)

def plots(d,r,s,grid):
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':120})
    def save(fig,name):
        fig.tight_layout(); fig.savefig(FIG/name,dpi=180,bbox_inches='tight'); plt.close(fig)
    # Daily hours, all eligible holdout dates; high-demand subset selected from actual outcomes only.
    fig,ax=plt.subplots(figsize=(12,5))
    for n,c in zip(NAMES,COLORS):
        g=r[r.strategy==n]; ax.plot(g.date,g.labor_hours,'o-',ms=3,lw=1.5,label=n,color=c)
    ax.set(title='Historical and recommended daily labor hours',ylabel='Employee labor hours',xlabel='Eligible holdout dates'); ax.legend(ncol=2,frameon=False); fig.autofmt_xdate(); save(fig,'01_daily_hours.png')
    fig,ax=plt.subplots(figsize=(8,5))
    for n,c in zip(NAMES,COLORS):
        g=s[(s.subset=='all')&(s.strategy==n)].iloc[0]; ax.scatter(g.labor_cost,g.coverage*100,s=80,color=c,label=n)
    ax.set(title='Labor spending versus modeled demand coverage',xlabel='Labor cost ($)',ylabel='Recorded entries covered (%)'); ax.legend(frameon=False); ax.grid(alpha=.15); save(fig,'02_cost_coverage.png')
    fig,ax=plt.subplots(figsize=(9,5.4)); a=grid[(grid.wage==17)&(grid.buffer==.2)&(grid.subset=='all')&(grid.strategy=='Buffered forecast')].pivot(index='penalty',columns='productivity',values='objective_delta_vs_historical'); lim=max(abs(a.to_numpy()).max(),1); im=ax.imshow(a,cmap='RdBu_r',vmin=-lim,vmax=lim,aspect='auto'); ax.set_xticks(range(len(a.columns)),[str(x) for x in a.columns]); ax.set_yticks(range(len(a.index)),[str(x) for x in a.index]); ax.set(xlabel='Assumed entries per labor hour',ylabel='Penalty per uncovered entry ($)',title='Buffered forecast: objective difference vs historical')
    for i in range(len(a.index)):
        for j in range(len(a.columns)):
            v=a.iloc[i,j]; ax.text(j,i,f'{v/1000:+.1f}k',ha='center',va='center',fontsize=9,color='white' if abs(v)>.55*lim else '#222')
    fig.colorbar(im,ax=ax,label='Objective difference ($); negative favors forecast'); save(fig,'03_sensitivity.png')
    fig,ax=plt.subplots(figsize=(12,5)); g=r[r.high_demand]; dates=g[g.strategy=='Historical'].date.dt.strftime('%m/%d'); x=np.arange(len(dates));
    for i,(n,c) in enumerate(zip(NAMES,COLORS)):
        y=g[g.strategy==n].labor_hours.to_numpy(); ax.bar(x+(i-1.5)*.2,y,width=.2,color=c,label=n)
    ax.set_xticks(x,dates,rotation=45,ha='right'); ax.set(title='Staffing on high-demand holdout days',ylabel='Labor hours'); ax.legend(ncol=2,frameon=False); save(fig,'04_high_demand.png')
    fig,ax=plt.subplots(figsize=(9,5)); a=s[s.subset=='all'].set_index('strategy').loc[NAMES]; x=np.arange(4); ax.bar(x,a.labor_cost,color='#3479a0',label='Labor cost'); ax.bar(x,a.shortage_penalty,bottom=a.labor_cost,color='#c58b3a',label='Modeled shortage penalty'); ax.set_xticks(x,NAMES,rotation=12); ax.set(ylabel='Scenario objective ($)',title='Total modeled cost: labor and shortage penalty'); ax.legend(frameon=False); save(fig,'05_objective.png')
    fig,ax=plt.subplots(figsize=(8,5)); q=grid[(grid.wage==17)&(grid.productivity==6)&(grid.penalty==5)&(grid.subset=='all')&(grid.strategy=='Buffered forecast')].sort_values('buffer'); ax.plot(q.labor_cost,q.coverage*100,'o-',color=COLORS[-1]);
    for _,row in q.iterrows(): ax.annotate(f"{row.buffer:.0%}",(row.labor_cost,row.coverage*100),xytext=(5,5),textcoords='offset points')
    ax.set(xlabel='Labor cost ($)',ylabel='Modeled demand coverage (%)',title='Forecast buffer tradeoff, other assumptions fixed'); ax.grid(alpha=.15); save(fig,'06_buffer_tradeoff.png')

def build_demo(d,info):
    payload={'rows':json.loads(d.assign(date=d.date.dt.strftime('%Y-%m-%d')).to_json(orient='records')),'params':DEFAULT,'threshold':info['holdout_high_demand_threshold'],'model':info['selected_model']}
    template=(ROOT/'demo/phase5_template.html').read_text(encoding='utf-8')
    (ROOT/'demo/staffing_policy_demo.html').write_text(template.replace('__PAYLOAD__',json.dumps(payload).replace('</','<\\/')),encoding='utf-8')

def main():
    FIG.mkdir(parents=True,exist_ok=True)
    for tag in ['primary','strict']:
        d,info=read_sample(tag); r=evaluate(d,DEFAULT,verify=True); s=summarize(r)
        r.to_csv(OUT/f'{tag}_daily_policies.csv',index=False); s.to_csv(OUT/f'{tag}_summary.csv',index=False)
        print(f'\n{tag.upper()} ({len(d)} holdout days, {d.high_demand.sum()} high demand):'); print(s[['subset','strategy','labor_hours','labor_cost','coverage','uncovered_entries','shortage_days','objective']].round(2).to_string(index=False))
        if tag=='primary':
            grid=sensitivity(d); grid.to_csv(OUT/'sensitivity_grid.csv',index=False); plots(d,r,s,grid); build_demo(d,info)
            g=grid[grid.subset=='all']; wins=g[g.strategy!='Historical'].groupby('strategy').objective_delta_vs_historical.agg(scenarios='size',lower_objective=lambda x:(x< -1e-7).sum(),equal_objective=lambda x:(abs(x)<=1e-7).sum()); wins.to_csv(OUT/'sensitivity_win_counts.csv'); print('\nScenario win counts (not probabilities):\n',wins)
            # Cross-check the grid at the default scenario.
            q=g[(g.wage==17)&(g.productivity==6)&(g.penalty==5)&(g.buffer==.2)].set_index('strategy'); assert np.allclose(q.loc[NAMES,'objective'],s[s.subset=='all'].set_index('strategy').loc[NAMES,'objective'])
    (OUT/'assumptions.json').write_text(json.dumps({'default':DEFAULT,'grid':'6 wages x 7 productivity values x 5 penalties x 5 buffers = 1050 scenarios; equal grid weights are not probabilities','caveat':'All costs and productivity are hypothetical; recorded throughput is not true demand or service quality. Historical hours are not clipped to proposed bounds. No causal or realized savings claims.'},indent=2))
    print('\nWrote Phase 5 results to',OUT)
if __name__=='__main__': main()
