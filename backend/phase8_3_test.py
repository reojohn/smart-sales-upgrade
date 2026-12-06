"""Groq provider regression tests; no actual provider calls."""
import os,sys,unittest
from pathlib import Path
from unittest.mock import patch,Mock
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from backend import assistant,demo
import requests

class GroqTests(unittest.TestCase):
    def setUp(self):
        env=patch.dict(os.environ,{"SMARTSALES_AI_PROVIDER":"groq","GROQ_API_KEY":"mock-groq-key","GROQ_MODEL":"openai/gpt-oss-120b","MISTRAL_API_KEY":"mock-other-key","SMARTSALES_MODE":"local-demo","SMARTSALES_AI_EXTERNAL":"1"})
        env.start();self.addCleanup(env.stop)
        ctx=patch.object(assistant,"provider_context",return_value={"catalog":[{"product":"Soap","stock":4}]})
        ctx.start();self.addCleanup(ctx.stop)
        budget=patch.object(assistant,"budget",assistant.Budget());budget.start();self.addCleanup(budget.stop)
        self.snap=demo.sample_state()
        self.body={"message":"Which products are low on stock?","allow_external":True}
    def test_groq_primary(self):
        post=Mock();post.return_value.json.return_value={"choices":[{"message":{"content":"Soap is low."}}]}
        r=assistant.respond(self.body,self.snap,post=post)
        self.assertEqual(r["mode"],"ai")
        self.assertEqual(post.call_args.args[0],"https://api.groq.com/openai/v1/chat/completions")
        k=post.call_args.kwargs
        self.assertEqual(k["headers"]["Authorization"],"Bearer mock-groq-key")
        self.assertEqual(k["json"]["model"],"openai/gpt-oss-120b")
        self.assertFalse(k["json"]["include_reasoning"])
        self.assertEqual(k["json"]["max_completion_tokens"],1600)
        self.assertNotIn("mock-groq-key",str(k["json"]))
    def test_stream_hides_reasoning(self):
        post=Mock();post.return_value.iter_lines.return_value=iter([
            b'data: {"choices":[{"delta":{"reasoning":"private trace"}}]}',
            b'data: {"choices":[{"delta":{"content":"Soap is low."}}]}',
            b'data: [DONE]'])
        events=list(assistant.stream_response(self.body,self.snap,post=post))
        self.assertEqual([e["text"] for e in events if e["type"]=="delta"],[])
        self.assertEqual(events[-1]["result"]["mode"],"ai")
        self.assertTrue(post.call_args.kwargs["json"]["stream"])
        post.return_value.close.assert_called_once()
    def test_public_demo_and_no_consent(self):
        post=Mock()
        with patch.dict(os.environ,{"SMARTSALES_MODE":"demo"}):
            self.assertEqual(assistant.respond(self.body,self.snap,post=post)["mode"],"verified")
        self.assertEqual(assistant.respond({**self.body,"allow_external":False},self.snap,post=post)["mode"],"verified")
        post.assert_not_called()
    def test_no_key_no_implicit_mistral(self):
        with patch.dict(os.environ,{"GROQ_API_KEY":""}):
            post=Mock()
            self.assertFalse(assistant.status()["configured"])
            self.assertEqual(assistant.respond(self.body,self.snap,post=post)["mode"],"verified")
            post.assert_not_called()
    def test_alternate_model(self):
        with patch.dict(os.environ,{"GROQ_MODEL":"openai/gpt-oss-20b"}):
            self.assertEqual(assistant.provider_config()[2],"openai/gpt-oss-20b")
    def test_provider_rate_error(self):
        response=requests.Response();response.status_code=429
        post=Mock(side_effect=requests.HTTPError(response=response))
        r=assistant.respond(self.body,self.snap,post=post)
        self.assertTrue(r["fallback"]);self.assertIn("provider usage limit",r["reply"])
    def test_invalid_provider(self):
        with patch.dict(os.environ,{"SMARTSALES_AI_PROVIDER":"unknown"}):
            self.assertFalse(assistant.status()["configured"])
            post=Mock();assistant.respond(self.body,self.snap,post=post);post.assert_not_called()
if __name__=="__main__":unittest.main(verbosity=2)
