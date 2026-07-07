import cytoscape, { Core, EventObject, NodeSingular } from "cytoscape";
import {
  BadgeCheck,
  BookOpen,
  BrainCircuit,
  CircleDot,
  Download,
  FileQuestion,
  Focus,
  GitBranch,
  Loader2,
  MessageSquareText,
  Minus,
  Network,
  Plus,
  RotateCcw,
  Search,
  ShieldCheck,
  TableProperties
} from "lucide-react";
import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import type { Confidence, Evidence, FmeaRow, GraphEdge, GraphNode, GraphRagPayload, SelectionInfo, VectorRagPayload } from "./types";

const CASES = [
  {
    id: "igbt",
    label: "IGBT cooling failure",
    question: "What happens if the IGBT cooling system fails?"
  },
  {
    id: "position",
    label: "Position sensor failure",
    question: "How is position sensor failure detected and mitigated?"
  }
];

const EXAMPLE_QUESTIONS = [
  "What happens if the IGBT cooling system fails?",
  "How is position sensor failure detected and mitigated?"
];

const confidenceLabels: Record<string, string> = {
  observed: "Observed",
  observed_presumed: "Observed / Presumed",
  simulated: "Simulated",
  synthetic_demo: "Synthetic Demo",
  observed_plus_synthetic: "Observed + Synthetic",
  simulated_plus_observed: "Simulated + Observed"
};

export default function App() {
  const [graphPayload, setGraphPayload] = useState<GraphRagPayload | null>(null);
  const [answerPayload, setAnswerPayload] = useState<GraphRagPayload | null>(null);
  const [question, setQuestion] = useState("");
  const [activeQuestion, setActiveQuestion] = useState("");
  const [selection, setSelection] = useState<SelectionInfo>(null);
  const [bottomTab, setBottomTab] = useState<"path" | "docs" | "reasoning" | "cypher">("path");
  const [isAsking, setIsAsking] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [resultPanels, setResultPanels] = useState({ answer: false, fmea: false, vector: false });
  const visibleResultCount = answerPayload
    ? [resultPanels.answer, resultPanels.fmea, resultPanels.vector].filter(Boolean).length
    : 0;
  const resultPanelOpen = visibleResultCount > 0;

  useEffect(() => {
    fetch("/data/graph_overview.json")
      .then((response) => response.json())
      .then((payload) => setGraphPayload(payload as GraphRagPayload));
  }, []);

  async function ask() {
    const liveQuestion = question.trim();
    if (!liveQuestion) {
      setError("Please enter a GraphRAG question or choose an example.");
      return;
    }
    setActiveQuestion(liveQuestion);
    setIsAsking(true);
    setError(null);
    setSelection(null);
    try {
      const response = await fetch("/api/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: liveQuestion })
      });
      const result = await response.json();
      if (!response.ok) {
        throw new Error(result.error || `GraphRAG request failed with HTTP ${response.status}`);
      }
      setAnswerPayload(result as GraphRagPayload);
      setResultPanels({ answer: true, fmea: true, vector: false });
    } catch (err) {
      setError(err instanceof Error ? err.message : "GraphRAG request failed.");
    } finally {
      setIsAsking(false);
    }
  }

  if (!graphPayload) {
    return (
      <main className="app app-loading">
        <div className="loading-panel">
          <Network size={28} />
          <span>Loading GraphRAG demo data</span>
        </div>
      </main>
    );
  }

  return (
    <main className="app">
      <QuestionPanel
        question={question}
        setQuestion={setQuestion}
        onAsk={ask}
        isAsking={isAsking}
        resultPanels={resultPanels}
        toggleResultPanel={(panel) => {
          if (!answerPayload) return;
          setResultPanels((current) => ({ ...current, [panel]: !current[panel] }));
        }}
        hasAnswer={Boolean(answerPayload)}
      />
      {error ? <div className="error-banner">{error}</div> : null}

      <section className={`demo-shell ${resultPanelOpen ? "with-side-panel" : "graph-only"}`}>
        <GraphExplorer
          graphPayload={graphPayload}
          answerPayload={answerPayload}
          selection={selection}
          setSelection={setSelection}
        />
        {resultPanelOpen && answerPayload ? (
          <aside className={`result-side-panel result-panel-count-${visibleResultCount}`}>
            {resultPanels.answer ? <AnswerPanel payload={answerPayload} question={activeQuestion} /> : null}
            {resultPanels.vector && answerPayload.vector_rag ? <VectorRagPanel payload={answerPayload.vector_rag} /> : null}
            {resultPanels.fmea ? <FmeaRecordPanel row={answerPayload.fmea_rows[0]} payload={answerPayload} /> : null}
          </aside>
        ) : null}
      </section>

      {answerPayload ? (
        <EvidencePanel
          payload={answerPayload}
          activeTab={bottomTab}
          setActiveTab={setBottomTab}
        />
      ) : null}
    </main>
  );
}

