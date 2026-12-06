"""Phase 4 business ledger tests; isolated temporary data only."""
import json, tempfile, unittest, sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from backend.storage import JsonStore, FILES, InputError, ConflictError, StorageError
from backend.services import BusinessService
from backend import ledger

class Phase4Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.seed=[ [{"month":"January","sales":100}], [{"product":"Test","last_sales":50,"stock":20}], [], {} ]
        for name,rows in zip(FILES,self.seed): (self.root/name).write_text(json.dumps(rows))
        self.store=JsonStore(self.root); self.service=BusinessService(self.store)
        self.uid=self.store.read(FILES[1])[0]["id"]
    def data(self): return self.store.snapshot()["data"]
    def details(self,**kwargs):
        return self.service.update_details({"id":self.uid,"sku":"TEST-1","category":"Food","unit_cost":"2.10","unit_price":"4.25","low_stock_threshold":5,**kwargs})
    def sell(self,**kwargs):
        return self.service.sell({"product":"Test","sold_quantity":2,"unit_price":"4.25",**kwargs})
    def test_legacy_state_no_fake_transactions(self):
        self.assertEqual(ledger.summary(self.data())["transactions"],[])
        self.assertEqual(self.data()[FILES[1]][0]["last_sales"],50)
        self.assertEqual(self.store.snapshot()["schema_version"],1)
    def test_atomic_sale_with_cost(self):
        self.details();self.sell()
        d=self.data(); t=d[ledger.TX][0];m=d[ledger.MOV][0]
        self.assertEqual((t["revenue_cents"],t["profit_cents"],t["quantity"]),(850,430,2))
        self.assertEqual((m["before"],m["after"],m["transaction_id"]),(20,18,t["id"]))
        self.assertEqual(d[FILES[1]][0]["last_sales"],58.5)
        self.assertEqual(JsonStore(self.root).snapshot()["data"],d)
    def test_unknown_cost_not_zero(self):
        self.sell(); self.assertIsNone(ledger.summary(self.data())["profit_cents"])
        self.details();self.sell()
        s=ledger.summary(self.data());self.assertEqual(s["unknown_cost_transactions"],1)
        self.assertEqual((s["revenue_cents"],s["known_cost_revenue_cents"],s["profit_cents"]),(1700,850,430))
    def test_backdated_cost_not_assumed(self):
        self.details();self.sell(date="2024-01-01")
        self.assertIsNone(self.data()[ledger.TX][0]["profit_cents"])
        self.sell(date="2024-01-02",unit_cost="5")
        self.assertEqual(self.data()[ledger.TX][1]["profit_cents"],-150)
    def test_price_validation_rollback(self):
        old=self.store.snapshot()
        for kwargs in ({"unit_price":"1.001"},{"unit_price":0},{"unit_cost":-1},{"date":"9999-01-01"},{"sold_quantity":21}):
            with self.assertRaises(InputError):self.sell(**kwargs)
        self.assertEqual(self.store.snapshot(),old)
    def test_sku_uniqueness(self):
        self.details()
        new,_=self.service.upsert_product({"product":"Other","stock":0,"last_sales":0})
        with self.assertRaises(InputError):self.details(id=new["id"],sku="test-1")
    def test_stock_history_and_delete(self):
        self.service.restock("Test",3);self.sell();self.service.delete_product({"product":"Test"})
        d=self.data();self.assertEqual([m["kind"] for m in d[ledger.MOV]],["restock","sale","archive"])
        self.assertEqual(len(d[ledger.TX]),1);self.assertEqual(d[FILES[1]],[])
    def test_forecast_inputs_no_double_count(self):
        self.sell(date="2024-01-01");self.sell(date="2024-02-01")
        self.service.add_sale({"month":"2024-01","sales":100})
        rows,derived,note=ledger.forecast_inputs(self.data(),current="2024-03")
        self.assertEqual([(r["month"],r["sales"]) for r in rows],[("2024-01",100),("2024-02",8.5)])
        self.assertEqual(len(derived),1);self.assertIn("undated",note);self.assertIn("override",note)
    def test_current_month_excluded(self):
        self.sell()
        rows,derived,_=ledger.forecast_inputs(self.data())
        self.assertEqual(derived,[]);self.assertEqual(rows,self.data()[FILES[0]])
        self.assertEqual(ledger.product_inputs(self.data())[0]["demand_history"],[])
    def test_demand_aggregation_and_override(self):
        self.sell(date="2024-01-01");self.sell(date="2024-02-01")
        self.service.save_demand({"id":self.uid,"month":"2024-01","units":7})
        p=ledger.product_inputs(self.data(),current="2024-03")[0]
        self.assertEqual([(r["month"],r["units"]) for r in p["demand_history"]],[("2024-01",7),("2024-02",2)])
        self.assertEqual(p["manual_demand_history"],[{"month":"2024-01","units":7}])
    def test_stale_edit(self):
        rev=self.store.snapshot()["revision"];self.sell()
        with self.assertRaises(ConflictError):self.service.replace_sales({"data":[],"revision":rev})
        self.assertEqual(len(self.data()[FILES[0]]),1)
    def test_csv_atomic_import(self):
        self.assertEqual(self.service.import_monthly({"csv":"month,sales\n2024-01,100\n2024-02,200"}),2)
        old=self.store.snapshot()
        for csv in ["month,sales\n2024-03,100\n2024-01,200","month,sales\n2024-03,10\n2024-04,-1","month,sales\n2024-03,10\n2024-03,20","month,sales\n2024-03"]:
            with self.assertRaises(InputError):self.service.import_monthly({"csv":csv})
        self.assertEqual(self.store.snapshot(),old)
    def test_filtered_summary(self):
        self.sell(date="2024-01-01");self.sell(date="2024-02-01")
        s=ledger.summary(self.data(),"2024-02-01","2024-02-01")
        self.assertEqual((s["revenue_cents"],s["units"],len(s["movements"])),(850,2,1))
    def test_ledger_corruption_rejected(self):
        self.sell()
        def corrupt(data):data[ledger.TX][0]["revenue_cents"]=1
        old=self.store.snapshot()
        with self.assertRaises(StorageError):self.store.update(corrupt)
        self.assertEqual(self.store.snapshot(),old)
    def test_blank_stock_preserves_existing_and_defaults_new(self):
        old,_=self.service.upsert_product({"product":"Test","last_sales":50,"stock":None})
        self.assertEqual(old["stock"],20)
        new,_=self.service.upsert_product({"product":"New","last_sales":0,"stock":None})
        self.assertEqual(new["stock"],0)
    def test_duplicate_month_alias(self):
        with self.assertRaises(InputError):self.service.add_sale({"month":"Jan","sales":10})

if __name__=="__main__":unittest.main(verbosity=2)
