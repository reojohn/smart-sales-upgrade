"""Local Flask test-client checks. Only temporary data; never calls Render or AI."""
import os, sys, tempfile, json, unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory()
        cls.env=patch.dict(os.environ,{"SMARTSALES_DATA_DIR":cls.temp.name,"MISTRAL_API_KEY":""})
        cls.env.start()
        root=Path(cls.temp.name)
        for name,data in {"sales_data.json":[{"month":f"2024-{i+1:02d}","sales":100+i*10} for i in range(12)],
                          "product_data.json":[{"product":"Test","stock":10,"last_sales":500}],
                          "product_sales.json":[],"data.json":{}}.items():
            (root/name).write_text(json.dumps(data))
        from backend.app import app
        cls.client=app.test_client()
    @classmethod
    def tearDownClass(cls):
        cls.env.stop();cls.temp.cleanup()
    def test_dashboard(self):
        for horizon in (1,3,6):
            res=self.client.get(f"/api/dashboard?horizon={horizon}")
            self.assertEqual(res.status_code,200)
            d=res.get_json()
            self.assertEqual(d["prediction"],220)
            self.assertEqual(len(d["forecast"]["forecasts"]),horizon)
            self.assertEqual(d["forecast"]["metrics"]["mae"],0)
            self.assertEqual(len(d["records"]),12)
        self.assertEqual(self.client.get("/api/dashboard?horizon=2").status_code,400)
    def test_product_demand(self):
        p=self.client.get("/api/products-dashboard").get_json()["predictions"][0]
        self.assertIsNone(p["forecast"])
        for month,units in (("2024-01",8),("2024-02",6)):
            res=self.client.put("/api/product-demand",json={"id":p["id"],"month":month,"units":units})
            self.assertEqual(res.status_code,200)
        self.assertEqual(self.client.put("/api/product-demand",json={"id":p["id"],"month":"2024-02","units":4}).status_code,400)
        p=self.client.get("/api/products-dashboard").get_json()["predictions"][0]
        self.assertEqual(p["forecast"],6)
        self.assertEqual(p["last_sales"],500)
if __name__=="__main__":unittest.main(verbosity=2)
