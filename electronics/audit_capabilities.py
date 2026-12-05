#!/usr/bin/env python3
"""Read-only capability audit. Run with python3 -B audit_capabilities.py.

Builds the reference netlist in memory, records connect-call source lines,
counts current parts (not frozen bom.csv files), and checks selected faults.
No design file is executed as __main__, changed, or generated.
"""
import csv
import importlib.util
import inspect
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("audit_v86", ROOT / "source/netlist-v8.6.py")
hw = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = hw
spec.loader.exec_module(hw)
orig_connect = hw.VerifiedPCBACircuitBuilder.connect
anchors = {}


def traced_connect(self, *args, **kwargs):
    anchors[(self.name, kwargs["ref"])] = inspect.currentframe().f_back.f_lineno
    return orig_connect(self, *args, **kwargs)


hw.VerifiedPCBACircuitBuilder.connect = traced_connect
old = dict(zip(("pdn", "logic"), (hw.build_pdn_60v_board_v5_0(), hw.build_isolated_logic_hub_board_v5_0())))


def read_csv(path):
    with (ROOT / path).open(newline="") as stream:
        return list(csv.DictReader(stream))


def old_parts(board):
    result = {}
    for conn in old[board].connections:
        part = result.setdefault(conn.ref, {
            "line": anchors[(old[board].name, conn.ref)], "part": conn.part_number,
            "lcsc": conn.lcsc_part, "pins": {}, "footprint": conn.footprint,
        })
        part["pins"][conn.pin] = conn.net
    return result


def counts():
    all_new = []
    for board in ("pdn", "pdn2", "logic"):
        parts = read_csv(f"{board}/parts.csv")
        fitted = [p for p in parts if p["populate"] == "1"]
        all_new += fitted
        print(board, json.dumps({
            "features": len(parts), "fitted": len(fitted),
            "not_factory_fitted": len(parts) - len(fitted),
            "class_types": {c: len({p["lcsc"] for p in fitted if p["class"] == c and p["lcsc"]}) for c in sorted({p["class"] for p in fitted})},
            "subsystem_fitted": dict(Counter(p["subsystem"] for p in fitted)),
        }))
    print("combined fitted", len(all_new), "class types", {
        c: len({p["lcsc"] for p in all_new if p["class"] == c and p["lcsc"]})
        for c in sorted({p["class"] for p in all_new})})
    print("combined all purchasable types", len({p["lcsc"] for b in ("pdn", "pdn2", "logic") for p in read_csv(f"{b}/parts.csv") if p["lcsc"]}))
    print("combined all coded types by class", {
        c: len({p["lcsc"] for b in ("pdn", "pdn2", "logic") for p in read_csv(f"{b}/parts.csv") if p["class"] == c and p["lcsc"]})
        for c in ("Basic", "Extended", "Preferred")})
    for b in old:
        parts = old_parts(b)
        print("v8.6", b, "features", len(parts), "nets", len(old[b].nets), "purchased features", sum("NO_BOM" not in p["lcsc"] for p in parts.values()), "types", len({p["lcsc"] for p in parts.values() if "NO_BOM" not in p["lcsc"]}))
    bom = read_csv("source/bom-panel.csv")
    print("v8.6 panel columns", list(bom[0]))
    print("v8.6 panel quantity", sum(int(r["Quantity"]) for r in bom))