function QuestionPanel({
  question,
  setQuestion,
  onAsk,
  isAsking,
  resultPanels,
  toggleResultPanel,
  hasAnswer
}: {
  question: string;
  setQuestion: (value: string) => void;
  onAsk: () => void;
  isAsking: boolean;
  resultPanels: { answer: boolean; fmea: boolean; vector: boolean };
  toggleResultPanel: (panel: "answer" | "fmea" | "vector") => void;
  hasAnswer: boolean;
}) {
  return (
    <section className="question-panel">
      <div className="brand-block">
        <div className="brand-icon"><BrainCircuit size={22} /></div>
        <div>
          <h1>GraphRAG Demo</h1>
        </div>
      </div>
      <div className="question-stack">
        <div className="question-controls">
          <label className="question-input">
            <Search size={18} />
            <input
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter") onAsk();
              }}
              aria-label="GraphRAG question"
            />
          </label>
          <button className="primary-button" onClick={onAsk} disabled={isAsking}>
            {isAsking ? <Loader2 className="spin" size={18} /> : <MessageSquareText size={18} />}
            {isAsking ? "Running" : "Ask"}
          </button>
        </div>
        <div className="example-strip" aria-label="Example questions">
          <span>Examples</span>
          {EXAMPLE_QUESTIONS.map((item) => (
            <button key={item} type="button" onClick={() => setQuestion(item)}>
              {item}
            </button>
          ))}
        </div>
      </div>
      <div className="result-toggles" aria-label="Result panel toggles">
        <button
          className={`side-toggle ${resultPanels.answer ? "active" : ""}`}
          onClick={() => toggleResultPanel("answer")}
          disabled={!hasAnswer}
          aria-pressed={resultPanels.answer}
          title="Toggle Graph RAG answer side panel"
        >
          <MessageSquareText size={18} />
          Graph RAG
        </button>
        <button
          className={`side-toggle ${resultPanels.vector ? "active" : ""}`}
          onClick={() => toggleResultPanel("vector")}
          disabled={!hasAnswer}
          aria-pressed={resultPanels.vector}
          title="Toggle Vector RAG baseline panel"
        >
          <BookOpen size={18} />
          Vector RAG
        </button>
        <button
          className={`side-toggle ${resultPanels.fmea ? "active" : ""}`}
          onClick={() => toggleResultPanel("fmea")}
          disabled={!hasAnswer}
          aria-pressed={resultPanels.fmea}
          title="Toggle FMEA record side panel"
        >
          <TableProperties size={18} />
          FMEA Record
        </button>
      </div>
    </section>
  );
}

