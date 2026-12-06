"""Regression tests for Phase 8.1. No network or owner data."""
import sys, unittest
from pathlib import Path
from unittest.mock import Mock, patch
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from backend import assistant, demo

class Tests(unittest.TestCase):
    def setUp(self):
        self.snapshot=demo.sample_state()
        self.post=Mock(side_effect=AssertionError("External AI must not be called"))
    def ask(self,q):
        return assistant.respond({"message":q,"allow_external":False},self.snapshot,post=self.post)
    def test_exact_user_question(self):
        r=self.ask("what are the products that is low stocks?")
        self.assertEqual(r["mode"],"verified")
        self.assertIn("Soap: 4 units",r["reply"])
        self.assertIn("Rice: 8 units",r["reply"])
        self.assertNotIn("Bottled Water:",r["reply"])
        self.assertIn("2 of 8",r["reply"])
        self.post.assert_not_called()
    def test_common_variants(self):
        for q in ("Which products are low on stock?", "what products have low stocks?",
                  "show my low stock products","list all items running low",
                  "which products are below their stock thresholds?",
                  "what are the low-stock items?", "low stocks"):
            with self.subTest(question=q):
                self.assertEqual(self.ask(q)["mode"],"verified")
    def test_qualified_requests_not_misrepresented(self):
        for q in ("Which products were low on stock last month?",
                  "Which products are low on stock in beverages?",
                  "Which products are low on stock and what is my revenue?",
                  "Which products are not low on stock?"):
            with self.subTest(question=q):
                self.assertEqual(self.ask(q)["mode"],"local_only")
    def test_demo_paragraphs(self):
        r=assistant.demo_reply(self.ask("what are the products that is low stocks?"))
        self.assertIn("**\n\n## Inventory watchlist",r["reply"])
        self.assertNotIn(r"\n",r["reply"])
        self.assertEqual(r["mode"],"verified")
        self.assertEqual(r["sources"],["Current product catalog"])
    def test_demo_fallback(self):
        r=assistant.demo_reply(self.ask("Tell me a joke"))
        self.assertIn("**\n\nExternal AI is disabled",r["reply"])
        self.assertNotIn(r"\n",r["reply"])
        self.assertEqual(r["mode"],"local_only")
    def test_read_only(self):
        import copy
        before=copy.deepcopy(self.snapshot)
        self.ask("what are the products that is low stocks?")
        self.assertEqual(before,self.snapshot)
if __name__=="__main__":unittest.main(verbosity=2)
