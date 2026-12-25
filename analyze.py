import duckdb, pandas as pd, numpy as np
from scipy import stats
db=duckdb.connect(); db.execute(open('sql/01_clean.sql').read())
for q in open('sql/02_questions.sql').read().split('-- ')[1:]:
    n,s=q.split('\n',1); print(n,db.execute(s).fetchall())
print('AUDIT',db.execute("select (select count(*) from raw),(select count(*) from dedup),(select count(*) from dedup where is_test),(select count(*) from dedup where status='CANCELLED' and not is_test),(select count(*) from dedup where status='REFUNDED' and not is_test),(select count(*) from raw where city not in('Mumbai','Bengaluru','Gurugram','Hyderabad')),(select count(*) from (select order_id,status from typed group by all having count(distinct (ts,gmv,customer_id,city))>1)),(select count(*) from orders where post and period='night' and store_id not in(select store_id from store_nights)),(select max(ts) from orders),(select sum(refund) from orders where post and period='night')").fetchall())
o=db.execute('select * from orders').df()
u=pd.read_csv('raw/experiment_assignment.csv').merge(pd.read_csv('raw/customers.csv'))
pre=o[~o.post].groupby('customer_id').size(); u['pre']=u.customer_id.map(pre).fillna(0)
p=o[o.post]; night=p[p.period=='night']
def add(name,s): u[name]=u.customer_id.map(s).fillna(0)
g=night.groupby('customer_id'); add('night_orders',g.size()); add('night_gmv',g.gmv.sum()); add('night_cm',(g.revenue.sum()-g.var_cost.sum()))
add('day_orders',p[p.period=='day'].groupby('customer_id').size())
a=p.groupby('customer_id'); add('total_cm',a.revenue.sum()-a.var_cost.sum()); u['converted']=(u.night_orders>0)*1.0
t=u.experiment_group=='free_delivery'
print('sizes',t.sum(),(~t).sum(),'SRM p',stats.binomtest(int(t.sum()),len(u)).pvalue,'pre p',stats.ttest_ind(u.pre[t],u.pre[~t]).pvalue,'city p',stats.chi2_contingency(pd.crosstab(u.city,t)).pvalue)
rows=[]
def eff(m,x,y):
    d=x.mean()-y.mean(); se=np.sqrt(x.var()/len(x)+y.var()/len(y)); rows.append((m,x.mean(),y.mean(),d,d-1.96*se,d+1.96*se,2*stats.norm.sf(abs(d/se))))
for m in ['converted','night_orders','night_cm','day_orders','total_cm']: eff(m,u[m][t],u[m][~t])
th=np.cov(u.pre,u.night_orders)[0,1]/u.pre.var(); adj=u.night_orders-th*(u.pre-u.pre.mean()); eff('night_orders_cuped',adj[t],adj[~t])
c=u.converted>0; aov=u.night_gmv/u.night_orders.replace(0,np.nan); eff('aov_orderers',aov[t&c],aov[~t&c])
e=pd.DataFrame(rows,columns='metric free control diff lo hi p'.split()); print(e.round(5).to_string()); e.to_csv('data/experiment.csv',index=False)
w=night[night.grp!='unassigned'].assign(week=((night.ts-pd.Timestamp('2026-09-28')).dt.days//7)+1).groupby(['week','grp']).size().unstack()
w['lift']=100*((w.free_delivery/t.sum())/(w.control/(~t).sum())-1); print(w.round(1).to_string()); w.to_csv('data/weekly_lift.csv')
x=night.groupby('grp').apply(lambda d:(d.revenue-d.var_cost).mean()); print('var margin/order',x.to_dict(), 'fee',night.groupby('grp').delivery_fee.mean().to_dict(),'day fee',p[p.period=='day'].groupby('grp').delivery_fee.mean().to_dict())
sn=db.execute('select count(*) from store_nights').fetchone()[0]; nv=(night.revenue-night.var_cost).mean()
print('store-nights',sn,'night orders',len(night),'per sn',len(night)/sn,'var cm',nv,'rev',night.revenue.mean(),'by city',night.groupby('city').apply(lambda d:(d.revenue-d.var_cost).mean()).to_dict())
print(p.assign(cm=p.revenue-p.var_cost).groupby('hr').cm.mean().round(1).to_dict())
o.drop(columns=['order_id']).to_parquet('data/orders.parquet'); db.execute("copy store_nights to 'data/store_nights.csv'")