function GraphExplorer({
  graphPayload,
  answerPayload,
  selection,
  setSelection
}: {
  graphPayload: GraphRagPayload;
  answerPayload: GraphRagPayload | null;
  selection: SelectionInfo;
  setSelection: (selection: SelectionInfo) => void;
}) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const cyRef = useRef<Core | null>(null);
  const [pathOnly, setPathOnly] = useState(false);

  const highlightedKeys = useMemo(() => {
    const nodeLabels = new Set<string>();
    const edgeKeys = new Set<string>();
    for (const path of answerPayload?.graph_paths ?? []) {
      nodeLabels.add(path.source);
      nodeLabels.add(path.target);
      edgeKeys.add(`${path.source}|${path.relation}|${path.target}`);
    }
    return { nodeLabels, edgeKeys, matchedNodeId: answerPayload?.matched_node.node_id };
  }, [answerPayload]);

  useEffect(() => {
    if (!containerRef.current) return;
    const elements = buildElements(graphPayload, highlightedKeys);
    const cy = cytoscape({
      container: containerRef.current,
      elements,
      wheelSensitivity: 0.18,
      minZoom: 0.45,
      maxZoom: 2.4,
      layout: { name: "preset", fit: true, padding: 44 },
      style: [
        {
          selector: "node",
          style: {
            shape: "ellipse",
            "background-color": "data(color)",
            "border-color": "data(border)",
            "border-width": "data(borderWidth)",
            label: "data(label)",
            color: "#202938",
            "font-size": "10",
            "font-weight": "bold",
            "text-wrap": "wrap",
            "text-max-width": "82",
            "text-valign": "center",
            "text-halign": "center",
            width: "data(size)",
            height: "data(size)",
            "overlay-padding": "8",
            "text-outline-color": "#ffffff",
            "text-outline-width": "1.4px",
            "text-outline-opacity": 0.85
          }
        },
        {
          selector: "edge",
          style: {
            width: "1.3",
            "line-color": "data(color)",
            "target-arrow-color": "data(color)",
            "target-arrow-shape": "triangle",
            "arrow-scale": 0.72,
            "curve-style": "bezier",
            label: "data(relation)",
            "font-size": "9",
            "text-background-color": "#ffffff",
            "text-background-opacity": 0.85,
            "text-background-padding": "3px",
            color: "#6b7280"
          }
        },
        {
          selector: "node.highlight",
          style: {
            "z-index": 20
          }
        },
        {
          selector: "edge.highlight",
          style: {
            "line-color": "#f59e0b",
            "target-arrow-color": "#f59e0b",
            width: "3",
            "z-index": 20
          }
        },
        {
          selector: ".faded",
          style: { opacity: 0.18 }
        },
        {
          selector: ".selected",
          style: {
            "border-width": "4",
            "border-color": "#22d3ee"
          }
        }
      ]
    });
    cy.fit(undefined, 28);

    cy.on("tap", "node", (event: EventObject) => {
      const node = event.target as NodeSingular;
      const nodeId = node.data("nodeId") as string;
      const graphNode = graphPayload.nodes.find((item) => item.node_id === nodeId);
      if (graphNode) {
        cy.elements().removeClass("selected");
        node.addClass("selected");
        setSelection({ kind: "node", node: graphNode });
      }
    });
    cy.on("tap", "edge", (event: EventObject) => {
      const edgeId = event.target.data("edgeId") as string;
      const graphEdge = graphPayload.edges.find((item) => item.edge_id === edgeId);
      if (graphEdge) {
        cy.elements().removeClass("selected");
        event.target.addClass("selected");
        setSelection({ kind: "edge", edge: graphEdge });
      }
    });
    cy.on("tap", (event: EventObject) => {
      if (event.target === cy) {
        cy.elements().removeClass("selected");
        setSelection(null);
      }
    });

    cyRef.current = cy;
    return () => {
      cy.destroy();
      cyRef.current = null;
    };
  }, [graphPayload, highlightedKeys, setSelection]);

  useEffect(() => {
    const cy = cyRef.current;
    if (!cy) return;
    if (pathOnly) {
      cy.elements().addClass("faded");
      cy.elements(".highlight").removeClass("faded");
    } else {
      cy.elements().removeClass("faded");
    }
  }, [pathOnly, graphPayload]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      cyRef.current?.resize();
    }, 0);
    return () => window.clearTimeout(timer);
  }, [Boolean(selection)]);

  function runLayout() {
    cyRef.current?.layout({
      name: "cose",
      animate: true,
      animationDuration: 550,
      nodeRepulsion: 32000,
      idealEdgeLength: 210,
      nodeOverlap: 24,
      componentSpacing: 120,
      gravity: 0.35,
      padding: 48,
      randomize: false
    }).run();
  }

  function fit() {
    cyRef.current?.fit(undefined, 34);
  }

  function zoom(delta: number) {
    const cy = cyRef.current;
    if (!cy) return;
    cy.zoom({
      level: Math.max(0.45, Math.min(2.4, cy.zoom() + delta)),
      renderedPosition: { x: cy.width() / 2, y: cy.height() / 2 }
    });
  }

  return (
    <section className="panel graph-panel">
      <PanelHeader
        icon={<Network size={18} />}
        title="Knowledge Graph Explorer"
        subtitle="Highlighted nodes and relationships are the GraphRAG evidence path"
      />
      <div className="graph-toolbar" aria-label="Graph toolbar">
        <IconButton label="Zoom in" onClick={() => zoom(0.18)} icon={<Plus size={16} />} />
        <IconButton label="Zoom out" onClick={() => zoom(-0.18)} icon={<Minus size={16} />} />
        <IconButton label="Fit graph" onClick={fit} icon={<Focus size={16} />} text="Fit" />
        <IconButton label="Reset layout" onClick={runLayout} icon={<RotateCcw size={16} />} text="Reset" />
        <IconButton
          label="Highlight evidence path"
          onClick={() => answerPayload ? setPathOnly(!pathOnly) : undefined}
          icon={<GitBranch size={16} />}
          text={pathOnly ? "Show all" : "Path"}
          disabled={!answerPayload}
        />
      </div>
      <div className={`graph-workspace ${selection ? "with-inspector" : "without-inspector"}`}>
        {selection ? <GraphInspector selection={selection} payload={answerPayload ?? graphPayload} /> : null}
        <div className="graph-stage" ref={containerRef} />
      </div>
    </section>
  );
}

