"""Rebuild the pinned historical study. See README.md for usage."""
import argparse
from pathlib import Path
from src.dataset import DATA, ROOT
import sqlite3
import json
import pandas as pd

from src.data import read
from src.forecast import demand
from src.delivery import deliveries
from src.stock import plan

def build(raw):
    items,orders=read(raw)
    d,compare,plans=demand(items,orders)
    deliveries_test,metrics,model=deliveries(items,orders)
    frames=dict(demand=d,orders=deliveries_test,models=compare,inventory=pd.DataFrame(list(map(plan,plans))))
    db=DATA/'relay.tmp'
    if db.exists():
        db.unlink()
    con=sqlite3.connect(db)
    try:
        for k,v in frames.items():
            v.to_sql(k,con,index=False)
        con.executescript((ROOT/'sql/analysis.sql').read_text())
        eligible,total = con.execute("SELECT SUM(orders >= 10), COUNT(*) FROM merchants").fetchone()
        destinations = pd.read_sql_query("SELECT * FROM destinations", con)
        con.commit()
    finally:
        con.close()
    db.replace(DATA/'relay.sqlite')
    payload = dict(metrics=metrics, model=model, plans=plans)
    (DATA/'study.json').write_text(json.dumps(payload,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n',encoding='utf8')
    print(compare.to_string(index=False))
    print(metrics)
    print('Eligible merchants',eligible,'of',total)
    print(frames['inventory'].round(2).to_string(index=False))
    print(destinations.nlargest(5,'orders').to_string(index=False))

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--raw',type=Path,default=ROOT/'data/raw')
    cli.add_argument('--render-only',action='store_true')
    cli.add_argument('--analysis-only',action='store_true')
    args=cli.parse_args()
    if args.render_only and args.analysis_only:
        cli.error('Choose one build mode')
    if not args.render_only:
        build(args.raw)
    if not args.analysis_only:
        from bi.build import build as make_reports
        make_reports()

