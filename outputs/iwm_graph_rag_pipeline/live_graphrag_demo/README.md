# Live GraphRAG FMEA Demo

This folder is separate from the static `ui/` demo.

The live demo runs:

```text
React UI -> /api/ask -> Python GraphRAG pipeline -> Siemens LLM Gateway -> UI update
```

The API key stays server-side in `../.env`; it is never sent to the browser.

## Build Frontend

```powershell
cd "C:\Users\z0050sxv\Documents\Codex\2026-06-24\c-users-z0050sxv-onedrive-siemens-ag\outputs\iwm_graph_rag_pipeline\live_graphrag_demo\frontend"
$env:Path = "C:\Users\z0050sxv\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin;" + $env:Path
& "C:\Users\z0050sxv\.cache\codex-runtimes\codex-primary-runtime\dependencies\bin\pnpm.cmd" install
& "C:\Users\z0050sxv\.cache\codex-runtimes\codex-primary-runtime\dependencies\bin\pnpm.cmd" run build
```

## Run Integrated Live Demo

```powershell
cd "C:\Users\z0050sxv\Documents\Codex\2026-06-24\c-users-z0050sxv-onedrive-siemens-ag\outputs\iwm_graph_rag_pipeline\live_graphrag_demo"
& "C:\Users\z0050sxv\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" server.py
```

Open:

```text
http://127.0.0.1:8765/
```

## Test

```powershell
& "C:\Users\z0050sxv\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" -m unittest discover -s tests -v
```
