"""Run with installed Flask on localhost. No external requests or real data."""
import os,sys,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))

class Phase4ApiTest(unittest.TestCase):
    def test_workflow(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{"SMARTSALES_DATA_DIR":tmp,"MISTRAL_API_KEY":""}):
            for name,rows in {"sales_data.json":[],"product_data.json":[{"product":"Test","last_sales":0,"stock":10}],"product_sales.json":[],"data.json":{}}.items():
                (Path(tmp)/name).write_text(json.dumps(rows))
            from backend.app import app
            client=app.test_client()
            p=client.get("/api/products").get_json()["data"][0]
            rev=client.get("/api/dashboard").get_json()["revision"]
            res=client.put("/api/product-details",json={"id":p["id"],"sku":"TEST","category":"General","unit_cost":"5.25","unit_price":"10.50","low_stock_threshold":4})
            self.assertEqual(res.status_code,200,res.get_json())
            res=client.post("/api/sell_product",json={"product":"Test","sold_quantity":2,"unit_price":"10.50","date":"2024-01-15","unit_cost":"5.25"})
            self.assertEqual(res.status_code,200,res.get_json())
            self.assertEqual(res.get_json()["data"]["stock"],8)
            self.assertEqual(client.post("/api/sell_product",json={"product":"Test","sold_quantity":9,"unit_price":10}).status_code,400)
            self.assertEqual(client.put("/api/update-sales",json={"data":[],"revision":rev}).status_code,409)
            result=client.get("/api/business?start=2024-01-01&end=2024-01-31").get_json()
            self.assertEqual((result["revenue_cents"],result["profit_cents"],result["units"]),(2100,1050,2))
            self.assertEqual(len(result["movements"]),1)
            self.assertEqual(client.get("/api/business?start=2024-02-01&end=2024-01-01").status_code,400)
            result=client.get("/api/dashboard").get_json()
            self.assertEqual(result["records"],[])
            self.assertEqual(result["transaction_months"][0]["sales"],21)
            self.assertEqual(client.post("/api/import-monthly",json={"csv":"month,sales\n2024-01,100"}).status_code,200)
            result=client.get("/api/dashboard").get_json()
            self.assertEqual(result["transaction_months"],[])
            self.assertEqual(result["forecast"]["history"]["sales"],[100.0])
            p=client.get("/api/products-dashboard").get_json()["predictions"][0]
            self.assertEqual(p["transaction_demand_history"][0]["units"],2)
            self.assertEqual(p["demand_history"],[])
            self.assertEqual(client.delete("/api/delete-product",json={"product":"Test"}).status_code,200)
            self.assertEqual(len(client.get("/api/business").get_json()["transactions"]),1)

if __name__=="__main__":unittest.main(verbosity=2)
