# IWM Graph RAG Minimal PoC

## Purpose

This minimal PoC covers two focused cases for the DENSO IWM Graph RAG demo:

1. IGBT cooling failure
2. Position sensor failure

The goal is not to complete a production FMEA. The goal is to demonstrate that Graph RAG can traverse system architecture, component relations, failure logic, evidence, and FMEA candidate rows more explicitly than Vector RAG.

## Files

- `evidence.csv`: source evidence map from Step 1 / Step 2 materials.
- `nodes.csv`: curated graph nodes for the two PoC cases.
- `edges.csv`: curated graph relationships.
- `fmea_seed.csv`: two FMEA candidate rows with confidence labels and synthetic S/O/D ratings.
- `demo_queries.md`: demo questions and expected Graph RAG traversal behavior.

## Confidence Labels

- `observed`: directly observed through report, disassembly, X-ray, or photos.
- `measured`: measured test value.
- `simulated`: generated from WP5 Amesim simulation or modeled failure logic.
- `presumed`: Siemens inference from evidence or public information.
- `observed_presumed`: observed basis plus interpretation.
- `synthetic_demo`: demo-only assumption added to make FMEA-style output possible.
- `observed_plus_synthetic`: observed architecture plus synthetic FMEA completion fields.
- `simulated_plus_observed`: observed hardware plus simulated behavior and synthetic FMEA completion fields.

## Case 1: IGBT Cooling Failure

Evidence-backed graph facts:

- IGBT belongs to the inverter power stage / power board.
- The lower L-shaped coolant lap directly cools the IGBT area.
- The cooling path has two laps: inverter cooling first, stator core cooling second.
- IGBT casing/cutouts improve cooling contact.

Synthetic demo additions:

- Failure mode: IGBT cooling failure.
- Causes: coolant blockage, leakage, poor contact, air pocket.
- Effects: overheating, derating, shutdown risk, torque disturbance.
- Detection: temperature rise, coolant delta-T, thermal model residual.
- S/O/D ratings.

## Case 2: Position Sensor Failure

Evidence-backed graph facts:

- Step 2 A3 found two sensor boxes and a 64-tooth magnetic target.
- The configuration is suitable for sine/cosine position or speed sensing.
- WP5 modeled position sensor failure.
- Non-zero average line current detection triggered after about 335 ms.
- In the 4-inverter model, inverter 1 and 2 are turned off for position sensor failure.
- The TCU redistributes torque to active inverters.
- WP5 concluded the 4-inverter system maintains torque control continuity under tested failures, unlike the equivalent 1-inverter comparison.

Synthetic demo additions:

- Generic sensor signal loss/corruption cause.
- S/O/D ratings.
- Recommended FMEA-style action framing.

## How to Use in the Demo

1. Load `nodes.csv` and `edges.csv` into Neo4j or another graph store.
2. Load `evidence.csv` as evidence metadata linked by `source_ids`.
3. Use `demo_queries.md` as the initial Graph RAG test set.
4. Use `fmea_seed.csv` as the first FMEA output table.
5. Compare against a Vector RAG baseline using the same two questions.

## Recommended First Demo Message

Step 1 provides the base IWM architecture and measured electrical characteristics. Step 2 adds cooling, winding, position sensing, and modeled failure behavior. This PoC uses two cases to show the value of Graph RAG: IGBT cooling failure connects physical cooling architecture to thermal failure hypotheses, while position sensor failure connects observed sensor hardware to simulated detection logic, inverter shutoff, torque redistribution, and FMEA candidate rows.
