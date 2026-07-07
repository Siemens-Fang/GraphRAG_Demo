import csv
from pathlib import Path


OUT = Path(__file__).resolve().parents[1] / "iwm_graph_rag_expanded"


def write_csv(path, rows, fields):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def evidence_rows():
    base = [
        ("SRC_STEP1_PROPOSAL", "Step1", "CN-0000958484 Proposal", "Slides 7-22", "Original scope covering WP1-WP6.", "observed"),
        ("SRC_STEP1_WP1_EXEC", "Step1", "CN-0000958484 WP1 Report", "Executive summary", "Power-off tests measured induced voltage, resistance, inductance, capacitor value, and discharge behavior.", "measured"),
        ("SRC_STEP1_WP2_EXEC", "Step1", "CN-0000958484 WP2 Report", "Executive summary", "PCB reverse engineering identified boards, MCU, FPGA, gate driver, current sensor, IGBT, redundancy, gel/glue, and cooling structure.", "observed_presumed"),
        ("SRC_STEP1_WP3_EXEC", "Step1", "CN-0000958484 WP3 Report", "Summary", "Intermediate review closed Step 1 Q&A and identified Step 2 needs.", "observed"),
        ("SRC_STEP1_3OPL", "Step1", "CN-0000958484 3OPL", "Items 1-25", "All Step 1 questions were closed.", "observed"),
        ("SRC_STEP2_PROPOSAL", "Step2", "CN-0001078483 Proposal", "Slides 9-17", "Step 2 scope covered WP4, WP5, and WP6.", "observed"),
        ("SRC_STEP2_WP4_REPORT", "Step2", "CN-0001078483 WP4 Report", "Slides 9-20", "WP4 used X-ray and waterjet cutting for internal investigation.", "observed"),
        ("SRC_STEP2_A1_INDUCTANCE", "Step2", "A1 Coil Inductance Imbalanced", "Slides 3-7", "UW inductance difference explained by coupling and measurement condition.", "observed_presumed"),
        ("SRC_STEP2_A2_CONNECTION", "Step2", "A2 Connection Diagram", "Slides 3-4", "Connection diagram links capacitor ring, inverter, power board, controller board, gate driver, MCU, FPGA, stator, and U/V/W outputs.", "observed"),
        ("SRC_STEP2_A3_POSITION_SENSOR", "Step2", "A3 Angle Sensor Investigation RevB", "Slides 12-16", "Two sensor boxes and a 64-tooth magnetic target were found.", "observed_presumed"),
        ("SRC_STEP2_A4_COOLING", "Step2", "A4 Cooling Circuit Analysis", "Slides 18-22", "Two-lap coolant path directly cools IGBTs and cools stator core; capacitor is near cooling cavities.", "observed"),
        ("SRC_STEP2_A5_CONNECTORS", "Step2", "A5 Connectors and Dust/Water Proof", "Slides 3-8", "Cooling connectors, air filter, lip ring, HV cable terminal, and LV connector were investigated.", "observed"),
        ("SRC_STEP2_A6_SPLINE", "Step2", "A6 Spline Investigation", "Slide 3", "Spline has 27 teeth and measured geometry.", "observed"),
        ("SRC_STEP2_B1_B3_WINDING_STRUCTURE", "Step2", "B1/B2/B3 Internal Structure", "Slides 3-7", "Winding subassembly uses steel core, PPS guide, copper winding, wire insulation, and overmold.", "observed"),
        ("SRC_STEP2_B4_WINDING_SPEC", "Step2", "B4 Winding Specification", "Slides 3-8", "Winding has 32 turns, two layers, and about 1.4 mm wire.", "observed"),
        ("SRC_STEP2_B5_SLOT", "Step2", "B5 Slot Dimension", "Workbook B5", "Slot dimensions were extracted from scan data.", "observed"),
        ("SRC_STEP2_B6_B8_PHASE_PATH", "Step2", "B6/B8 Phase Path", "Slides/workbook", "U/V/W path from PCB to stator windings is mapped using busbars and junction bars.", "observed"),
        ("SRC_STEP2_3OPL", "Step2", "CN-0001078483 3OPL", "Items 1-5", "Step 2 questions were closed; coolant path and UW imbalance interpretation were confirmed.", "observed"),
        ("SRC_STEP2_WP5_MODEL", "Step2", "WP5 Modeling Report", "Slides 3-98", "Amesim modeled 4-inverter and 1-inverter systems with six failure cases and safety logic.", "simulated"),
        ("SRC_SYNTH_FMEA_ASSUMPTIONS", "Demo", "Synthetic FMEA assumptions", "Expanded demo", "Demo-only FMEA ratings, causes, effects, and actions.", "synthetic_demo"),
    ]
    return [
        {
            "source_id": sid,
            "project": project,
            "document": doc,
            "location": loc,
            "evidence_summary": summary,
            "confidence": conf,
        }
        for sid, project, doc, loc, summary, conf in base
    ]


def node(node_id, label, node_type, description, confidence, source_ids):
    return {
        "node_id": node_id,
        "label": label,
        "node_type": node_type,
        "description": description,
        "confidence": confidence,
        "source_ids": source_ids,
    }


