"""Expanding-window weekly forecasts. Category and model selection precede the test."""
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from src.data import START,TEST,VALID,END

def demand(items,orders):
    lines=items.merge(orders[['order_id','week']],on='order_id',validate='many_to_one')
    lines=lines[(lines.week>=START)&(lines.week<END)]
    names=lines[lines.week<VALID].category.value_counts().head(12).index.tolist()
    dates=pd.date_range(START,END,freq='W-MON')
    y=lines.groupby(['week','category']).size().unstack().reindex(index=dates[:-1],columns=names,fill_value=0).fillna(0).to_numpy(dtype=float)
    prices=lines.groupby('category').price.median()
    history_x=[]
    history_y=[]
    predictions=[]
    candidates=['Previous week','4-week mean','8-week mean','Ridge regression']
    for i in range(8,len(dates)):
        # Pooled autoregression across categories. Every feature ends at t-1.
        features=np.column_stack([y[i-lag] for lag in (1,2,3,4)]+[y[i-4:i].mean(0),y[i-8:i].mean(0),np.eye(len(names))*10])
        if dates[i]>=VALID:
            ridge=Ridge(alpha=1500).fit(np.vstack(history_x),np.concatenate(history_y))
            estimates=np.stack([y[i-1],y[i-4:i].mean(0),y[i-8:i].mean(0),np.maximum(0,ridge.predict(features))],axis=1)
            predictions.append(estimates)
        if i<len(y):
            history_x.append(features)
            history_y.append(y[i])
    p=np.stack(predictions)
    def scores(actual,predicted):
        return np.abs(actual[:,:,None]-predicted).sum((0,1))/actual.sum()
    validation=scores(y[-24:-12],p[:12])
    best=int(validation.argmin())
    test=scores(y[-12:],p[12:24])
    results=pd.DataFrame(dict(model=candidates,validation=validation,test=test,selected=np.arange(4)==best))
    records=[]
    for k,week in enumerate(dates[-13:-1]):
        for c,name in enumerate(names):
            a=int(y[-12+k,c])
            v=float(p[12+k,c,best])
            records.append(dict(week=week.date().isoformat(),category=name,actual=a,forecast=v,
                                naive=int(p[12+k,c,0]),error=abs(a-v),ridge=float(p[12+k,c,3])))
    # Recenter 24 past misses so a scenario's center is the new forecast.
    residual=y[-24:]-p[:24,:,best]
    plans=[]
    for c,name in enumerate(names):
        base=float(p[-1,c,best])
        err=residual[:,c]-residual[:,c].mean()
        plans.append(dict(category=name,forecast=base,price=float(prices[name]),stock=round(.85*base),
                          errors=err.round(8).tolist()))
    return pd.DataFrame(records),results,plans

