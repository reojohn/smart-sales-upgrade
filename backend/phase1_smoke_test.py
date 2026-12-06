"""Offline Flask smoke test. All writes go to a temporary copy; no AI calls."""
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

BASE = Path(__file__).resolve().parent


class PhaseOneSmokeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.env = patch.dict(os.environ, {
            "SMARTSALES_DATA_DIR": cls.tmp.name,
            "MISTRAL_API_KEY": "",
            "SMARTSALES_CORS_ORIGINS": "",
        })
        cls.env.start()
        for filename in ("sales_data.json", "product_data.json", "product_sales.json", "data.json"):
            shutil.copy2(BASE / filename, cls.tmp.name)
        import app as module
        cls.module = module
        cls.client = module.app.test_client()

    @classmethod
    def tearDownClass(cls):
        cls.env.stop()
        cls.tmp.cleanup()

    def test_health(self):
        self.assertEqual(self.client.get("/api/health").get_json()["status"], "ok")

    def test_read_routes(self):
        for route in ("/api/sales-data", "/api/products", "/api/products-dashboard", "/api/dashboard", "/api/product-sales"):
            with self.subTest(route=route):
                self.assertEqual(self.client.get(route).status_code, 200)

    def test_write_isolated(self):
        original = (BASE / "sales_data.json").read_bytes()
        response = self.client.post("/api/add-sale", json={"month": "Phase1Test", "sales": 123})
        self.assertEqual(response.status_code, 200)
        self.assertEqual((BASE / "sales_data.json").read_bytes(), original)
        rows = self.module.store.read("sales_data.json")
        self.assertEqual(rows[-1]["month"], "Phase1Test")
        self.assertEqual(rows[-1]["sales"], 123)
        self.assertTrue(rows[-1]["id"])

    def test_phase2_inventory_api(self):
        response = self.client.post("/add_product_sales", json={"product":"Phase2TestProduct","last_sales":0,"stock":5})
        self.assertEqual(response.status_code, 200)
        response = self.client.post("/api/sell_product", json={"product":"Phase2TestProduct","sold_quantity":2,"cost_per_unit":10})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["data"]["stock"], 3)
        self.assertEqual(response.get_json()["total_sale"], 20)
        response = self.client.post("/api/sell_product", json={"product":"Phase2TestProduct","sold_quantity":4,"cost_per_unit":10})
        self.assertEqual(response.status_code, 400)
        response = self.client.post("/api/restock", json={"productName":"Phase2TestProduct","quantity":2})
        self.assertEqual(response.status_code, 200)
        response = self.client.delete("/api/delete-product", json={"product":"Phase2TestProduct"})
        self.assertEqual(response.status_code, 200)

    def test_phase2_bad_input(self):
        for payload in ([], {"month":"January","sales":-1}, {"month":"January","sales":1.5}):
            self.assertEqual(self.client.post("/api/add-sale", json=payload).status_code, 400)

    def test_chat_without_key_never_calls_network(self):
        with patch.object(self.module.requests, "post") as post:
            response = self.client.post("/api/mistral", json={"message": "Hello"})
            self.assertEqual(response.status_code, 503)
            post.assert_not_called()


if __name__ == "__main__":
    unittest.main()
