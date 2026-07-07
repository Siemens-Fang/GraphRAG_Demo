import argparse
import csv
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, deque
from dataclasses import dataclass
from pathlib import Path


DEFAULT_GRAPH_DIR = Path(__file__).resolve().parents[1] / "iwm_graph_rag_expanded"
DEFAULT_DOTENV_PATHS = (
    Path.cwd() / ".env",
    Path(__file__).resolve().parent / ".env",
)
DOTENV_ALIASES = {
    "ENDPOINTURL": "SIEMENS_LLM_ENDPOINT",
    "ENDPOINT_URL": "SIEMENS_LLM_ENDPOINT",
    "SIEMENS_LLM_ENDPOINT": "SIEMENS_LLM_ENDPOINT",
    "APIKEY": "SIEMENS_LLM_API_KEY",
    "API_KEY": "SIEMENS_LLM_API_KEY",
    "SIEMENS_LLM_API_KEY": "SIEMENS_LLM_API_KEY",
    "MODEL": "SIEMENS_LLM_MODEL",
    "LLM_MODEL": "SIEMENS_LLM_MODEL",
    "SIEMENS_LLM_MODEL": "SIEMENS_LLM_MODEL",
    "CHAT_PATH": "SIEMENS_LLM_CHAT_PATH",
    "SIEMENS_LLM_CHAT_PATH": "SIEMENS_LLM_CHAT_PATH",
    "API_KEY_HEADER": "SIEMENS_LLM_API_KEY_HEADER",
    "SIEMENS_LLM_API_KEY_HEADER": "SIEMENS_LLM_API_KEY_HEADER",
}


@dataclass(frozen=True)
class RouteMatch:
    node_id: str
    score: int
    matched_terms: tuple[str, ...]


class CsvGraphStore:
    def __init__(self, nodes, edges, evidence, fmea_rows):
        self.nodes = nodes
        self.edges = edges
        self.evidence = evidence
        self.fmea_rows = fmea_rows
        self.outgoing = {}
        self.incoming = {}
        for edge in edges:
            self.outgoing.setdefault(edge["source"], []).append(edge)
            self.incoming.setdefault(edge["target"], []).append(edge)

    @classmethod
    def load(cls, graph_dir):
        graph_dir = Path(graph_dir)
        nodes = _read_csv_by_key(graph_dir / "nodes.csv", "node_id")
        evidence = _read_csv_by_key(graph_dir / "evidence.csv", "source_id")
        edges = _read_csv_list(graph_dir / "edges.csv")
        fmea_rows = _read_csv_list(graph_dir / "fmea_seed.csv")
        return cls(nodes=nodes, edges=edges, evidence=evidence, fmea_rows=fmea_rows)

    def neighbors(self, node_id, relation_filter=None, include_incoming=False):
        relation_filter = set(relation_filter or [])
        all_edges = list(self.outgoing.get(node_id, []))
        if include_incoming:
            all_edges.extend(self.incoming.get(node_id, []))
        for edge in all_edges:
            if relation_filter and edge["relation"] not in relation_filter:
                continue
            other_id = edge["target"] if edge["source"] == node_id else edge["source"]
            if other_id in self.nodes:
                yield edge, self.nodes[other_id]

    def evidence_for_source_ids(self, source_ids):
        result = []
        for source_id in _split_ids(source_ids):
            item = self.evidence.get(source_id)
            if item:
                result.append(item)
        return result

    def fmea_for_node(self, node_id):
        node = self.nodes[node_id]
        label = node["label"].lower()
        rows = []
        for row in self.fmea_rows:
            haystack = " ".join(
                [
                    row.get("case_id", ""),
                    row.get("item", ""),
                    row.get("failure_mode", ""),
                    row.get("evidence_path", ""),
                ]
            ).lower()
            if node_id.lower().replace("fm_", "").replace("_", " ") in haystack or label in haystack:
                rows.append(row)
        return rows


