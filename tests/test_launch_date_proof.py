import importlib.util
import json
from pathlib import Path
import sys
import unittest
from types import ModuleType, SimpleNamespace
from unittest.mock import patch


SOURCE = Path(__file__).resolve().parents[1] / "contracts" / "launch_date_proof.py"
FIRST = "https://announcements.example.com/nova"
SECOND = "https://docs.example.org/releases/nova"
EVENT = "Nova (NOVA) token launch"


def expose(method):
    return method


class UserError(Exception):
    pass


class LaunchDateProofTests(unittest.TestCase):
    def setUp(self):
        self.pages = {}
        self.quotes = {}
        self.votes = None
        self.extract_count = 0
        genlayer = ModuleType("genlayer")
        genlayer.u256 = int
        genlayer.gl = SimpleNamespace(
            Contract=object,
            public=SimpleNamespace(view=expose, write=expose),
            vm=SimpleNamespace(UserError=UserError),
            eq_principle=SimpleNamespace(strict_eq=self.evaluate_twice),
            nondet=SimpleNamespace(
                web=SimpleNamespace(render=self.pages.__getitem__),
                exec_prompt=self.extract_quote,
            ),
        )
        spec = importlib.util.spec_from_file_location("launch_date_proof", SOURCE)
        module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {"genlayer": genlayer}):
            spec.loader.exec_module(module)
        self.contract = module.LaunchDateProof(EVENT, FIRST, SECOND)

    def extract_quote(self, prompt, response_format):
        self.assertEqual(response_format, "json")
        query = json.loads(prompt.split("\n", 1)[1])
        self.assertEqual(query["event"], EVENT)
        self.extract_count += 1
        return {"quote": self.quotes[query["page"]]}

    def evaluate_twice(self, observe):
        leader, validator = observe(), observe()
        self.votes = (leader, validator)
        self.assertEqual(leader, validator)
        return leader

    def evidence(self, url, page, quote=None):
        self.pages[url] = page
        self.quotes[page] = page if quote is None else quote

    def result(self):
        return json.loads(self.contract.get_result())

    def test_confirms_same_date_in_two_formats(self):
        self.assertEqual(self.result()["status"], "UNVERIFIED")
        self.evidence(FIRST, "The Nova token launched on 2026-06-18.")
        self.evidence(SECOND, "NOVA went live on June 18, 2026.")
        self.contract.check_sources(0)
        result = self.result()
        self.assertEqual(result["status"], "CONFIRMED")
        self.assertEqual(result["date"], "2026-06-18")
        self.assertEqual(result["revision"], 1)
        self.assertEqual([item["url"] for item in result["evidence"]], [FIRST, SECOND])
        self.assertEqual(self.votes, (("2026-06-18", "2026-06-18"),) * 2)
        self.assertEqual(self.extract_count, 4)

    def test_insufficient_when_one_source_has_no_confirmed_date(self):
        self.evidence(FIRST, "The Nova token launched on 2026-06-18.")
        self.evidence(SECOND, "NOVA is planned for the summer of 2026.", "")
        self.contract.check_sources(0)
        result = self.result()
        self.assertEqual(result["status"], "INSUFFICIENT")
        self.assertEqual(result["date"], "")
        self.assertEqual([item["date"] for item in result["evidence"]], ["2026-06-18", ""])

    def test_conflicting_dates_keep_both_sources(self):
        self.evidence(FIRST, "The Nova token launched on 2026-06-18.")
        self.evidence(SECOND, "NOVA went live on June 19, 2026.")
        self.contract.check_sources(0)
        result = self.result()
        self.assertEqual(result["status"], "CONFLICTING")
        self.assertEqual(result["date"], "")
        self.assertEqual(
            result["evidence"],
            [{"url": FIRST, "date": "2026-06-18"}, {"url": SECOND, "date": "2026-06-19"}],
        )

    def test_fabricated_excerpt_fails_without_changing_evidence(self):
        self.evidence(FIRST, "Launch details are pending.", "NOVA went live on June 18, 2026.")
        with self.assertRaisesRegex(UserError, "not found"):
            self.contract.check_sources(0)
        self.assertEqual(self.result()["revision"], 0)

    def test_stale_revision_rejects_before_external_calls(self):
        with self.assertRaisesRegex(UserError, "revision changed"):
            self.contract.check_sources(1)
        self.assertEqual(self.extract_count, 0)


if __name__ == "__main__":
    unittest.main()
