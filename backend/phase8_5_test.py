"""Phase 8.5: tolerant output formatting without publishing unsupported numerical prose."""
import os,sys,json,unittest
from pathlib import Path
from unittest.mock import Mock
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from backend import assistant
from backend import phase8_4_test as previous

class OwnerResponseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        previous.GroundingTests.setUpClass()
        cls.facts=previous.GroundingTests.facts
    def test_numbered_lists_and_bold_bulleted_refs(self):
        out=assistant.render_owner_response("## Strengths\n1. Sales are recorded consistently.\n2. Review stock weekly.\n- **[[F001]]**\n* [[F002]]",self.facts,"Analyze my store")
        self.assertIn("Sales are recorded consistently.",out)
        self.assertIn("Review stock weekly.",out)
        self.assertIn("PHP 520,846.00",out)
        self.assertNotIn("[[F",out)
        self.assertNotIn("omitted",out)
    def test_mixed_bad_and_safe_overview(self):
        content="## Strengths\n1. Revenue reached PHP 1,500,000.\n2. Pantry is a leading category.\n## Weaknesses\n- Rice and Soap need attention.\n- WAPE is 4.5%.\n- Monitor purchasing and review supplier lead times.\n- [[F001]]"
        out=assistant.render_owner_response(content,self.facts,"Analyze my store's overall performance. What are its strengths and weaknesses?")
        self.assertIn("Soap: 4 units on hand",out)
        self.assertIn("Rice: 8 units on hand",out)
        self.assertIn("Monitor purchasing",out)
        self.assertIn("PHP 15,009.00",out)
        self.assertIn("61.94%",out)
        self.assertIn("Suggested actions (AI guidance)",out)
        self.assertNotIn("## Verified figures",out)
        self.assertNotIn("1,500,000",out)
        self.assertNotIn("WAPE",out)
    def test_reference_after_complete_sentence(self):
        out=assistant.render_owner_response("Check recent sales. [[F001]]",self.facts,"Analyze sales")
        self.assertIn("Check recent sales.",out)
        self.assertIn("PHP 520,846.00",out)
    def test_inline_numeric_claim_is_removed(self):
        out=assistant.render_owner_response("Revenue is 9999999 [[F001]].\n\nReview inventory regularly.",self.facts,"Analyze sales")
        self.assertNotIn("9999999",out)
        self.assertIn("PHP 520,846.00",out)
        self.assertIn("Review inventory regularly.",out)
    def test_fully_invalid_reply_still_rejected(self):
        for text in ("Revenue is PHP 1500000.","[[F999]]","## Summary\nMargin is 80%.","| Revenue | 900000 |"):
            with self.subTest(text=text),self.assertRaises(assistant.GroundingError):
                assistant.render_owner_response(text,self.facts,"Analyze my store overall performance")
    def test_unknown_ref_does_not_leak(self):
        out=assistant.render_owner_response("Review sales.\n\n[[F999]]\n\n[[F001]]",self.facts,"Analyze sales")
        self.assertNotIn("F999",out)
        self.assertIn("Review sales.",out)
    def test_wrap_unsafe_paragraph(self):
        out=assistant.render_owner_response("Revenue is about\n1.5 million.\n\nMonitor sales regularly.",self.facts,"Analyze sales")
        self.assertNotIn("Revenue is about",out)
        self.assertIn("Monitor sales regularly.",out)
    def test_no_raw_table(self):
        out=assistant.render_owner_response("| Product | Stock |\n| --- | --- |\n| Soap | 900 |\n\nReview the inventory watchlist.",self.facts,"Analyze sales")
        self.assertNotIn("900",out)
        self.assertIn("Review the inventory watchlist.",out)

class LivePathTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        previous.GroundingTests.setUpClass()
        cls.snapshot=previous.GroundingTests.snapshot
        cls.ctx=previous.GroundingTests.ctx
        cls.facts=previous.GroundingTests.facts
    setUp=previous.GroundingTests.setUp
    def test_partial_stream_is_ai_not_fallback(self):
        post=Mock()
        # Produce actual newlines in the mock provider text.
        post.return_value.iter_lines.return_value=iter([
            ("data: "+json.dumps({"choices":[{"delta":{"content":part}}]})).encode()
            for part in ["## Strengths\n","1. Revenue reached PHP 1,500,000.\n","2. Check recent sales patterns.\n","- [[F001]]"]
        ]+[b"data: [DONE]"])
        events=list(assistant.stream_response({"message":"Analyze my store's overall performance. What are its strengths and weaknesses?","allow_external":True},self.snapshot,post=post))
        self.assertEqual(events[-1]["result"]["mode"],"ai")
        self.assertIn("Check recent sales patterns.",events[-1]["result"]["reply"])
        self.assertNotIn("1,500,000",str(events))
        self.assertIn("PHP 15,009.00",events[-1]["result"]["reply"])
        self.assertFalse(any(e["type"]=="delta" for e in events))
    def test_non_stream_uses_same_filter(self):
        post=Mock()
        post.return_value.json.return_value={"choices":[{"message":{"content":"1. Review purchases.\n2. Margin is 99%.\n- [[F001]]"}}]}
        answer=assistant.respond({"message":"Analyze my store overall performance","allow_external":True},self.snapshot,post=post)
        self.assertEqual(answer["mode"],"ai")
        self.assertIn("Review purchases.",answer["reply"])
        self.assertNotIn("99%",answer["reply"])
        self.assertIn("PHP 520,846.00",answer["reply"])
if __name__=="__main__":unittest.main(verbosity=2)
