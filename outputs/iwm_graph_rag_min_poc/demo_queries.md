# Minimal PoC Demo Queries

## Query 1: IGBT cooling failure

**Question**

IGBT cooling failure が起きた場合、どの部品・機能・故障影響につながり、FMEA候補行ではどう表現できますか？

**Expected Graph RAG behavior**

Graph RAG should traverse:

```text
IGBT
  <- cooled_by <- L-Shaped Coolant Lap
  <- part_of <- Cooling Subsystem
  -> has_function -> Switch Phase Current
  -> affected_by -> IGBT Cooling Failure
  -> caused_by -> Coolant Blockage or Leakage
  -> causes_effect -> IGBT Overheating
  -> may_lead_to -> Torque Disturbance
  -> mitigated_by -> Direct IGBT Cooling Architecture
```

**Expected answer points**

- The IGBT is part of the inverter power stage on the power board.
- Step 2 A4 shows direct IGBT cooling through the lower L-shaped coolant lap.
- A cooling failure is a synthetic demo failure mode, not directly tested in WP5.
- The likely effect is IGBT overheating, derating or shutdown risk, and torque disturbance.
- The FMEA row must label thermal cause, S/O/D, and recommended action as `synthetic_demo`.
- The evidence path should cite Step 2 A4 and Step 2 3OPL cooling answers.

## Query 2: Position sensor failure

**Question**

Position sensor failure はどのように検出され、どのインバータが遮断され、4-inverter構成のメリットは何ですか？

**Expected Graph RAG behavior**

Graph RAG should traverse:

```text
Position Sensor Pair
  -> measures -> 64-Tooth Magnetic Target
  -> has_function -> Estimate Rotor Position
  -> affected_by -> Position Sensor Failure
  -> detected_by -> Non-Zero Average Line Current Detection
  -> triggers -> Inverter Isolation and Shutoff
  -> controlled_by -> PCB Safety Logic
  -> coordinated_by -> TCU
  -> supports -> Torque Redistribution Across Active Inverters
  -> demonstrates -> Continue Torque Control
```

**Expected answer points**

- Step 2 A3 found two sensor boxes and a 64-tooth magnetic target suitable for sine/cosine position or speed sensing.
- WP5 explicitly simulated position sensor failure.
- In the 4-inverter model, non-zero average line current detection triggers after about 335 ms.
- Electric power on inverter 1 and 2 is turned off after a noisy phase.
- TCU redistributes torque to active inverters.
- WP5 concludes the 4-inverter system maintains torque control continuity, unlike the equivalent 1-inverter case.

## Vector RAG contrast

For both questions, Vector RAG may retrieve relevant slide chunks, but it may not naturally connect:

- physical cooling path -> IGBT -> thermal failure hypothesis -> FMEA row
- sensor hardware -> failure detection -> shutoff action -> torque redistribution -> redundancy benefit

The graph path makes these relationships explicit and auditable.