class QuestionRouter:
    def __init__(self, store):
        self.store = store

    def route(self, question):
        tokens = _tokens(question)
        normalized_question = _normalize_query_text(question)
        candidates = []
        for node_id, node in self.store.nodes.items():
            label = node.get("label", "")
            normalized_label = _normalize_query_text(label)
            searchable = _tokens(
                " ".join(
                    [
                        node_id,
                        label,
                        node.get("node_type", ""),
                        node.get("description", ""),
                    ]
                )
            )
            matched = tuple(sorted(tokens & searchable))
            score = len(matched)
            if normalized_question == normalized_label:
                score += 10
            elif normalized_label and normalized_label in normalized_question:
                score += 5
            if node.get("node_type") == "FailureMode" and "failure" in tokens:
                score += 2
            if score:
                candidates.append(
                    RouteMatch(
                        node_id=node_id,
                        score=score,
                        matched_terms=matched,
                    )
                )
        if not candidates:
            return RouteMatch(node_id="SYS_IWM", score=0, matched_terms=())
        return sorted(
            candidates,
            key=lambda item: (
                -item.score,
                len(self.store.nodes[item.node_id].get("label", "")),
                item.node_id,
            ),
        )[0]


class GraphRagPipeline:
    DEFAULT_RELATIONS = {
        "affects",
        "caused_by",
        "causes_effect",
        "detected_by",
        "mitigated_by",
        "triggers",
        "supports",
        "controls",
        "implemented_in",
        "requires",
        "may_lead_to",
        "cools",
        "part_of",
        "has_function",
        "measures",
    }

    def __init__(self, store):
        self.store = store
        self.router = QuestionRouter(store)

    def query(self, question, depth=3, relation_filter=None, max_nodes=30):
        match = self.router.route(question)
        relation_filter = relation_filter or self.DEFAULT_RELATIONS
        nodes, edges = self._traverse(match.node_id, depth, relation_filter, max_nodes)
        evidence = self._collect_evidence(nodes, edges)
        fmea_rows = self.store.fmea_for_node(match.node_id)
        confidence_summary = Counter(
            item.get("confidence", "unknown") for item in nodes + edges + evidence
        )
        return {
            "question": question,
            "matched_node": self.store.nodes[match.node_id] | {"node_id": match.node_id},
            "matched_terms": list(match.matched_terms),
            "answer": _draft_answer(question, match.node_id, nodes, edges, evidence, fmea_rows),
            "graph_paths": _graph_paths(match.node_id, nodes, edges),
            "nodes": nodes,
            "edges": edges,
            "evidence": evidence,
            "fmea_rows": fmea_rows,
            "confidence_summary": dict(confidence_summary),
        }

    def _traverse(self, start_id, depth, relation_filter, max_nodes):
        seen_nodes = {start_id}
        seen_edges = {}
        queue = deque([(start_id, 0)])
        while queue and len(seen_nodes) < max_nodes:
            node_id, level = queue.popleft()
            if level >= depth:
                continue
            include_incoming = node_id == start_id
            for edge, neighbor in self.store.neighbors(node_id, relation_filter, include_incoming=include_incoming):
                edge_id = edge["edge_id"]
                seen_edges[edge_id] = edge
                neighbor_id = neighbor["node_id"]
                if neighbor_id not in seen_nodes:
                    seen_nodes.add(neighbor_id)
                    queue.append((neighbor_id, level + 1))
                    if len(seen_nodes) >= max_nodes:
                        break

        nodes = [self.store.nodes[node_id] | {"node_id": node_id} for node_id in sorted(seen_nodes)]
        edges = [seen_edges[edge_id] for edge_id in sorted(seen_edges)]
        return nodes, edges

    def _collect_evidence(self, nodes, edges):
        source_ids = []
        for item in nodes + edges:
            source_ids.extend(_split_ids(item.get("source_ids", "")))
        evidence = []
        seen = set()
        for source_id in source_ids:
            if source_id in seen:
                continue
            seen.add(source_id)
            item = self.store.evidence.get(source_id)
            if item:
                evidence.append(item)
        return evidence