function AnswerPanel({ payload, question }: { payload: GraphRagPayload; question: string }) {
  return (
    <section className="panel answer-panel">
      <PanelHeader
        icon={<MessageSquareText size={18} />}
        title="Graph RAG Answer"
      />
      <div className="question-echo">
        <FileQuestion size={16} />
        <span>{question}</span>
      </div>
      <MarkdownBlock text={payload.generated_answer ?? payload.answer} />
    </section>
  );
}

function FmeaRecordPanel({ row, payload }: { row?: FmeaRow; payload: GraphRagPayload }) {
  const jsonHref = `data:application/json;charset=utf-8,${encodeURIComponent(JSON.stringify(payload, null, 2))}`;
  return (
    <section className="panel fmea-panel">
      <PanelHeader
        icon={<TableProperties size={18} />}
        title="FMEA Record"
        subtitle="Structured output from graph-grounded answer"
      />
      {!row ? (
        <>
          <div className="empty-result">
            <TableProperties size={20} />
            <strong>No FMEA row retrieved</strong>
            <p>This question returned graph evidence and confidence labels, but it did not match a specific FMEA candidate row.</p>
          </div>
          <a className="export-link" href={jsonHref} download="graphrag_payload.json">
            <Download size={16} />
            JSON payload
          </a>
          <div className="confidence-summary">
            {Object.entries(payload.confidence_summary).map(([key, value]) => (
              <span key={key} className={`mini-pill ${confidenceClass(key)}`}>{confidenceLabel(key)}: {value}</span>
            ))}
          </div>
        </>
      ) : (
        <>
      <div className="case-card">
        <span className="label">Case ID</span>
        <strong>{row.case_id}</strong>
      </div>
      <RecordField label="Item" value={row.item} />
      <RecordField label="Function" value={row.function} />
      <RecordField label="Failure Mode" value={row.failure_mode} />
      <RecordList label="Potential Cause" value={row.cause} />
      <RecordList label="Potential Effect" value={row.effect} />
      <div className="score-grid">
        <ScoreChip label="S" value={row.s} tone="high" />
        <ScoreChip label="O" value={row.o} tone="medium" />
        <ScoreChip label="D" value={row.d} tone="medium" />
      </div>
      <div className="rpn-card">
        <span>RPN</span>
        <strong>{row.rpn}</strong>
      </div>
      <RecordList label="Recommended Action" value={row.mitigation} />
      <div className="confidence-card">
        <ShieldCheck size={16} />
        <span>{confidenceLabel(row.confidence)}</span>
      </div>
      <a className="export-link" href={jsonHref} download={`${row.case_id || "graphrag"}_payload.json`}>
        <Download size={16} />
        JSON payload
      </a>
      <div className="confidence-summary">
        {Object.entries(payload.confidence_summary).map(([key, value]) => (
          <span key={key} className={`mini-pill ${confidenceClass(key)}`}>{confidenceLabel(key)}: {value}</span>
        ))}
      </div>
        </>
      )}
    </section>
  );
}

