# IWM Graph RAG Expanded Knowledge Graph

## Purpose

This expanded graph extends the minimal two-case PoC to cover the broader Step 1 and Step 2 project materials.

It is intended for a Graph RAG demo that can later generate FMEA candidate rows. It is not a production FMEA.

## Scope

Included domains:

- Step 1 project scope, power-off measurements, PCB reverse engineering, and Q&A.
- Step 2 project scope, stator/rotor reverse engineering, cooling path, winding structure, connectors, sealing, angle sensor, phase path, and modeling.
- WP5 modeled failure cases and detection logic.
- FMEA seed rows for observed/simulated/synthetic failure cases.

## Files

- `evidence.csv`: evidence map from proposal, reports, 3OPL, and analysis files.
- `nodes.csv`: expanded graph nodes.
- `edges.csv`: expanded graph relationships.
- `fmea_seed.csv`: FMEA candidate rows for demo.
- `demo_queries.md`: suggested demo queries.
- `import_neo4j.cypher`: Neo4j import helper.
- `graph_preview.mmd`: simplified Mermaid preview.

## Confidence Labels

- `observed`: directly observed from reports, X-ray, photos, diagrams, or documents.
- `measured`: measured test value.
- `simulated`: generated from WP5 Amesim model or failure logic.
- `presumed`: Siemens inference from observed evidence.
- `observed_presumed`: observed basis plus interpretation.
- `measured_presumed`: measurement plus inferred component/value.
- `synthetic_demo`: demo-only assumption added to make FMEA-like output possible.
- `observed_plus_synthetic`: observed architecture with synthetic FMEA completion fields.
- `simulated_plus_observed`: observed hardware with simulated behavior and synthetic FMEA fields.

## Major Knowledge Areas

### Step 1 Base Architecture

- Four-inverter architecture.
- Controller board and power board.
- MCU, FPGA, gate driver, IGBT, current sensor, capacitor ring.
- Gel/glue protection.
- Redundant left/right board architecture and dual lock-step MCU.
- Power-off measurements and electrical parameters.

### Step 2 Mechanical / Electrical Detail

- Two-lap coolant path.
- Direct IGBT cooling and stator core cooling.
- Winding subassembly structure.
- Slot dimensions.
- U/V/W busbar and phase path.
- Position sensor pair and 64-tooth magnetic target.
- HV cable terminal, LV connector, cooling connector, lip ring, and air filter.

### WP5 Failure Modeling

Included modeled failure cases:

- Controller communication failure.
- Controller failure.
- Inverter command failure.
- Inverter open circuit failure.
- Position sensor failure.
- Current sensor failure.

Implemented detection methods:

- Current target deviation.
- Inverter current discrepancy.
- Non-zero average line current.
- Peak current threshold.

Mitigation concepts:

- Inverter isolation/shutoff.
- Torque redistribution.
- Four-inverter redundancy.

## Recommended Neo4j Use

Copy these files to the Neo4j import directory:

- `nodes.csv`
- `edges.csv`
- `evidence.csv`

Then run `import_neo4j.cypher` in Neo4j Query.

Useful first visualization:

```cypher
MATCH (n:IWMNode)-[r:IWM_REL]->(m:IWMNode)
RETURN n, r, m
LIMIT 150;
```

Failure-mode table:

```cypher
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
```

## Demo Framing

Step 1 builds the base IWM architecture and measured parameters. Step 2 adds the missing internal architecture, cooling path, winding structure, sensor architecture, phase path, and modeled failure behavior. The expanded graph lets Graph RAG traverse from components to failure modes, detection logic, mitigation, simulation evidence, and FMEA candidate rows.
