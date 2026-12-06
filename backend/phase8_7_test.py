"""Forecast planning regression tests: no live API calls or real data."""
import copy
import json
import os
import sys
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import Mock, patch
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from backend import planning, assistant, demo, ledger, access

class PlanningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snapshot=demo.sample_state(as_of=date(2026,12,5))
    def setUp(self):
        planning._cache.clear()
        env=patch.dict(os.environ,{"SMARTSALES_MODE":"local-demo","SMARTSALES_AI_EXTERNAL":"1","SMARTSALES_AI_PROVIDER":"groq","GROQ_API_KEY":"mock"})
        env.start();self.addCleanup(env.stop)
        b=patch.object(assistant,"budget",assistant.Budget());b.start();self.addCleanup(b.stop)
        self.post=Mock()
        self.post.return_value.json.return_value={"choices":[{"message":{"content":"- Review supplier delivery schedules.\n- Monitor recorded revenue before adjusting purchases."},"finish_reason":"stop"}]}
    def generate(self,horizon=1,**kw):
        return planning.generate(self.snapshot,horizon,current="2026-12",post=self.post,**kw)
    def test_demo_forecast_and_stock(self):
        ctx=planning.context(self.snapshot,1,current="2026-12")
        self.assertEqual(ctx["last_observed"],{"period":"2026-11","revenue_php":15009.0})
        self.assertEqual(ctx["projections"][0]["period"],"2026-12")
        self.assertEqual(ctx["next_change_percent"],planning._pct(ctx["projections"][0]["revenue_php"],15009))
        self.assertEqual(ctx["low_stock_count"],2)
        self.assertEqual([r["product"] for r in ctx["low_stock"]],["Soap","Rice"])
        self.assertNotIn("_cents",json.dumps(ctx))
    def test_horizons(self):
        for h in (1,3,6):
            self.assertEqual(len(planning.context(self.snapshot,h,current="2026-12")["projections"]),h)
    def test_opt_in_and_public_mode(self):
        for opts in ({},{"allow_external":True,"public":True}):
            self.assertEqual(self.generate(**opts)["source"],"local")
        self.post.assert_not_called()
        self.assertEqual(access.permission("demo","POST","/api/forecast-planning",None,"http://localhost",[],"127.0.0.1",True)[0],403)
    def test_success_and_cache(self):
        first=self.generate(allow_external=True)
        self.assertEqual(first["source"],"ai");self.assertFalse(first["cached"])
        self.assertEqual(first["actions"][0],"Review supplier delivery schedules.")
        self.assertTrue(self.generate(allow_external=True)["cached"])
        self.post.assert_called_once()
        self.assertEqual(self.post.call_args.kwargs["json"]["model"],"openai/gpt-oss-120b")
        self.assertFalse(self.post.call_args.kwargs["json"]["include_reasoning"])
        self.assertNotIn("mock",json.dumps(self.post.call_args.kwargs["json"]))
        self.assertEqual(first["projections"],planning.context(self.snapshot,1,current="2026-12")["projections"])
    def test_refresh_and_horizon_cache(self):
        self.generate(allow_external=True)
        self.generate(allow_external=True,refresh=True)
        self.generate(3,allow_external=True)
        self.assertEqual(self.post.call_count,3)
    def test_revision_invalidation(self):
        self.generate(allow_external=True)
        changed=copy.deepcopy(self.snapshot);changed["revision"]+=1
        planning.generate(changed,1,current="2026-12",post=self.post,allow_external=True)
        self.assertEqual(self.post.call_count,2)
    def test_bad_advice_filtered(self):
        self.post.return_value.json.return_value={"choices":[{"message":{"content":"- Revenue is PHP 900000.\n- Review overstocked products.\n- Order exactly 500 units.\n- Check supplier delivery times."}}]}
        out=self.generate(allow_external=True)
        self.assertEqual(out["actions"],["Check supplier delivery times."])
        self.assertEqual(out["source"],"ai")
    def test_invalid_completion_uses_local(self):
        self.post.return_value.json.return_value={"choices":[{"message":{"content":"- Review overstocked products.\n- Order 500 units."}}]}
        out=self.generate(allow_external=True)
        self.assertEqual(out["source"],"local");self.assertTrue(out["notice"])
        self.assertFalse(planning._cache)
    def test_provider_failure_and_no_cache(self):
        self.post.side_effect=ValueError("provider error")
        out=self.generate(allow_external=True)
        self.assertEqual(out["source"],"local");self.assertTrue(out["notice"])
        self.assertFalse(planning._cache)
    def test_no_history_and_zero_baseline(self):
        self.assertIsNone(planning._pct(100,0))
        state=copy.deepcopy(self.snapshot)
        state["data"][ledger.SALES]=[];state["data"][ledger.TX]=[]
        out=planning.generate(state,1,current="2026-12",allow_external=True,post=self.post)
        self.assertEqual(out["source"],"local");self.assertFalse(out["projections"])
        self.post.assert_not_called()
    def test_older_or_undated_history(self):
        result={"history":{"months":["2025-01"],"sales":[100]},"forecasts":[{"period":"2025-02","value":100}],"status":"provisional","date_basis":"dated","missing_periods":1}
        out=planning.local_guidance(planning.context(self.snapshot,1,result,current="2026-12"))
        self.assertIn("not for the current calendar month",out["outlook"])
        self.assertIn("Missing historical months",out["outlook"])
        result["date_basis"]="legacy_single_cycle_assumption"
        self.assertIn("years",planning.local_guidance(planning.context(self.snapshot,1,result,current="2026-12"))["outlook"])
    def test_no_database_changes(self):
        before=copy.deepcopy(self.snapshot)
        self.generate(allow_external=True)
        self.assertEqual(before,self.snapshot)

if __name__=="__main__":unittest.main(verbosity=2)