function VectorRagPanel({ payload }: { payload: VectorRagPayload }) {
  return (
    <section className="panel vector-panel">
      <PanelHeader
        icon={<BookOpen size={18} />}
        title="Vector RAG Answer"
      />
      <div className="vector-note">
        <CircleDot size={15} />
        <span>{payload.note}</span>
      </div>
      {payload.generated_answer_error ? (
        <div className="error-banner compact">{payload.generated_answer_error}</div>
      ) : null}
      <div className="vector-answer-block">
        <h3>1) LLM Answer</h3>
        <MarkdownBlock text={stripLeadingDirectAnswerHeading(payload.generated_answer ?? payload.answer)} />
      </div>
      <div className="vector-chunk-list">
        <h3>2) Retrieved Chunks</h3>
        {payload.chunks.map((chunk) => (
          <article className="vector-chunk" key={chunk.chunk_id}>
            <div>
              <strong>{chunk.title || chunk.chunk_id}</strong>
              <span>{chunk.source_type} | score {chunk.similarity_score}</span>
            </div>
            <p>{chunk.text}</p>
            {chunk.confidence ? <span className={`mini-pill ${confidenceClass(chunk.confidence)}`}>{confidenceLabel(chunk.confidence)}</span> : null}
          </article>
        ))}
      </div>
    </section>
  );
}

function EvidencePanel({
  payload,
  activeTab,
  setActiveTab
}: {
  payload: GraphRagPayload;
  activeTab: "path" | "docs" | "reasoning" | "cypher";
  setActiveTab: (tab: "path" | "docs" | "reasoning" | "cypher") => void;
}) {
  const tabs = [
    { id: "path", label: "Evidence Path", icon: <GitBranch size={16} /> },
    { id: "docs", label: "Retrieved Documents", icon: <BookOpen size={16} /> },
    { id: "reasoning", label: "GraphRAG Reasoning", icon: <BrainCircuit size={16} /> },
    { id: "cypher", label: "Cypher Query", icon: <CircleDot size={16} /> }
  ] as const;

  return (
    <section className="evidence-panel">
      <div className="tab-list">
        {tabs.map((tab) => (
          <button key={tab.id} className={activeTab === tab.id ? "active" : ""} onClick={() => setActiveTab(tab.id)}>
            {tab.icon}
            {tab.label}
          </button>
        ))}
      </div>
      <div className="tab-body">
        {activeTab === "path" && <EvidencePath payload={payload} />}
        {activeTab === "docs" && <DocumentList evidence={payload.evidence} />}
        {activeTab === "reasoning" && <ReasoningStepper />}
        {activeTab === "cypher" && <CypherSnippet payload={payload} />}
      </div>
    </section>
  );
}

