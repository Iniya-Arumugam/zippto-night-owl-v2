import pandas as pd
o=pd.read_parquet('data/orders.parquet'); s=pd.read_csv('data/store_nights.csv')
n=o[o.post&(o.period=='night')&o.store_id.isin(s.store_id)]
g=n.assign(v=n.revenue-n.var_cost).groupby(['store_id','city']).agg(orders=('v','size'),v=('v','sum')).reset_index()
nights=s.groupby('store_id').size()
g['nights']=g.store_id.map(nights)
g['orders_per_night']=g.orders/g.nights
g['break_even']=2300/(g.v/g.orders)
g['profit_per_night']=g.v/g.nights-2300
g=g.sort_values('profit_per_night',ascending=False)
g['action']=['Keep' if p>=0 else 'Watch' if a>=0.75*b else 'Test closing' for p,a,b in zip(g.profit_per_night,g.orders_per_night,g.break_even)]
g[['store_id','city','orders_per_night','break_even','profit_per_night','action']].round(1).to_csv('data/store_plan.csv',index=False)