def build_answer_payload(
    graph_dir=DEFAULT_GRAPH_DIR,
    question="IGBT cooling failure",
    generate=False,
    generator=None,
):
    store = CsvGraphStore.load(graph_dir)
    payload = GraphRagPipeline(store).query(question)
    if generate:
        payload["grounded_prompt"] = build_grounded_prompt(payload)
        generator = generator or LocalGroundedGenerator()
        payload["generated_answer"] = generator.generate(payload)
        if hasattr(generator, "metadata"):
            payload["generator"] = generator.metadata()
    return payload


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="IWM Graph RAG CSV demo pipeline")
    parser.add_argument("question", nargs="*", help="Question to ask the graph")
    parser.add_argument("--graph-dir", default=str(DEFAULT_GRAPH_DIR), help="Directory with nodes/edges/evidence/FMEA CSV files")
    parser.add_argument("--output", help="Optional JSON output path")
    parser.add_argument("--generate", action="store_true", help="Include grounded prompt and generated answer in JSON output")
    parser.add_argument("--llm", action="store_true", help="Use Siemens LLM Gateway for generated_answer; implies --generate")
    parser.add_argument("--endpoint", default=None, help="LLM endpoint base URL; defaults to SIEMENS_LLM_ENDPOINT")
    parser.add_argument("--model", default=None, help="LLM model/deployment name; defaults to SIEMENS_LLM_MODEL")
    parser.add_argument("--chat-path", default=None, help="Chat completions path; defaults to SIEMENS_LLM_CHAT_PATH or /v1/chat/completions")
    parser.add_argument("--env-file", default=None, help="Optional .env file path; defaults to .env in current or pipeline directory")
    parser.add_argument("--timeout", type=float, default=60.0, help="LLM request timeout in seconds")
    args = parser.parse_args()

    load_dotenv(args.env_file)
    question = " ".join(args.question).strip() or "What happens with position sensor failure?"
    generator = None
    if args.llm:
        generator = SiemensLLMGroundedGenerator(
            endpoint=args.endpoint,
            model=args.model,
            chat_path=args.chat_path,
            timeout=args.timeout,
        )
    payload = build_answer_payload(
        graph_dir=Path(args.graph_dir),
        question=question,
        generate=args.generate or args.llm,
        generator=generator,
    )
    text = json.dumps(payload, ensure_ascii=False, indent=2)

    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
    print(text)


def _read_csv_list(path):
    with Path(path).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _read_csv_by_key(path, key):
    rows = _read_csv_list(path)
    return {row[key]: row for row in rows}


def load_dotenv(path=None, override=False):
    env_path = _resolve_dotenv_path(path)
    if not env_path:
        return None
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        parsed = _parse_dotenv_line(raw_line)
        if not parsed:
            continue
        key, value = parsed
        target_key = DOTENV_ALIASES.get(_normalize_env_key(key), key)
        if override or target_key not in os.environ:
            os.environ[target_key] = value
    return env_path


def _resolve_dotenv_path(path=None):
    if path:
        env_path = Path(path)
        if not env_path.exists():
            raise FileNotFoundError(f".env file not found: {env_path}")
        return env_path
    for candidate in DEFAULT_DOTENV_PATHS:
        if candidate.exists():
            return candidate
    return None


def _parse_dotenv_line(raw_line):
    line = raw_line.strip()
    if not line or line.startswith("#") or "=" not in line:
        return None
    if line.startswith("export "):
        line = line[len("export ") :].lstrip()
    key, value = line.split("=", 1)
    key = key.strip()
    value = _strip_inline_comment(value.strip())
    if (value.startswith('"') and value.endswith('"')) or (value.startswith("'") and value.endswith("'")):
        value = value[1:-1]
    return key, value


def _strip_inline_comment(value):
    quote = None
    for index, char in enumerate(value):
        if char in {"'", '"'}:
            quote = None if quote == char else char
        if char == "#" and quote is None and (index == 0 or value[index - 1].isspace()):
            return value[:index].rstrip()
    return value


