"""Phase 7 regression tests on disposable JSON state."""
import json, tempfile, unittest, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from backend.storage import JsonStore, FILES, InputError
from backend.services import BusinessService
from backend.analytics import report_snapshot
class Reports(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        root=Path(t.name)
        for f,v in zip(FILES,[[{"month":"January","sales":999}], [{"product":"Test","last_sales":10,"stock":20}],[],{}]):
            (root/f).write_text(json.dumps(v))
        self.store=JsonStore(root);self.service=BusinessService(self.store)
        self.uid=self.store.read(FILES[1])[0]["id"]
    def sell(self,date,cost=None):
        self.service.sell({"product":"Test","sold_quantity":2,"unit_price":"5.00","unit_cost":cost,"date":date})
    def report(self,**kw):return report_snapshot(self.store.snapshot(),**kw)
    def test_legacy_not_revenue(self):
        r=self.report();self.assertEqual(r["summary"]["revenue_cents"],0);self.assertEqual(r["monthly"],[])
    def test_mixed_costs(self):
        self.sell("2024-01-01","2");self.sell("2024-02-01")
        r=self.report();self.assertEqual(r["summary"]["revenue_cents"],2000);self.assertEqual(r["summary"]["profit_cents"],600)
        self.assertEqual(r["summary"]["margin_percent"],60);self.assertEqual(r["summary"]["unknown_cost_transactions"],1)
        self.assertIsNone(r["monthly"][1]["profit_cents"])
    def test_date_filter_inventory_unfiltered(self):
        self.sell("2024-01-01","2");self.sell("2024-02-01")
        r=self.report(start="2024-02-01",end="2024-02-01");self.assertEqual(r["transaction_count"],1);self.assertEqual(r["inventory"]["units"],16)
    def test_archived_rank(self):
        self.sell("2024-01-01");self.service.delete_product({"product":"Test"})
        self.assertTrue(self.report()["rankings"][0]["archived"])
    def test_category_and_stock_value(self):
        self.service.update_details({"id":self.uid,"sku":"TEST","category":"Food","unit_cost":"2","unit_price":"5","low_stock_threshold":19})
        self.sell("2024-01-01","2");r=self.report();self.assertEqual(r["categories"][0]["name"],"Food")
        self.assertEqual(r["inventory"]["known_cost_value_cents"],3600);self.assertEqual(r["inventory"]["low_stock"],1)
    def test_forecast_and_product_scopes(self):
        r=self.report(scope="forecast",horizon=3);self.assertEqual(r["forecast"]["prediction"],999);self.assertIsNone(r["forecast"]["metrics"]);self.assertEqual(len(r["forecast"]["forecasts"]),3)
        self.assertIsNone(self.report(scope="product")["product_forecasts"][0]["forecast"])
    def test_validation(self):
        for kw in ({"start":"2024-02-02","end":"2024-01-01"},{"start":"bad"},{"scope":"bad"},{"horizon":2}):
            with self.assertRaises(InputError):self.report(**kw)
    def test_comparisons_only_observed_periods(self):
        self.sell("2023-02-01");self.sell("2024-01-01");self.sell("2024-02-01")
        r=self.report()
        self.assertEqual(r["comparisons"][-1]["mom_percent"],0)
        self.assertEqual(r["comparisons"][-1]["yoy_percent"],0)
        self.assertIsNone(r["comparisons"][-2]["mom_percent"])
        self.assertEqual([a["year"] for a in r["annual"]],["2023","2024"])
    def test_read_only_revision(self):
        self.sell("2024-01-01");before=self.store.snapshot()
        self.assertEqual(self.report()["revision"],before["revision"]);self.report(scope="forecast");self.report(scope="product")
        self.assertEqual(before,self.store.snapshot())
    def test_missing_month_not_zero_and_negative_profit(self):
        self.sell("2024-01-01","8");self.sell("2024-03-01","1")
        r=self.report();self.assertEqual([m["month"] for m in r["monthly"]],["2024-01","2024-03"]);self.assertEqual(r["monthly"][0]["profit_cents"],-600)
if __name__=="__main__":unittest.main(verbosity=2)
