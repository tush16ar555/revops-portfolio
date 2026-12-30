import csv,json,datetime,pathlib
D='/mnt/project-files/revops/crm/'
R=lambda p:list(csv.DictReader(open(D+p,encoding='utf-8')))
ba=R('import/before_after.csv')
checks=[{"check":b['rule'],"before":int(b['before_rows']),"after":int(b['after_deals'])} for b in ba if '%' not in b['before_rows'] and b['rule'] not in('Fails at least one rule','Open deals checked')]
asof=datetime.date(2026,10,28)
act={a['deal_id']:a['what_to_do'] for a in R('import/seller_action_list.csv')}
before_fail=int([b for b in ba if b['rule'].startswith('Fails')][0]['before_rows'])
deals=[]
for d in R('import/hubspot_clean_deals.csv'):
    last=d['last_activity_src']
    q=(asof-datetime.date.fromisoformat(last or d['source_created_date'])).days
    deals.append({"deal_id":d['tallowmere_id'],"deal":d['dealname'],"seller":d['assigned_seller'],"stage":d['dealstage'],"amount":float(d['amount']),"close_date":d['closedate'][:10],"quiet_days":q,"fails":1 if d['hygiene_issue'] else 0,"what_to_do":act.get(d['tallowmere_id'],'')})
summary=[{"when":"before","checked":300,"failing":before_fail},{"when":"after","checked":len(deals),"failing":sum(x['fails'] for x in deals)}]
code=open(__file__).read()
meta=[{"label":"build.py","value":code,"type":"code","lang":"python"},{"label":"Input","value":"crm/import/*.csv, written by crm/scripts/audit.py"}]
for n,r in(('checks',checks),('deals',deals),('summary',summary)):
    pathlib.Path(n+'.json').write_text(json.dumps({"rows":r,"meta":meta}))
    print(n,len(r))
