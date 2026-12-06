"""Offline Phase 8 tests; no owner records or API calls."""
import sys, tempfile, unittest, json
from pathlib import Path
from datetime import date
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from backend import demo, access, ledger, analytics
from backend.storage import JsonStore, atomic_write, STATE, StorageError
from backend.services import BusinessService

class Phase8(unittest.TestCase):
    def test_synthetic_36_months(self):
        s=demo.sample_state(date(2026,12,5))
        self.assertTrue(s["synthetic"])
        self.assertEqual(s,demo.sample_state(date(2026,12,5)))
        data=s["data"]
        self.assertEqual(len(data[ledger.TX]),576)
        inputs,_,_=ledger.forecast_inputs(data,"2026-12")
        self.assertEqual(len(inputs),36)
        self.assertEqual(inputs[-1]["month"],"2026-11")
        self.assertEqual(sum(r["sales"] for r in inputs),sum(t["revenue_cents"] for t in data[ledger.TX])/100)
        self.assertTrue(all(len(r["demand_history"])==36 for r in ledger.product_inputs(data,"2026-12")))
    def test_stock_chain(self):
        data=demo.sample_state()["data"]
        for p in data[ledger.PRODUCTS]:
            moves=[m for m in data[ledger.MOV] if m["product_id"]==p["id"]]
            current=0
            for m in moves:
                self.assertEqual(current,m["before"]);current=m["after"]
            self.assertEqual(current,p["stock"])
        self.assertEqual(len({t["id"] for t in data[ledger.TX]}),576)
    def test_demo_isolation_and_persistence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); owner=root/"owner"; owner.mkdir()
            original=owner/"private.json";original.write_text("private")
            store=demo.prepare_demo(root/"demo")
            before=store.snapshot()
            store.update(lambda d:d[ledger.PRODUCTS][0].update(stock=21))
            self.assertEqual(demo.prepare_demo(root/"demo").snapshot()["data"][ledger.PRODUCTS][0]["stock"],21)
            self.assertEqual(original.read_text(),"private")
            self.assertNotEqual(before,store.snapshot())
    def test_non_demo_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); state=demo.sample_state();state.pop("synthetic")
            atomic_write(root/STATE,state)
            with self.assertRaises(StorageError):demo.prepare_demo(root)
            self.assertNotIn("synthetic",json.loads((root/STATE).read_text()))
    def test_demo_analytics(self):
        d=analytics.report_snapshot(demo.sample_state())
        self.assertEqual(d["transaction_count"],576)
        self.assertEqual(len(d["monthly"]),36)
        self.assertGreater(d["summary"]["profit_cents"],0)
        self.assertGreaterEqual(d["inventory"]["low_stock"],2)
    def test_public_readonly(self):
        def check(method,path,origin=None,json_body=True):
            return access.permission("demo",method,path,origin,"https://demo.example/",[],"8.8.8.8",json_body)
        for p in ("/api/sell_product","/api/delete-product","/add_sales","/add_product_sales","/api/import-monthly"):
            self.assertEqual(check("POST",p)[0],403)
        self.assertIsNone(check("GET","/api/analytics"))
        self.assertIsNone(check("POST","/api/mistral"))
        self.assertEqual(check("POST","/api/mistral","https://evil.example")[0],403)
    def test_local_and_owner_origin(self):
        def check(mode,remote,origin,json_body=True):
            return access.permission(mode,"POST","/api/sell_product",origin,"https://owner.example/",[] ,remote,json_body)
        self.assertEqual(check("local","8.8.8.8",None)[0],403)
        self.assertIsNone(check("local","127.0.0.1","http://127.0.0.1:3000"))
        self.assertEqual(check("local","127.0.0.1","https://evil.example")[0],403)
        self.assertEqual(check("owner","8.8.8.8","https://evil.example")[0],403)
        self.assertEqual(check("owner","8.8.8.8","https://owner.example",False)[0],415)
    def test_auth(self):
        a=SimpleNamespace(type="basic",username="owner",password="secret")
        self.assertTrue(access.credentials_ok(a,"owner","secret"))
        self.assertFalse(access.credentials_ok(a,"owner","wrong"))
        self.assertFalse(access.credentials_ok(None,"owner","secret"))
    def test_limit(self):
        b=access.Window(2,60)
        self.assertTrue(b.take(0));self.assertTrue(b.take(1));self.assertFalse(b.take(2));self.assertTrue(b.take(60))
    def test_workspace_mode(self):
        self.assertTrue(access.workspace("demo")["read_only"])
        self.assertTrue(access.workspace("local-demo")["synthetic"])
        self.assertTrue(access.workspace("local-demo")["external_ai_allowed"])
        self.assertFalse(access.workspace("demo")["external_ai_allowed"])
        self.assertFalse(access.workspace("local-demo")["read_only"])
        self.assertFalse(access.workspace("local")["synthetic"])
        with patch.dict("os.environ",{"SMARTSALES_MODE":"local","SMARTSALES_LOCAL_DEV":"0"}):
            with self.assertRaises(RuntimeError):access.mode_from_env()
if __name__=="__main__":unittest.main(verbosity=2)
