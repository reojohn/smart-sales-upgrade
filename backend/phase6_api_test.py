"""Flask integration checks, run locally in the project virtual environment."""
import os,sys,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch,Mock
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
class Phase6Api(unittest.TestCase):
    def test_assistant(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{"SMARTSALES_DATA_DIR":tmp,"SMARTSALES_AI_PROVIDER":"mistral","MISTRAL_API_KEY":"","SMARTSALES_AI_EXTERNAL":"0","SMARTSALES_LOCAL_DEV":"1"}):
            for name,rows in {"sales_data.json":[],"product_data.json":[{"product":"Test","last_sales":0,"stock":2}],"product_sales.json":[],"data.json":{}}.items():
                (Path(tmp)/name).write_text(json.dumps(rows))
            from backend.app import app,store
            c=app.test_client();old=store.snapshot()
            self.assertEqual(c.get("/api/health").status_code,200)
            self.assertFalse(c.get("/api/assistant/status").get_json()["external_enabled"])
            self.assertEqual(c.get("/api/assistant/status").get_json()["assistant_version"],"8.4")
            r=c.post("/api/mistral",json={"message":"Which products are low on stock?"})
            self.assertEqual(r.status_code,200);self.assertEqual(r.get_json()["mode"],"verified")
            self.assertIn("Test: 2 units",r.get_json()["reply"])
            self.assertEqual(c.post("/api/mistral",json={"message":"what are the top 3 products that needs restocking?"}).get_json()["mode"],"verified")
            self.assertEqual(c.post("/api/mistral",json={"message":"other"}).get_json()["mode"],"local_only")
            self.assertEqual(c.post("/api/mistral",json={"message":""}).status_code,400)
            self.assertEqual(c.post("/api/mistral",data="x"*66000,content_type="application/json").status_code,413)
            self.assertEqual(c.post("/api/mistral",data="bad",content_type="application/json").status_code,400)
            self.assertEqual(old,store.snapshot())
if __name__=="__main__":unittest.main(verbosity=2)