def _normalize_env_key(key):
    return "".join(char for char in key.upper() if char.isalnum() or char == "_")


def _split_ids(value):
    return [item for item in str(value or "").split(";") if item]


def _tokens(text):
    normalized = "".join(ch.lower() if ch.isalnum() else " " for ch in text)
    tokens = {token for token in normalized.split() if len(token) > 1}
    synonyms = {
        "igbt": {"igbt", "inverter", "cooling"},
        "position": {"position", "sensor", "rotor"},
        "current": {"current", "sensor", "peak"},
        "communication": {"communication", "controller", "redundancy"},
        "cooling": {"cooling", "coolant", "thermal"},
    }
    expanded = set(tokens)
    for token in list(tokens):
        expanded.update(synonyms.get(token, set()))
    return expanded


def _normalize_query_text(text):
    return " ".join(
        "".join(ch.lower() if ch.isalnum() else " " for ch in text).split()
    )


def _draft_answer(question, matched_node_id, nodes, edges, evidence, fmea_rows):
    matched = next(node for node in nodes if node["node_id"] == matched_node_id)
    detections = _labels_for_relation(edges, nodes, "detected_by")
    effects = _labels_for_relation(edges, nodes, "causes_effect") + _labels_for_relation(edges, nodes, "may_lead_to")
    mitigations = _labels_for_relation(edges, nodes, "mitigated_by") + _labels_for_relation(edges, nodes, "supports")
    evidence_names = [f'{item["project"]}: {item["document"]} ({item["location"]})' for item in evidence[:4]]
    lines = [
        f'Matched graph node: {matched["label"]} [{matched["confidence"]}].',
        f'Question: {question}',
    ]
    if detections:
        lines.append("Detection path: " + "; ".join(sorted(set(detections))) + ".")
    if effects:
        lines.append("Effect path: " + "; ".join(sorted(set(effects))) + ".")
    if mitigations:
        lines.append("Mitigation path: " + "; ".join(sorted(set(mitigations))) + ".")
    if fmea_rows:
        row = fmea_rows[0]
        lines.append(
            "FMEA candidate: "
            f'{row["item"]} | {row["failure_mode"]} | RPN={row["rpn"]} | '
            f'confidence={row["confidence"]}.'
        )
    if evidence_names:
        lines.append("Evidence used: " + " | ".join(evidence_names) + ".")
    return "\n".join(lines)


def _labels_for_relation(edges, nodes, relation):
    node_by_id = {node["node_id"]: node for node in nodes}
    labels = []
    for edge in edges:
        if edge["relation"] == relation:
            node = node_by_id.get(edge["target"])
            if node:
                labels.append(node["label"])
    return labels


def _graph_paths(start_id, nodes, edges):
    labels = {node["node_id"]: node["label"] for node in nodes}
    paths = []
    for edge in edges:
        if edge["source"] in labels and edge["target"] in labels:
            paths.append(
                {
                    "source": labels[edge["source"]],
                    "relation": edge["relation"],
                    "target": labels[edge["target"]],
                    "confidence": edge["confidence"],
                }
            )
    return paths


