from reportlab.platypus import *
from reportlab.lib.styles import getSampleStyleSheet as S
s=S(); B=s['BodyText']; H=s['Heading2']; F=[]
P=lambda t,y=B: F.append(Paragraph(t,y))
def T(d): F.append(Table([[Paragraph(str(c),B) for c in r] for r in d],style=[('GRID',(0,0),(-1,-1),.4,'grey'),('VALIGN',(0,0),(-1,-1),'TOP')]))
P('CFO memo: Zippto Night Owl',s['Title'])
P('<b>Decision:</b> do not scale nights in their current form. End free delivery, charge Rs 25, and run a 4-week test with fewer night stores, starting in Hyderabad and Gurugram. Close nights if margin per order is still negative.')
P('Evidence',H)
P('1. <b>Nights lose money.</b> Rs -21.52 per night order against Rs +97.17 by day. Before store cost a night order earns Rs +48.71; the store cost (Rs 70 per order) wipes it out. Break-even needs 47 orders per store-night; we get 33.')
P('2. <b>Free delivery buys little.</b> Night orders per user rose 14.9%, but night margin per user before store cost fell 31% (Rs 40.30 to 27.82). The weekly lift fell from 36.6% in week 1 to 0.0% in week 8.')
P('3. <b>No sign it builds a habit.</b> Day orders per user did not move significantly (+0.03, 95% CI -0.03 to 0.09), and control-group night orders stayed about flat for 8 weeks.')
P('Risks and limits',H)
P('The test shows the effect of free delivery, not of night delivery itself: everyone got night access. 85.7% of night customers ordered twice or more, so closing nights may upset loyal users. At today\'s control-group demand, charging Rs 25 alone still loses about Rs 13 per order; 12 stores would give about Rs +5 only if no orders are lost, which is untested. Deducting night refunds worsens the margin from Rs -21.52 to about Rs -34.4. Eight weeks is short and has no holiday season.')
F.append(PageBreak()); P('The 12 questions',H)
q=open('sql/02_questions.sql').read().split('-- ')[1:]
a=['316,981','Bengaluru 32,123,771.74; Mumbai 29,164,027.49; Gurugram 17,017,372.66; Hyderabad 16,815,852.52 (Rs)','16.89%','Night Rs 475.08; day Rs 575.30','Night 80.31%; day 66.58%','Night Rs -21.52; day Rs 97.17','Hyderabad (Rs -52.14)','85.72%','Night 2.72%; day 1.81%','3,702','102,224','Free 0.7467; control 0.6501; lift +14.9%']
T([['Q','Answer','Query (runs after sql/01_clean.sql)']]+[[i+1,a[i],x.split('\n',1)[1].strip().replace('<','&lt;').replace('>','&gt;')] for i,x in enumerate(q)])
F[-1]._argW=[25,140,285]
P('Data quality',H)
T([['Issue','Rows','Fix'],['Duplicate order rows (app and legacy_pos copies)','3,702','Keep one per order_id and status, after time conversion'],['City spelling variants','102,359','Mapped to 4 cities'],['UTC timestamps (legacy_pos)','102,224','Added 5h30 before any night/day split'],['Test orders (after dedup)','900','Removed'],['Refunds as negative rows (after dedup)','10,005','Netted against the original order, using its time'],['Cancelled (after dedup)','8,661','Excluded']])
P('Rows: 340,249 raw; 336,547 after dedup; 316,981 delivered and clean.')
P('Unit economics',H)
P('Margin = 22% x (GMV - discount) + delivery fee - rider - Rs 7 packaging - night store cost (Rs 2,300 x 896 store-nights). Night by city: Bengaluru -1.77, Mumbai -9.41, Gurugram -50.65, Hyderabad -52.14. No city is positive. Before store cost, hours 0-3 earn about Rs 49, hours 6-21 about Rs 97-99, hours 22-23 about Rs 90.')
import pandas as pd
o=pd.read_parquet('data/orders.parquet'); o=o[o.post]
band=pd.cut(o.hr,[-1,3,11,16,23],labels=['00-04','04-12','12-17','17-24'])
t=(o.revenue-o.var_cost).groupby([o.city,band],observed=True).mean().unstack()
t['00-04']=pd.Series({'Bengaluru':-1.77,'Mumbai':-9.41,'Gurugram':-50.65,'Hyderabad':-52.14})
P('Margin per order (Rs) by city and hour band since launch; 00-04 includes night store cost:')
T([['City']+list(t.columns)]+[[c]+[f'{v:.2f}' for v in r] for c,r in t.iterrows()])
P('Experiment readout',H)
P('Balance: 21,098 free and 20,902 control (p=0.34); pre-launch orders p=0.83; city mix p=0.49.')
import pandas as pd
e=pd.read_csv('data/experiment.csv')
T([['Metric (per user)','Free','Control','Difference (95% CI)','p']]+[[r.metric,f'{r.free:.4f}',f'{r.control:.4f}',f'{r["diff"]:.4f} ({r.lo:.4f} to {r.hi:.4f})',f'{r.p:.4f}'] for _,r in e.iterrows()])
w=pd.read_csv('data/weekly_lift.csv'); P('Weekly lift %, weeks 1-8: '+', '.join(f'{x:.1f}' for x in w.lift)+'. This is a novelty pattern, so the 8-week average overstates the lasting effect. night_cm excludes store cost. CUPED uses pre-launch order count.')
P('Bonus analyses',H)
b=pd.read_csv('data/bonus.csv').iloc[0]
P(f'Night users vs others, change in day orders per customer (8 weeks before vs after): {b["did"]:+.2f} (95% CI {b.lo:+.2f} to {b.hi:+.2f}). Self-selected, so not causal.')
P(f'Night demand forecast, next 4 weeks: {b.total:,.0f} orders (weekday average; backtest error {b.mape:.1f}%).')
P('AI judgment',H)
P('AI (Claude) profiled the data and drafted the SQL, statistics, dashboard and this report. Check: Q1, Q3-Q6, Q8 and Q10-Q12 were recomputed from the raw files with a separate pandas script (verify.py, also AI-written) and matched. One AI error: the first script assumed a Parquet library was installed and crashed while saving; installing pyarrow fixed it.')
SimpleDocTemplate('report.pdf').build(F)
