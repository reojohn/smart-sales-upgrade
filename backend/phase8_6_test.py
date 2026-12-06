"""Phase 8.6: compact grounded overview and safe recommendations, no network."""
import copy
import json
import unittest
from unittest.mock import Mock, patch
from backend import assistant, phase8_4_test as base

class OwnerOverviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base.GroundingTests.setUpClass()
        cls.snapshot=base.GroundingTests.snapshot
        cls.ctx=base.GroundingTests.ctx
        cls.facts=assistant.fact_catalog(cls.ctx)

    def setUp(self):
        base.GroundingTests.setUp(self)

    def overview(self, advice="- Prioritize reviewing replenishment for Rice and Soap.\n- Monitor monthly revenue before adjusting orders."):
        return assistant.render_owner_response(advice,self.facts,"Analyze my store's overall performance. What are its strengths and weaknesses?")

    def test_demo_recovery_and_peak(self):
        out=self.overview()
        for expected in ("PHP 520,846.00","PHP 162,575.50","31.21%","2026-11","PHP 15,009.00","8.90%","PHP 13,783.00","2026-04","PHP 17,564.00","61.94%"):
            self.assertIn(expected,out)
        self.assertIn("increased by 8.90%",out)
        self.assertNotIn("## Verified figures",out)
        self.assertLess(len(out),2500)

    def test_qualitative_hallucinations_not_displayed(self):
        out=self.overview("## Weaknesses\n- Several consecutive months show negative changes.\n- Bread is overstocked.\n- Revenue is PHP 1,500,000.\n- Focus on high-margin categories.\n- Review supplier delivery times.\n- Monitor sales before adjusting purchasing.")
        for bad in ("overstocked","consecutive months show","1,500,000","high-margin categories"):
            self.assertNotIn(bad,out)
        self.assertIn("Review supplier delivery times.",out)
        self.assertIn("Monitor sales before adjusting purchasing.",out)
        self.assertIn("increased by 8.90%",out)

    def test_stock_facts_not_order_quantities(self):
        out=self.overview()
        for expected in ("Soap: 4 units on hand","Rice: 8 units on hand","17.00 units","70.58 units","not order quantities","incoming orders"):
            self.assertIn(expected,out)

    def test_compact_overview_ignores_reference_dump(self):
        out=self.overview("\n".join("[["+k+"]]" for k in self.facts)+"\n- Review supplier terms.")
        self.assertIn("Review supplier terms.",out)
        self.assertNotIn("[[F",out)
        self.assertNotIn("2026-01",out)
        self.assertLess(len(out),2500)

    def test_missing_month_not_inferred(self):
        ctx=copy.deepcopy(self.ctx)
        ctx["monthly"]=[m for m in ctx["monthly"] if m["month"]!="2026-10"]
        meta,text=assistant.owner_trend(ctx)
        self.assertIsNone(meta["change"])
        self.assertIn("comparison is unavailable",text)
        self.assertNotIn("8.90%",text)

    def test_current_partial_month_ignored(self):
        ctx=copy.deepcopy(self.ctx)
        ctx["monthly"].append({"month":"2026-12","revenue_php":1,"revenue_change_percent":-99.9})
        meta,text=assistant.owner_trend(ctx)
        self.assertEqual(meta["latest"]["month"],"2026-11")
        self.assertNotIn("99.9",text)

    def test_stale_and_unknown_costs(self):
        ctx=copy.deepcopy(self.ctx)
        ctx["current_month"]="2027-02"
        ctx["unknown_cost_transactions"]=12
        ctx["known_cost_gross_profit_php"]=None
        ctx["known_cost_margin_percent"]=None
        out=assistant._render_overview(assistant.fact_catalog(ctx))
        self.assertIn("12 transactions have unknown costs",out)
        self.assertIn("gross margin: **Unknown**",out)
        self.assertIn("newer sales coverage is missing",out)
        self.assertNotIn("positive gross profit.",out)

    def test_empty_records(self):
        ctx={"current_month":"2026-12","monthly":[],"transaction_count":0,"catalog_count":0}
        out=assistant._render_overview(assistant.fact_catalog(ctx))
        self.assertIn("No dated sales transactions are recorded",out)
        self.assertIn("No completed dated sales months",out)
        self.assertNotIn("positive gross profit.",out)

    def test_reference_placement_and_limit(self):
        refs=list(self.facts)[:15]
        content="## Recorded sales\n"+"\n".join("[["+k+"]]" for k in refs)+"\n## Advice\n- Review stock regularly."
        out=assistant.render_owner_response(content,self.facts,"Tell me about sales")
        self.assertIn(self.facts[refs[0]],out)
        self.assertNotIn(self.facts[refs[6]],out)
        self.assertLess(out.index(self.facts[refs[0]]),out.index("## Advice"))
        self.assertIn("selected facts only",out)
        self.assertNotIn("## Verified figures",out)

    def test_overview_provider_payload_compact(self):
        messages,_=assistant._provider_inputs("Analyze my store overall performance",[],self.snapshot["data"],*assistant.facts(self.snapshot["data"]))
        wire=json.dumps(messages)
        self.assertIn("server_verified_overview",wire)
        self.assertNotIn("fact_references",wire)
        self.assertNotIn("2026-01",wire)
        self.assertIn("15,009.00",wire)

    def test_previous_overview_only_advice_replayed(self):
        previous=self.overview()
        messages,_=assistant._provider_inputs("Explain your recommendation",[{"role":"assistant","content":previous}],self.snapshot["data"],*assistant.facts(self.snapshot["data"]))
        history=[m["content"] for m in messages if m["role"]=="assistant"]
        self.assertEqual(len(history),1)
        self.assertIn("Monitor monthly revenue",history[0])
        self.assertNotIn("Performance snapshot",history[0])
        self.assertNotIn("positive gross profit",history[0])

    def test_stream_final_and_nonstream_match(self):
        text="- Prioritize reviewing replenishment for Rice and Soap.\n- Monitor monthly revenue."
        post=Mock()
        post.return_value.iter_lines.return_value=iter([("data: "+json.dumps({"choices":[{"delta":{"content":text}}]})).encode(),b"data: [DONE]"])
        body={"message":"Analyze my store's overall performance. What are its strengths and weaknesses?","allow_external":True}
        events=list(assistant.stream_response(body,self.snapshot,post=post))
        self.assertFalse(any(e["type"]=="delta" for e in events))
        self.assertEqual(events[-1]["result"]["mode"],"ai")
        post.return_value.json.return_value={"choices":[{"message":{"content":text}}]}
        second=assistant.respond(body,self.snapshot,post=post)
        self.assertEqual(second["mode"],"ai")
        self.assertEqual(events[-1]["result"]["reply"],second["reply"])

    def test_fallback_has_same_current_facts(self):
        post=Mock()
        post.return_value.json.return_value={"choices":[{"message":{"content":"Revenue is PHP 99999999. Bread is overstocked."}}]}
        out=assistant.respond({"message":"Analyze my store overall performance","allow_external":True},self.snapshot,post=post)
        self.assertEqual(out["mode"],"verified")
        self.assertIn("8.90%",out["reply"])
        self.assertIn("520,846.00",out["reply"])
        self.assertNotIn("99999999",out["reply"])
        self.assertNotIn("overstocked",out["reply"])

    def test_public_demo_does_not_call_provider(self):
        post=Mock()
        with patch.dict(__import__("os").environ,{"SMARTSALES_MODE":"demo"}):
            out=assistant.respond({"message":"Analyze my store overall performance","allow_external":True},self.snapshot,post=post)
        post.assert_not_called()
        self.assertEqual(out["mode"],"verified")
        self.assertIn("8.90%",out["reply"])

if __name__=="__main__":
    unittest.main(verbosity=2)