def nodes():
    rows = [
        node("SYS_IWM", "IWM System", "System", "Protean-style in-wheel motor system.", "observed", "SRC_STEP1_PROPOSAL;SRC_STEP2_PROPOSAL"),
        node("SUBSYS_DRIVE", "Electric Drive Subsystem", "Subsystem", "Motor, inverter, controller, sensors, and torque control.", "observed", "SRC_STEP2_WP5_MODEL"),
        node("SUBSYS_MOTOR", "Motor Subsystem", "Subsystem", "Rotor, stator, windings, and electromagnetic conversion.", "observed", "SRC_STEP1_WP1_EXEC;SRC_STEP2_WP4_REPORT"),
        node("SUBSYS_INVERTER", "Four-Inverter Subsystem", "Subsystem", "Four-inverter architecture.", "observed", "SRC_STEP1_WP2_EXEC;SRC_STEP2_WP5_MODEL"),
        node("SUBSYS_PCB", "PCB Subsystem", "Subsystem", "Controller and power board structure.", "observed", "SRC_STEP1_WP2_EXEC"),
        node("SUBSYS_COOLING", "Cooling Subsystem", "Subsystem", "Two-lap coolant architecture.", "observed", "SRC_STEP2_A4_COOLING;SRC_STEP2_3OPL"),
        node("SUBSYS_POSITION", "Position Sensing Subsystem", "Subsystem", "Sensor pair and magnetic target.", "observed_presumed", "SRC_STEP2_A3_POSITION_SENSOR"),
        node("SUBSYS_CONNECTOR_SEAL", "Connector and Sealing Subsystem", "Subsystem", "Connectors, cable gland, air vent, and sealing.", "observed", "SRC_STEP2_A5_CONNECTORS"),
    ]
    components = [
        ("COMP_CONTROLLER_BOARD", "Controller Board", "SRC_STEP1_WP2_EXEC;SRC_STEP2_A2_CONNECTION"),
        ("COMP_POWER_BOARD", "Power Board", "SRC_STEP1_WP2_EXEC;SRC_STEP2_A2_CONNECTION"),
        ("COMP_MCU", "Texas Instruments TMS570 MCU", "SRC_STEP1_WP2_EXEC"),
        ("COMP_FPGA", "FPGA / Programmable Logic", "SRC_STEP1_WP2_EXEC"),
        ("COMP_GATE_DRIVER", "Broadcom ACPL-32JT Gate Driver", "SRC_STEP1_WP2_EXEC"),
        ("COMP_IGBT", "IGBT", "SRC_STEP1_WP2_EXEC"),
        ("COMP_CURRENT_SENSOR", "Allegro A1366 Current Sensor", "SRC_STEP1_WP2_EXEC"),
        ("COMP_CAPACITOR", "Capacitor Ring", "SRC_STEP1_WP1_EXEC;SRC_STEP2_A4_COOLING"),
        ("COMP_DISCHARGE_RESISTOR", "Discharge Resistor", "SRC_STEP1_WP1_EXEC"),
        ("COMP_STATOR", "Stator", "SRC_STEP2_WP4_REPORT"),
        ("COMP_ROTOR", "Rotor", "SRC_STEP2_WP4_REPORT"),
        ("COMP_STATOR_CORE", "Stator Core", "SRC_STEP2_A4_COOLING;SRC_STEP2_B1_B3_WINDING_STRUCTURE"),
        ("COMP_WINDING_SUBASM", "Winding Subassembly", "SRC_STEP2_B1_B3_WINDING_STRUCTURE"),
        ("COMP_COPPER_WINDING", "Copper Winding", "SRC_STEP2_B4_WINDING_SPEC"),
        ("COMP_PPS_GUIDE", "PPS Plastic Guide", "SRC_STEP2_B1_B3_WINDING_STRUCTURE"),
        ("COMP_WIRE_INSULATION", "Wire Insulation", "SRC_STEP2_B1_B3_WINDING_STRUCTURE"),
        ("COMP_OVERMOLD", "Over-Molded Plastic", "SRC_STEP2_B1_B3_WINDING_STRUCTURE"),
        ("COMP_SLOT", "Stator Slot", "SRC_STEP2_B5_SLOT"),
        ("COMP_BUSBAR", "UVW Busbar / Junction Bar", "SRC_STEP2_B6_B8_PHASE_PATH"),
        ("COMP_NEUTRAL_BAR", "Neutral Junction Bar", "SRC_STEP2_B6_B8_PHASE_PATH"),
        ("COMP_COOLANT_L_LAP", "L-Shaped Coolant Lap", "SRC_STEP2_A4_COOLING;SRC_STEP2_3OPL"),
        ("COMP_COOLANT_I_LAP", "I-Shaped Coolant Lap", "SRC_STEP2_A4_COOLING;SRC_STEP2_3OPL"),
        ("COMP_COOLING_CONNECTOR", "Cooling Connector", "SRC_STEP2_A5_CONNECTORS"),
        ("COMP_LIP_RING", "Lip Ring", "SRC_STEP2_A5_CONNECTORS"),
        ("COMP_AIR_FILTER", "Air Vent / Filter", "SRC_STEP2_A5_CONNECTORS"),
        ("COMP_HV_CABLE", "HV Cable and Terminal Nuts", "SRC_STEP2_A5_CONNECTORS"),
        ("COMP_LV_CONNECTOR", "14-Pin Low-Voltage Connector", "SRC_STEP2_A5_CONNECTORS"),
        ("COMP_SPLINE", "Hub Spline", "SRC_STEP2_A6_SPLINE"),
        ("COMP_POS_SENSOR", "Position Sensor Pair", "SRC_STEP2_A3_POSITION_SENSOR"),
        ("COMP_MAG_TARGET", "64-Tooth Magnetic Target", "SRC_STEP2_A3_POSITION_SENSOR"),
        ("COMP_TCU", "Torque Control Unit", "SRC_STEP2_WP5_MODEL"),
        ("COMP_PCB_LOGIC", "PCB Safety Logic", "SRC_STEP2_WP5_MODEL"),
    ]
    rows.extend(node(i, l, "Component" if not i.startswith("COMP_TCU") and not i.startswith("COMP_PCB_LOGIC") else "ControlLogic", f"{l} from IWM investigation.", "observed" if "WP5" not in s else "simulated", s) for i, l, s in components)
    features = [
        ("DESIGN_GEL", "PCB Gel Protection", "SRC_STEP1_WP2_EXEC"),
        ("DESIGN_GLUE", "PCB Glue Fixing", "SRC_STEP1_WP2_EXEC"),
        ("DESIGN_REDUNDANT_BOARDS", "Left/Right Board Redundancy", "SRC_STEP1_WP2_EXEC;SRC_STEP2_WP5_MODEL"),
        ("DESIGN_DUAL_LOCKSTEP", "Dual Lock-Step MCU", "SRC_STEP1_WP2_EXEC"),
    ]
    rows.extend(node(i, l, "DesignFeature", f"{l} design feature.", "observed_presumed", s) for i, l, s in features)
    params = [
        ("PARAM_POLE_PAIRS", "32 Pole Pairs / 64 Poles", "SRC_STEP1_WP1_EXEC"),
        ("PARAM_RESISTANCE", "Inter-Phase Resistance 218 mOhm", "SRC_STEP1_WP1_EXEC"),
        ("PARAM_INDUCTANCE", "Coil Inductance 1.1-1.5 mH", "SRC_STEP1_WP1_EXEC"),
        ("PARAM_UW_IMBALANCE", "UW Inductance Imbalance", "SRC_STEP1_WP1_EXEC;SRC_STEP2_A1_INDUCTANCE;SRC_STEP2_3OPL"),
        ("PARAM_CAP_VALUE", "Capacitor 210.84 uF", "SRC_STEP1_WP1_EXEC"),
        ("PARAM_SLOT_DIM", "Slot Dimensions", "SRC_STEP2_B5_SLOT"),
        ("PARAM_WINDING_TURNS", "32 Turns per Coil", "SRC_STEP2_B4_WINDING_SPEC"),
        ("PARAM_WIRE_DIAMETER", "Wire Diameter 1.4 mm", "SRC_STEP2_B4_WINDING_SPEC"),
        ("PARAM_COOLING_LAPS", "Two-Lap Cooling Path", "SRC_STEP2_A4_COOLING;SRC_STEP2_3OPL"),
    ]
    rows.extend(node(i, l, "MeasuredParameter", f"{l} measured or observed parameter.", "measured" if "STEP1_WP1" in s else "observed", s) for i, l, s in params)
    functions = [
        "Switch Phase Current", "Control Torque", "Remove Heat", "Estimate Rotor Position",
        "Measure Phase Current", "Insulate Windings", "Seal Against Dust and Water", "Continue Torque Control"
    ]
    rows.extend(node("FUNC_" + l.upper().replace(" ", "_"), l, "Function", f"Function: {l}.", "observed", "SRC_STEP2_WP5_MODEL") for l in functions)
    detections = [
        ("DETECT_CURRENT_DEVIATION", "Current Target Deviation Detection"),
        ("DETECT_INVERTER_DISCREPANCY", "Inverter Current Discrepancy Detection"),
        ("DETECT_NONZERO_AVG_CURRENT", "Non-Zero Average Line Current Detection"),
        ("DETECT_PEAK_CURRENT", "Peak Current Detection"),
        ("DETECT_TEMP_RISE", "Temperature or Thermal Proxy Detection"),
    ]
    rows.extend(node(i, l, "DetectionMethod", f"Detection method: {l}.", "simulated" if i != "DETECT_TEMP_RISE" else "synthetic_demo", "SRC_STEP2_WP5_MODEL" if i != "DETECT_TEMP_RISE" else "SRC_SYNTH_FMEA_ASSUMPTIONS") for i, l in detections)
    mitigations = [
        ("MITIGATE_DIRECT_COOLING", "Direct IGBT Cooling Architecture", "observed", "SRC_STEP2_A4_COOLING"),
        ("MITIGATE_INVERTER_SHUTOFF", "Inverter Isolation and Shutoff", "simulated", "SRC_STEP2_WP5_MODEL"),
        ("MITIGATE_TORQUE_REDIST", "Torque Redistribution Across Active Inverters", "simulated", "SRC_STEP2_WP5_MODEL"),
        ("MITIGATE_REDUNDANCY", "Four-Inverter Redundancy", "simulated", "SRC_STEP2_WP5_MODEL"),
        ("MITIGATE_INSULATION", "Physical Insulation Stack", "observed", "SRC_STEP2_B1_B3_WINDING_STRUCTURE"),
        ("MITIGATE_SEALING", "Dust/Water Sealing Architecture", "observed", "SRC_STEP2_A5_CONNECTORS"),
    ]
    rows.extend(node(i, l, "Mitigation", f"Mitigation: {l}.", c, s) for i, l, c, s in mitigations)
    failures = [
        ("FM_IGBT_COOLING_FAILURE", "IGBT Cooling Failure", "synthetic_demo", "SRC_STEP2_A4_COOLING;SRC_SYNTH_FMEA_ASSUMPTIONS"),
        ("FM_POSITION_SENSOR_FAILURE", "Position Sensor Failure", "simulated", "SRC_STEP2_WP5_MODEL;SRC_STEP2_A3_POSITION_SENSOR"),
        ("FM_CURRENT_SENSOR_FAILURE", "Current Sensor Failure", "simulated", "SRC_STEP2_WP5_MODEL;SRC_STEP1_WP2_EXEC"),
        ("FM_CONTROLLER_COMM_FAILURE", "Controller Communication Failure", "simulated", "SRC_STEP2_WP5_MODEL"),
        ("FM_CONTROLLER_FAILURE", "Controller Failure", "simulated", "SRC_STEP2_WP5_MODEL"),
        ("FM_INVERTER_COMMAND_FAILURE", "Inverter Command Failure", "simulated", "SRC_STEP2_WP5_MODEL"),
        ("FM_INVERTER_OPEN_CIRCUIT", "Inverter Open Circuit Failure", "simulated", "SRC_STEP2_WP5_MODEL"),
        ("FM_WINDING_INSULATION_FAILURE", "Winding Insulation Failure", "synthetic_demo", "SRC_STEP2_B1_B3_WINDING_STRUCTURE;SRC_SYNTH_FMEA_ASSUMPTIONS"),
        ("FM_DUST_WATER_INGRESS", "Dust or Water Ingress", "synthetic_demo", "SRC_STEP2_A5_CONNECTORS;SRC_SYNTH_FMEA_ASSUMPTIONS"),
        ("FM_HV_TERMINAL_LOOSENING", "HV Terminal Loosening", "synthetic_demo", "SRC_STEP2_A5_CONNECTORS;SRC_SYNTH_FMEA_ASSUMPTIONS"),
    ]
    rows.extend(node(i, l, "FailureMode", f"Failure mode: {l}.", c, s) for i, l, c, s in failures)
    causes = ["Coolant Blockage or Leakage", "Signal Loss or Corruption", "Insulation Degradation", "Seal or Filter Degradation"]
    rows.extend(node("CAUSE_" + l.upper().replace(" ", "_").replace("/", "_"), l, "FailureCause", f"Cause: {l}.", "synthetic_demo", "SRC_SYNTH_FMEA_ASSUMPTIONS") for l in causes)
    effects = [
        "IGBT Overheating", "Torque Disturbance", "Inverter Pair Shutoff", "Single Inverter Shutoff",
        "Maintained Torque Control Continuity", "Torque Control Function Failure", "Short Circuit or Ground Fault",
        "Corrosion or Contamination"
    ]
    rows.extend(node("EFFECT_" + l.upper().replace(" ", "_").replace("/", "_"), l, "FailureEffect", f"Effect: {l}.", "simulated" if "Torque" in l or "Inverter" in l else "synthetic_demo", "SRC_STEP2_WP5_MODEL" if "Torque" in l or "Inverter" in l else "SRC_SYNTH_FMEA_ASSUMPTIONS") for l in effects)
    rows.extend([
        node("SIM_4INV_FAILURE_TEST", "4-Inverter Failure Test", "SimulationCase", "WP5 4-inverter failure simulation.", "simulated", "SRC_STEP2_WP5_MODEL"),
        node("SIM_1INV_FAILURE_TEST", "1-Inverter Failure Test", "SimulationCase", "WP5 1-inverter comparison simulation.", "simulated", "SRC_STEP2_WP5_MODEL"),
    ])
    return rows


