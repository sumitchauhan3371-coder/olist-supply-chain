"""Build Power BI and Tableau reports from the same verified aggregate file."""
from pathlib import Path
import io
import csv
import json
from .powerbi import make_powerbi
from .tableau import make_tableau

BI=Path(__file__).resolve().parent
def build():
    d=json.loads((BI.parent/'outputs/study.json').read_text(encoding='utf8'))
    types={'Week':'string','Category':'string','State':'string','Age':'int64','UnitsN':'int64',
           'ForecastN':'double','ErrorN':'double','NaiveErrorN':'double','OrderN':'int64',
           'SavingN':'double','StockN':'int64','OrdersN':'int64','LateN':'int64','ReviewedN':'int64',
           'FoundN':'int64','DaysN':'int64'}
    prices={a['category']:a for a in d['inventory']}
    stream=io.StringIO()
    writer=csv.writer(stream,lineterminator='\n')
    writer.writerow(types)
    dates=sorted(set(x['week'] for x in d['demand']),reverse=True)
    for x in d['demand']:
        age=dates.index(x['week'])+1
        p=prices[x['category']]
        baseline=[p['order'],p['saving'],p['stock']] if age==1 else [0]*3
        writer.writerow([x['week'],x['category'],'',age,x['actual'],x['forecast'],x['error'],
                        abs(x['actual']-x['naive']),*baseline,*[0]*5])
    for s in d['destinations']:
        writer.writerow(['','',s['state'],13,*[0]*7,s['orders'],s['late'],s['flagged'],s['caught'],s['transit']])
    raw=stream.getvalue().encode('utf8')
    make_powerbi(BI/'PowerBI',raw,types)
    make_tableau(BI/'Tableau',raw,types)
    print('Embedded',len(d['demand'])+len(d['destinations']),'rows in both BI reports.')