def build_grounded_prompt(payload):
    graph_lines = [
        f'- {path["source"]} --{path["relation"]}--> {path["target"]} [{path["confidence"]}]'
        for path in payload.get("graph_paths", [])[:24]
    ]
    evidence_lines = [
        "- "
        + f'{item["project"]} | {item["document"]} | {item["location"]} | '
        + f'{item["confidence"]}: {item["evidence_summary"]}'
        for item in payload.get("evidence", [])[:10]
    ]
    fmea_lines = [
        "- "
        + f'{row["case_id"]}: item={row["item"]}; failure={row["failure_mode"]}; '
        + f'detection={row["detection"]}; mitigation={row["mitigation"]}; '
        + f'RPN={row["rpn"]}; confidence={row["confidence"]}; notes={row["synthetic_notes"]}'
        for row in payload.get("fmea_rows", [])
    ]
    confidence = ", ".join(
        f"{key}={value}" for key, value in sorted(payload.get("confidence_summary", {}).items())
    )
    return "\n".join(
        [
            "You are generating a grounded Graph RAG answer for an IWM FMEA demo.",
            "Use only the graph context, evidence, confidence labels, and FMEA rows below.",
            "Clearly separate observed/measured/simulated facts from synthetic_demo assumptions.",
            "",
            f'Question: {payload["question"]}',
            f'Matched node: {payload["matched_node"]["label"]} '
            f'({payload["matched_node"]["node_id"]}, {payload["matched_node"]["confidence"]})',
            "",
            "Graph paths:",
            "\n".join(graph_lines) if graph_lines else "- No graph paths retrieved.",
            "",
            "Evidence:",
            "\n".join(evidence_lines) if evidence_lines else "- No evidence retrieved.",
            "",
            "FMEA candidate rows:",
            "\n".join(fmea_lines) if fmea_lines else "- No FMEA row retrieved.",
            "",
            f"Confidence summary: {confidence or 'none'}",
            "",
            "Answer format:",
            "1. Direct answer in 2-4 sentences.",
            "2. Graph path used.",
            "3. Evidence and confidence.",
            "4. FMEA candidate row if available.",
        ]
    )


class LocalGroundedGenerator:
    def generate(self, payload):
        matched = payload["matched_node"]
        detections = _target_labels(payload, "detected_by")
        effects = _target_labels(payload, "causes_effect") + _target_labels(payload, "may_lead_to")
        mitigations = _target_labels(payload, "mitigated_by") + _target_labels(payload, "supports")
        fmea_rows = payload.get("fmea_rows", [])
        evidence = payload.get("evidence", [])

        lines = [
            f'1. Direct answer: {matched["label"]} is the matched graph node '
            f'and is labeled `{matched["confidence"]}`. '
            f'The retrieved graph connects it to detection, effect, mitigation, and source evidence.'
        ]
        if detections or effects or mitigations:
            lines.append(
                "2. Graph path used: "
                + _join_clause("detection", detections)
                + "; "
                + _join_clause("effect", effects)
                + "; "
                + _join_clause("mitigation", mitigations)
                + "."
            )
        else:
            lines.append("2. Graph path used: no direct detection/effect/mitigation path was retrieved.")

        if evidence:
            evidence_bits = [
                f'{item["project"]} / {item["document"]} ({item["confidence"]})'
                for item in evidence[:4]
            ]
            lines.append("3. Evidence and confidence: " + " | ".join(evidence_bits) + ".")
        else:
            lines.append("3. Evidence and confidence: no evidence nodes were retrieved.")

        if fmea_rows:
            row = fmea_rows[0]
            lines.append(
                "4. FMEA candidate row: "
                f'Item=`{row["item"]}`, Function=`{row["function"]}`, '
                f'Failure Mode=`{row["failure_mode"]}`, Effect=`{row["effect"]}`, '
                f'Detection=`{row["detection"]}`, Mitigation=`{row["mitigation"]}`, '
                f'RPN={row["rpn"]}, confidence=`{row["confidence"]}`. '
                f'Note: {row["synthetic_notes"]}'
            )
        else:
            lines.append("4. FMEA candidate row: no FMEA seed row was retrieved.")
        return "\n".join(lines)