def edge(edge_id, source, target, relation, description, confidence, source_ids):
    return {
        "edge_id": edge_id, "source": source, "target": target, "relation": relation,
        "description": description, "confidence": confidence, "source_ids": source_ids
    }


def edges():
    rows = []
    n = 1

    def add(s, t, r, d, c="observed", src="SRC_STEP2_WP5_MODEL"):
        nonlocal n
        rows.append(edge(f"E{n:03d}", s, t, r, d, c, src))
        n += 1

    for s in ["SUBSYS_DRIVE", "SUBSYS_MOTOR", "SUBSYS_INVERTER", "SUBSYS_PCB", "SUBSYS_COOLING", "SUBSYS_POSITION", "SUBSYS_CONNECTOR_SEAL"]:
        add(s, "SYS_IWM", "part_of", f"{s} belongs to IWM system.", "observed", "SRC_STEP1_PROPOSAL;SRC_STEP2_PROPOSAL")
    for c in ["COMP_CONTROLLER_BOARD", "COMP_POWER_BOARD", "DESIGN_GEL", "DESIGN_GLUE"]:
        add(c, "SUBSYS_PCB", "part_of", f"{c} belongs to PCB subsystem.", "observed", "SRC_STEP1_WP2_EXEC")
    chain = ["COMP_MCU", "COMP_FPGA", "COMP_GATE_DRIVER", "COMP_IGBT"]
    for a, b in zip(chain, chain[1:]):
        add(a, b, "controls", f"{a} controls or drives {b}.", "observed_presumed", "SRC_STEP1_WP2_EXEC;SRC_STEP2_A2_CONNECTION")
    add("COMP_IGBT", "FUNC_SWITCH_PHASE_CURRENT", "has_function", "IGBT switches phase current.", "observed", "SRC_STEP1_WP2_EXEC")
    add("COMP_CURRENT_SENSOR", "FUNC_MEASURE_PHASE_CURRENT", "has_function", "Current sensor measures current.", "observed", "SRC_STEP1_WP2_EXEC")
    add("COMP_CAPACITOR", "SUBSYS_INVERTER", "part_of", "Capacitor ring supports inverter DC link.", "observed", "SRC_STEP1_WP1_EXEC")
    add("COMP_DISCHARGE_RESISTOR", "COMP_CAPACITOR", "connected_to", "Discharge resistor inferred from discharge behavior.", "measured_presumed", "SRC_STEP1_WP1_EXEC")
    for c in ["COMP_STATOR", "COMP_ROTOR"]:
        add(c, "SUBSYS_MOTOR", "part_of", f"{c} belongs to motor subsystem.", "observed", "SRC_STEP2_WP4_REPORT")
    for c in ["COMP_STATOR_CORE", "COMP_WINDING_SUBASM", "COMP_SLOT", "COMP_BUSBAR", "COMP_NEUTRAL_BAR"]:
        add(c, "COMP_STATOR", "part_of", f"{c} belongs to stator.", "observed", "SRC_STEP2_B6_B8_PHASE_PATH")
    add("COMP_COPPER_WINDING", "COMP_WINDING_SUBASM", "part_of", "Copper winding is part of winding assembly.", "observed", "SRC_STEP2_B4_WINDING_SPEC")
    add("COMP_PPS_GUIDE", "COMP_WINDING_SUBASM", "part_of", "PPS guide is part of winding assembly.", "observed", "SRC_STEP2_B1_B3_WINDING_STRUCTURE")
    add("COMP_WIRE_INSULATION", "COMP_COPPER_WINDING", "insulates", "Wire insulation covers copper winding.", "observed", "SRC_STEP2_B1_B3_WINDING_STRUCTURE")
    add("COMP_PPS_GUIDE", "COMP_STATOR_CORE", "insulates_from", "PPS guide isolates winding from core.", "observed", "SRC_STEP2_B1_B3_WINDING_STRUCTURE")
    add("COMP_OVERMOLD", "COMP_WINDING_SUBASM", "protects", "Overmold protects winding structure.", "observed", "SRC_STEP2_B1_B3_WINDING_STRUCTURE")
    add("COMP_POWER_BOARD", "COMP_BUSBAR", "connected_to", "Power board connects to U/V/W busbars.", "observed", "SRC_STEP2_B6_B8_PHASE_PATH")
    add("COMP_BUSBAR", "COMP_WINDING_SUBASM", "welded_to", "Windings are welded to busbars.", "observed", "SRC_STEP2_B6_B8_PHASE_PATH")
    add("COMP_COOLANT_L_LAP", "SUBSYS_COOLING", "part_of", "Lower lap belongs to cooling subsystem.", "observed", "SRC_STEP2_A4_COOLING")
    add("COMP_COOLANT_I_LAP", "SUBSYS_COOLING", "part_of", "Upper lap belongs to cooling subsystem.", "observed", "SRC_STEP2_A4_COOLING")
    add("COMP_COOLANT_L_LAP", "COMP_IGBT", "cools", "Lower L-shaped cavity cools IGBT.", "observed", "SRC_STEP2_A4_COOLING;SRC_STEP2_3OPL")
    add("COMP_COOLANT_I_LAP", "COMP_STATOR_CORE", "cools", "Upper I-shaped cavity cools stator core.", "observed", "SRC_STEP2_A4_COOLING;SRC_STEP2_3OPL")
    add("COMP_COOLANT_I_LAP", "COMP_CAPACITOR", "cools", "Capacitor likely benefits from nearby coolant cavities.", "observed_presumed", "SRC_STEP2_A4_COOLING")
    add("SUBSYS_COOLING", "FUNC_REMOVE_HEAT", "has_function", "Cooling removes heat.", "observed", "SRC_STEP2_A4_COOLING")
    for c in ["COMP_COOLING_CONNECTOR", "COMP_LIP_RING", "COMP_AIR_FILTER", "COMP_HV_CABLE", "COMP_LV_CONNECTOR"]:
        add(c, "SUBSYS_CONNECTOR_SEAL", "part_of", f"{c} belongs to connector/sealing subsystem.", "observed", "SRC_STEP2_A5_CONNECTORS")
    add("SUBSYS_CONNECTOR_SEAL", "FUNC_SEAL_AGAINST_DUST_AND_WATER", "has_function", "Connector/sealing subsystem seals against environment.", "observed", "SRC_STEP2_A5_CONNECTORS")
    add("COMP_POS_SENSOR", "SUBSYS_POSITION", "part_of", "Position sensor belongs to position subsystem.", "observed_presumed", "SRC_STEP2_A3_POSITION_SENSOR")
    add("COMP_MAG_TARGET", "SUBSYS_POSITION", "part_of", "Magnetic target belongs to position subsystem.", "observed", "SRC_STEP2_A3_POSITION_SENSOR")
    add("COMP_POS_SENSOR", "COMP_MAG_TARGET", "measures", "Sensor pair reads 64-tooth target.", "observed_presumed", "SRC_STEP2_A3_POSITION_SENSOR")
    add("SUBSYS_POSITION", "FUNC_ESTIMATE_ROTOR_POSITION", "has_function", "Position subsystem estimates rotor position.", "observed_presumed", "SRC_STEP2_A3_POSITION_SENSOR")
    param_targets = {
        "PARAM_POLE_PAIRS": "SUBSYS_MOTOR", "PARAM_RESISTANCE": "COMP_WINDING_SUBASM",
        "PARAM_INDUCTANCE": "COMP_WINDING_SUBASM", "PARAM_UW_IMBALANCE": "PARAM_INDUCTANCE",
        "PARAM_CAP_VALUE": "COMP_CAPACITOR", "PARAM_SLOT_DIM": "COMP_SLOT",
        "PARAM_WINDING_TURNS": "COMP_COPPER_WINDING", "PARAM_WIRE_DIAMETER": "COMP_COPPER_WINDING",
        "PARAM_COOLING_LAPS": "SUBSYS_COOLING"
    }
    for p, t in param_targets.items():
        add(p, t, "parameter_of", f"{p} characterizes {t}.", "measured", "SRC_STEP1_WP1_EXEC;SRC_STEP2_B4_WINDING_SPEC;SRC_STEP2_B5_SLOT;SRC_STEP2_A4_COOLING")
    add("PARAM_UW_IMBALANCE", "COMP_WINDING_SUBASM", "explained_by", "A1 explains UW imbalance with coupling and measurement condition.", "observed_presumed", "SRC_STEP2_A1_INDUCTANCE;SRC_STEP2_3OPL")
    add("COMP_TCU", "FUNC_CONTROL_TORQUE", "controls", "TCU controls torque command.", "simulated", "SRC_STEP2_WP5_MODEL")
    add("COMP_PCB_LOGIC", "FUNC_CONTROL_TORQUE", "controls", "PCB logic controls inverter current loops.", "simulated", "SRC_STEP2_WP5_MODEL")
    add("COMP_TCU", "MITIGATE_TORQUE_REDIST", "controls", "TCU controls torque redistribution.", "simulated", "SRC_STEP2_WP5_MODEL")
    add("MITIGATE_TORQUE_REDIST", "FUNC_CONTINUE_TORQUE_CONTROL", "supports", "Torque redistribution supports continuity.", "simulated", "SRC_STEP2_WP5_MODEL")
    add("MITIGATE_REDUNDANCY", "FUNC_CONTINUE_TORQUE_CONTROL", "supports", "4-inverter redundancy supports continuity.", "simulated", "SRC_STEP2_WP5_MODEL")
    failure_specs = [
        ("FM_IGBT_COOLING_FAILURE", "COMP_IGBT", "CAUSE_COOLANT_BLOCKAGE_OR_LEAKAGE", "EFFECT_IGBT_OVERHEATING", "DETECT_TEMP_RISE", "MITIGATE_DIRECT_COOLING"),
        ("FM_POSITION_SENSOR_FAILURE", "COMP_POS_SENSOR", "CAUSE_SIGNAL_LOSS_OR_CORRUPTION", "EFFECT_INVERTER_PAIR_SHUTOFF", "DETECT_NONZERO_AVG_CURRENT", "MITIGATE_INVERTER_SHUTOFF"),
        ("FM_CURRENT_SENSOR_FAILURE", "COMP_CURRENT_SENSOR", "CAUSE_SIGNAL_LOSS_OR_CORRUPTION", "EFFECT_SINGLE_INVERTER_SHUTOFF", "DETECT_PEAK_CURRENT", "MITIGATE_INVERTER_SHUTOFF"),
        ("FM_CONTROLLER_COMM_FAILURE", "DESIGN_REDUNDANT_BOARDS", "CAUSE_SIGNAL_LOSS_OR_CORRUPTION", "EFFECT_INVERTER_PAIR_SHUTOFF", "DETECT_INVERTER_DISCREPANCY", "MITIGATE_TORQUE_REDIST"),
        ("FM_CONTROLLER_FAILURE", "COMP_CONTROLLER_BOARD", "CAUSE_SIGNAL_LOSS_OR_CORRUPTION", "EFFECT_SINGLE_INVERTER_SHUTOFF", "DETECT_CURRENT_DEVIATION", "MITIGATE_INVERTER_SHUTOFF"),
        ("FM_INVERTER_COMMAND_FAILURE", "COMP_GATE_DRIVER", "CAUSE_SIGNAL_LOSS_OR_CORRUPTION", "EFFECT_SINGLE_INVERTER_SHUTOFF", "DETECT_INVERTER_DISCREPANCY", "MITIGATE_INVERTER_SHUTOFF"),
        ("FM_INVERTER_OPEN_CIRCUIT", "COMP_IGBT", "CAUSE_SIGNAL_LOSS_OR_CORRUPTION", "EFFECT_SINGLE_INVERTER_SHUTOFF", "DETECT_CURRENT_DEVIATION", "MITIGATE_INVERTER_SHUTOFF"),
        ("FM_WINDING_INSULATION_FAILURE", "COMP_WINDING_SUBASM", "CAUSE_INSULATION_DEGRADATION", "EFFECT_SHORT_CIRCUIT_OR_GROUND_FAULT", "DETECT_TEMP_RISE", "MITIGATE_INSULATION"),
        ("FM_DUST_WATER_INGRESS", "SUBSYS_CONNECTOR_SEAL", "CAUSE_SEAL_OR_FILTER_DEGRADATION", "EFFECT_CORROSION_OR_CONTAMINATION", "DETECT_TEMP_RISE", "MITIGATE_SEALING"),
        ("FM_HV_TERMINAL_LOOSENING", "COMP_HV_CABLE", "CAUSE_SEAL_OR_FILTER_DEGRADATION", "EFFECT_TORQUE_DISTURBANCE", "DETECT_TEMP_RISE", "MITIGATE_SEALING"),
    ]
    for fm, comp, cause, effect, detect, mitigate in failure_specs:
        add(fm, comp, "affects", f"{fm} affects {comp}.", "simulated" if "SENSOR" in fm or "CONTROLLER" in fm or "INVERTER" in fm else "synthetic_demo", "SRC_STEP2_WP5_MODEL;SRC_SYNTH_FMEA_ASSUMPTIONS")
        add(fm, cause, "caused_by", f"{fm} is caused by {cause}.", "synthetic_demo", "SRC_SYNTH_FMEA_ASSUMPTIONS")
        add(fm, effect, "causes_effect", f"{fm} causes {effect}.", "simulated" if "INVERTER" in effect else "synthetic_demo", "SRC_STEP2_WP5_MODEL;SRC_SYNTH_FMEA_ASSUMPTIONS")
        add(fm, detect, "detected_by", f"{fm} is detected by {detect}.", "simulated" if detect != "DETECT_TEMP_RISE" else "synthetic_demo", "SRC_STEP2_WP5_MODEL;SRC_SYNTH_FMEA_ASSUMPTIONS")
        add(fm, mitigate, "mitigated_by", f"{fm} is mitigated by {mitigate}.", "simulated" if "INVERTER" in mitigate or "TORQUE" in mitigate else "observed", "SRC_STEP2_WP5_MODEL;SRC_STEP2_A4_COOLING;SRC_STEP2_A5_CONNECTORS")
    for detect in ["DETECT_NONZERO_AVG_CURRENT", "DETECT_PEAK_CURRENT", "DETECT_CURRENT_DEVIATION", "DETECT_INVERTER_DISCREPANCY"]:
        add(detect, "COMP_PCB_LOGIC", "implemented_in", f"{detect} is implemented in PCB logic.", "simulated", "SRC_STEP2_WP5_MODEL")
        add(detect, "MITIGATE_INVERTER_SHUTOFF", "triggers", f"{detect} triggers shutoff.", "simulated", "SRC_STEP2_WP5_MODEL")
    add("MITIGATE_INVERTER_SHUTOFF", "MITIGATE_TORQUE_REDIST", "enables", "Shutoff enables redistribution.", "simulated", "SRC_STEP2_WP5_MODEL")
    add("MITIGATE_TORQUE_REDIST", "EFFECT_MAINTAINED_TORQUE_CONTROL_CONTINUITY", "causes_effect", "Redistribution maintains continuity.", "simulated", "SRC_STEP2_WP5_MODEL")
    add("SIM_4INV_FAILURE_TEST", "EFFECT_MAINTAINED_TORQUE_CONTROL_CONTINUITY", "demonstrates", "4-inverter test demonstrated continuity.", "simulated", "SRC_STEP2_WP5_MODEL")
    add("SIM_1INV_FAILURE_TEST", "EFFECT_TORQUE_CONTROL_FUNCTION_FAILURE", "demonstrates", "1-inverter comparison showed failure.", "simulated", "SRC_STEP2_WP5_MODEL")
    return rows


