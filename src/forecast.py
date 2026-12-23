"""Historical, day-ahead, hourly energy forecast and reproducible model selection."""
from __future__ import annotations
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from threadpoolctl import threadpool_limits
from .warehouse import DOI

SPLITS={'train':'2018-01-29 to 2018-07-31 (initial; 28-day lag warm-up)',
        'validation':'2018-08-01 to 2018-09-30 (two expanding monthly folds)',
        'calibration':'2018-10-01 to 2018-10-31 (separate interval-calibration period)',
        'test':'2018-11-01 to 2018-12-31 (untouched until final evaluation)'}
DISPLAY={'week':'Same hour last week','median':'Median of the last four matching weekdays','boost':'Gradient-boosted trees'}
def design(y):
    """No same-date measured information in any feature. Each 24-hour vector is available at 00:00."""
    i=y.index; hour=i.hour.to_numpy(); dow=i.dayofweek.to_numpy()
    x=pd.DataFrame({'hour':hour,'weekday':dow,'weekend':(dow>=5).astype(int),
        'sin_hour':np.sin(2*np.pi*hour/24),'cos_hour':np.cos(2*np.pi*hour/24)},index=i)
    for d in [1,2,3,7,14,21,28]: x[f'lag_{d}d']=y.shift(24*d)
    x['four_week_median']=x[['lag_7d','lag_14d','lag_21d','lag_28d']].median(axis=1,skipna=False)
    daily=y.groupby(i.normalize()).agg(['mean','max','min'])
    for name in daily: x['previous_day_'+name]=pd.Series((i.normalize()-pd.Timedelta(days=1)).map(daily[name]),index=i)
    return x
def predict(which, xtr, ytr, x):
    if which=='week': return x.lag_7d.to_numpy(copy=True)
    if which=='median': return x.four_week_median.to_numpy(copy=True)
    if which!='boost': raise ValueError('unknown candidate')
    model=HistGradientBoostingRegressor(loss='absolute_error',max_iter=125,max_leaf_nodes=15,min_samples_leaf=30,
          learning_rate=.07,l2_regularization=2.,early_stopping=False,random_state=17)
    with threadpool_limits(limits=1): model.fit(xtr,ytr); p=model.predict(x)
    return p.clip(0)
def score(y,p):
    err=np.asarray(p)-np.asarray(y)
    return dict(mae=float(np.abs(err).mean()),rmse=float(np.mean(err**2)**.5),bias=float(err.mean()))
def arr(x): return np.asarray(x).round(4).tolist()
def peak(a): return int(np.argmax(a))
def run(y,quality):
    x=design(y).dropna(); y=y.loc[x.index]
    folds=[('2018-08-01','2018-09-01'),('2018-09-01','2018-10-01')]
    cvs={}; all_preds={key:[] for key in DISPLAY}; truths=[]
    for lo,hi in folds:
        tr=x.index<lo; va=(x.index>=lo)&(x.index<hi)
        truths.append(y[va].to_numpy())
        for key in DISPLAY:
            pp=predict(key,x[tr],y[tr],x[va]); all_preds[key].append(pp)
            cvs.setdefault(key,[]).append({'start':lo,'stop_exclusive':hi,'hours':int(va.sum()),**score(y[va],pp)})
    ranks={k:score(np.concatenate(truths),np.concatenate(pp))['mae'] for k,pp in all_preds.items()}
    champion=min(ranks,key=ranks.get)
    tr=x.index<'2018-10-01'; post=~tr
    p=pd.Series(predict(champion,x[tr],y[tr],x[post]),index=x[post].index)
    yc=y.loc['2018-10']; pc=p.loc[yc.index]
    # Finite-sample absolute-error order statistic. Serial dependence forbids a coverage guarantee.
    residual=np.sort(np.abs(yc-pc)); rank=min(len(residual),int(np.ceil((len(residual)+1)*.90)))
    radius=float(residual[rank-1])
    yt=y.loc['2018-11-01':]; pt=p.loc[yt.index]; b=x.lag_7d.loc[yt.index]
    lower=(pt-radius).clip(0); upper=pt+radius
    days=[]
    for day,a in yt.groupby(yt.index.normalize()):
        q=pt.loc[a.index]; n=b.loc[a.index]
        days.append(dict(date=day.date().isoformat(),actual=arr(a),forecast=arr(q),baseline=arr(n),
          lower=arr(lower[a.index]),upper=arr(upper[a.index]),actual_total=round(float(a.sum()),4),
          forecast_total=round(float(q.sum()),4),baseline_total=round(float(n.sum()),4),
          actual_peak_hour=peak(a),forecast_peak_hour=peak(q)))
    peak_hit=np.mean([d['actual_peak_hour']==d['forecast_peak_hour'] for d in days]); metrics=score(yt,pt); base=score(yt,b)
    totals=np.array([d['actual_total'] for d in days]); day_mae=float(np.mean(np.abs(totals-[d['forecast_total'] for d in days])))
    report={'schema_version':1,'source':{'name':'Steel Industry Energy Consumption','url':DOI,
        'license':'CC BY 4.0','license_url':'https://creativecommons.org/licenses/by/4.0/','rows':quality['source_rows'],
        'authors':'Sathishkumar V E, Changsun Shin, Yongyun Cho (2021)','facility':'DAEWOO Steel Co., Gwangyang, South Korea','year':2018},
        'grain':'Hourly energy (sum of four 15-minute intervals), labeled by local start hour.',
        'unit':'kWh','horizon':'24 hourly forecasts issued at local midnight before the forecast day, assuming all preceding readings have arrived.',
        'model':{'name':DISPLAY[champion],'key':champion,'baseline':DISPLAY['week'],'features':x.columns.to_list(),
          'selection':'Lowest pooled hourly MAE across August and September expanding-window validation folds. No test tuning.',
          'validation_mae':{DISPLAY[k]:v for k,v in ranks.items()},'folds':{DISPLAY[k]:v for k,v in cvs.items()},
          'final_fit_hours':int(tr.sum()),'warm_up_days':28},
        'periods':SPLITS,'metrics':{'model':metrics,'baseline':base,'improvement_pct':100*(1-metrics['mae']/base['mae']),
           'daily_total_mae_kwh':day_mae,'peak_hour_exact_hit_pct':float(100*peak_hit),'test_days':len(days),'test_hours':len(yt),
           'band_target_pct':90,'band_test_coverage_pct':float(((yt>=lower)&(yt<=upper)).mean()*100),'band_halfwidth_kwh':radius},
        'quality':quality,'days':days,'notes':[
         'Historical single-site demonstration, not live telemetry or a client deployment.',
         'Highest hourly energy is a proxy for highest hourly average load; not a utility 15-minute billing-demand peak.',
         'Intervals use an empirical October absolute-error band; no simultaneous daily or future coverage guarantee.',
         'The model never sees realized load class, reactive power, CO2, power factor, or same-day measured usage as a predictor.',
         'Tariff inputs, if shown, are user-defined scenarios; they are not measured costs or verified savings.']}
    return report