function EvidencePath({ payload }: { payload: GraphRagPayload }) {
  return (
    <div className="path-ribbon">
      {payload.graph_paths.map((item, index) => (
        <div className="path-segment" key={`${item.source}-${item.relation}-${item.target}-${index}`}>
          <span className={`path-node ${confidenceClass(item.confidence)}`}>{item.source}</span>
          <span className="path-relation">{item.relation}</span>
          <span className={`path-node ${confidenceClass(item.confidence)}`}>{item.target}</span>
        </div>
      ))}
    </div>
  );
}

function DocumentList({ evidence }: { evidence: Evidence[] }) {
  return (
    <div className="document-grid">
      {evidence.map((item) => (
        <article className="document-card" key={item.source_id}>
          <div>
            <BadgeCheck size={16} />
            <strong>{item.document}</strong>
          </div>
          <p>{item.evidence_summary}</p>
          <span className={`mini-pill ${confidenceClass(item.confidence)}`}>{item.project} | {item.location} | {confidenceLabel(item.confidence)}</span>
        </article>
      ))}
    </div>
  );
}

function ReasoningStepper() {
  const steps = ["Question", "Retrieve Nodes", "Expand Relationships", "Rank Evidence", "Retrieve Documents", "LLM", "Generate FMEA"];
  return (
    <div className="stepper">
      {steps.map((step, index) => (
        <div className="step" key={step}>
          <span>{index + 1}</span>
          <strong>{step}</strong>
        </div>
      ))}
    </div>
  );
}

function CypherSnippet({ payload }: { payload: GraphRagPayload }) {
  const query = `MATCH p = (fm:IWMNode)-[*1..4]-(n)\nWHERE fm.node_id = '${payload.matched_node.node_id}'\nRETURN p\nLIMIT 80;`;
  return <pre className="cypher-block">{query}</pre>;
}

function GraphInspector({ selection, payload }: { selection: NonNullable<SelectionInfo>; payload: GraphRagPayload }) {
  if (selection.kind === "node") {
    const relatedEvidence = evidenceFor(selection.node.source_ids, payload.evidence);
    const connected = payload.edges
      .filter((edge) => edge.source === selection.node.node_id || edge.target === selection.node.node_id)
      .slice(0, 5);
    return (
      <aside className="graph-inspector">
        <h3>{selection.node.label}</h3>
        <span className={`mini-pill ${confidenceClass(selection.node.confidence)}`}>{selection.node.node_type} | {confidenceLabel(selection.node.confidence)}</span>
        <p>{selection.node.description}</p>
        <h4>Related Documents</h4>
        {relatedEvidence.map((item) => <small key={item.source_id}>{item.project}: {item.document}</small>)}
        <h4>Connected Nodes</h4>
        {connected.map((edge) => <small key={edge.edge_id}>{`${edge.relation}: ${edge.source} -> ${edge.target}`}</small>)}
      </aside>
    );
  }
  return (
    <aside className="graph-inspector">
      <h3>{selection.edge.relation}</h3>
      <span className={`mini-pill ${confidenceClass(selection.edge.confidence)}`}>{confidenceLabel(selection.edge.confidence)}</span>
      <p>{selection.edge.description}</p>
      <small>Source: {labelForNode(selection.edge.source, payload.nodes)}</small>
      <small>Target: {labelForNode(selection.edge.target, payload.nodes)}</small>
    </aside>
  );
}

function PanelHeader({ icon, title, subtitle }: { icon: ReactNode; title: string; subtitle?: string }) {
  return (
    <header className="panel-header">
      <div className="panel-title">
        {icon}
        <h2>{title}</h2>
      </div>
      {subtitle ? <p>{subtitle}</p> : null}
    </header>
  );
}

function IconButton({
  label,
  icon,
  text,
  onClick,
  disabled = false
}: {
  label: string;
  icon: ReactNode;
  text?: string;
  onClick: () => void;
  disabled?: boolean;
}) {
  return (
    <button className="icon-button" onClick={onClick} title={label} aria-label={label} disabled={disabled}>
      {icon}
      {text ? <span>{text}</span> : null}
    </button>
  );
}

