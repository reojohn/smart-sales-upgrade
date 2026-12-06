"""Mistral-first and streaming regressions; all provider calls mocked."""
import os, sys, json, unittest, copy
from pathlib import Path
from unittest.mock import patch, Mock
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from backend import assistant, demo, access
import requests

class Phase82(unittest.TestCase):
    def setUp(self):
        self.snapshot=demo.sample_state()
        self.env=patch.dict(os.environ,{"SMARTSALES_MODE":"local-demo","SMARTSALES_LOCAL_DEV":"1","SMARTSALES_AI_EXTERNAL":"1","SMARTSALES_AI_PROVIDER":"mistral","MISTRAL_API_KEY":"test-key-not-real"})
        self.env.start();self.addCleanup(self.env.stop)
        b=patch.object(assistant,"budget",assistant.Budget());b.start();self.addCleanup(b.stop)
        self.context=patch.object(assistant,"provider_context",return_value={"catalog":[{"product":"Soap","stock":4}],"synthetic_demo":True})
        self.context.start();self.addCleanup(self.context.stop)
    def body(self,question="what are the products that is low stocks?",share=True):
        return {"message":question,"allow_external":share,"history":[{"role":"user","content":"Earlier question"},{"role":"assistant","content":"Earlier answer"}]}
    def stream_mock(self, lines):
        post=Mock()
        post.return_value.iter_lines.return_value=iter(lines)
        return post
    def test_recognized_question_uses_provider_first(self):
        post=Mock();post.return_value.json.return_value={"choices":[{"message":{"content":"Soap needs attention."}}]}
        result=assistant.respond(self.body(),self.snapshot,post=post)
        self.assertEqual(result["mode"],"ai");post.assert_called_once()
        self.assertIn("Earlier question",str(post.call_args.kwargs["json"]))
        self.assertNotIn("test-key-not-real",str(post.call_args.kwargs["json"]))
    def test_stream_actual_chunks(self):
        post=self.stream_mock([b'data: {"choices":[{"delta":{"content":"Soap"}}]}',b'data: {"choices":[{"delta":{"content":" is low."}}]}',b'data: [DONE]'])
        events=list(assistant.stream_response(self.body(),self.snapshot,post=post))
        self.assertEqual([e["text"] for e in events if e["type"]=="delta"],[])
        self.assertEqual(events[-1]["result"]["reply"],"Soap is low.")
        self.assertEqual(events[-1]["result"]["mode"],"ai")
        self.assertTrue(post.call_args.kwargs["stream"]);self.assertTrue(post.call_args.kwargs["json"]["stream"])
        post.return_value.close.assert_called_once()
    def test_public_demo_never_calls_provider(self):
        post=Mock(side_effect=AssertionError("Public demo cannot call provider"))
        with patch.dict(os.environ,{"SMARTSALES_MODE":"demo"}):
            events=list(assistant.stream_response(self.body(),self.snapshot,post=post))
            self.assertFalse(assistant.external_allowed())
        self.assertEqual(events[-1]["result"]["mode"],"verified");post.assert_not_called()
        self.assertFalse(access.workspace("demo")["external_ai_allowed"])
    def test_private_consent(self):
        post=Mock(side_effect=AssertionError("Sharing off"))
        events=list(assistant.stream_response(self.body(share=False),self.snapshot,post=post))
        self.assertEqual(events[-1]["result"]["mode"],"verified");post.assert_not_called()
    def test_provider_failure_fallback(self):
        post=Mock(side_effect=requests.Timeout())
        events=list(assistant.stream_response(self.body(),self.snapshot,post=post))
        final=events[-1]["result"]
        self.assertTrue(final["fallback"]);self.assertEqual(final["mode"],"verified")
        self.assertIn("Soap: 4 units",final["reply"]);self.assertIn("temporarily unavailable",final["reply"])
    def test_incomplete_stream_replaces_partial(self):
        post=self.stream_mock([b'data: {"choices":[{"delta":{"content":"Partial text"}}]}'])
        events=list(assistant.stream_response(self.body(),self.snapshot,post=post))
        self.assertEqual(events[-1]["result"]["mode"],"verified")
        self.assertNotIn("Partial text",events[-1]["result"]["reply"])
        post.return_value.close.assert_called_once()
    def test_no_key_does_not_call_provider(self):
        post=Mock()
        with patch.dict(os.environ,{"SMARTSALES_AI_PROVIDER":"mistral","MISTRAL_API_KEY":""}):
            events=list(assistant.stream_response(self.body(),self.snapshot,post=post))
        self.assertEqual(events[-1]["result"]["mode"],"verified");post.assert_not_called()
    def test_budget_fallback(self):
        post=Mock()
        with patch.object(assistant,"budget",assistant.Budget(0)):
            events=list(assistant.stream_response(self.body(),self.snapshot,post=post))
        self.assertIn("usage limit",events[-1]["result"]["reply"]);post.assert_not_called()
    def test_actual_context_read_only(self):
        self.context.stop()
        before=copy.deepcopy(self.snapshot)
        # Stub only the expensive model fits; validate actual ledger calculations and context.
        with patch.object(assistant,"product_forecasts",return_value=[]):
            s,low,top=assistant.facts(self.snapshot["data"])
            ctx=assistant.provider_context(self.snapshot["data"],s,low,top)
        self.assertEqual(ctx["transaction_count"],576)
        self.assertEqual(len(ctx["monthly"]),36)
        self.assertEqual(len(ctx["catalog"]),8)
        self.assertEqual(ctx["low_stock_count"],2)
        self.assertEqual(self.snapshot,before)
    def test_local_demo_labels(self):
        r=assistant.demo_reply({"reply":"An AI answer.","mode":"ai","sources":[]},public=False)
        self.assertIn("**\n\nAn AI answer.",r["reply"])
        self.assertIn("not actual store records",r["reply"])
    def test_stream_close_releases_slot(self):
        post=self.stream_mock([b'data: {"choices":[{"delta":{"content":"Soap"}}]}',b'data: [DONE]'])
        stream=assistant.stream_response(self.body(),self.snapshot,post=post)
        next(stream);next(stream);stream.close()
        post.return_value.close.assert_called_once()
        self.assertTrue(assistant.inflight.acquire(blocking=False))
        self.assertTrue(assistant.inflight.acquire(blocking=False))
        assistant.inflight.release();assistant.inflight.release()

if __name__=="__main__":unittest.main(verbosity=2)