class SiemensLLMGroundedGenerator:
    def __init__(
        self,
        endpoint=None,
        api_key=None,
        model=None,
        chat_path=None,
        api_key_header=None,
        timeout=60.0,
        temperature=1.0,
    ):
        self.endpoint = (endpoint or os.environ.get("SIEMENS_LLM_ENDPOINT") or "https://llm.sdc.siemens.cloud").rstrip("/")
        self.api_key = api_key if api_key is not None else os.environ.get("SIEMENS_LLM_API_KEY")
        self.model = model or os.environ.get("SIEMENS_LLM_MODEL")
        self.chat_path = chat_path or os.environ.get("SIEMENS_LLM_CHAT_PATH") or "/v1/chat/completions"
        self.api_key_header = api_key_header or os.environ.get("SIEMENS_LLM_API_KEY_HEADER") or "x-api-key"
        self.timeout = timeout
        self.temperature = temperature

    def generate(self, payload):
        if not self.api_key:
            raise ValueError("Set SIEMENS_LLM_API_KEY before using --llm.")
        if not self.model:
            raise ValueError("Set SIEMENS_LLM_MODEL or pass --model before using --llm.")

        prompt = payload.get("grounded_prompt") or build_grounded_prompt(payload)
        request_body = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are a Siemens engineering assistant. Answer only from the supplied "
                        "Graph RAG context, preserve confidence labels, and identify synthetic_demo "
                        "assumptions separately from observed, measured, or simulated facts."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": self.temperature,
        }
        request = urllib.request.Request(
            _join_url(self.endpoint, _render_chat_path(self.chat_path, self.model)),
            data=json.dumps(request_body).encode("utf-8"),
            headers=_llm_headers(self.api_key, self.api_key_header),
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                response_body = response.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(_format_http_error(exc.code, detail, self)) from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"LLM gateway request failed: {exc.reason}") from exc

        return _extract_chat_content(json.loads(response_body))

    def metadata(self):
        return {
            "provider": "siemens_llm_gateway",
            "endpoint": self.endpoint,
            "chat_path": _render_chat_path(self.chat_path, self.model),
            "model": self.model,
            "api_key_header": self.api_key_header,
        }


def _llm_headers(api_key, api_key_header):
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    if api_key_header.lower() == "authorization":
        headers[api_key_header] = _authorization_value(api_key)
    else:
        headers[api_key_header] = api_key
    return headers


def _authorization_value(api_key):
    if api_key.lower().startswith("bearer "):
        return api_key
    return f"Bearer {api_key}"


def _join_url(endpoint, path):
    return endpoint.rstrip("/") + "/" + path.lstrip("/")


def _render_chat_path(chat_path, model):
    deployment = urllib.parse.quote(str(model), safe="")
    return chat_path.replace("{deployment}", deployment).replace("{model}", deployment)


def _format_http_error(status_code, detail, generator):
    hint = ""
    try:
        parsed = json.loads(detail)
    except json.JSONDecodeError:
        parsed = {}
    error = parsed.get("error", {}) if isinstance(parsed, dict) else {}
    code = error.get("code")
    message = error.get("message")
    if code == "DeploymentNotFound":
        hint = (
            " Hint: the gateway accepted the API key, but the configured deployment was not found. "
            "Check SIEMENS_LLM_MODEL against the exact model/deployment name on the Siemens subscription page, "
            "or set SIEMENS_LLM_CHAT_PATH if the page shows a deployment-specific URL."
        )
    compact_detail = f"{code}: {message}" if code and message else detail
    return (
        f"LLM gateway request failed with HTTP {status_code}: {compact_detail}"
        f" [endpoint={generator.endpoint}, chat_path={_render_chat_path(generator.chat_path, generator.model)}, "
        f"model={generator.model}, api_key_header={generator.api_key_header}].{hint}"
    )


def _extract_chat_content(response):
    choices = response.get("choices") or []
    if not choices:
        raise RuntimeError("LLM gateway response did not include choices.")
    first = choices[0]
    message = first.get("message") or {}
    content = message.get("content") or first.get("text")
    if not content:
        raise RuntimeError("LLM gateway response did not include message content.")
    return content


def _target_labels(payload, relation):
    return sorted(
        {
            path["target"]
            for path in payload.get("graph_paths", [])
            if path["relation"] == relation
        }
    )


def _join_clause(name, labels):
    if not labels:
        return f"{name}=not retrieved"
    return f"{name}=" + ", ".join(labels)


if __name__ == "__main__":
    main()
