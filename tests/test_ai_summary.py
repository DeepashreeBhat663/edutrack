"""Tests for src/ai_summary.py. No real API is used: call_llm is replaced by a fake."""
import json
import os
import unittest
from pathlib import Path
from unittest.mock import patch

from src import ai_summary

# Load the sample results saved in tests/fixtures.
FIXTURE = Path(__file__).parent / "fixtures" / "sample_results.json"
with open(FIXTURE, encoding="utf-8") as f:
    RESULTS = json.load(f)

SCHEMA_KEYS = {"overall_summary", "key_findings", "students_needing_support",
               "recommendations", "caveats"}


def good_reply() -> str:
    """A valid LLM reply: the template summary built from RESULTS, as JSON text."""
    return json.dumps(ai_summary.build_fallback_summary(RESULTS))


class TestGenerateAiSummary(unittest.TestCase):

    def check_shape(self, out: dict) -> None:
        """Every result must follow the agreement, whether ok is True or False."""
        self.assertEqual(set(out), {"ok", "summary", "warnings", "error"})
        self.assertIsInstance(out["ok"], bool)
        self.assertIsInstance(out["warnings"], list)
        self.assertEqual(set(out["summary"]), SCHEMA_KEYS)

    def test_valid_json(self):
        with patch.object(ai_summary, "call_llm", return_value=good_reply()):
            out = ai_summary.generate_ai_summary(RESULTS)
        self.check_shape(out)
        self.assertTrue(out["ok"])
        self.assertIsNone(out["error"])
        self.assertEqual(out["warnings"], [])

    def test_valid_json_in_code_fence(self):
        fenced = "```json\n" + good_reply() + "\n```"
        with patch.object(ai_summary, "call_llm", return_value=fenced):
            out = ai_summary.generate_ai_summary(RESULTS)
        self.assertTrue(out["ok"])

    def test_invalid_json(self):
        with patch.object(ai_summary, "call_llm", return_value="this is not json"):
            out = ai_summary.generate_ai_summary(RESULTS)
        self.check_shape(out)
        self.assertFalse(out["ok"])
        self.assertIn("JSON", out["error"])

    def test_json_missing_keys(self):
        with patch.object(ai_summary, "call_llm", return_value='{"overall_summary": "hi"}'):
            out = ai_summary.generate_ai_summary(RESULTS)
        self.check_shape(out)
        self.assertFalse(out["ok"])

    def test_empty_results(self):
        out = ai_summary.generate_ai_summary({})
        self.check_shape(out)
        self.assertFalse(out["ok"])

    def test_none_results_never_raises(self):
        out = ai_summary.generate_ai_summary(None)
        self.check_shape(out)
        self.assertFalse(out["ok"])

    def test_missing_key(self):
        # Use the REAL call_llm, but with an empty key and .env loading switched off.
        with patch.object(ai_summary, "load_dotenv"), \
             patch.dict(os.environ, {"LLM_API_KEY": ""}):
            out = ai_summary.generate_ai_summary(RESULTS)
        self.check_shape(out)
        self.assertFalse(out["ok"])
        self.assertIn("LLM_API_KEY", out["error"])

    def test_api_error(self):
        with patch.object(ai_summary, "call_llm", side_effect=ConnectionError("network down")):
            out = ai_summary.generate_ai_summary(RESULTS)
        self.check_shape(out)
        self.assertFalse(out["ok"])
        self.assertIn("network down", out["error"])

    def test_rate_limit_retries_once_then_succeeds(self):
        fake = patch.object(ai_summary, "call_llm",
                            side_effect=[Exception("429 RESOURCE_EXHAUSTED"), good_reply()])
        with fake as mock_llm, patch.object(ai_summary, "RETRY_WAIT_SECONDS", 0):
            out = ai_summary.generate_ai_summary(RESULTS)
        self.assertTrue(out["ok"])
        self.assertEqual(mock_llm.call_count, 2)

    def test_rate_limit_twice_falls_back(self):
        fake = patch.object(ai_summary, "call_llm", side_effect=Exception("429 quota exceeded"))
        with fake as mock_llm, patch.object(ai_summary, "RETRY_WAIT_SECONDS", 0):
            out = ai_summary.generate_ai_summary(RESULTS)
        self.assertFalse(out["ok"])
        self.assertEqual(mock_llm.call_count, 2)     # one try + exactly one retry

    def test_unknown_student_gives_warning(self):
        summary = ai_summary.build_fallback_summary(RESULTS)
        summary["students_needing_support"][0]["student_id"] = "S999"
        with patch.object(ai_summary, "call_llm", return_value=json.dumps(summary)):
            out = ai_summary.generate_ai_summary(RESULTS)
        self.assertTrue(out["ok"])
        self.assertTrue(any("S999" in w for w in out["warnings"]))

    def test_api_key_is_not_leaked_in_error(self):
        with patch.dict(os.environ, {"LLM_API_KEY": "SECRET123"}), \
             patch.object(ai_summary, "call_llm", side_effect=Exception("bad key SECRET123")):
            out = ai_summary.generate_ai_summary(RESULTS)
        self.assertNotIn("SECRET123", out["error"])


class TestFallbackSummary(unittest.TestCase):

    def test_fallback_follows_schema(self):
        summary = ai_summary.build_fallback_summary(RESULTS)
        self.assertEqual(set(summary), SCHEMA_KEYS)

    def test_fallback_handles_empty_results(self):
        summary = ai_summary.build_fallback_summary({})
        self.assertEqual(set(summary), SCHEMA_KEYS)

    def test_fallback_lists_students_needing_support(self):
        ids = [s["student_id"] for s in ai_summary.build_fallback_summary(RESULTS)["students_needing_support"]]
        self.assertIn("S002", ids)


if __name__ == "__main__":
    unittest.main()