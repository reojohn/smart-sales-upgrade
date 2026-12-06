"""Flask integration checks: mocked provider, temporary workspace, no real API calls.
Run: python backend/phase8_2_api_test.py local-demo|demo
"""
import json, os, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch, Mock
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from backend import demo, assistant
mode=sys.argv.pop(1) if len(sys.argv)>1 else "local-demo"
if mode not in ("local-demo","demo"):raise SystemExit("Use local-demo or demo")

class Tests(unittest.TestCase):
    def test_route_and_stream(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {
            "SMARTSALES_MODE":mode,"SMARTSALES_LOCAL_DEV":"1" if mode=="local-demo" else "0",
            "SMARTSALES_AI_EXTERNAL":"1","SMARTSALES_AI_PROVIDER":"groq","GROQ_API_KEY":"test-only",
            "SMARTSALES_DATA_DIR":tmp,"SMARTSALES_CORS_ORIGINS":""}):
            store=demo.prepare_demo(Path(tmp)/"test-demo")
            with patch.object(demo,"prepare_demo",return_value=store):
                from backend.app import app
            c=app.test_client()
            status=c.get("/api/assistant/status").get_json()
            self.assertEqual(status["assistant_version"],"8.4")
            self.assertEqual(status["external_enabled"],mode=="local-demo")
            before=store.snapshot()
            post=Mock()
            post.return_value.iter_lines.return_value=iter([
                b'data: {"choices":[{"delta":{"content":"Soap is low."}}]}',
                b'data: [DONE]'])
            with patch.object(assistant.requests,"post",post), patch.object(assistant,"provider_context",return_value={"synthetic_demo":True}), patch.object(assistant,"budget",assistant.Budget()):
                r=c.post("/api/mistral",json={"message":"Which products are low on stock?","allow_external":True},headers={"Accept":"application/x-ndjson"},buffered=True)
            self.assertEqual(r.status_code,200)
            events=[json.loads(x) for x in r.get_data(as_text=True).splitlines() if x.strip()]
            self.assertEqual(events[-1]["type"],"final")
            self.assertIn("Synthetic demo data",events[-1]["result"]["reply"])
            if mode=="local-demo":
                self.assertEqual(events[-1]["result"]["mode"],"ai")
                self.assertFalse(any(e["type"]=="delta" for e in events));post.assert_called_once()
            else:
                self.assertEqual(events[-1]["result"]["mode"],"verified");post.assert_not_called()
            self.assertEqual(before,store.snapshot())

if __name__=="__main__":unittest.main(verbosity=2)
