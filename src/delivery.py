"""Delivery risk at checkout and seller diagnostics."""
import pandas as pd
import numpy as np
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss
from sklearn.linear_model import LogisticRegression
from sklearn.feature_extraction import DictVectorizer
from src.data import START,TEST,END

def deliveries(items,orders):
    bundles=items.groupby('order_id').agg(sellers=('seller_id','nunique'),seller=('seller_id','first'),
        origin=('seller_state','first'),units=('price','size'),price=('price','sum'),freight=('freight_value','sum'),
        grams=('product_weight_g','sum'),deadline=('shipping_limit_date','min')).reset_index()
    a=orders.merge(bundles,on='order_id',validate='one_to_one')
    a=a[(a.sellers==1)&(a.order_status=='delivered')&a.order_delivered_customer_date.notna()&
        (a.date>=START)&(a.date<END)].copy()
    delivered=pd.to_datetime(a.order_delivered_customer_date).dt.normalize()
    promised=pd.to_datetime(a.order_estimated_delivery_date).dt.normalize()
    a['target']=(delivered>promised).astype(int)
    a['days']=(delivered-a.date).dt.days
    a['promise']=(promised-a.date).dt.days
    a['dest']=a.customer_state
    a['carrier']=pd.to_datetime(a.order_delivered_carrier_date).dt.normalize()
    a['handoffs']=a.carrier.notna().astype(int)
    a['missed']=((a.carrier>pd.to_datetime(a.deadline).dt.normalize())&a.carrier.notna()).astype(int)
    a['train']=(a.date<TEST-pd.Timedelta(days=60))&(delivered<TEST)&(promised<TEST)
    a['test']=a.date>=TEST
    a=a[(a.train|a.test)&(a.days>=0)&(a.promise>=1)].copy()
    # No actual dates, shipping outcomes or seller performance are features.
    feat=pd.DataFrame({'origin':a.origin,'dest':a.dest,'local':(a.origin==a.dest).astype(float),
        'promise':a.promise/10,'short':(a.promise-10).clip(upper=0)/10,'long':(a.promise-25).clip(lower=0)/10,
        'value':np.log1p(a.price),'freight':np.log1p(a.freight),'weight':np.log1p(a.grams/1000),
        'units':np.log1p(a.units),'weekend':(a.date.dt.weekday>=5).astype(float)})
    vector=DictVectorizer()
    X=vector.fit_transform(feat[a.train].to_dict('records'))
    clf=LogisticRegression(max_iter=1200,C=.7,tol=1e-6).fit(X,a.loc[a.train,'target'])
    v=a[a.test].copy()
    v['risk']=clf.predict_proba(vector.transform(feat[a.test].to_dict('records')))[:,1]
    v=v.sort_values(['risk','order_id'],ascending=[False,True]).reset_index(drop=True)
    y=v.target
    n=int(np.ceil(len(y)/10))
    v['flag']=(v.index<n).astype(int)
    v['caught']=v.flag*v.target
    prior=float(a.loc[a.train,'target'].mean())
    metrics=dict(train=int(a.train.sum()),tested=len(y),late=int(y.sum()),ranked=n,found=int(y[:n].sum()),
        auc=roc_auc_score(y,v.risk),ap=average_precision_score(y,v.risk),brier=brier_score_loss(y,v.risk),
        baseBrier=brier_score_loss(y,np.full(len(y),prior)),base=prior,mean=float(v.risk.mean()))
    model=dict(intercept=clf.intercept_[0],coef=dict(zip(vector.get_feature_names_out(),clf.coef_[0])))
    lookup={s:'S'+str(i+1).zfill(4) for i,s in enumerate(sorted(v.seller.unique()))}
    v['seller']=v.seller.map(lookup)
    v['week']=v.week.dt.strftime('%Y-%m-%d')
    v['weekend']=(v.date.dt.weekday>=5).astype(int)
    numbers=['price','freight','grams']
    v[numbers]=v[numbers].round(2)
    return v[['week','origin','dest','seller','promise','units','price','freight','grams','weekend',
              'days','handoffs','missed','risk','flag','target','caught']],metrics,model

