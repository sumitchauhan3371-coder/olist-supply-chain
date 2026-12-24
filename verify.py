"""Offline verification. No training data or external APIs are needed."""
from pathlib import Path
import sqlite3
import subprocess
import json
import sys
from math import isclose
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'src'))
from stock import plan
db=sqlite3.connect((ROOT/'outputs/relay.sqlite').as_uri()+'?mode=ro',uri=True)
db.row_factory=sqlite3.Row
assert db.execute('pragma integrity_check').fetchone()[0]=='ok'
obj=json.loads((ROOT/'outputs/study.json').read_text(encoding='utf8'))
for k in ('demand','risk_deciles','destinations','inventory'):
    assert [dict(r) for r in db.execute('SELECT * FROM '+k)]==obj[k]
assert [dict(r) for r in db.execute('select * from merchants where orders>=10 order by orders desc,seller asc')]==obj['merchants']
for src,expected in zip(obj['plans'],obj['inventory']):
    assert plan(src)==expected
assert len(obj['demand'])==144 and len(obj['destinations'])==27
assert len(obj['merchants'])==395
orders=[dict(r) for r in db.execute('select * from orders order by rowid')]
m=obj['metrics']
assert len(orders)==m['tested']==17671
assert sum(o['flag'] for o in orders)==m['ranked']==1768
assert sum(o['target'] for o in orders)==m['late']==669
assert sum(o['target']*o['flag'] for o in orders)==m['found']==147
assert all(o['target']==int(o['days']>o['promise']) for o in orders)
assert all(a['risk']>=b['risk'] for a,b in zip(orders,orders[1:]))
assert isclose(sum((o['risk']-o['target'])**2 for o in orders)/len(orders),m['brier'])
# Pairwise rank statistic with tie correction.
n0=0
wins=0
from itertools import groupby
for value,g in groupby(reversed(orders),key=lambda r:r['risk']):
    group=list(g)
    pos=sum(r['target'] for r in group)
    neg=len(group)-pos
    wins+=pos*(n0+.5*neg)
    n0+=neg
assert isclose(wins/(n0*m['late']),m['auc'])
assert sum(int(p['order']) for p in obj['inventory'])==428
assert min(obj['models'],key=lambda x:x['validation'])['selected']
assert len(set(o['week'] for o in orders))==12
assert all(isclose(x['error'],abs(x['forecast']-x['actual'])) for x in obj['demand'])
html=(ROOT/'index.html').read_text(encoding='utf8')
for path in ['src/app.js','src/style.css','src/engine.js','outputs/study.json']:
    assert (ROOT/path).read_text(encoding='utf8') in html
db.close()
print('Verified SQL, dashboard payload, model evaluation and default orders.')
subprocess.run([sys.executable,'bi/verify_bi.py'],cwd=ROOT,check=True)
if '--full' in sys.argv:
    subprocess.run(['node','tests/engine.test.js','--orders'],cwd=ROOT,input=json.dumps(orders).encode(),check=True)

