"""Offline verification. No training data or external APIs are needed."""
from pathlib import Path
import sqlite3
import subprocess
from src.dataset import load
import sys
from math import isclose
ROOT=Path(__file__).resolve().parent
from src.stock import plan
db=sqlite3.connect((ROOT/'data/relay.sqlite').as_uri()+'?mode=ro',uri=True)
db.row_factory=sqlite3.Row
assert db.execute('pragma integrity_check').fetchone()[0]=='ok'
obj=load()
assert db.execute("SELECT COUNT(*) FROM merchants WHERE orders >= 10").fetchone()[0] == 395
assert db.execute("SELECT SUM(orders) FROM lanes").fetchone()[0] == 17671
for src,expected in zip(obj['plans'],obj['inventory']):
    assert plan(src)==expected
assert len(obj['demand'])==144 and len(obj['destinations'])==27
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
db.close()
print('Verified SQL, dashboard payload, model evaluation and default orders.')
subprocess.run([sys.executable,'-m','bi.verify_bi'],cwd=ROOT,check=True)
if '--full' in sys.argv:
    subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-p','test_planning.py'],cwd=ROOT,check=True)
