# GraphRAG FMEA UI Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a local React TypeScript demo UI that shows GraphRAG retrieval, graph traversal, evidence, LLM answer, and structured FMEA output.

**Architecture:** The UI is a static Vite app under `outputs/iwm_graph_rag_pipeline/ui`. It loads the existing Graph RAG JSON artifacts from `public/data`, maps them into Cytoscape nodes/edges, and renders a three-column dashboard: graph explorer, answer, and FMEA record.

**Tech Stack:** React, TypeScript, Vite, Cytoscape.js, lucide-react, local JSON files.

---

### Task 1: Project Skeleton

**Files:**
- Create: `outputs/iwm_graph_rag_pipeline/ui/package.json`
- Create: `outputs/iwm_graph_rag_pipeline/ui/index.html`
- Create: `outputs/iwm_graph_rag_pipeline/ui/tsconfig.json`
- Create: `outputs/iwm_graph_rag_pipeline/ui/vite.config.ts`

- [ ] Create a Vite React TypeScript app shell with dependencies on `@vitejs/plugin-react`, `vite`, `typescript`, `react`, `react-dom`, `cytoscape`, and `lucide-react`.
- [ ] Configure the dev server on port `5173`.

### Task 2: Data Fixtures

**Files:**
- Create: `outputs/iwm_graph_rag_pipeline/ui/public/data/sample_igbt_llm_output.json`
- Create: `outputs/iwm_graph_rag_pipeline/ui/public/data/sample_position_sensor_llm_output.json`

- [ ] Copy the two generated LLM output JSON files from `outputs/iwm_graph_rag_pipeline/output`.
- [ ] Keep fixtures static for the first PoC, with the app structured so a future API can return the same shape.

### Task 3: Dashboard Components

**Files:**
- Create: `outputs/iwm_graph_rag_pipeline/ui/src/main.tsx`
- Create: `outputs/iwm_graph_rag_pipeline/ui/src/App.tsx`
- Create: `outputs/iwm_graph_rag_pipeline/ui/src/types.ts`
- Create: `outputs/iwm_graph_rag_pipeline/ui/src/styles.css`

- [ ] Implement `QuestionPanel`, `GraphExplorer`, `AnswerPanel`, `FmeaRecordPanel`, and `EvidencePanel`.
- [ ] Use Cytoscape.js with zoom, pan, drag, fit, reset, expand, collapse, and highlighted path styling.
- [ ] Make node and edge click interactions show detail in an inspector inside the graph panel.
- [ ] Render S/O/D as chips and RPN as a prominent value.

### Task 4: Verification

**Files:**
- Modify: none beyond UI files.

- [ ] Run `npm install`.
- [ ] Run `npm run build`.
- [ ] Start the dev server and confirm the app URL.
- [ ] Fix build or rendering errors before final response.
