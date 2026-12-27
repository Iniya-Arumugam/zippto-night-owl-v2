import streamlit as st, pandas as pd
st.set_page_config('Zippto Night Owl',layout='wide')
@st.cache_data
def load():
    o=pd.read_parquet('data/orders.parquet'); s=pd.read_csv('data/store_nights.csv',parse_dates=['night'])
    o['day']=o.ts.dt.normalize(); o['week']=(o.day-pd.Timestamp('2026-08-03')).dt.days//7+1
    o['band']=pd.cut(o.hr,[-1,3,11,16,23],labels=['Night 00-04','Morning 04-12','Afternoon 12-17','Evening 17-24']).astype(str)
    cost=s.groupby(['city','night']).size()*2300
    night=o.post&(o.period=='night'); n=o[night].groupby(['city','day']).size()
    per=(cost.rename_axis(['city','day'])/n).rename('alloc')
    o=o.join(per,on=['city','day']); o.loc[~night,'alloc']=0
    o['cm']=o.revenue-o.var_cost-o.alloc.fillna(0); o['ontime']=o.delivered_minutes<=o.promised_minutes
    return o
o=load(); f=o
st.title('🦉 Zippto Night Owl: does the night pay for itself?')
st.error('**Verdict: not yet.** Each night order since launch loses ₹21.52, while each day order earns ₹97.17.')
for col,(l,v,d) in zip(st.columns(3),[('🌙 Break-even gap','33 of 47','orders per store-night'),('🎁 Free delivery lift','36.6% → 0%','week 1 to week 8'),('🏙️ Worst city at night','Hyderabad','₹-52.14 per order')]):
    with col.container(border=True): st.metric(l,v); st.caption(d)
st.subheader('Explore the data')
for c,l in [('city','City'),('band','Hour band'),('grp','Experiment group'),('week','Week')]:
    v=st.sidebar.multiselect(l,sorted(o[c].unique()))
    if v: f=f[f[c].isin(v)]
if f.empty: st.warning('No orders for these filters.'); st.stop()
rep=(f.groupby('customer_id').size()>=2).mean()
for col,(l,v) in zip(st.columns(6),[('Orders',f'{len(f):,}'),('GMV',f'₹{f.gmv.sum()/1e7:.2f} Cr'),('AOV',f'₹{f.gmv.mean():.0f}'),('Margin/order',f'₹{f.cm.mean():.2f}'),('Repeat rate',f'{rep:.1%}'),('On-time',f'{f.ontime.mean():.1%}')]): col.metric(l,v)
t1,t2,t3,t4,t5,t6,t7=st.tabs(['📈 Trends','🧪 Experiment','⚖️ Break-even lab','🔁 Habit test','🔮 Forecast','💬 Ask the data','🏪 Store plan'])
def summary(k): return f.groupby(k).agg(orders=('gmv','size'),gmv=('gmv','sum'),aov=('gmv','mean'),margin_per_order=('cm','mean'),on_time=('ontime','mean'),customers=('customer_id','nunique')).round(2)
with t1:
    m=st.selectbox('Metric',['orders','gmv','aov','margin_per_order','on_time'],index=3)
    st.line_chart(f.groupby(['week','period'])[['gmv']].size().unstack() if m=='orders' else summary(['week','period'])[m].unstack())
    k=st.selectbox('Drill down by',['city','store_id','hr','band','day']); st.dataframe(summary(k),width='stretch')
    if k=='city':
        c=st.selectbox('Open a city to see its stores',sorted(f.city.unique())); st.dataframe(f[f.city==c].groupby('store_id').agg(orders=('gmv','size'),margin_per_order=('cm','mean')).round(2))
with t2:
    st.caption('Full experiment since launch; sidebar filters do not apply here.')
    st.dataframe(pd.read_csv('data/experiment.csv'),hide_index=True)
    st.subheader('Weekly lift in night orders (%): the novelty test'); st.bar_chart(pd.read_csv('data/weekly_lift.csv',index_col=0).lift)
with t3:
    st.caption('Scenario on the 8 post-launch weeks. Assumes demand stays as set below, which is not tested for fewer stores.')
    fee=st.slider('Night delivery fee (₹)',0,40,25); stores=st.slider('Night stores (today 16)',4,16,12)
    demand=st.slider('Night orders per night',200,800,int(29343/56)); rider=st.slider('Night rider cost per order (₹)',34,70,58)
    n=o[o.post&(o.period=='night')]; base=(0.22*(n.gmv-n.discount)).mean()
    unit=base+fee-rider-7; cm=unit-2300*stores/demand
    a,b=st.columns(2); a.metric('Margin per night order',f'₹{cm:.2f}'); b.metric('Break-even orders per store-night',f'{2300/unit:.0f}' if unit>0 else 'never',f'now {demand/stores:.0f}',delta_color='off')
b=pd.read_csv('data/bonus.csv').iloc[0]
with t4:
    st.subheader('Do night users order more in the day too?')
    st.dataframe(pd.read_csv('data/habit.csv').round(2),hide_index=True)
    st.info(f'Night users changed by {b["did"]:+.2f} day orders per customer compared with others (95% CI {b.lo:+.2f} to {b.hi:+.2f}). Night users chose themselves, so this is a link, not proof of cause.')
with t5:
    st.subheader('Night orders: next 4 weeks')
    st.line_chart(pd.read_csv('data/forecast.csv',parse_dates=['date'],index_col='date'))
    st.caption(f'Weekday average of the last 4 weeks. Backtest error on the last 2 weeks: {b.mape:.1f}%. Expected total: {b.total:,.0f} orders. Holidays are not modelled.')
with t6:
    st.caption('Keyword search over the 12 contest answers (full data, not the sidebar filters).')
    q=st.chat_input('Try: refund rate, worst city, free delivery')
    if q:
        k=pd.read_csv('data/answers.csv'); words=set(q.lower().replace('?','').split())-{'the','is','a','of','what','how','which','by','in'}
        score=k.keywords.map(lambda s:len(words&set(s.split())))
        st.chat_message('user').write(q)
        r=k.loc[score.idxmax()]
        st.chat_message('assistant').write(f'**{r.question}:** {r.answer}' if score.max() else 'I can only answer the 12 contest questions. Try "margin" or "on time".')
with t7:
    st.subheader('Which night stores should we keep?')
    p=pd.read_csv('data/store_plan.csv')
    for col,x in zip(st.columns(3),['Keep','Watch','Test closing']): col.metric(x,int((p.action==x).sum()))
    st.bar_chart(p.set_index('store_id').profit_per_night)
    st.dataframe(p,hide_index=True)
    st.caption('Keep: covers its store cost. Watch: at least 75% of break-even orders. Test closing: below that. Based on all 8 post-launch weeks. Closing a store may lose or shift orders, so test before deciding.')