function MarkdownBlock({ text }: { text: string }) {
  return (
    <div className="markdown-block">
      {text.split("\n").map((line, index) => {
        if (!line.trim()) return <div className="md-space" key={index} />;
        if (/^\d+\)/.test(line)) return <h3 key={index}>{normalizeNumberedHeading(line)}</h3>;
        if (line.startsWith("- ")) return <p className="bullet-line" key={index}>{line.slice(2)}</p>;
        return <p key={index}>{line}</p>;
      })}
    </div>
  );
}

function normalizeNumberedHeading(line: string) {
  if (/^1\)\s*Direct answer\b/i.test(line)) return "1) LLM Answer";
  return line;
}

function stripLeadingDirectAnswerHeading(text: string) {
  return text
    .split("\n")
    .filter((line, index) => !(index === 0 && /^1?\)?\s*Direct answer\b/i.test(line.trim())))
    .join("\n")
    .trim();
}

function RecordField({ label, value }: { label: string; value: string }) {
  return (
    <div className="record-field">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function RecordList({ label, value }: { label: string; value: string }) {
  const items = value.split(/,\s+|;\s+/).filter(Boolean);
  return (
    <div className="record-field">
      <span>{label}</span>
      <ul>
        {items.map((item) => <li key={item}>{item}</li>)}
      </ul>
    </div>
  );
}

function ScoreChip({ label, value, tone }: { label: string; value: string; tone: "high" | "medium" }) {
  return (
    <div className={`score-chip ${tone}`}>
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function buildElements(payload: GraphRagPayload, highlighted: { nodeLabels: Set<string>; edgeKeys: Set<string>; matchedNodeId?: string }) {
  const positions = graphPositions(payload);
  const nodes = payload.nodes.map((node) => {
    const isMatched = node.node_id === highlighted.matchedNodeId;
    const isHighlight = highlighted.nodeLabels.has(node.label);
    return {
      data: {
        id: node.node_id,
        nodeId: node.node_id,
        label: node.label,
        color: nodeColor(node),
        border: isMatched ? "#22d3ee" : "#ffffff",
        borderWidth: isMatched ? 3 : 0,
        size: isMatched ? 48 : isHighlight ? 42 : 38
      },
      position: positions.get(node.node_id),
      classes: isHighlight ? "highlight" : ""
    };
  });
  const edges = payload.edges.map((edge) => {
    const source = payload.nodes.find((node) => node.node_id === edge.source);
    const target = payload.nodes.find((node) => node.node_id === edge.target);
    const sourceLabel = source?.label ?? edge.source;
    const targetLabel = target?.label ?? edge.target;
    const edgeKey = `${sourceLabel}|${edge.relation}|${targetLabel}`;
    const isHighlight = highlighted.edgeKeys.has(edgeKey);
    return {
      data: {
        id: edge.edge_id,
        edgeId: edge.edge_id,
        source: edge.source,
        target: edge.target,
        relation: edge.relation,
        color: isHighlight ? "#f59e0b" : confidenceColor(edge.confidence)
      },
      classes: isHighlight ? "highlight" : ""
    };
  });
  return [...nodes, ...edges];
}

function graphPositions(payload: GraphRagPayload) {
  const positions = new Map<string, { x: number; y: number }>();
  const center = { x: 330, y: 265 };
  const matchedId = payload.matched_node.node_id;
  positions.set(matchedId, center);

  if (payload.graph_paths.length === 0) {
    const typeRank: Record<string, number> = {
      System: 0,
      Subsystem: 1,
      Component: 2,
      Function: 2,
      ControlLogic: 2,
      DetectionMethod: 3,
      Mitigation: 3,
      FailureMode: 3,
      FailureCause: 4,
      FailureEffect: 4
    };
    const groups = new Map<number, GraphNode[]>();
    payload.nodes
      .filter((node) => node.node_id !== matchedId)
      .forEach((node) => {
        const rank = typeRank[node.node_type] ?? 4;
        groups.set(rank, [...(groups.get(rank) ?? []), node]);
      });
    const ringRadius: Record<number, number> = { 1: 135, 2: 250, 3: 365, 4: 480 };
    for (const [rank, nodes] of groups) {
      const radius = ringRadius[rank] ?? 480;
      nodes.forEach((node, index) => {
        const angle = (-Math.PI / 2) + (index * Math.PI * 2) / Math.max(nodes.length, 1);
        positions.set(node.node_id, {
          x: center.x + Math.cos(angle) * radius,
          y: center.y + Math.sin(angle) * radius
        });
      });
    }
    return positions;
  }

  const semanticSlots: Record<string, { x: number; y: number }> = {
    Component: { x: 150, y: 265 },
    Function: { x: 92, y: 118 },
    FailureCause: { x: 540, y: 118 },
    FailureEffect: { x: 540, y: 405 },
    DetectionMethod: { x: 118, y: 410 },
    Mitigation: { x: 330, y: 448 },
    Subsystem: { x: 150, y: 130 },
    ControlLogic: { x: 520, y: 265 }
  };

  const usedSlots = new Set<string>();
  const primaryIds: string[] = [];
  for (const path of payload.graph_paths) {
    const source = payload.nodes.find((node) => node.label === path.source);
    const target = payload.nodes.find((node) => node.label === path.target);
    if (source?.node_id && source.node_id !== matchedId && !primaryIds.includes(source.node_id)) primaryIds.push(source.node_id);
    if (target?.node_id && target.node_id !== matchedId && !primaryIds.includes(target.node_id)) primaryIds.push(target.node_id);
  }

  primaryIds.forEach((nodeId, index) => {
    const node = payload.nodes.find((item) => item.node_id === nodeId);
    const slotKey = node?.node_type ?? "";
    const slot = semanticSlots[slotKey];
    if (slot && !usedSlots.has(slotKey)) {
      positions.set(nodeId, slot);
      usedSlots.add(slotKey);
      return;
    }
    const angle = (-Math.PI / 2) + (index * Math.PI * 2) / Math.max(primaryIds.length, 1);
    positions.set(nodeId, { x: center.x + Math.cos(angle) * 245, y: center.y + Math.sin(angle) * 185 });
  });

  const remaining = payload.nodes.filter((node) => !positions.has(node.node_id));
  remaining.forEach((node, index) => {
    const angle = (-Math.PI / 2) + (index * Math.PI * 2) / Math.max(remaining.length, 1);
    positions.set(node.node_id, {
      x: center.x + Math.cos(angle) * 455,
      y: center.y + Math.sin(angle) * 335
    });
  });
  return positions;
}

function nodeColor(node: GraphNode) {
  if (node.node_type === "FailureMode") return "#f6a04d";
  if (node.node_type === "Evidence") return "#f6a04d";
  return "#ffb5a6";
}

function confidenceColor(confidence: Confidence) {
  const key = String(confidence);
  if (key.includes("observed")) return "#b7c1cc";
  if (key.includes("simulated")) return "#c4ccd5";
  if (key.includes("synthetic")) return "#c9d1d9";
  return "#c9d1d9";
}

function confidenceClass(confidence: Confidence) {
  const key = String(confidence);
  if (key.includes("observed") && key.includes("synthetic")) return "mixed";
  if (key.includes("observed")) return "observed";
  if (key.includes("simulated")) return "simulated";
  if (key.includes("synthetic")) return "synthetic";
  return "neutral";
}

function confidenceLabel(confidence: Confidence) {
  return confidenceLabels[String(confidence)] ?? String(confidence).replaceAll("_", " ");
}

function evidenceFor(sourceIds = "", evidence: Evidence[]) {
  const ids = sourceIds.split(";").filter(Boolean);
  return evidence.filter((item) => ids.includes(item.source_id));
}

function labelForNode(nodeId: string, nodes: GraphNode[]) {
  return nodes.find((node) => node.node_id === nodeId)?.label ?? nodeId;
}
