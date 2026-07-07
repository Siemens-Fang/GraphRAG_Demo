import csv
import json
import math
import mimetypes
import os
import sys
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse


DEMO_DIR = Path(__file__).resolve().parent
PIPELINE_DIR = DEMO_DIR.parent
FRONTEND_DIST = DEMO_DIR / "frontend" / "dist"
GRAPH_DIR = PIPELINE_DIR.parent / "iwm_graph_rag_expanded"

sys.path.insert(0, str(PIPELINE_DIR))

from iwm_graph_rag import (  # noqa: E402
    SiemensLLMGroundedGenerator,
    build_answer_payload,
    load_dotenv,
)


def parse_ask_body(raw_body):
    try:
        body = json.loads(raw_body.decode("utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError("Request body must be valid JSON.") from exc

    question = str(body.get("question", "")).strip()
    if not question:
        raise ValueError("Request JSON must include a non-empty question.")
    return {"question": question}


def ask_graph_rag(question, generator=None):
    load_dotenv(PIPELINE_DIR / ".env")
    generator = generator or SiemensLLMGroundedGenerator()
    payload = build_answer_payload(
        graph_dir=GRAPH_DIR,
        question=question,
        generate=True,
        generator=generator,
    )
    payload["vector_rag"] = ask_vector_rag(question, generator=generator)
    return payload


def ask_vector_rag(question, top_k=5, generator=None):
    chunks = _load_vector_chunks(GRAPH_DIR)
    ranked = _rank_chunks(question, chunks)[:top_k]
    payload = {
        "retrieval_method": "vector_rag_baseline",
        "note": "Document-only TF-IDF cosine baseline over source evidence chunks; it does not use graph nodes, graph edges, or FMEA seed rows.",
        "question": question,
        "answer": _draft_vector_answer(question, ranked),
        "chunks": ranked,
    }
    payload["grounded_prompt"] = build_vector_grounded_prompt(payload)
    if generator:
        try:
            payload["generated_answer"] = generator.generate(payload)
            if hasattr(generator, "metadata"):
                payload["generator"] = generator.metadata()
        except Exception as exc:
            payload["generated_answer_error"] = str(exc)
    return payload


def build_vector_grounded_prompt(payload):
    lines = [
        "You are generating a Vector RAG baseline answer for an IWM FMEA demo.",
        "Use only the retrieved source-document/evidence chunks below.",
        "Do not use graph nodes, graph edges, graph traversal, or FMEA seed rows.",
        "Clearly state that this is based on similar document chunks rather than graph traversal.",
        "",
        f"Question: {payload['question']}",
        "",
        "Top retrieved chunks:",
    ]
    for chunk in payload["chunks"]:
        lines.append(
            " - "
            f"{chunk['chunk_id']} | {chunk['source_type']} | "
            f"score={chunk.get('similarity_score', 0)} | "
            f"confidence={chunk.get('confidence', '')}: "
            f"{chunk.get('title', '')} :: {chunk.get('text', '')}"
        )
    lines.extend(
        [
            "",
            "Answer format:",
            "1. Direct answer in 2-4 sentences.",
            "2. Retrieved chunks used.",
            "3. Limits versus GraphRAG.",
        ]
    )
    return "\n".join(lines)


def _load_vector_chunks(graph_dir):
    graph_dir = Path(graph_dir)
    return _evidence_chunks(graph_dir / "evidence.csv")


def _evidence_chunks(path):
    rows = _read_csv_rows(path)
    return [
        _chunk(
            chunk_id=f"evidence:{row.get('source_id', '')}",
            source_type="evidence",
            title=f"{row.get('project', '')}: {row.get('document', '')}",
            confidence=row.get("confidence", ""),
            text=" | ".join(
                [
                    row.get("project", ""),
                    row.get("document", ""),
                    row.get("location", ""),
                    row.get("evidence_summary", ""),
                    row.get("confidence", ""),
                ]
            ),
        )
        for row in rows
    ]


def _chunk(chunk_id, source_type, title, confidence, text):
    return {
        "chunk_id": chunk_id,
        "source_type": source_type,
        "title": title,
        "confidence": confidence,
        "text": text,
    }


def _rank_chunks(question, chunks):
    query_terms = _vector_terms(question)
    if not query_terms:
        return []
    document_terms = [_vector_terms(chunk["text"]) for chunk in chunks]
    document_frequency = Counter()
    for terms in document_terms:
        document_frequency.update(set(terms))
    total_documents = max(len(chunks), 1)
    query_vector = _tfidf_vector(query_terms, document_frequency, total_documents)
    ranked = []
    for chunk, terms in zip(chunks, document_terms):
        vector = _tfidf_vector(terms, document_frequency, total_documents)
        score = _cosine_similarity(query_vector, vector)
        if score <= 0:
            continue
        item = dict(chunk)
        item["similarity_score"] = round(score, 4)
        ranked.append(item)
    return sorted(ranked, key=lambda item: (-item["similarity_score"], item["chunk_id"]))


def _tfidf_vector(terms, document_frequency, total_documents):
    term_frequency = Counter(terms)
    vector = {}
    for term, frequency in term_frequency.items():
        inverse_document_frequency = math.log((1 + total_documents) / (1 + document_frequency[term])) + 1
        vector[term] = frequency * inverse_document_frequency
    return vector


def _cosine_similarity(left, right):
    shared = set(left) & set(right)
    numerator = sum(left[term] * right[term] for term in shared)
    left_norm = math.sqrt(sum(value * value for value in left.values()))
    right_norm = math.sqrt(sum(value * value for value in right.values()))
    if not left_norm or not right_norm:
        return 0.0
    return numerator / (left_norm * right_norm)


def _vector_terms(text):
    stopwords = {
        "and",
        "are",
        "for",
        "how",
        "into",
        "is",
        "of",
        "or",
        "the",
        "to",
        "what",
        "which",
        "with",
    }
    normalized = "".join(char.lower() if char.isalnum() else " " for char in str(text))
    return [term for term in normalized.split() if len(term) > 1 and term not in stopwords]


def _draft_vector_answer(question, ranked_chunks):
    if not ranked_chunks:
        return "Vector RAG baseline did not retrieve relevant chunks for this question."
    top_titles = "; ".join(chunk["title"] for chunk in ranked_chunks[:3] if chunk["title"])
    source_types = ", ".join(sorted({chunk["source_type"] for chunk in ranked_chunks}))
    return (
        f"Vector RAG baseline retrieved semantically similar chunks for: {question}. "
        f"Top retrieved context: {top_titles}. "
        f"Retrieved source types: {source_types}. "
        "This baseline summarizes nearby text chunks only; it does not explicitly follow cause/effect/detection/mitigation graph relations."
    )


def _read_csv_rows(path):
    with Path(path).open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


class LiveGraphRagHandler(BaseHTTPRequestHandler):
    server_version = "IWMGraphRAGLive/0.1"

    def do_OPTIONS(self):
        self._send_empty(204)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/health":
            self._send_json({"status": "ok"})
            return
        self._serve_static(parsed.path)

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path != "/api/ask":
            self._send_json({"error": "Not found"}, status=404)
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            request = parse_ask_body(self.rfile.read(length))
            payload = ask_graph_rag(request["question"])
        except ValueError as exc:
            self._send_json({"error": str(exc)}, status=400)
            return
        except Exception as exc:  # Keep API errors visible to the demo operator.
            self._send_json({"error": str(exc)}, status=500)
            return

        self._send_json(payload)

    def _serve_static(self, request_path):
        if request_path in {"", "/"}:
            file_path = FRONTEND_DIST / "index.html"
        else:
            relative = Path(unquote(request_path).lstrip("/"))
            file_path = (FRONTEND_DIST / relative).resolve()
            if not str(file_path).startswith(str(FRONTEND_DIST.resolve())):
                self._send_json({"error": "Invalid path"}, status=400)
                return
            if not file_path.exists():
                file_path = FRONTEND_DIST / "index.html"

        if not file_path.exists():
            self._send_json(
                {
                    "error": "Frontend build not found. Run pnpm build in live_graphrag_demo/frontend first."
                },
                status=404,
            )
            return

        content_type = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
        data = file_path.read_bytes()
        self.send_response(200)
        self._send_common_headers(content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _send_json(self, payload, status=200):
        data = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(status)
        self._send_common_headers("application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _send_empty(self, status):
        self.send_response(status)
        self._send_common_headers("text/plain")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _send_common_headers(self, content_type):
        self.send_header("Content-Type", content_type)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def log_message(self, format, *args):
        print(f"[live-graphrag] {self.address_string()} - {format % args}")


def run(host="127.0.0.1", port=8765):
    server = ThreadingHTTPServer((host, port), LiveGraphRagHandler)
    print(f"Live GraphRAG demo: http://{host}:{port}/")
    print("Press Ctrl+C to stop.")
    server.serve_forever()


if __name__ == "__main__":
    port = int(os.environ.get("LIVE_GRAPHRAG_PORT", "8765"))
    run(port=port)
