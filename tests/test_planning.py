from contextlib import closing
from itertools import product
import sqlite3
from unittest import TestCase

from src.dataset import DATA, load
from src.planning import forecast_history, performance, rank
from src.stock import allocate, costs, plan, scenarios


class Planner(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study=load()
        cls.items=cls.study["plans"]

    def test_all_delivery_scores(self):
        with closing(sqlite3.connect((DATA/"relay.sqlite").as_uri()+"?mode=ro",uri=True)) as db:
            db.row_factory=sqlite3.Row
            count=0
            for order in db.execute("SELECT * FROM orders"):
                score, band=rank(self.study,order)
                self.assertAlmostEqual(order["risk"],score,places=10)
                self.assertEqual(order["flag"],int(band["band"]==1))
                count+=1
        self.assertEqual(count,17671)

    def test_exhaustive_inventory(self):
        count=0
        for item,weeks,shock,ratio,(margin,carry) in product(
                self.items, range(1,5), [-40,0,80], [0,1,2], [(1,30),(25,5),(80,1)]):
            initial=ratio*item["stock"]
            result=plan(item,initial,shock,weeks,margin,carry)
            demand=scenarios(item,weeks,shock)
            self.assertEqual(len(demand),25-weeks)
            self.assertGreaterEqual(result["stockout"],result["residual"])
            best=min(sum(max(0,d-v)*margin + max(0,v-d)*carry for d in demand)
                     for v in range(initial,max(initial,max(demand))+1))
            self.assertAlmostEqual(best*item["price"]/(100*len(demand)),result["after"],places=6)
            count+=1
        self.assertEqual(count,1296)

    def test_shared_capacity_against_all_splits(self):
        a,b=self.items[:2]
        for cap in range(0,101):
            allocation=allocate([a,b],cap)
            best=min(costs(scenarios(a),a["stock"]+k,a["price"],25,5)[2]
                     +costs(scenarios(b),b["stock"]+cap-k,b["price"],25,5)[2]
                     for k in range(cap+1))
            no_limit=sum(x["after"] for x in allocate([a,b]))
            if sum(row["requested"] for row in allocation) <= cap:
                best=no_limit
            self.assertAlmostEqual(sum(x["after"] for x in allocation),best)
            self.assertLessEqual(sum(x["order"] for x in allocation),cap)

    def test_portfolio(self):
        rows=allocate(self.items)
        self.assertEqual(sum(r["order"] for r in rows),428)
        self.assertEqual(sum(r["order"] for r in allocate(self.items,200)),200)
        self.assertEqual(plan(self.items[3],weeks=2)["order"],251)
        weekly,error,naive=forecast_history(self.study)
        self.assertEqual(weekly.actual.sum(),14301)
        self.assertAlmostEqual(error,next(x["test"] for x in self.study["models"] if x["selected"]))
        self.assertLess(error,naive)
        self.assertEqual(forecast_history(self.study,weeks=4)[0].actual.sum(),5336)
        self.assertEqual(len(performance("merchants",10)),395)
        self.assertEqual(performance("lanes",1).orders.sum(),17671)

    def test_boundaries(self):
        for fields in [dict(stock=-1),dict(weeks=0),dict(margin=0),dict(weeks=1.5),dict(shock=81)]:
            with self.assertRaises(ValueError):
                plan(self.items[0],**fields)
        with self.assertRaises(ValueError):
            allocate(self.items,-1)
        with self.assertRaises(ValueError):
            rank(self.study,{"origin":"XY","dest":"RJ"})
