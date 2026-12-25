import pandas as pd, numpy as np
o=pd.read_parquet('data/orders.parquet'); L=pd.Timestamp('2026-09-28')
# 1. Do night users order more in the day? Day orders per customer, 8 weeks before vs after
users=pd.Index(o.customer_id.unique()); night=users.isin(o[o.post&(o.period=='night')].customer_id)
d=o[o.period=='day']; c=lambda x:x.groupby('customer_id').size().reindex(users,fill_value=0).to_numpy()
pre,post=c(d[~d.post]),c(d[d.post]); ch=post-pre
h=pd.DataFrame([{'group':n,'customers':int(m.sum()),'before':pre[m].mean(),'after':post[m].mean(),'change':ch[m].mean()} for n,m in [('Night users',night),('Others',~night)]])
diff=ch[night].mean()-ch[~night].mean(); se=np.sqrt(ch[night].var(ddof=1)/night.sum()+ch[~night].var(ddof=1)/(~night).sum())
h.to_csv('data/habit.csv',index=False); print(h.to_string()); print('did',diff,diff-1.96*se,diff+1.96*se)
# 2. 4-week forecast: weekday average of the last 4 weeks, backtested on the last 2 weeks
s=o[o.post&(o.period=='night')].groupby(o.ts.dt.normalize()).size()
def fc(train,days):
    m=train[-28:].groupby(train[-28:].index.dayofweek).mean(); return pd.Series(m.reindex(days.dayofweek).to_numpy(),index=days)
test=s[-14:]; err=test-fc(s[:-14],test.index); mape=(err.abs()/test).mean()*100
f=fc(s,pd.date_range(s.index[-1]+pd.Timedelta(days=1),periods=28)); w=1.96*np.sqrt((err**2).mean())
pd.DataFrame({'date':f.index,'forecast':f.values,'low':f.values-w,'high':f.values+w}).to_csv('data/forecast.csv',index=False)
pd.DataFrame([{'did':diff,'lo':diff-1.96*se,'hi':diff+1.96*se,'mape':mape,'total':f.sum()}]).to_csv('data/bonus.csv',index=False)
print('mape',mape,'total',f.sum(),'daily',f.mean(),'band',w, s.mean())
