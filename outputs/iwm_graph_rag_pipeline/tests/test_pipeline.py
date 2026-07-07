import json
import os
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from iwm_graph_rag import (
    CsvGraphStore,
    GraphRagPipeline,
    LocalGroundedGenerator,
    QuestionRouter,
    SiemensLLMGroundedGenerator,
    build_answer_payload,
    build_grounded_prompt,
    load_dotenv,
)


EXPANDED_DIR = (
    Path(__file__).resolve().parents[2] / "iwm_graph_rag_expanded"
)


class GraphRagPipelineTests(unittest.TestCase):
    def test_loads_expanded_graph_files(self):
        store = CsvGraphStore.load(EXPANDED_DIR)

        self.assertGreaterEqual(len(store.nodes), 90)
        self.assertGreaterEqual(len(store.edges), 100)
        self.assertIn("FM_IGBT_COOLING_FAILURE", store.nodes)
        self.assertIn("FM_POSITION_SENSOR_FAILURE", store.nodes)

    def test_routes_question_to_failure_node(self):
        store = CsvGraphStore.load(EXPANDED_DIR)
        router = QuestionRouter(store)

        match = router.route("How is position sensor failure detected?")

        self.assertEqual(match.node_id, "FM_POSITION_SENSOR_FAILURE")
        self.assertIn("position", match.matched_terms)

    def test_routes_exact_controller_failure_before_controller_communication_failure(self):
        store = CsvGraphStore.load(EXPANDED_DIR)
        router = QuestionRouter(store)

        match = router.route("How is Controller Failure detected and mitigated?")

        self.assertEqual(match.node_id, "FM_CONTROLLER_FAILURE")

    def test_retrieves_position_sensor_failure_context(self):
        pipeline = GraphRagPipeline(CsvGraphStore.load(EXPANDED_DIR))

        result = pipeline.query("Position sensor failure detection and mitigation")

        labels = {node["label"] for node in result["nodes"]}
        relations = {edge["relation"] for edge in result["edges"]}
        self.assertIn("Position Sensor Failure", labels)
        self.assertIn("Non-Zero Average Line Current Detection", labels)
        self.assertIn("Inverter Isolation and Shutoff", labels)
        self.assertIn("detected_by", relations)
        self.assertIn("triggers", relations)

    def test_fmea_payload_for_igbt_cooling_case(self):
        payload = build_answer_payload(
            graph_dir=EXPANDED_DIR,
            question="Create FMEA row for IGBT cooling failure",
        )

        self.assertEqual(payload["matched_node"]["node_id"], "FM_IGBT_COOLING_FAILURE")
        self.assertTrue(payload["fmea_rows"])
        self.assertEqual(payload["fmea_rows"][0]["case_id"], "CASE_IGBT_COOLING")
        self.assertIn("synthetic", payload["fmea_rows"][0]["synthetic_notes"].lower())

    def test_cli_json_shape(self):
        with tempfile.NamedTemporaryFile("w+", suffix=".json", delete=False) as tmp:
            output_path = Path(tmp.name)

        try:
            payload = build_answer_payload(
                graph_dir=EXPANDED_DIR,
                question="What happens with current sensor failure?",
            )
            output_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

            loaded = json.loads(output_path.read_text(encoding="utf-8"))
            self.assertIn("answer", loaded)
            self.assertIn("graph_paths", loaded)
            self.assertIn("evidence", loaded)
            self.assertIn("confidence_summary", loaded)
        finally:
            output_path.unlink(missing_ok=True)

    def test_grounded_prompt_contains_graph_and_evidence(self):
        payload = build_answer_payload(
            graph_dir=EXPANDED_DIR,
            question="Create FMEA row for IGBT cooling failure",
            generate=False,
        )

        prompt = build_grounded_prompt(payload)

        self.assertIn("IGBT Cooling Failure", prompt)
        self.assertIn("Direct IGBT Cooling Architecture", prompt)
        self.assertIn("A4 Cooling Circuit Analysis", prompt)
        self.assertIn("synthetic_demo", prompt)

    def test_local_generator_creates_final_answer(self):
        payload = build_answer_payload(
            graph_dir=EXPANDED_DIR,
            question="Position sensor failure detection and mitigation",
            generate=False,
        )

        answer = LocalGroundedGenerator().generate(payload)

        self.assertIn("Position Sensor Failure", answer)
        self.assertIn("Non-Zero Average Line Current Detection", answer)
        self.assertIn("FMEA candidate", answer)
        self.assertIn("confidence", answer)

    def test_build_payload_can_include_generated_answer(self):
        payload = build_answer_payload(
            graph_dir=EXPANDED_DIR,
            question="Create FMEA row for IGBT cooling failure",
            generate=True,
        )

        self.assertIn("generated_answer", payload)
        self.assertIn("IGBT Cooling Failure", payload["generated_answer"])

    def test_siemens_llm_generator_calls_openai_compatible_gateway(self):
        payload = build_answer_payload(
            graph_dir=EXPANDED_DIR,
            question="Create FMEA row for IGBT cooling failure",
            generate=False,
        )
        server, calls = _start_fake_chat_server()

        try:
            endpoint = f"http://127.0.0.1:{server.server_port}"
            generator = SiemensLLMGroundedGenerator(
                endpoint=endpoint,
                api_key="test-key",
                model="demo-model",
                chat_path="/v1/chat/completions",
            )

            answer = generator.generate(payload)

            self.assertEqual(answer, "LLM grounded answer from fake gateway")
            self.assertEqual(calls[0]["path"], "/v1/chat/completions")
            self.assertEqual(calls[0]["x_api_key"], "test-key")
            self.assertIsNone(calls[0]["authorization"])
            self.assertEqual(calls[0]["body"]["model"], "demo-model")
            self.assertEqual(calls[0]["body"]["messages"][0]["role"], "system")
            self.assertEqual(calls[0]["body"]["messages"][1]["role"], "user")
            self.assertIn("IGBT Cooling Failure", calls[0]["body"]["messages"][1]["content"])
        finally:
            server.shutdown()
            server.server_close()

    def test_siemens_llm_generator_supports_deployment_path_placeholder(self):
        payload = build_answer_payload(
            graph_dir=EXPANDED_DIR,
            question="Create FMEA row for IGBT cooling failure",
            generate=False,
        )
        server, calls = _start_fake_chat_server()

        try:
            endpoint = f"http://127.0.0.1:{server.server_port}"
            generator = SiemensLLMGroundedGenerator(
                endpoint=endpoint,
                api_key="test-key",
                model="gpt-4.1",
                chat_path="/openai/deployments/{deployment}/chat/completions?api-version=2024-10-21",
            )

            generator.generate(payload)

            self.assertEqual(
                calls[0]["path"],
                "/openai/deployments/gpt-4.1/chat/completions?api-version=2024-10-21",
            )
        finally:
            server.shutdown()
            server.server_close()

    def test_siemens_llm_generator_adds_hint_for_deployment_not_found(self):
        payload = build_answer_payload(
            graph_dir=EXPANDED_DIR,
            question="Create FMEA row for IGBT cooling failure",
            generate=False,
        )
        server = _start_error_server(
            status=404,
            response={
                "error": {
                    "code": "DeploymentNotFound",
                    "message": "The API deployment for this resource does not exist.",
                }
            },
        )

        try:
            endpoint = f"http://127.0.0.1:{server.server_port}"
            generator = SiemensLLMGroundedGenerator(
                endpoint=endpoint,
                api_key="test-key",
                model="gpt-4.1",
            )

            with self.assertRaisesRegex(RuntimeError, "SIEMENS_LLM_MODEL"):
                generator.generate(payload)
        finally:
            server.shutdown()
            server.server_close()

    def test_siemens_llm_generator_requires_api_key(self):
        payload = build_answer_payload(
            graph_dir=EXPANDED_DIR,
            question="Create FMEA row for IGBT cooling failure",
            generate=False,
        )
        generator = SiemensLLMGroundedGenerator(
            endpoint="http://127.0.0.1:9",
            api_key=None,
            model="demo-model",
        )

        with self.assertRaisesRegex(ValueError, "SIEMENS_LLM_API_KEY"):
            generator.generate(payload)

    def test_load_dotenv_populates_gateway_settings_without_overriding_existing_values(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = Path(tmpdir) / ".env"
            env_path.write_text(
                "\n".join(
                    [
                        "SIEMENS_LLM_ENDPOINT=https://example.invalid",
                        "SIEMENS_LLM_API_KEY='dotenv-key'",
                        'SIEMENS_LLM_MODEL="dotenv-model"',
                        "SIEMENS_LLM_CHAT_PATH=/custom/chat/path",
                        "SIEMENS_LLM_API_KEY_HEADER=Authorization",
                    ]
                ),
                encoding="utf-8",
            )
            previous = {key: os.environ.get(key) for key in _LLM_ENV_KEYS}

            try:
                for key in _LLM_ENV_KEYS:
                    os.environ.pop(key, None)
                os.environ["SIEMENS_LLM_MODEL"] = "existing-model"

                loaded = load_dotenv(env_path)
                generator = SiemensLLMGroundedGenerator()

                self.assertEqual(loaded, env_path)
                self.assertEqual(generator.endpoint, "https://example.invalid")
                self.assertEqual(generator.api_key, "dotenv-key")
                self.assertEqual(generator.model, "existing-model")
                self.assertEqual(generator.chat_path, "/custom/chat/path")
                self.assertEqual(generator.api_key_header, "Authorization")
            finally:
                for key, value in previous.items():
                    if value is None:
                        os.environ.pop(key, None)
                    else:
                        os.environ[key] = value

def _start_fake_chat_server():
    calls = []

    class FakeChatHandler(BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers["Content-Length"])
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            calls.append(
                {
                    "path": self.path,
                    "authorization": self.headers.get("Authorization"),
                    "x_api_key": self.headers.get("x-api-key"),
                    "body": body,
                }
            )
            response = {
                "choices": [
                    {"message": {"content": "LLM grounded answer from fake gateway"}}
                ]
            }
            data = json.dumps(response).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, format, *args):
            return

    server = HTTPServer(("127.0.0.1", 0), FakeChatHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, calls


def _start_error_server(status, response):
    class ErrorHandler(BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            if length:
                self.rfile.read(length)
            data = json.dumps(response).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, format, *args):
            return

    server = HTTPServer(("127.0.0.1", 0), ErrorHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server


_LLM_ENV_KEYS = (
    "SIEMENS_LLM_ENDPOINT",
    "SIEMENS_LLM_API_KEY",
    "SIEMENS_LLM_MODEL",
    "SIEMENS_LLM_CHAT_PATH",
    "SIEMENS_LLM_API_KEY_HEADER",
)


if __name__ == "__main__":
    unittest.main()
