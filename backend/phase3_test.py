"""Offline forecasting and demand storage tests. No network or real data writes."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from backend.forecasting import forecast, predict, metrics, product_forecasts, _forecast
from backend.storage import JsonStore, InputError, FILES
from backend.services import BusinessService

def rows(n, fn=lambda i:100+10*i):
    return [{"month":f"{2020+i//12}-{i%12+1:02d}","sales":fn(i)} for i in range(n)]

class ForecastTests(unittest.TestCase):
    def test_no_data(self):
        self.assertIsNone(forecast([])["prediction"])
    def test_legacy_gap(self):
        result=forecast([{"month":m,"sales":v} for m,v in zip(["Jan","Feb","Mar","Apr","Jun","Jul","Aug"],[6000,9500,9000,6000,10000,5000,8000])])
        self.assertEqual(result["prediction"],8000)
        self.assertEqual(result["history"]["sales"][4],None)
        self.assertEqual(result["training_observations"],3)
        self.assertIsNone(result["metrics"])
        self.assertEqual(result["date_basis"],"legacy_single_cycle_assumption")
    def test_duplicate_and_mixed(self):
        for data in [[{"month":"Jan","sales":1},{"month":"january","sales":2}],
                     [{"month":"Jan","sales":1},{"month":"2024-02","sales":2}]]:
            self.assertEqual(forecast(data)["status"],"invalid_history")
    def test_order_and_rollover(self):
        result=forecast(list(reversed(rows(12))),3)
        self.assertEqual(result["next_period"],"2021-01")
        self.assertEqual(result["forecasts"][-1]["period"],"2021-03")
        self.assertEqual(result["history"]["sales"][0],100)
    def test_linear_decreasing_and_nonnegative(self):
        self.assertEqual(predict("Linear Regression",[30,20,10],3),[0,0,0])
    def test_zero_denominator(self):
        result=metrics([0,0],[0,1],[0,0])
        self.assertIsNone(result["wape"])
        self.assertIsNone(result["mase"])
    def test_model_comparison(self):
        result=forecast(rows(12))
        self.assertEqual(result["selected_model"],"Linear Regression")
        self.assertEqual(result["prediction"],220)
        self.assertEqual(result["metrics"]["mae"],0)
        self.assertEqual(result["evaluation_type"],"rolling_holdout")
        self.assertEqual(len({m["samples"] for m in result["models"]}),1)
    def test_holdout_is_not_selection(self):
        baseline=forecast(rows(12))
        shock=forecast(rows(12,lambda i:100+10*i if i<9 else 5000+i))
        self.assertEqual(baseline["models"],shock["models"])
        self.assertEqual(baseline["selected_model"],shock["selected_model"])
        self.assertNotEqual(baseline["metrics"],shock["metrics"])
    def test_cache(self):
        _forecast.cache_clear()
        forecast(rows(6));forecast(rows(6))
        self.assertEqual(_forecast.cache_info().hits,1)
    def test_invalid_horizon(self):
        with self.assertRaises(ValueError):forecast(rows(6),2)
    def test_no_product_history(self):
        p={"id":"x","product":"test","last_sales":12345,"stock":9}
        r=product_forecasts([p])[0]
        self.assertIsNone(r["forecast"])
        self.assertEqual(r["trend"],"Unavailable")
    def test_product_units_not_revenue(self):
        p={"id":"x","product":"test","last_sales":12345,"stock":9,
           "demand_history":[{"month":"2024-01","units":4},{"month":"2024-02","units":3}]}
        r=product_forecasts([p])[0]
        self.assertEqual(r["forecast"],3)
        self.assertEqual(r["trend"],"Stable")
        self.assertEqual(r["last_sales"],12345)
    def test_product_persistence_and_replacement(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)
            for name in FILES:
                (path/name).write_text(json.dumps({} if name=="data.json" else []))
            store=JsonStore(path); service=BusinessService(store)
            p,_=service.upsert_product({"product":"sample","last_sales":100,"stock":4})
            entry={"id":p["id"],"month":"2024-01","units":5}
            service.save_demand(entry)
            with self.assertRaises(InputError):service.save_demand(entry)
            service.save_demand({**entry,"units":0,"replace":True})
            service.sell({"product":"sample","sold_quantity":1,"cost_per_unit":20})
            r=JsonStore(path).read("product_data.json")[0]
            self.assertEqual(r["demand_history"],[{"month":"2024-01","units":0}])
            self.assertEqual(r["last_sales"],120)
            self.assertEqual(r["stock"],3)
    def test_model_fit_failure_is_unscored(self):
        original=predict
        def flaky(name,y,horizon):
            if name!="Naive":raise ValueError("unavailable")
            return original(name,y,horizon)
        _forecast.cache_clear()
        with patch("backend.forecasting.predict",side_effect=flaky):
            result=forecast(rows(8))
        self.assertEqual(result["selected_model"],"Naive")
        self.assertEqual([m["model"] for m in result["models"]],["Naive"])
        _forecast.cache_clear()
if __name__=="__main__":unittest.main(verbosity=2)
