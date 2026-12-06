"""Run in local Flask venv: phase8_api_test.py demo|owner. No real data."""
import os,sys,tempfile,unittest,json,base64
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
mode=sys.argv.pop(1) if len(sys.argv)>1 else "demo"
if mode not in ("demo","owner"):raise SystemExit("Use demo or owner")
tmp=tempfile.TemporaryDirectory()
os.environ.update(SMARTSALES_MODE=mode,SMARTSALES_LOCAL_DEV="0",SMARTSALES_DATA_DIR=tmp.name,
    SMARTSALES_OWNER_USER="test",SMARTSALES_OWNER_PASSWORD="test-only-long-password",
    MISTRAL_API_KEY="",SMARTSALES_CORS_ORIGINS="")
for name,v in {"sales_data.json":[],"product_data.json":[],"product_sales.json":[],"data.json":{}}.items():
    (Path(tmp.name)/name).write_text(json.dumps(v))
from backend.app import app,store
class Tests(unittest.TestCase):
    def test_mode(self):
        c=app.test_client()
        if mode=="owner":
            self.assertEqual(c.get("/api/health").status_code,401)
            self.assertEqual(c.get("/").status_code,401)
            auth={"Authorization":"Basic "+base64.b64encode(b"test:test-only-long-password").decode()}
            self.assertEqual(c.get("/api/workspace",headers=auth).get_json()["mode"],"owner")
            self.assertEqual(c.get("/api/analytics",headers=auth).status_code,200)
            self.assertEqual(c.post("/api/add-sale",json={},headers={**auth,"Origin":"https://untrusted.invalid"}).status_code,403)
        else:
            self.assertNotEqual(store.directory,Path(tmp.name))
            before=store.snapshot()
            self.assertTrue(c.get("/api/workspace").get_json()["synthetic"])
            self.assertEqual(c.get("/api/analytics").get_json()["transaction_count"],576)
            self.assertTrue(c.get("/api/analytics").get_json()["synthetic"])
            self.assertEqual(c.post("/api/add-sale",json={"month":"2020-01","sales":1}).status_code,403)
            self.assertFalse(c.get("/api/assistant/status").get_json()["external_enabled"])
            r=c.post("/api/mistral",json={"message":"Summarize my sales","allow_external":True})
            self.assertEqual(r.status_code,200);self.assertIn("Synthetic demo data",r.get_json()["reply"])
            r=c.post("/api/mistral",json={"message":"what are the products that is low stocks?","allow_external":True})
            self.assertEqual(r.status_code,200)
            payload=r.get_json()
            self.assertEqual(payload["mode"],"verified")
            self.assertIn("Soap: 4 units",payload["reply"])
            self.assertIn("Rice: 8 units",payload["reply"])
            self.assertIn("**\n\n## Inventory watchlist",payload["reply"])
            self.assertNotIn(r"\n",payload["reply"])
            self.assertEqual(store.snapshot(),before)
if __name__=="__main__":
    unittest.main(verbosity=2)
