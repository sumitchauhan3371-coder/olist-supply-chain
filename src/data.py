from pathlib import Path
from urllib.request import urlopen
import json
import hashlib
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'outputs'
START = pd.Timestamp('2017-01-02')
TEST = pd.Timestamp('2018-06-04')
VALID = TEST - pd.Timedelta(weeks=12)
END = pd.Timestamp('2018-08-27')
BASE = 'https://raw.githubusercontent.com/tunguyenn99/ecommerce-data-modeling/63401c2739ae42dd9bbfa7e20227fe7b7de725a3/dataset/'

def read(folder):
    folder.mkdir(parents=True,exist_ok=True)
    frames={}
    for name,key in json.loads((ROOT/'data/sources.json').read_text()).items():
        path=folder/name
        data=path.read_bytes() if path.exists() else urlopen(BASE+name,timeout=120).read()
        if hashlib.sha256(data).hexdigest()!=key:
            raise ValueError(f'Wrong bytes for {name}. Verify the pinned source revision.')
        if not path.exists():
            path.write_bytes(data)
        frames[name.removeprefix('olist_').split('_dataset')[0]]=pd.read_csv(path)
    orders=frames['orders']
    orders['date']=pd.to_datetime(orders.order_purchase_timestamp).dt.normalize()
    orders['week']=orders.date-pd.to_timedelta(orders.date.dt.weekday,unit='d')
    orders=orders.merge(frames['customers'][['customer_id','customer_state']],on='customer_id',validate='many_to_one')
    products=frames['products'].merge(frames['product_category_name_translation.csv'],on='product_category_name',how='left',validate='many_to_one')
    products['category']=products.product_category_name_english.fillna('other').str.replace('_',' ').str.title().replace({
        'Bed Bath Table':'Bed & bath','Sports Leisure':'Sports & leisure','Furniture Decor':'Furniture & decor',
        'Health Beauty':'Health & beauty','Computers Accessories':'Computer accessories','Watches Gifts':'Watches & gifts',
        'Auto':'Automotive','Garden Tools':'Garden tools','Cool Stuff':'Cool stuff'})
    items=frames['order_items'].merge(products[['product_id','category','product_weight_g']],on='product_id',validate='many_to_one')
    items=items.merge(frames['sellers'][['seller_id','seller_state']],on='seller_id',validate='many_to_one')
    assert len(items)==112650 and len(orders)==99441 and orders.order_id.is_unique
    return items,orders

