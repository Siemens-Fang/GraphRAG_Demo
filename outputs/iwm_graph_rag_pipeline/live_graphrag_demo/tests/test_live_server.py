import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import server


class FakeGenerator:
    def __init__(self):
        self.calls = []

    def generate(self, payload):
        self.calls.append(payload)
        if payload.get("retrieval_method") == "vector_rag_baseline":
            return "fake vector answer from retrieved chunks"
        return f"fake live answer for {payload['matched_node']['label']}"

    def metadata(self):
        return {
            "provider": "fake",
            "endpoint": "local",
            "chat_path": "/fake",
            "model": "fake-model",
            "api_key_header": "none",
        }


class LiveServerTests(unittest.TestCase):
    def test_vector_rag_baseline_returns_ranked_chunks(self):
        result = server.ask_vector_rag(
            "How is Controller Failure detected and mitigated?",
        )

        self.assertEqual(result["retrieval_method"], "vector_rag_baseline")
        self.assertTrue(result["chunks"])
        self.assertIn("Controller", result["answer"])
        self.assertIn("similarity_score", result["chunks"][0])

    def test_vector_rag_uses_document_chunks_only(self):
        result = server.ask_vector_rag(
            "What happens if the IGBT cooling system fails?",
        )

        self.assertTrue(result["chunks"])
        self.assertEqual({"evidence"}, {chunk["source_type"] for chunk in result["chunks"]})
        self.assertTrue(all(chunk["chunk_id"].startswith("evidence:") for chunk in result["chunks"]))
        self.assertNotIn("nodes.csv", result["grounded_prompt"])
        self.assertNotIn("edges.csv", result["grounded_prompt"])
        self.assertNotIn("fmea_seed.csv", result["grounded_prompt"])

    def test_vector_rag_baseline_can_generate_llm_answer(self):
        generator = FakeGenerator()
        result = server.ask_vector_rag(
            "How is Controller Failure detected and mitigated?",
            generator=generator,
        )

        self.assertEqual(result["generated_answer"], "fake vector answer from retrieved chunks")
        self.assertEqual(result["generator"]["model"], "fake-model")
        self.assertIn("grounded_prompt", result)
        self.assertIn("Top retrieved chunks", result["grounded_prompt"])
        self.assertEqual(generator.calls[0]["retrieval_method"], "vector_rag_baseline")

    def test_ask_graph_rag_returns_generated_payload(self):
        generator = FakeGenerator()
        payload = server.ask_graph_rag(
            "Create FMEA row for IGBT cooling failure",
            generator=generator,
        )

        self.assertEqual(payload["matched_node"]["node_id"], "FM_IGBT_COOLING_FAILURE")
        self.assertIn("generated_answer", payload)
        self.assertIn("fake live answer", payload["generated_answer"])
        self.assertEqual(payload["generator"]["model"], "fake-model")
        self.assertIn("vector_rag", payload)
        self.assertEqual(payload["vector_rag"]["retrieval_method"], "vector_rag_baseline")
        self.assertEqual(payload["vector_rag"]["generated_answer"], "fake vector answer from retrieved chunks")
        self.assertEqual(len(generator.calls), 2)

    def test_parse_json_body_rejects_empty_question(self):
        with self.assertRaisesRegex(ValueError, "question"):
            server.parse_ask_body(json.dumps({"question": "  "}).encode("utf-8"))

    def test_parse_json_body_accepts_question(self):
        request = server.parse_ask_body(json.dumps({"question": "position sensor"}).encode("utf-8"))

        self.assertEqual(request["question"], "position sensor")


if __name__ == "__main__":
    unittest.main()
