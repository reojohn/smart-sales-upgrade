"""Run separately in local Flask virtual environment; never uses live data."""
import os,sys,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
class API(unittest.TestCase):
    def test_reports(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{"SMARTSALES_DATA_DIR":tmp,"SMARTSALES_LOCAL_DEV":"1","MISTRAL_API_KEY":""}):
            for n,v in {"sales_data.json":[],"product_data.json":[{"product":"Test","stock":4,"last_sales":0}],"product_sales.json":[],"data.json":{}}.items():
                (Path(tmp)/n).write_text(json.dumps(v))
            from backend.app import app,store
            c=app.test_client();before=store.snapshot()
            for scope in ("business","forecast","product"):
                r=c.get("/api/analytics?scope="+scope);self.assertEqual(r.status_code,200);self.assertEqual(r.get_json()["scope"],scope);self.assertEqual(r.get_json()["reporting_version"],"7.1")
            self.assertEqual(c.get("/api/analytics?start=bad").status_code,400)
            self.assertEqual(c.get("/api/analytics?horizon=2").status_code,400)
            self.assertEqual(c.get("/api/analytics?scope=bad").status_code,400)
            self.assertEqual(c.get("/api/assistant/status").get_json()["assistant_version"],"6.1")
            self.assertEqual(c.get("/reports").status_code,302)
            self.assertEqual(before,store.snapshot())
if __name__=="__main__":unittest.main(verbosity=2)