def faults():
    p, l = old_parts("pdn"), old_parts("logic")
    checks = {
        "external_master_ground_short": p["SW_ONBOARD_MASTER_PWR"]["pins"]["3_OFF"] == "PWR_GND" and p["J_MASTER_PWR_SCREW"]["pins"] == {"1_VBAT_RAW": "VBAT_RAW", "2_SYS_PWR_EN": "SYS_PWR_EN"},
        "battery_connectors_parallel": p["J_BAT_EGO_1"]["pins"] == p["J_BAT_EGO_2"]["pins"],
        "camera_bank_shared": all(l[f"F_USBC_15W_PTC_{i}"]["pins"]["1"] == "+5V_USBC_BANK2" for i in (1, 2)),
        "no_pdn_fuses": not any(r.startswith("F_") for r in p),
        "backup_oled_main_rail": "+3V3_CLEAN" in l["J_LOGIC_OLED_I2C"]["pins"].values(),
        "backup_controllers_main_rail": all("+3V3_CLEAN" in l[r]["pins"].values() for r in ("U_SUP_CANFD_CTRL", "U_SUP_CANFD_CTRL_2")),
        "brake_gate_uses_outa": p["U_CHOP_COMP"]["pins"]["1_OUTA"] == p["U_CHOP_DRV"]["pins"]["IN+"],
        "brake_supply_same_as_master_enabled_buck": p["U_CHOP_COMP"]["pins"]["5_VDD"] == p["U_CHOP_DRV"]["pins"]["VDD"] == p["L_BUCK12"]["pins"]["2"] and p["U_BUCK_12V_PWR"]["pins"]["3_EN"] == "SYS_PWR_EN",
        "divider_claimed_parts": all(s in p[r]["part"] for r, s in (("R_UV_TOP", "220k"), ("R_UV_M18_BYP", "220k"), ("R_UV_BOT", "10k"), ("R_OV_TOP", "220k"), ("R_OV_BOT", "5.1k"))),
    }
    assert all(checks.values()), checks
    print("confirmed connectivity assertions", json.dumps(checks))
    print("LM5069 nominal UVLO 5S/10S/OVLO V", 2.5*(1+110/10), 2.5*(1+220/10), 2.5*(1+220/5.1))
    print("old PD preregulator W", 1.006*(1+220/10)*5)
    print("two 60 W ports input A at 92 percent", 120/(.92*1.006*(1+220/10)))
    print("two cameras A vs bank A", 2*3, 5)
    divider_gain = 1 / ((10/230) * 4.7 / (220*10/230+10+4.7))
    print("brake divider gain / OUTA turn-on / release", divider_gain, .4055*divider_gain, .400*divider_gain)
    print("original hot-swap intended power W at 42 V / timer ms", 22000/(130000*.0005)+.00118*42/.0005, 100e-9*4/85e-6*1000)
    print("new one-input A at Jetson 65 W, same logic estimate", 65/12+5.05, "30 A contact margin", 30/(65/12+5.05))
    print("precharge 4 mF energy J at 58.8 V", .5*.004*58.8**2)
    print("10 ohm vs 2.5 ohm precharge drop at .48 A", 10*.48, 2.5*.48)
    print("two-board old area / three-board current area mm2", 95*78+100*76, 140*140+110*90+110*95)
    new_nets = {b: {r["ref"]+":"+r["pad"]: r["net"] for r in read_csv(b+"/netlist.csv")} for b in ("pdn", "pdn2", "logic")}
    current = {
        "two_distinct_logic_inlets": new_nets["logic"]["J_UMBILICAL_LOGIC_XT60:1"] != new_nets["logic"]["J_UMBILICAL_ORIN_XT60:1"],
        "camera_1p5A_select": all(new_nets["logic"][f"U_USBC_PORT_{i}:8"] == "LOGIC_GND" for i in (1, 2)),
        "monitor_is_battery_side": new_nets["pdn"]["U_PDN_INA238:8"] == "VBAT_PROT",
        "IO2_is_armed_readback": new_nets["pdn"]["U_PDN_IO_EXP:3"] == "DONE_SNS",
        "logic_brick_ahead_of_motor_switch": new_nets["pdn"]["F_AUX:1"] == "VBAT_PROT" and new_nets["pdn2"]["U_ISO_12V:1"] == "VBAT_AUX",
    }
    assert all(current.values()), current
    print("current connectivity assertions", json.dumps(current))
    print("CAN one 240 ohm far end plus pair 120 ohm / three 240 ohm far ends", 1/(1/240+1/120), 240/3)


def report_check():
    """Check reference bounds and table shape; prose/technical review is separate."""
    report = (ROOT / "CAPABILITIES.md").read_text()
    aliases = {"A": "source/architecture-v8.6.md", "N": "source/netlist-v8.6.py", "B": "source/bom-panel.csv"}
    refs = re.findall(r"(?<![\w/])([ABN]|(?:[\w.-]+/)*[\w.-]+\.(?:md|py|csv)):(\d+)", report)
    errors = []
    for path, number in refs:
        target = ROOT / aliases.get(path, path)
        if not target.is_file() or not 0 < int(number) <= len(target.read_text().splitlines()):
            errors.append((path, number))
    counts = Counter()
    in_capabilities = False
    for num, line in enumerate(report.splitlines(), 1):
        if line.startswith("## "):
            in_capabilities = line.startswith("## Capability table:")
        if in_capabilities and line.startswith("| ") and not line.startswith("| Item "):
            cells = [v.strip() for v in line.strip("|").split("|")]
            if len(cells) != 5:
                errors.append(("table columns", num, len(cells)))
            elif cells[-1] not in ("same", "better", "worse-justified", "worse-unjustified", "v8.6 could not deliver"):
                errors.append(("verdict", num, cells[-1]))
            else:
                counts[cells[-1]] += 1
    print("report references checked", len(refs), "capability rows", dict(counts))
    assert not errors, errors
    banned = r"(?i)\b(delv[e]|foster|leverage|genuinely)\b|the whole of|in its own terms|it is worth noting|Bottom Line"
    print("writing pattern candidates", re.findall(banned, report))
    long = []
    prose = "\n".join(s for s in report.splitlines() if not s.startswith(("|", "#")))
    for sent in re.split(r"(?<=[.!?])\s+", prose):
        if len(sent.split()) > 45:
            long.append((len(sent.split()), sent[:160]))
    print("long prose candidates", json.dumps(long))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "report":
        report_check()
    elif len(sys.argv) > 1 and sys.argv[1] == "old":
        board = sys.argv[2]
        filters = sys.argv[3:]
        for ref, part in old_parts(board).items():
            if not filters or any(f in ref for f in filters):
                print(ref, json.dumps(part))
    else:
        counts()
        faults()
