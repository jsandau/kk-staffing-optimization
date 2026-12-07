"""Chronological forecasts; observed weather is a retrospective scenario."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.linear_model import Ridge
from sklearn.ensemble import RandomForestRegressor
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs'/'models'; OUT.mkdir(parents=True,exist_ok=True)
CAT=['weekday','academic_period']
CAL=['spring_break','thanksgiving_break','finals_study_period','commencement_day','home_football_game','home_hockey_game','summer_tuesday','patio_extended_season_proxy']
PROMO=['fac','senior_thursday','special_event','live_music','graduation_special','breakfast_klub','hockey_pregame']
WEATHER=['temp_max_f','precip_inches','snow_inches','patio_extended_open_proxy']
FOLDS=[('2026-03-01','2026-05-01'),('2026-05-01','2026-07-01'),('2026-07-01','2026-09-01')]
SPECS={'weekday_mean':('baseline',[],[None]),'weekday_period_mean':('group',[],[None]),'ridge_calendar':('ridge',CAL,[1,10,50,100]),'ridge_promotions':('ridge',CAL+PROMO,[1,10,50,100]),'random_forest':('forest',CAL+PROMO,[3,6,10]),'ridge_weather_scenario':('ridge',CAL+PROMO+WEATHER,[1,10,50,100]),'forest_weather_scenario':('forest',CAL+PROMO+WEATHER,[3,6,10])}

def forecast(name,param,train,test):
    kind,num,_=SPECS[name]; y=train.throughput
    if kind in ('baseline','group'):
        weekday=train.groupby('weekday').throughput.mean(); pred=test.weekday.map(weekday).fillna(y.mean()).to_numpy().copy()
        if kind=='group':
            stat=train.groupby(CAT).throughput.agg(['mean','size'])
            for i,key in enumerate(zip(test.weekday,test.academic_period)):
                if key in stat.index and stat.loc[key,'size']>=3: pred[i]=stat.loc[key,'mean']
        return np.maximum(pred,0)
    pre=ColumnTransformer([('categorical',OneHotEncoder(handle_unknown='ignore'),CAT),('numeric',StandardScaler() if kind=='ridge' else 'passthrough',num)])
    model=Ridge(alpha=param,solver='lsqr') if kind=='ridge' else RandomForestRegressor(n_estimators=100,max_depth=param,min_samples_leaf=4,random_state=5533,n_jobs=1)
    pipe=Pipeline([('preprocess',pre),('model',model)])
    pipe.fit(train[CAT+num],y)
    return np.maximum(pipe.predict(test[CAT+num]),0)

def metrics(y,p):
    e=np.asarray(p)-np.asarray(y)
    if not len(e):return {'n':0,'mae':None,'rmse':None,'underprediction_rate':None,'mean_bias':None,'mean_shortfall_entries':None}
    return {'n':len(e),'mae':float(np.mean(abs(e))),'rmse':float(np.sqrt(np.mean(e**2))),'underprediction_rate':float(np.mean(e<0)),'mean_bias':float(np.mean(e)),'mean_shortfall_entries':float(np.mean(np.maximum(-e,0)))}

def evaluate(df,tag):
    dev=df[df.date<'2026-09-01']; test=df[df.date>='2026-09-01']; rows=[]; tuned={}; dev_predictions=[]
    for name,(_,_,params) in SPECS.items():
        results=[]
        for param in params:
            fold_rows=[]
            for start,end in FOLDS:
                tr=dev[dev.date<start]; va=dev[(dev.date>=start)&(dev.date<end)]
                pred=forecast(name,param,tr,va); threshold=tr.throughput.quantile(.75)
                fold_rows.append(pd.DataFrame({'date':va.date,'actual':va.throughput,'predicted':pred,'high_demand':va.throughput>=threshold,'threshold':threshold,'fold':start,'model':name}))
            out=pd.concat(fold_rows,ignore_index=True); score=metrics(out.actual,out.predicted)['mae']; results.append((score,param,out))
            rows.append({'sample':tag,'model':name,'parameter':param,'validation_mae':score})
        score,param,best=min(results,key=lambda z:z[0]); tuned[name]={'parameter':param,'validation_mae':score}; dev_predictions.append(best)
    dp=pd.concat(dev_predictions,ignore_index=True); dp.to_csv(OUT/f'{tag}_development_predictions.csv',index=False)
    pd.DataFrame(rows).to_csv(OUT/f'{tag}_tuning.csv',index=False)
    primary=[n for n in SPECS if 'weather' not in n]; winner=min(primary,key=lambda n:tuned[n]['validation_mae']); threshold=float(dev.throughput.quantile(.75))
    summary=[]; hp=[]
    for name in SPECS:
        a=dp[dp.model==name]
        for subset,part in [('all',a),('high_demand',a[a.high_demand])]:summary.append({'sample':tag,'split':'development_cv','model':name,'subset':subset,**metrics(part.actual,part.predicted)})
        pred=forecast(name,tuned[name]['parameter'],dev,test)
        h=pd.DataFrame({'date':test.date,'actual':test.throughput,'predicted':pred,'high_demand':test.throughput>=threshold,'threshold':threshold,'model':name,'historical_labor_hours':test.labor_hours,'weekday':test.weekday,'home_football_game':test.home_football_game})
        hp.append(h)
        for subset,part in [('all',h),('high_demand',h[h.high_demand])]:summary.append({'sample':tag,'split':'holdout','model':name,'subset':subset,**metrics(part.actual,part.predicted)})
    pd.concat(hp,ignore_index=True).to_csv(OUT/f'{tag}_holdout_predictions.csv',index=False)
    pd.DataFrame(summary).to_csv(OUT/f'{tag}_metrics.csv',index=False)
    info={'sample':tag,'development_days':len(dev),'holdout_days':len(test),'holdout_high_demand_threshold':threshold,'selected_model':winner,'selection_rule':'minimum pooled chronological development MAE among non-weather models','tuned':tuned,'folds':FOLDS,'note':'Retrospective holdout, previously viewed descriptively. Realized weather is not operational forecast. Promotion recurrence and availability may be hindsight.'}
    (OUT/f'{tag}_selection.json').write_text(json.dumps(info,indent=2)); return pd.DataFrame(summary),info

def main():
    d=pd.read_csv(ROOT/'data'/'processed'/'modeling_dataset.csv',parse_dates=['date'])
    assert d[CAT+CAL+PROMO+WEATHER].notna().all().all()
    m,i=evaluate(d,'primary'); evaluate(d.loc[~d.auxiliary_warning].copy(),'strict')
    print(json.dumps(i,indent=2)); print(m.loc[m.split=='holdout'].round(2).to_string(index=False))
    fig,ax=plt.subplots(figsize=(10,5)); dev=m[(m.split=='development_cv')&(m.subset=='all')].set_index('model'); ho=m[(m.split=='holdout')&(m.subset=='all')].set_index('model'); order=dev.sort_values('mae').index; x=np.arange(len(order)); ax.bar(x-.2,dev.loc[order,'mae'],.4,label='Development CV',color='#496D89'); ax.bar(x+.2,ho.loc[order,'mae'],.4,label='Holdout',color='#D6A84D'); ax.set_xticks(x,[z.replace('_','\n') for z in order],fontsize=8); ax.set_ylabel('MAE (recorded entries)'); ax.set_title('Forecast error: chronological evaluation'); ax.legend(frameon=False); fig.tight_layout(); fig.savefig(ROOT/'outputs'/'figures'/'11_model_mae.png',dpi=170); plt.close(fig)
    h=pd.read_csv(OUT/'primary_holdout_predictions.csv',parse_dates=['date']); h=h[h.model==i['selected_model']]; fig,ax=plt.subplots(figsize=(10,4.8)); ax.plot(h.date,h.actual,'o-',label='Recorded',color='#7A2337',ms=4); ax.plot(h.date,h.predicted,'o-',label='Predicted',color='#496D89',ms=3); ax.axhline(i['holdout_high_demand_threshold'],color='#777',ls='--',label='High-demand threshold'); ax.set_ylabel('Recorded entries'); ax.set_title(f"Holdout: {i['selected_model'].replace('_',' ')}"); ax.legend(frameon=False); fig.tight_layout(); fig.savefig(ROOT/'outputs'/'figures'/'12_holdout_forecast.png',dpi=170); plt.close(fig)
if __name__=='__main__':main()