def fmea_rows():
    cases = [
        ("CASE_IGBT_COOLING", "IGBT / Cooling Subsystem", "Switch phase current while maintaining thermal margin", "IGBT cooling failure", "Coolant blockage, leakage, poor thermal contact, air pocket, or degraded coolant flow", "IGBT overheating, derating, inverter shutdown risk, torque disturbance", "Temperature rise, coolant delta-T, inverter derating signal, thermal model residual", "Direct IGBT coolant contact through L-shaped cavity; add thermal monitoring and coolant diagnostics", "IGBT -> cooled_by -> L-shaped coolant lap -> cooling failure -> overheating", "observed_plus_synthetic", 8, 3, 4),
        ("CASE_POSITION_SENSOR", "Position Sensor Pair / Rotor Target", "Provide rotor position or speed information for torque control", "Position sensor failure", "Signal loss, corrupted sine/cosine signal, implausible rotor position", "Noisy current phase, torque disturbance, inverter 1 and 2 shutoff", "Non-zero average line current, about 335 ms", "Shut off inverter 1 and 2; redistribute torque", "Position sensor -> 64-tooth target -> failure -> non-zero average current -> shutoff", "simulated_plus_observed", 7, 4, 5),
        ("CASE_CURRENT_SENSOR", "Current Sensor", "Measure phase current", "Current sensor failure", "Signal loss, offset, saturation, wiring issue", "Incorrect current feedback, peak current event, inverter 1 shutoff", "Peak current threshold triggers instantly", "Circuit breaker / inverter isolation; torque redistribution", "Current sensor -> failure -> peak current detection -> inverter shutoff", "simulated_plus_observed", 8, 4, 3),
        ("CASE_CONTROLLER_COMM", "Left/Right Controller Communication", "Share failure and control information", "Controller communication failure", "Communication bus break, connector issue, logic fault", "Loss of coordination, inverter 1 and 2 shutoff", "Inverter current discrepancy", "Turn off affected inverter pair; use remaining inverters", "Board redundancy -> communication failure -> discrepancy -> pair shutoff", "simulated_plus_presumed", 7, 3, 3),
        ("CASE_CONTROLLER_FAILURE", "Controller Board / MCU-FPGA Logic", "Generate inverter control commands", "Controller failure", "MCU/FPGA/control logic fault, software fault", "Inverter command abnormality, inverter 1 shutoff", "Current close-loop deviation and inverter current discrepancy", "Failure flag, inverter isolation, torque redistribution", "Controller board -> controller failure -> deviation/discrepancy -> shutoff", "simulated_plus_observed", 8, 3, 3),
        ("CASE_INVERTER_COMMAND", "Inverter Command Path", "Command inverter phase voltages", "Inverter command failure", "Command signal stuck, PWM logic fault, gate command issue", "Incorrect inverter output, inverter 1 shutoff", "Current close-loop deviation and inverter current discrepancy", "Failure flag, inverter shutoff, torque redistribution", "FPGA/gate driver/IGBT chain -> command failure -> detection -> shutoff", "simulated_plus_observed", 8, 3, 3),
        ("CASE_INVERTER_OPEN", "Inverter Power Stage", "Conduct commanded phase current", "Inverter open circuit failure", "Open circuit in phase path, IGBT/module fault, busbar/weld issue", "Machine current transient, inverter 1 shutoff after peak dissipation", "Current close-loop deviation and inverter current discrepancy", "Circuit breaker/inverter isolation; torque redistribution", "IGBT/busbar path -> open circuit -> detection -> shutoff", "simulated_plus_observed", 9, 3, 3),
        ("CASE_WINDING_INSULATION", "Winding Subassembly", "Generate torque while isolated from core and windings", "Winding insulation failure", "Thermal aging, vibration, contamination, manufacturing defect", "Short circuit or ground fault, current imbalance, torque loss", "Insulation resistance test, current imbalance, protection trip", "PPS guide, wire insulation, over-molded plastic, gel protection", "Winding -> insulated_by -> PPS/wire/overmold -> insulation failure", "observed_plus_synthetic", 9, 2, 5),
        ("CASE_DUST_WATER", "Dust/Water Protection", "Seal electrical chamber and protect electronics", "Dust or water ingress", "Lip ring/filter/gasket/cable gland degradation", "Corrosion, contamination, leakage path, electronics failure", "Visual inspection, humidity/pressure sensor, isolation resistance", "Lip ring, air vent/filter, flat seals, gel, cable gland", "Sealing subsystem -> lip ring/filter/gel -> ingress failure", "observed_plus_synthetic", 8, 3, 6),
        ("CASE_HV_TERMINAL", "HV Cable Terminal", "Transfer HV power safely", "HV terminal loosening or degradation", "Terminal nut loosening, cable gland degradation, vibration", "Increased resistance, heat generation, intermittent HV supply", "Voltage drop, thermal hotspot, resistance check", "HV cable + terminal nuts + cable gland; inspection controls", "HV terminal -> potential loosening -> heat/power interruption", "observed_plus_synthetic", 9, 2, 5),
    ]
    rows = []
    for case_id, item, function, failure, cause, effect, detection, mitigation, path, conf, s, o, d in cases:
        rows.append({
            "case_id": case_id, "item": item, "function": function, "failure_mode": failure,
            "cause": cause, "effect": effect, "detection": detection, "mitigation": mitigation,
            "evidence_path": path, "confidence": conf, "s": s, "o": o, "d": d,
            "rpn": s * o * d, "synthetic_notes": "S/O/D and some FMEA fields are synthetic demo values."
        })
    return rows


def main():
    write_csv(OUT / "evidence.csv", evidence_rows(), ["source_id", "project", "document", "location", "evidence_summary", "confidence"])
    write_csv(OUT / "nodes.csv", nodes(), ["node_id", "label", "node_type", "description", "confidence", "source_ids"])
    write_csv(OUT / "edges.csv", edges(), ["edge_id", "source", "target", "relation", "description", "confidence", "source_ids"])
    write_csv(OUT / "fmea_seed.csv", fmea_rows(), ["case_id", "item", "function", "failure_mode", "cause", "effect", "detection", "mitigation", "evidence_path", "confidence", "s", "o", "d", "rpn", "synthetic_notes"])
    print(f"Wrote expanded graph to {OUT}")


if __name__ == "__main__":
    main()
