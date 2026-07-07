# Expanded IWM Graph RAG Demo Queries

## 1. IGBT cooling failure

```cypher
MATCH path =
  (:IWMNode {node_id:'FM_IGBT_COOLING_FAILURE'})
  -[:IWM_REL*1..4]-
  (:IWMNode)
RETURN path
LIMIT 40;
```

Question:

IGBT cooling failure が発生した場合、どの部品・冷却経路・影響・検出・対策につながりますか？

Expected answer:

- IGBT is on the power board / inverter power stage.
- It is cooled by the lower L-shaped coolant lap.
- Step 2 confirms the first coolant lap cools the inverter area, and the second lap cools the stator core.
- Failure mode and thermal ratings are synthetic demo assumptions.
- Observed mitigation is direct IGBT coolant contact through cutouts and metallic casing geometry.

## 2. Position sensor failure

```cypher
MATCH path =
  (:IWMNode {node_id:'FM_POSITION_SENSOR_FAILURE'})
  -[:IWM_REL*1..5]-
  (:IWMNode)
RETURN path
LIMIT 50;
```

Question:

Position sensor failure はどのように検出され、どのインバータが遮断され、4-inverter構成のメリットは何ですか？

Expected answer:

- Two sensor boxes and a 64-tooth magnetic target were found in Step 2.
- WP5 simulated position sensor failure.
- Detection uses non-zero average line current and triggers after about 335 ms.
- Inverter 1 and 2 are turned off.
- TCU redistributes torque to active inverters.
- 4-inverter architecture maintains torque control continuity in tested cases.

## 3. Current sensor failure

```cypher
MATCH path =
  (:IWMNode {node_id:'FM_CURRENT_SENSOR_FAILURE'})
  -[:IWM_REL*1..4]-
  (:IWMNode)
RETURN path
LIMIT 40;
```

Question:

Current sensor failure はどの検出ロジックで検出され、FMEA候補行ではどのように表現できますか？

Expected answer:

- Current sensor is identified in Step 1 PCB reverse engineering.
- WP5 models current sensor failure.
- Peak current detection triggers instantly.
- Electric power on inverter 1 is turned off by circuit breaker / inverter isolation.
- FMEA cause/rating values are synthetic demo assumptions.

## 4. Controller communication failure

```cypher
MATCH path =
  (:IWMNode {node_id:'FM_CONTROLLER_COMM_FAILURE'})
  -[:IWM_REL*1..4]-
  (:IWMNode)
RETURN path
LIMIT 40;
```

Question:

Left/Right controller communication failure が起きた場合、Graph RAG はどのように redundancy と torque continuity に接続できますか？

Expected answer:

- Step 1 found left/right board redundancy.
- WP5 modeled communication failure.
- Discrepancy between inverter currents detects the failure.
- Inverter 1 and 2 are turned off.
- 4-inverter redundancy and torque redistribution support continued torque control.

## 5. Winding insulation failure

```cypher
MATCH path =
  (:IWMNode {node_id:'FM_WINDING_INSULATION_FAILURE'})
  -[:IWM_REL*1..4]-
  (:IWMNode)
RETURN path
LIMIT 40;
```

Question:

Winding insulation failure の候補行を、観察済み構造と synthetic demo 仮説を分けて説明してください。

Expected answer:

- Observed structure: steel sheet stack core, PPS plastic guide, copper winding, wire insulation, over-molded plastic.
- The observed mitigations are PPS guide, wire insulation, overmolding, and gel.
- Failure mode, cause, detection, and ratings are synthetic demo additions.

## 6. Dust/water ingress

```cypher
MATCH path =
  (:IWMNode {node_id:'FM_DUST_WATER_INGRESS'})
  -[:IWM_REL*1..4]-
  (:IWMNode)
RETURN path
LIMIT 40;
```

Question:

Dust/water ingress に対する設計上の対策は何ですか？

Expected answer:

- Step 2 A5 identified lip ring, proof chamber, air filter/vent, flat seals, cooling connectors, HV cable gland, and LV connector.
- Step 1 WP2 identified PCB gel/glue protection.
- FMEA effects and ratings are synthetic demo assumptions.

## 7. All failure modes with detection and mitigation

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

## 8. Architecture and parameters

```cypher
MATCH (p:IWMNode {node_type:'MeasuredParameter'})-[:IWM_REL]->(target:IWMNode)
RETURN p.label AS parameter,
       p.confidence AS confidence,
       target.label AS applies_to,
       p.description AS description
ORDER BY parameter;
```

