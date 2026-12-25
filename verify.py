# Independent pandas re-check of the SQL answers, straight from raw/
import pandas as pd
o=pd.read_csv('raw/orders.csv'); raw=len(o); z=o.created_at.str.endswith('Z')
t=pd.to_datetime(o.created_at.str.rstrip('Z').str.replace('T',' '))
o['ts']=t+pd.to_timedelta(z*330,unit='min'); o=o.drop_duplicates(['order_id','status'])
print('Q1',((o.status=='DELIVERED')&~o.is_test).sum(),'Q10',raw-len(o),'Q11',z.sum())
d=o[(o.status=='DELIVERED')&~o.is_test]; p=d[d.ts>='2026-09-28']; n=p.ts.dt.hour<4
print('Q3',round(100*n.mean(),2),'Q4',round(p.gmv[n].mean(),2),round(p.gmv[~n].mean(),2))
ok=p.delivered_minutes<=p.promised_minutes; print('Q5',round(100*ok[n].mean(),2),round(100*ok[~n].mean(),2))
r=p.ts.dt.hour.map(pd.read_csv('raw/cost_rider_by_hour.csv').set_index('hour').rider_cost_per_order)
m=.22*(p.gmv-p.discount)+p.delivery_fee-r-7
print('Q6',round((m[n].sum()-2300*16*56)/n.sum(),2),round(m[~n].mean(),2))
print('Q8',round(100*(p[n].customer_id.value_counts()>=2).mean(),2))
g=pd.read_csv('raw/experiment_assignment.csv').set_index('customer_id').experiment_group
x=p[n].customer_id.map(g).value_counts()/g.value_counts(); print('Q12',x.round(4).to_dict())
