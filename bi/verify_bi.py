"""Cross-check BI packages without installing desktop apps. No DAX or VizQL runtime required."""
import base64
import csv
import io
import json
import re
import sqlite3
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
PBI = ROOT/'PowerBI'
REPORT = PBI/'Relay.Report'
SEMANTIC = PBI/'Relay.SemanticModel'


def obj(p):
    return json.loads(p.read_text(encoding='utf-8'))


def rectangles(seq, width, height):
    areas=[]
    for x,y,w,h in seq:
        assert 0<=x<x+w<=width and 0<=y<y+h<=height, (x,y,w,h)
        for a,b,c,d in areas:
            assert (x+w<=a or x>=c or y+h<=b or y>=d),(x,y,w,h,a,b,c,d)
        areas.append((x,y,x+w,y+h))


class Verify(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables={t['name']:t for t in obj(SEMANTIC/'model.bim')['model']['tables']}
        query=cls.tables['Operations']['partitions'][0]['source']['expression']
        pieces=re.findall('"([A-Za-z0-9+/=]+)"',query[1])
        cls.binary=base64.b64decode(''.join(pieces),validate=True)
        with ZipFile(ROOT/'Tableau/Relay.twbx') as z:
            assert z.testzip() is None
            cls.book=ET.fromstring(z.read('Relay.twb'))
            path=cls.book.find(".//connection[@class='textscan']")
            cls.csv=z.read(path.get('directory')+'/'+path.get('filename'))
        cls.rows=list(csv.DictReader(io.StringIO(cls.csv.decode('utf8'))))
        cls.db=sqlite3.connect((ROOT.parent/'outputs/relay.sqlite').as_uri()+'?mode=ro',uri=True)
        cls.db.row_factory=sqlite3.Row

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_data(self):
        self.assertEqual(self.binary,self.csv)
        header=list(self.rows[0])
        self.assertEqual(header,[c['name'] for c in self.tables['Operations']['columns']])
        self.assertEqual(header,[c.get('name') for c in self.book.findall('.//relation/columns/column')])
        self.assertEqual(len(self.rows),171)
        demand={(r['week'],r['category']):r for r in self.db.execute('select * from demand')}
        supply={r['category']:r for r in self.db.execute('select * from inventory')}
        states={r['state']:r for r in self.db.execute('select * from destinations')}
        visited=set()
        for row in self.rows:
            key=(row['Week'],row['Category'],row['State'])
            self.assertNotIn(key,visited)
            visited.add(key)
            if row['State']:
                self.assertEqual(int(row['Age']),13)
                self.assertEqual(row['Week']+row['Category'],'')
                stats=states[row['State']]
                for col,k in zip(['OrdersN','LateN','ReviewedN','FoundN','DaysN'],['orders','late','flagged','caught','transit']):
                    self.assertEqual(int(row[col]),stats[k])
            else:
                d=demand[key[:2]]
                self.assertEqual(int(row['UnitsN']),d['actual'])
                self.assertAlmostEqual(float(row['ForecastN']),d['forecast'])
                self.assertAlmostEqual(float(row['ErrorN']),d['error'])
                self.assertEqual(int(row['NaiveErrorN']),abs(d['actual']-d['naive']))
                stock=supply[row['Category']]
                for k,name in [('StockN','stock'),('OrderN','order'),('SavingN','saving')]:
                    self.assertAlmostEqual(float(row[k]),stock[name] if int(row['Age'])==1 else 0)

    def test_week_filters(self):
        param=self.book.find("./datasources/datasource[@name='Parameters']/column")
        self.assertEqual(int(param.get('value')),12)
        domain=param.find('range')
        self.assertEqual((int(domain.get('min')),int(domain.get('max'))),(1,12))
        for n in range(1,13):
            rows=[r for r in self.rows if int(r['Age'])<=n]
            self.assertEqual(len(rows),12*n)
            data=self.db.execute("SELECT sum(actual),sum(forecast),sum(error) FROM (SELECT * FROM demand ORDER BY week DESC LIMIT ?)",(12*n,)).fetchone()
            for k,v in zip(('UnitsN','ForecastN','ErrorN'),data):
                self.assertAlmostEqual(sum(float(r[k]) for r in rows),v)
            self.assertEqual(sum(int(r['OrderN']) for r in rows),428)

    def test_power_bi(self):
        project=obj(PBI/'Relay.pbip')
        self.assertEqual((PBI/project['artifacts'][0]['report']['path']).resolve(),REPORT.resolve())
        model_path=obj(REPORT/'definition.pbir')['datasetReference']['byPath']['path']
        self.assertEqual((REPORT/model_path).resolve(),SEMANTIC.resolve())
        self.assertEqual(obj(SEMANTIC/'definition.pbism')['version'],'1.0')
        folder=REPORT/'definition'
        doc=obj(folder/'report.json')
        for package in doc['resourcePackages']:
            for item in package['items']:
                self.assertTrue((REPORT/'StaticResources'/package['name']/item['path']).is_file())
        fields={t:{'Measure':{x['name'] for x in info.get('measures',[])},
                   'Column':{x['name'] for x in info['columns']}} for t,info in self.tables.items()}
        for tab in self.tables.values():
            for m in tab.get('measures',[]):
                for entity,key in re.findall(r'(\w*)\[([^\]]+)\]',m['expression']):
                    self.assertIn(key,fields[entity or 'Operations']['Column' if entity else 'Measure'])
        order=obj(folder/'pages/pages.json')
        self.assertEqual(len(order['pageOrder']),2)
        self.assertIn(order['activePageName'],order['pageOrder'])
        for key in order['pageOrder']:
            pg=folder/'pages'/key
            page=obj(pg/'page.json')
            self.assertEqual(page['name'],key)
            positions=[]
            visuals=set()
            for file in pg.glob('visuals/*/visual.json'):
                v=obj(file)
                self.assertEqual(v['name'],file.parent.name)
                visuals.add(v['name'])
                positions.append(tuple(v['position'][s] for s in ['x','y','width','height']))
                for role in v['visual'].get('query',{}).get('queryState',{}).values():
                    for entry in role['projections']:
                        kind,f=next(iter(entry['field'].items()))
                        tab=f['Expression']['SourceRef']['Entity']
                        self.assertIn(f['Property'],fields[tab][kind])
            self.assertGreaterEqual(len(visuals),6)
            for link in page.get('visualInteractions',[]):
                self.assertTrue({link['source'],link['target']}<=visuals)
            rectangles(positions,page['width'],page['height'])

    def test_tableau(self):
        book=self.book
        ds=book.find("./datasources/datasource[@caption='Olist operations']")
        definitions={c.get('name') for c in ds.findall('column')}
        sheets={s.get('name') for s in book.findall('./worksheets/worksheet')}
        self.assertEqual(len(sheets),14)
        for sheet in book.findall('./worksheets/worksheet'):
            deps=sheet.find(".//datasource-dependencies[@datasource='"+ds.get('name')+"']")
            cols={c.get('name') for c in deps.findall('column')}
            self.assertTrue(cols<=definitions)
            for calc in deps.findall('column/calculation'):
                used=set(re.findall(r'\[[^\]]+\]',calc.get('formula')))
                self.assertFalse(used-cols-{'[Parameters]','[Parameter 1]'})
            attrs=set()
            for c in deps.findall('column-instance'):
                self.assertIn(c.get('column'),cols)
                attrs.add('['+ds.get('name')+'].'+c.get('name'))
            for channel in sheet.findall('.//encodings/*'):
                self.assertIn(channel.get('column'),attrs)
            for address in ('table/rows','table/cols'):
                for ref in re.findall(r'\[[^\]]+\]\.\[[^\]]+\]',sheet.findtext(address)):
                    self.assertIn(ref,attrs)
        dashboards=book.findall('./dashboards/dashboard')
        self.assertEqual(len(dashboards),2)
        for dash in dashboards:
            zones=dash.findall('./zones/zone/zone')
            rectangles([tuple(int(z.get(k)) for k in 'xywh') for z in zones],100000,100000)
            self.assertTrue({z.get('name') for z in zones if z.get('name')}<=sheets)


if __name__=='__main__':
    unittest.main(verbosity=2)
