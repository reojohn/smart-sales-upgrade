"""Offline assistant tests. No network, real credentials, or actual records."""
import os, sys, tempfile, json, unittest
from pathlib import Path
from unittest.mock import patch, Mock
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from backend import assistant, ledger
from backend.storage import JsonStore, FILES, InputError
from backend.services import BusinessService

class AssistantTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        root=Path(self.tmp.name)
        for name,rows in zip(FILES,[[{"month":"January","sales":100},{"month":"February","sales":200}],[{"product":"Test","last_sales":50,"stock":3}],[],{}]):
            (root/name).write_text(json.dumps(rows))
        self.store=JsonStore(root)
        self.service=BusinessService(self.store)
        self.uid=self.store.read(FILES[1])[0]["id"]
        env=patch.dict(os.environ,{"SMARTSALES_AI_PROVIDER":"mistral","MISTRAL_API_KEY":"","SMARTSALES_AI_EXTERNAL":"0","SMARTSALES_LOCAL_DEV":"1"})
        env.start();self.addCleanup(env.stop)
    def reply(self,question,**kw):
        return assistant.respond({"message":question,**kw},self.store.snapshot(),post=Mock(side_effect=AssertionError("Unexpected network call")))
    def test_sales_no_legacy_double_count(self):
        r=self.reply("Summarize my sales")
        self.assertEqual(r["mode"],"verified");self.assertIn("₱0.00",r["reply"]);self.assertIn("Unknown",r["reply"])
    def test_low_stock(self):
        self.assertIn("Test: 3 units",self.reply("Which products are low on stock?")["reply"])
    def test_forecast_provisional(self):
        r=self.reply("Explain my revenue forecast")
        self.assertIn("₱200.00",r["reply"]);self.assertIn("preliminary estimate",r["reply"])
    def test_no_demand_invented(self):
        r=self.reply("Which products should I restock?")
        self.assertIn("1 products have insufficient",r["reply"])
    def test_ranked_restock_natural_question(self):
        r=self.reply("what are the top 3 products that needs restocking?")
        self.assertEqual(r["mode"],"verified")
        self.assertIn("top 3 cannot be established",r["reply"])
        self.assertIn("Test: 3 units",r["reply"])
    def test_ranked_restock_respects_limit(self):
        from unittest.mock import patch
        products=[{"id":str(i),"product":f"P{i}","stock":0,"low_stock_threshold":0} for i in range(5)]
        predictions=[{"id":str(i),"forecast":i+1,"forecast_period":ledger.today()[:7],"forecast_status":"provisional"} for i in range(5)]
        with patch.object(assistant,"product_forecasts",return_value=predictions), patch.object(ledger,"product_inputs",return_value=[]):
            r=assistant.local_answer("what are the top 3 products that needs restocking?",{},{"products":products},[],[])
        self.assertIn("P4: stock",r["reply"])
        self.assertIn("P2: stock",r["reply"])
        self.assertNotIn("P1: stock",r["reply"])
        self.assertIn("Showing 3 largest",r["reply"])
    def test_actual_sales_profit(self):
        self.service.update_details({"id":self.uid,"sku":"TEST","category":"Food","unit_cost":"2.10","unit_price":"4.25","low_stock_threshold":5})
        self.service.sell({"product":"Test","sold_quantity":2,"unit_price":"4.25"})
        old=self.store.snapshot()
        r=self.reply("Show my gross profit")
        self.assertIn("₱8.50",r["reply"]);self.assertIn("₱4.30",r["reply"])
        self.assertIn("Test: 2 units",self.reply("Show my top selling products")["reply"])
        self.assertEqual(old,self.store.snapshot())
    def test_unknown_cost(self):
        self.service.sell({"product":"Test","sold_quantity":1,"unit_price":"4.25"})
        r=self.reply("Summarize my sales")
        self.assertIn("Known-cost gross profit: Unknown",r["reply"])
        self.assertIn("Transactions with unknown cost: 1",r["reply"])
    def test_external_requires_consent_and_configuration(self):
        self.assertEqual(self.reply("Tell me something")["mode"],"local_only")
        with patch.dict(os.environ,{"SMARTSALES_AI_EXTERNAL":"1","SMARTSALES_AI_PROVIDER":"mistral","MISTRAL_API_KEY":"test-only"}):
            self.assertEqual(self.reply("Tell me something")["mode"],"local_only")
    def test_payload_validation(self):
        for body in (None,{},{"message":"a"*4001},{"message":"ok","history":[{"role":"system","content":"bad"}]},{"message":"ok","allow_external":"true"},{"message":"ok","history":[{"role":"user","content":"x"}]*9}):
            with self.assertRaises(InputError):assistant.parse_body(body)
    def test_provider_payload_and_context(self):
        mock=Mock();mock.return_value.json.return_value={"choices":[{"message":{"content":"Consider collecting more history."}}]}
        with patch.dict(os.environ,{"SMARTSALES_AI_EXTERNAL":"1","SMARTSALES_AI_PROVIDER":"mistral","MISTRAL_API_KEY":"test-only"}),patch.object(assistant,"budget",assistant.Budget()):
            r=assistant.respond({"message":"Explain why","history":[{"role":"user","content":"Earlier question"},{"role":"assistant","content":"Earlier answer"}],"allow_external":True},self.store.snapshot(),post=mock)
        self.assertEqual(r["mode"],"ai")
        args,kw=mock.call_args
        self.assertEqual(args[0],"https://api.mistral.ai/v1/chat/completions")
        self.assertEqual(kw["json"]["messages"][1]["content"],"Earlier question")
        self.assertIn("Current workspace facts",kw["json"]["messages"][-1]["content"])
        self.assertNotIn("test-only",json.dumps(kw["json"]))
        self.assertFalse(kw["allow_redirects"])
    def test_provider_failure(self):
        import requests
        with patch.dict(os.environ,{"SMARTSALES_AI_EXTERNAL":"1","SMARTSALES_AI_PROVIDER":"mistral","MISTRAL_API_KEY":"test-only"}),patch.object(assistant,"budget",assistant.Budget()):
            r=assistant.respond({"message":"Why?","allow_external":True},self.store.snapshot(),post=Mock(side_effect=requests.Timeout()))
        self.assertEqual(r["mode"],"unavailable")
    def test_budget(self):
        b=assistant.Budget(2,60)
        self.assertTrue(b.take());self.assertTrue(b.take());self.assertFalse(b.take())
    def test_status_no_key_value(self):
        with patch.dict(os.environ,{"SMARTSALES_AI_PROVIDER":"mistral","MISTRAL_API_KEY":"test-only"}):
            self.assertTrue(assistant.status()["configured"]);self.assertNotIn("test-only",json.dumps(assistant.status()))
    def test_specific_questions_not_misrepresented(self):
        self.assertEqual(self.reply("What was revenue last month?")["mode"],"local_only")

if __name__=="__main__":unittest.main(verbosity=2)
