export type Confidence =
  | "observed"
  | "observed_presumed"
  | "simulated"
  | "synthetic_demo"
  | "observed_plus_synthetic"
  | "simulated_plus_observed"
  | string;

export type GraphNode = {
  node_id: string;
  label: string;
  node_type: string;
  description: string;
  confidence: Confidence;
  source_ids?: string;
};

export type GraphEdge = {
  edge_id: string;
  source: string;
  target: string;
  relation: string;
  description: string;
  confidence: Confidence;
  source_ids?: string;
};

export type GraphPath = {
  source: string;
  relation: string;
  target: string;
  confidence: Confidence;
};

export type Evidence = {
  source_id: string;
  project: string;
  document: string;
  location: string;
  evidence_summary: string;
  confidence: Confidence;
};

export type FmeaRow = {
  case_id: string;
  item: string;
  function: string;
  failure_mode: string;
  cause: string;
  effect: string;
  detection: string;
  mitigation: string;
  evidence_path: string;
  confidence: Confidence;
  s: string;
  o: string;
  d: string;
  rpn: string;
  synthetic_notes: string;
};

export type GraphRagPayload = {
  question: string;
  matched_node: GraphNode;
  matched_terms: string[];
  answer: string;
  graph_paths: GraphPath[];
  nodes: GraphNode[];
  edges: GraphEdge[];
  evidence: Evidence[];
  fmea_rows: FmeaRow[];
  confidence_summary: Record<string, number>;
  grounded_prompt?: string;
  generated_answer?: string;
  generator?: {
    provider: string;
    endpoint: string;
    chat_path: string;
    model: string;
    api_key_header: string;
  };
};

export type SelectionInfo =
  | { kind: "node"; node: GraphNode }
  | { kind: "edge"; edge: GraphEdge }
  | null;
