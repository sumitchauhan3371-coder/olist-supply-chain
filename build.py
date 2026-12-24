"""Rebuild the pinned historical study. See README.md for usage."""
import sys
import argparse
from pathlib import Path
import sqlite3
import json
import pandas as pd

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'src'))
from data import OUT, read
from forecast import demand
from delivery import deliveries
from stock import plan

def build(raw):
    items,orders=read(raw)
    d,compare,plans=demand(items,orders)
    deliveries_test,metrics,model=deliveries(items,orders)
    frames=dict(demand=d,orders=deliveries_test,models=compare,inventory=pd.DataFrame(list(map(plan,plans))))
    OUT.mkdir(exist_ok=True)
    db=OUT/'relay.tmp'
    if db.exists():
        db.unlink()
    con=sqlite3.connect(db)
    try:
        for k,v in frames.items():
            v.to_sql(k,con,index=False)
        con.executescript((ROOT/'sql/analysis.sql').read_text())
        for k in ['merchants','destinations','risk_deciles','lanes','weekly_forecast']:
            frames[k]=pd.read_sql_query('SELECT * FROM '+k,con)
        con.commit()
    finally:
        con.close()
    db.replace(OUT/'relay.sqlite')
    for k,v in frames.items():
        if k!='orders':
            v.to_csv(OUT/(k+'.csv'),index=False,lineterminator='\n')
    payload={k:frames[k].to_dict('records') for k in ['demand','models','destinations','risk_deciles','inventory']}
    payload['merchants']=frames['merchants'].query('orders>=10').sort_values(['orders','seller'],ascending=[False,True]).to_dict('records')
    payload.update(metrics=metrics,model=model,plans=plans)
    (OUT/'study.json').write_text(json.dumps(payload,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n',encoding='utf8')
    print(compare.to_string(index=False))
    print(metrics)
    print('Eligible merchants',len(payload['merchants']),'of',len(frames['merchants']))
    print(frames['inventory'].round(2).to_string(index=False))
    print(frames['destinations'].nlargest(5,'orders').to_string(index=False))

def render():
    html=(ROOT/'src/dashboard.html').read_text(encoding='utf8')
    for tag,file in [('CSS','src/style.css'),('DATA','outputs/study.json'),('ENGINE','src/engine.js'),('APP','src/app.js')]:
        html=html.replace('%%'+tag+'%%',(ROOT/file).read_text(encoding='utf8'))
    (ROOT/'index.html').write_text(html,encoding='utf8',newline='\n')

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--raw',type=Path,default=ROOT/'data/raw')
    cli.add_argument('--render-only',action='store_true')
    cli.add_argument('--analysis-only',action='store_true')
    args=cli.parse_args()
    if not args.render_only:
        build(args.raw)
    if not args.analysis_only:
        render()
        from bi.build import build as make_reports
        make_reports()

