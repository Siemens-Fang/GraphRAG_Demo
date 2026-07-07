# IWM Graph RAG Pipeline Demo

## Purpose

This is a lightweight local Graph RAG pipeline for the IWM knowledge graph.

It reads the expanded graph CSV files, links a user question to a likely graph node, traverses related graph context, attaches evidence, and returns a JSON payload with:

- matched graph node
- answer draft
- graph paths
- supporting evidence
- confidence summary
- FMEA candidate row when available

This version is intentionally CSV-backed so it can run without Neo4j credentials or LLM API keys. Neo4j can still be used for visualization.

## Files

- `iwm_graph_rag.py`: CSV-backed Graph RAG retrieval pipeline and CLI.
- `generate_expanded_graph.py`: reproducible generator for the expanded graph CSV files.
- `tests/test_pipeline.py`: unit tests for graph loading, entity routing, retrieval, and FMEA payload.
- `sample_position_sensor_output.json`: sample CLI output.

## Run Tests

From the workspace root:

```powershell
& 'C:\Users\z0050sxv\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' -m unittest discover -s outputs\iwm_graph_rag_pipeline\tests -v
```

## Regenerate Expanded Graph CSV

```powershell
& 'C:\Users\z0050sxv\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' outputs\iwm_graph_rag_pipeline\generate_expanded_graph.py
```

## Ask a Question

```powershell
& 'C:\Users\z0050sxv\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' outputs\iwm_graph_rag_pipeline\iwm_graph_rag.py "Position sensor failure detection and mitigation"
```

## Generate a Grounded Answer

Use `--generate` to add two extra JSON fields:

- `grounded_prompt`: the prompt/context package that would be sent to an LLM.
- `generated_answer`: a local deterministic answer generated from the graph payload, unless `--llm` is used.

```powershell
& 'C:\Users\z0050sxv\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' outputs\iwm_graph_rag_pipeline\iwm_graph_rag.py "Position sensor failure detection and mitigation" --generate
```

Write output to JSON:

```powershell
& 'C:\Users\z0050sxv\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' outputs\iwm_graph_rag_pipeline\iwm_graph_rag.py "Create FMEA row for IGBT cooling failure" --generate --output outputs\iwm_graph_rag_pipeline\sample_igbt_generated_output.json
```

## Use Siemens LLM Gateway

`--llm` sends the grounded prompt to a Siemens LLM Gateway chat-completions endpoint and writes the response into `generated_answer`.

The CLI automatically reads `.env` from the current directory or this pipeline directory before creating the LLM client. Keep that file local and do not commit it.

Recommended `.env` format:

```text
SIEMENS_LLM_ENDPOINT=https://llm.sdc.siemens.cloud
SIEMENS_LLM_API_KEY=<paste your API key here>
SIEMENS_LLM_MODEL=<model or deployment name from your Siemens subscription>
SIEMENS_LLM_CHAT_PATH=/v1/chat/completions
SIEMENS_LLM_API_KEY_HEADER=x-api-key
```

The loader also accepts simple aliases such as `EndpointURL=...`, `API_KEY=...`, and `MODEL=...`.
For the Siemens gateway, `x-api-key` is the expected API-key header. Use `SIEMENS_LLM_API_KEY_HEADER=Authorization` only for a different OpenAI-compatible endpoint that expects bearer authentication.

Run:

```powershell
& 'C:\Users\z0050sxv\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' outputs\iwm_graph_rag_pipeline\iwm_graph_rag.py "Create FMEA row for IGBT cooling failure" --llm --output outputs\iwm_graph_rag_pipeline\sample_igbt_llm_output.json
```

Use a specific `.env` file if needed:

```powershell
& 'C:\Users\z0050sxv\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' outputs\iwm_graph_rag_pipeline\iwm_graph_rag.py "Create FMEA row for IGBT cooling failure" --llm --env-file outputs\iwm_graph_rag_pipeline\.env
```

The default chat path is `/v1/chat/completions`, which matches OpenAI-compatible gateways. If the Siemens subscription page shows a different path, pass it explicitly:

```powershell
& 'C:\Users\z0050sxv\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' outputs\iwm_graph_rag_pipeline\iwm_graph_rag.py "Position sensor failure detection and mitigation" --llm --chat-path "<gateway chat path>"
```

If the subscription page shows an Azure/OpenAI deployment-style path, use `{deployment}` as a placeholder:

```text
SIEMENS_LLM_MODEL=<exact deployment name from Siemens subscription>
SIEMENS_LLM_CHAT_PATH=/openai/deployments/{deployment}/chat/completions?api-version=<api version>
```

`DeploymentNotFound` means the API key reached the gateway, but `SIEMENS_LLM_MODEL` does not match a deployed model/deployment for that subscription, or the chat path does not match the subscription URL.

You can also pass the model without an environment variable:

```powershell
& 'C:\Users\z0050sxv\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' outputs\iwm_graph_rag_pipeline\iwm_graph_rag.py "Position sensor failure detection and mitigation" --llm --model "<model or deployment name>"
```

For offline demos, keep using `--generate` without `--llm`; it uses the deterministic local generator and does not require credentials.

## Run the GraphRAG FMEA UI

The React demo UI is in `ui/`. It uses the generated JSON files in `ui/public/data/`.

```powershell
cd outputs\iwm_graph_rag_pipeline\ui
$env:Path = "C:\Users\z0050sxv\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin;" + $env:Path
& "C:\Users\z0050sxv\.cache\codex-runtimes\codex-primary-runtime\dependencies\bin\pnpm.cmd" install
& "C:\Users\z0050sxv\.cache\codex-runtimes\codex-primary-runtime\dependencies\bin\pnpm.cmd" run dev
```

Open:

```text
http://127.0.0.1:5173/
```

Build check:

```powershell
& "C:\Users\z0050sxv\.cache\codex-runtimes\codex-primary-runtime\dependencies\bin\pnpm.cmd" run build
```
