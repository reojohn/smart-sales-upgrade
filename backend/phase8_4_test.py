"""Grounding regressions using synthetic records only; provider calls mocked."""
import os,sys,json,unittest,copy
from datetime import date
from pathlib import Path
from unittest.mock import patch,Mock
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from backend import assistant,demo,ledger

class GroundingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Freeze the demo date to reproduce the December 2026 test dataset.
        with patch.object(ledger,"today",return_value="2026-12-05"):
            cls.snapshot=demo.sample_state(as_of=date(2026,12,5))
            cls.ctx=assistant.provider_context(cls.snapshot["data"],*assistant.facts(cls.snapshot["data"]))
        cls.facts=assistant.fact_catalog(cls.ctx)
    def setUp(self):
        env=patch.dict(os.environ,{"SMARTSALES_MODE":"local-demo","SMARTSALES_AI_EXTERNAL":"1","SMARTSALES_AI_PROVIDER":"groq","GROQ_API_KEY":"mock"})
        env.start();self.addCleanup(env.stop)
        b=patch.object(assistant,"budget",assistant.Budget());b.start();self.addCleanup(b.stop)
        c=patch.object(assistant,"provider_context",return_value=self.ctx);c.start();self.addCleanup(c.stop)
    def test_peso_units(self):
        self.assertEqual(self.ctx["revenue_php"],520846.0)
        self.assertEqual(self.ctx["known_cost_gross_profit_php"],162575.5)
        self.assertEqual(self.ctx["known_cost_margin_percent"],31.21)
        self.assertEqual(self.ctx["monthly"][-1]["revenue_php"],15009.0)
        self.assertEqual(self.ctx["categories"][0]["revenue_php"],177845.0)
        self.assertEqual(self.ctx["top_two_category_share_percent"],61.94)
        self.assertEqual(self.ctx["monthly"][-1]["revenue_change_percent"],8.9)
        self.assertNotIn("_cents",json.dumps(self.ctx))
    def test_facts_have_labels(self):
        self.assertIn("PHP 520,846.00",self.facts["F001"])
        self.assertTrue(any("2026-11" in x and "PHP 15,009.00" in x for x in self.facts.values()))
        self.assertTrue(any("Pantry" in x and "34.15%" in x for x in self.facts.values()))
        self.assertNotIn("SARIMA",json.dumps(self.facts))
    def test_verified_reference(self):
        answer=assistant.render_grounded("Review your store's sales.\n[[F001]]",self.facts)
        self.assertIn("Recorded transaction revenue, all dates: PHP 520,846.00",answer)
        self.assertNotIn("[[F001]]",answer)
    def test_reject_unsupported_values(self):
        for text in ("Revenue is PHP 1,500,000.", "Revenue is 1.5 million.", "Margin is 80%.", "SARIMA is best.", "[[F999]]", "Revenue [[F001]]"):
            with self.subTest(text=text),self.assertRaises(assistant.GroundingError):
                assistant.render_grounded(text,self.facts)
    def test_history_numbers_removed(self):
        data=self.snapshot["data"]
        messages,_=assistant._provider_inputs("Explain your recommendation",
            [{"role":"user","content":"Analyze sales"},{"role":"assistant","content":"Revenue PHP 1500000.\nMonitor inventory.\n## Verified figures\n- Fake: 900000"}],
            data,*assistant.facts(data))
        wire=json.dumps(messages)
        self.assertNotIn("1500000",wire);self.assertNotIn("900000",wire)
        self.assertIn("Monitor inventory.",wire)
    def test_stream_checks_before_display(self):
        post=Mock();post.return_value.iter_lines.return_value=iter([
            ("data: "+json.dumps({"choices":[{"delta":{"content":part}}]})).encode()
            for part in ["Monitor sales.\n[[F","001]]"]]+[b"data: [DONE]"])
        events=list(assistant.stream_response({"message":"Analyze my store","allow_external":True},self.snapshot,post=post))
        self.assertFalse(any(e["type"]=="delta" for e in events))
        self.assertEqual(events[-1]["result"]["mode"],"ai")
        self.assertIn("PHP 520,846.00",events[-1]["result"]["reply"])
        post.return_value.close.assert_called_once()
    def test_bad_stream_fallback(self):
        post=Mock();post.return_value.iter_lines.return_value=iter([
            b'data: {"choices":[{"delta":{"content":"Revenue is PHP 1500000."}}]}',
            b'data: [DONE]'])
        events=list(assistant.stream_response({"message":"Analyze my store overall performance","allow_external":True},self.snapshot,post=post))
        self.assertEqual(events[-1]["result"]["mode"],"verified")
        self.assertIn("520,846.00",events[-1]["result"]["reply"])
        self.assertNotIn("1500000",str(events))
    def test_no_data_mutation(self):
        before=copy.deepcopy(self.snapshot)
        post=Mock();post.return_value.json.return_value={"choices":[{"message":{"content":"Review sales.\n[[F001]]"}}]}
        answer=assistant.respond({"message":"Analyze my store","allow_external":True},self.snapshot,post=post)
        self.assertEqual(answer["mode"],"ai")
        self.assertEqual(before,self.snapshot)
if __name__=="__main__":unittest.main(verbosity=2)
