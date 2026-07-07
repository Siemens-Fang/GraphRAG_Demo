// IWM Graph RAG Expanded Knowledge Graph - Neo4j import helper
//
// Usage:
// 1. Copy nodes.csv, edges.csv, and evidence.csv into Neo4j import directory.
// 2. Run this script in Neo4j Query.
// 3. For a clean reload, optionally run the cleanup block below first.

// Optional cleanup:
// MATCH (n) DETACH DELETE n;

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
    n.source_ids = CASE
      WHEN row.source_ids IS NULL OR row.source_ids = '' THEN []
      ELSE split(row.source_ids, ';')
    END;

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
    r.source_ids = CASE
      WHEN row.source_ids IS NULL OR row.source_ids = '' THEN []
      ELSE split(row.source_ids, ';')
    END;

MATCH (n:IWMNode)
UNWIND n.source_ids AS sid
MATCH (e:Evidence {source_id: sid})
MERGE (n)-[:SUPPORTED_BY]->(e);

MATCH ()-[r:IWM_REL]->()
UNWIND r.source_ids AS sid
MATCH (e:Evidence {source_id: sid})
WITH r, collect(e.source_id) AS evidence_ids
SET r.evidence_ids = evidence_ids;

// Overview
MATCH (n:IWMNode)-[r:IWM_REL]->(m:IWMNode)
RETURN n, r, m
LIMIT 150;

// Failure-mode table
MATCH (fm:IWMNode {node_type:'FailureMode'})
OPTIONAL MATCH (fm)-[:IWM_REL {relation:'detected_by'}]->(det:IWMNode)
OPTIONAL MATCH (fm)-[:IWM_REL {relation:'mitigated_by'}]->(mit:IWMNode)
OPTIONAL MATCH (fm)-[:IWM_REL {relation:'causes_effect'}]->(eff:IWMNode)
RETURN fm.label AS failure_mode,
       fm.confidence AS confidence,
       collect(DISTINCT det.label) AS detections,
       collect(DISTINCT mit.label) AS mitigations,
       collect(DISTINCT eff.label) AS effects
ORDER BY failure_mode;

// Position sensor failure path
MATCH path =
  (:IWMNode {node_id:'FM_POSITION_SENSOR_FAILURE'})
  -[:IWM_REL*1..5]-
  (:IWMNode)
RETURN path
LIMIT 50;

// Four-inverter redundancy path
MATCH path =
  (:IWMNode {node_id:'MITIGATE_REDUNDANCY'})
  -[:IWM_REL*1..4]-
  (:IWMNode {node_id:'EFFECT_TORQUE_CONTINUITY'})
RETURN path;
