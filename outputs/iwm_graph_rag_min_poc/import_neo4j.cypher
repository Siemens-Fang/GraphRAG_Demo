// IWM Graph RAG Minimal PoC - Neo4j import helper
//
// Usage:
// 1. Copy evidence.csv, nodes.csv, edges.csv into Neo4j import directory.
// 2. Run this script in Neo4j Browser or cypher-shell.
// 3. Confirm counts:
//    MATCH (n:IWMNode) RETURN count(n);
//    MATCH ()-[r:IWM_REL]->() RETURN count(r);

CREATE CONSTRAINT iwm_node_id IF NOT EXISTS
FOR (n:IWMNode)
REQUIRE n.node_id IS UNIQUE;

CREATE CONSTRAINT iwm_evidence_id IF NOT EXISTS
FOR (e:Evidence)
REQUIRE e.source_id IS UNIQUE;

LOAD CSV WITH HEADERS FROM 'file:///nodes.csv' AS row
MERGE (n:IWMNode {node_id: row.node_id})
SET n.label = row.label,
    n.node_type = row.node_type,
    n.description = row.description,
    n.confidence = row.confidence,
    n.source_ids = split(row.source_ids, ';');

LOAD CSV WITH HEADERS FROM 'file:///evidence.csv' AS row
MERGE (e:Evidence {source_id: row.source_id})
SET e.project = row.project,
    e.document = row.document,
    e.location = row.location,
    e.evidence_summary = row.evidence_summary,
    e.confidence = row.confidence;

LOAD CSV WITH HEADERS FROM 'file:///edges.csv' AS row
MATCH (s:IWMNode {node_id: row.source})
MATCH (t:IWMNode {node_id: row.target})
MERGE (s)-[r:IWM_REL {edge_id: row.edge_id}]->(t)
SET r.relation = row.relation,
    r.description = row.description,
    r.confidence = row.confidence,
    r.source_ids = split(row.source_ids, ';');

MATCH (n:IWMNode)
UNWIND n.source_ids AS sid
MATCH (e:Evidence {source_id: sid})
MERGE (n)-[:SUPPORTED_BY]->(e);

MATCH ()-[r:IWM_REL]->()
UNWIND r.source_ids AS sid
MATCH (e:Evidence {source_id: sid})
WITH r, collect(e.source_id) AS evidence_ids
SET r.evidence_ids = evidence_ids;

// Useful demo queries

// IGBT cooling failure path
MATCH path = (fm:IWMNode {node_id:'FM_IGBT_COOLING_FAILURE'})-[*1..4]-(n:IWMNode)
RETURN path
LIMIT 30;

// Position sensor failure path
MATCH path = (fm:IWMNode {node_id:'FM_POSITION_SENSOR_FAILURE'})-[*1..5]-(n:IWMNode)
RETURN path
LIMIT 40;

// Failure modes with detections and mitigations
MATCH (fm:IWMNode {node_type:'FailureMode'})
OPTIONAL MATCH (fm)-[d:IWM_REL {relation:'detected_by'}]->(det:IWMNode)
OPTIONAL MATCH (fm)-[m:IWM_REL {relation:'mitigated_by'}]->(mit:IWMNode)
RETURN fm.label AS failure_mode,
       collect(DISTINCT det.label) AS detections,
       collect(DISTINCT mit.label) AS mitigations,
       fm.confidence AS confidence;
