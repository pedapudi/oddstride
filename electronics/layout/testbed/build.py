#!/usr/bin/env python3
"""Build the two-layer test board (electronics/testbed/TEST-PLAN.md) from its contract.

Steps: gen.py (six-layer board and schematic from the contract), then here: two copper layers and their stackup,
placement from the table below, power pours on both layers, Freerouting for the signal nets (Specctra DSN/SES),
a ground pour on both layers with stitching vias, zone fill, silk legends, positions.csv and renders.

usage: tools/.venv/bin/python layout/testbed/build.py [--place-only] [--passes N]
Freerouting: the jar path is FREEROUTING or the newest freerouting-*.jar under a .cache/freerouting folder.
"""
import argparse, math, os, re, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path.insert(0, str(E / 'tools'))
from common import *  # noqa: E402,F401  pcb, nm, mm, vec, fill, Contract, render, rounded_outline, corner_radii
from shapely.geometry import box, Point, Polygon  # noqa: E402
from shapely.ops import unary_union, split  # noqa: E402
from shapely.geometry import LineString  # noqa: E402

SRC = E / 'testbed'
OUT = E / 'tools' / 'out' / 'testbed'
W, H = 100.0, 90.0
GAP = 0.5            # pour gap between different nets (power classes 0.5 mm)

# ---------------------------------------------------------------------------- placement (x, y, rotation), mm, y down
P = {}
def at(ref, x, y, r=0): P[ref] = (x, y, r)
def col(refs, x, y0, dy, r=0):
    for i, ref in enumerate(refs): at(ref, x, y0 + i * dy, r)
def row(refs, x0, y, dx, r=0):
    for i, ref in enumerate(refs): at(ref, x0 + i * dx, y, r)

# HOTSWAP, north-west. Terminals on the west edge; three TOLLs in a column, drains west, sources east; the load-step
# TOLL below them with its drain toward T_HS_LOAD.
at('T_VIN_HS', 4.5, 5); at('T_GND_HS', 4.5, 15); at('T_VOUT_HS', 4.5, 37.5); at('T_HS_LOAD', 4.5, 48)
at('R_SHUNT_H', 13, 4.5)
at('C_HS_IN', 9.8, 10.5, 90)
for k, y in zip((1, 2, 3), (6.5, 18.0, 29.5)):
    at(f'Q_HS_{k}', 25, y, 180); at(f'R_HS_G{k}', 34, y + 4.2)
at('U_HOTSWAP', 41, 18, 180)
at('C_HS_BST', 37.6, 12.5); at('C_HS_BST2', 37.6, 10.8)
col(['R_HS_SET', 'R_HS_ISCP', 'R_HS_KP', 'R_HS_KN', 'R_HS_VS'], 37.6, 22.5, 2.1)
col(['C_HS_KP', 'C_HS_KN', 'C_HS_VIN'], 41.6, 26.7, 2.1)
col(['R_HS_EN_T', 'R_HS_EN_B', 'R_HS_INP', 'R_HS_INP_PD', 'R_HS_FLT_PU', 'R_HS_IWRN', 'R_HS_TMR'], 47.5, 12.0, 1.7)
col(['C_HS_TMR', 'C_HS_TMR_2', 'C_HS_TMR_3', 'C_HS_TMR_4'], 47.0, 25.5, 3.5)
at('TP_HS_VIN_KELVIN', 13.5, 11.5); at('TP_HS_SENSE_KELVIN', 13.5, 15.5)   # DMM across the shunt's sense pads
at('R_HS_BLEED', 11.5, 43.5, 90); at('C_HS_OUT', 14.5, 43.5, 90)
row(['TP_HS_DRAIN_NODE', 'TP_HS_GATE_Q1', 'TP_HS_GATE_COMMON', 'TP_HS_BST', 'TP_VOUT_HS', 'TP_HS_TMR', 'TP_HS_FLT',
     'TP_HS_INP', 'TP_GND_1'], 12.0, 37.5, 3.4)
at('Q_HSL', 24, 47, 180)
at('U_HSL_DRV', 36, 51); at('C_HSL_DEC', 36, 47.5); at('R_HSL_G', 32.5, 54.0); at('R_HSL_GPD', 32.5, 56.0)
at('R_HSL_S', 40.5, 53.5); at('R_HSL_PD', 40.5, 55.5)
at('TP_HSL_GATE', 25, 57.0); at('TP_GND_2', 28.6, 57.0)

# MEASURE, south-west: XIAO with USB out of the south edge; transceiver west of it, I2C and NTC parts east.
at('U_XIAO', 36, 79, 270)
at('U_CAN', 15, 78, 0)
at('R_CAN_TXD_PU', 20.5, 73.5, 90); at('C_CAN_VCC', 10.5, 74.5, 90); at('C_CAN_VIO', 10.5, 81.5, 90)
at('R_CAN_TERM', 21.0, 82.5, 90)
at('J_CAN', 14.0, 86.5, 90)
at('TP_3V3', 30.6, 63.5); at('TP_GND_3', 23.4, 63.5)
at('R_SDA_PU', 47.5, 68.0, 90); at('R_SCL_PU', 49.2, 68.0, 90)
at('R_NTC1_PU', 47.5, 74.0, 90); at('C_NTC1', 49.2, 74.0, 90)
at('J_NTC1', 49.0, 86.5, 90)
at('TP_GND_4', 52.5, 81.0)

# ACTBUS and CHOPPER, east. Terminals on the north edge; supply diode, freewheel diode and chopper TOLL in a row under
# them; comparator block west of the bus spine; shunts and ports on the east edge.
at('T_VSUP', 56, 4.5); at('T_GND_SUP', 65, 4.5); at('T_DUMP_P', 74, 4.5); at('T_DUMP_N', 86, 4.5)
at('D_IN', 57, 19, 270)
at('D_BRAKE_FW', 72, 18, 180); at('Q_CHOP', 89.5, 18, 180)
at('R_CHOP_G', 93.5, 26.5, 90); at('U_CHOP_DRV', 88.5, 29.5, 0); at('C_DRV_DEC1', 84.5, 29.5, 90)
at('R_BRAKE_SNUB', 81, 26.0, 0); at('C_BRAKE_SNUB', 81, 29.0, 0)
at('C_ACT_HF2', 76.4, 28.6, 0)
at('TP_CHOP_DRV_OUT', 93.5, 31.0); at('TP_CHOPPER_GATE', 97.0, 26.5); at('TP_BRAKE_DRAIN', 80.5, 9.5)
# chopper comparator and backup divider west of the spine; the rev B relative trigger (P59) between them and the
# spine: input filters and blocking diodes beside the bus spine, the matched pair under them, the output parts in the
# column next to the comparator's BK_OUT input
at('U_CHOP_COMP', 55, 31.5, 0)
col(['R_CB_T1', 'R_CB_T2', 'R_CB_B', 'C_CB', 'C_CB_2', 'R_CHOP_PULLUP', 'R_CHOP_REF', 'C_CHOP_REF'], 52.2, 36.0, 1.7)
col(['R_CHOP_HYS', 'R_CHOP_HYS_3', 'R_CHOP_HYS_2', 'R_BK_L', 'C_BK', 'R_BK_HYS'], 55.8, 36.0, 1.7)
col(['R_BK_FR', 'R_BK_FB', 'R_RAW_BLEED', 'R_BK_K1', 'R_BK_K2', 'R_BK_E', 'R_BK_S'], 60.9, 28.4, 1.7)
at('C_BK_FR', 64.8, 28.5); at('C_BK_FB', 64.8, 30.5); at('D_BK_RAW', 64.9, 32.85); at('D_BK_BUS', 64.9, 35.25)
at('Q_BK', 64.8, 38.6); at('Q_BKC', 64.8, 42.2); at('Q_BK_SINK', 60.7, 41.05); at('U_CHOP_REF', 60.0, 44.75, 90)
at('R_BK_C', 56.0, 46.6)
at('Q_VCHOP', 55.5, 52.5, 0); at('D_VCHOP', 65.0, 48.4, 0); at('R_VZ', 64.5, 51.6, 0); at('R_VZ2', 64.5, 54.3, 0)
at('C_VCHOP', 64.5, 57.0, 0); at('D_OR_ACT', 55.5, 58.0, 0); at('D_OR_HS', 55.5, 60.8, 0)
at('Q_CHOP_SENSE', 62.0, 60.3, 0); at('R_CHOP_SENSE_PU', 65.0, 60.3, 90); at('R_CHOP_SENSE', 66.7, 60.3, 90)
row(['TP_VBUS_SNS', 'TP_BK_OUT', 'TP_REF_CHOP', 'TP_CHOP_N', 'TP_VCHOP'], 52.5, 64.5, 3.6); at('TP_GND_5', 49.0, 64.5)
# bus, shunts and ports
at('C_ACT_BULK', 62, 76, 180); at('C_ACT_HF1', 76.2, 62.0, 0); at('TP_VBUS_ACT', 71.8, 68.0)
PX = W - 12.28 + 0.5      # XT30 centre: mating face 0.5 mm past the east edge (breakout6 practice)
at('J_PORT_A', PX, 49.5, 90); at('J_PORT_B', PX, 74.5, 90)
at('R_SH_A', 77.5, 52.4, 0); at('R_SH_B', 77.5, 78.4, 0)
at('U_INA_A', 79, 44.5, 0); at('C_INA_A_VS', 83.5, 41.5, 90); at('C_INA_A_DIFF', 83.5, 45.6, 90)
at('R_INA_A_P', 77.0, 47.85); at('R_INA_A_N', 80.5, 47.85)
at('U_INA_B', 79, 70.5, 0); at('C_INA_B_VS', 83.5, 67.5, 90); at('C_INA_B_DIFF', 83.5, 71.6, 90)
at('R_INA_B_P', 77.0, 73.85); at('R_INA_B_N', 80.5, 73.85)
# SENSE, west under the hot-swap: copies of the core's precharge-ready (Q_PR, U_CMP_B) and weak-pack (U_CMP_MID,
# U_TOP) stages. VIN_HS and VOUT_HS stand for the pack and the motor rail; J_MID takes the middle wire at the west edge.
# The lower-pack string as a ladder in signal order: R_MW, R_MID_T (turned so BAT_MID_IN joins R_MW in a straight
# line) and R_MID_T2 down the first column, the 10k trio side by side down the second, so each node is one short
# track. Its bottom leg (R_MID_B, R_MID_B2) and filter C_MID sit by U_CMP_MID, where MID_SNS enters the comparator.
col(['R_MW', 'R_MID_T', 'R_MID_T2'], 10.2, 47.0, 1.7); at('R_MID_T', 10.2, 48.7, 180)
col(['R_MID_T3', 'R_MID_T4', 'R_MID_T5'], 13.8, 47.0, 1.7)
col(['R_MID_B', 'R_MID_B2'], 6.0, 54.0, 1.7, 180); at('C_MID', 2.6, 59.6, 0)
at('R_TOP_L', 11.8, 54.7); at('C_TOP', 11.9, 56.6)
at('Q_PR', 16.0, 54.2); at('U_REF', 20.0, 54.2)
col(['R_PR_E', 'R_PR_B'], 15.6, 57.0, 1.65); col(['R_PR_C', 'R_PR_L', 'C_PR'], 19.6, 57.0, 1.65)
at('C_REF', 23.0, 54.0, 90); at('C_REF_IN', 25.5, 54.25, 0)
# U_TOP's supply (P62): Q_TOPN on D_TOP, fed by R_TOP_BIAS through the switch Q_TOPS, R_TOPS_E, R_TOPS_B and Q_TOPG.
# It takes VIN_HS and feeds only U_TOP, so it sits on the pack feed west of the hot-swap TOLLs, between the west-edge
# terminals and Q_HS_2/3, where the VIN_HS feed to the sense block runs on B.Cu; this leaves the sense block its room.
at('R_TOPS_B', 8.9, 21.0, 90); at('Q_TOPG', 12.0, 21.0, 180)
at('R_TOPS_E', 8.9, 24.6, 90); at('Q_TOPS', 12.0, 24.6, 0); at('R_TOP_BIAS', 15.6, 24.6, 0)
at('D_TOP', 11.6, 28.4, 180); at('Q_TOPN', 16.0, 28.8, 0)
# The presence stage by the test-pad row and the XIAO.
at('Q_LWEAK', 24.0, 74.25, 0); at('R_PRS_T', 20.5, 76.0, 0); at('R_PRS_B', 18.0, 74.25, 0); at('R_PRS_PU', 25.0, 77.0, 0)
at('TP_PRS_OUT', 27.25, 66.5)
# The upper-pack level shifter (U_TOP's loop with Q_TOP and the R_TOP_E string) in the free strip north of the
# hot-swap, beside VIN_HS (the pack): the sense block has no room left for it. TOP_SNS, TOP_G and TOP_VCC run to it.
at('U_TOP', 42.0, 5.0, 0); at('Q_TOP', 36.25, 3.25, 90); at('C_TOP_V', 47.5, 2.5, 90)
at('R_TOP_E3', 37.25, 7.0, 90); at('R_TOP_E4', 35.5, 8.0, 90); at('R_TOP_E2', 39.75, 8.75, 0); at('R_TOP_E', 43.0, 8.75, 0)
at('R_TOP_IN', 47.5, 7.0, 0); at('TP_TOP_X', 46.25, 9.5)
at('U_CMP_MID', 5.2, 63.8, 0); at('U_CMP_B', 16.8, 63.8, 0)
at('C_CMP_MID', 10.2, 62.6, 90); at('C_CMP_B', 11.9, 62.6, 90); at('R_MIDOK_PU', 10.2, 66.0, 90); at('R_PROK_PU', 11.9, 66.0, 90)
at('J_MID', 2.0, 69.0, 0)
row(['TP_MID', 'TP_MID_SNS', 'TP_TOP_SNS', 'TP_MID_OK', 'TP_PR_SNS', 'TP_PR_OK', 'TP_REF25'], 5.4, 69.8, 3.2)
at('TP_GND_6', 4.6, 74.6)

# LINK, centre: the pdn2 level shifter next to the bus, the far-end INA237 with the core's pull-ups, and the two cable
# pad rows side by side so the test cable leaves from one and returns to the other.
at('Q_LINK_SDA', 44.0, 51.5); at('Q_LINK_SCL', 48.0, 51.5)
at('U_INA_L', 46.5, 42.5, 0); at('C_INA_L_VS', 46.5, 45.6)
at('R_LINK_SDA_PU', 44.2, 47.6); at('R_LINK_SCL_PU', 48.0, 47.6); at('R_LINK5', 44.2, 55.4)
at('J_LINK_N', 35.5, 59.7, 90); at('J_LINK_F', 35.5, 63.5, 90)
# bench feet
at('H_1', 4.5, 85.5); at('H_2', 64.5, 86.0); at('H_3', 95.5, 4.5); at('H_4', 4.5, 26.5)


def jar():
    if os.environ.get('FREEROUTING'): return Path(os.environ['FREEROUTING'])
    found = sorted(Path('/tmp').glob('claude-*/**/.cache/freerouting/freerouting-*.jar')) + sorted(E.glob('tools/.cache/freerouting/freerouting-*.jar'))
    if not found: raise FileNotFoundError('no freerouting jar; set FREEROUTING')
    return found[-1]


STACKUP = ('(stackup (layer "F.SilkS" (type "Top Silk Screen")) (layer "F.Paste" (type "Top Solder Paste")) '
           '(layer "F.Mask" (type "Top Solder Mask") (thickness 0.01)) (layer "F.Cu" (type "copper") (thickness 0.035)) '
           '(layer "dielectric 1" (type "core") (thickness 1.51) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02)) '
           '(layer "B.Cu" (type "copper") (thickness 0.035)) (layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01)) '
           '(layer "B.Paste" (type "Bottom Solder Paste")) (layer "B.SilkS" (type "Bottom Silk Screen")) '
           '(copper_finish "HAL lead-free") (dielectric_constraints no))')
STACK_LABEL = 'JLC two layers, 1 oz outer, FR-4 1.6 mm, lead-free HASL'


def restack2(path):
    text = Path(path).read_text(); i = text.index('(stackup'); depth = 0
    for j in range(i, len(text)):
        depth += {'(': 1, ')': -1}.get(text[j], 0)
        if depth == 0: break
    text = text[:i] + STACKUP + text[j + 1:]
    text = re.sub(r'\(property "Stackup" "[^"]*"\)', f'(property "Stackup" "{STACK_LABEL}")', text)
    Path(path).write_text(text)


# Short silk names for the test pads, read under a scope probe; PROCEDURES.md keys them to the nets.
TP_LABEL = {'TP_HS_DRAIN_NODE': 'DRN', 'TP_HS_GATE_Q1': 'G1', 'TP_HS_GATE_COMMON': 'GAT', 'TP_HS_BST': 'BST', 'TP_VOUT_HS': 'OUT',
            'TP_HS_TMR': 'TMR', 'TP_HS_FLT': 'FLT', 'TP_HS_INP': 'INP', 'TP_HS_VIN_KELVIN': 'K+', 'TP_HS_SENSE_KELVIN': 'K-',
            'TP_HSL_GATE': 'LDG', 'TP_3V3': '3V3', 'TP_CHOP_DRV_OUT': 'DRV', 'TP_CHOPPER_GATE': 'CHG',
            'TP_BRAKE_DRAIN': 'BRK', 'TP_VBUS_SNS': 'BSN', 'TP_BK_OUT': 'BKO', 'TP_REF_CHOP': 'REF', 'TP_CHOP_N': 'CHN',
            'TP_VCHOP': 'VCH', 'TP_VBUS_ACT': 'BUS', 'TP_MID': 'MID', 'TP_MID_SNS': 'MSN', 'TP_TOP_SNS': 'TSN',
            'TP_MID_OK': 'MOK', 'TP_PR_SNS': 'PRS', 'TP_PR_OK': 'RDY', 'TP_REF25': 'R25',
            'TP_PRS_OUT': 'PRE', 'TP_TOP_X': 'TX'}
LABEL_SIDE = {'TP_HS_VIN_KELVIN': (2.6, 0), 'TP_HS_SENSE_KELVIN': (2.6, 0), 'TP_CHOPPER_GATE': (0, -2.3), 'TP_CHOP_DRV_OUT': (0, 2.3)}
# Reference text moved off its default spot where the dense rev B blocks would overlap it: (x, y, angle), mm.
REF_AT = {'U_CMP_MID': (8.9, 60.4, 0), 'U_CMP_B': (21.2, 61.0, 0), 'J_LINK_N': (40.6, 57.3, 0), 'J_LINK_F': (40.6, 65.9, 0),
          'J_MID': (2.4, 66.9, 0)}


def labels(b):
    """Test pads: the reference is hidden and a short name (3 characters at most, 0.8 mm) sits under the pad, so a row at
    3.4 mm pitch stays readable. Passive, small-diode and SOT-23/SOT-223/SOT-363 references are hidden too: they collide in the dense
    blocks, and JLC places from the CPL, not the silk. ICs, transistors, connectors and terminals keep theirs."""
    for d in [d for d in b.GetDrawings() if isinstance(d, pcb.PCB_TEXT) and d.GetLayer() == pcb.F_SilkS and d.GetText() in set(TP_LABEL.values()) | {'GND'}]:
        b.RemoveNative(d)
    for f in b.GetFootprints():
        ref = f.GetReference()
        if ref.startswith(('TP_', 'R_', 'C_', 'D_OR_', 'D_BK_', 'D_TOP', 'H_')): f.Reference().SetVisible(False)
        if ref.startswith(('Q_', 'U_')) and any(k in str(f.GetFPID().GetUniStringLibId()) for k in (':SOT-2', ':SOT-3')): f.Reference().SetVisible(False)
        if ref in REF_AT:
            x, y, ang = REF_AT[ref]; f.Reference().SetPosition(vec(x, y)); f.Reference().SetTextAngleDegrees(ang)
        if ref.startswith('T_') and mm(f.GetPosition().y) < 10:   # north-edge terminals: name between the ring and the edge
            f.Reference().SetTextSize(vec(0.8, 0.8)); f.Reference().SetTextThickness(nm(0.12))
            f.Reference().SetPosition(vec(mm(f.GetPosition().x), 0.85))
        if not ref.startswith('TP_'): continue
        name = 'GND' if ref.startswith('TP_GND') else TP_LABEL[ref]
        dx, dy = LABEL_SIDE.get(ref, (0, 2.3)); x, y = mm(f.GetPosition().x), mm(f.GetPosition().y)
        txt = pcb.PCB_TEXT(b); txt.SetText(name); txt.SetLayer(pcb.F_SilkS); txt.SetPosition(vec(x + dx, y + dy))
        txt.SetTextSize(vec(0.8, 0.8)); txt.SetTextThickness(nm(0.15)); b.Add(txt)


def place(b):
    refs = {f.GetReference() for f in b.GetFootprints()}
    missing = sorted(refs - set(P))
    if missing: raise ValueError(f'unplaced: {missing}')
    for f in b.GetFootprints():
        ref = f.GetReference()
        if ref in P:
            x, y, r = P[ref]; f.SetPosition(vec(x, y)); f.SetOrientationDegrees(r)
    for ref in ('J_PORT_A', 'J_PORT_B'):   # solid joins to the pours: the 15 A pins, soldered by hand with a 60 W iron
        for q in b.FindFootprintByReference(ref).Pads(): q.SetLocalZoneConnection(pcb.ZONE_CONNECTION_FULL)
    for f in b.GetFootprints():   # the generated symbols carry no exclude-from-BOM flag; the library test pads and holes do
        f.SetAttributes(f.GetAttributes() & ~pcb.FP_EXCLUDE_FROM_BOM)
    for f in b.GetFootprints():
        f.Reference().SetVisible(True); f.Reference().SetTextSize(vec(0.8, 0.8)); f.Reference().SetTextThickness(nm(0.12))


def main():
    a = argparse.ArgumentParser(description=__doc__); a.add_argument('--place-only', action='store_true'); a.add_argument('--passes', type=int, default=30); a.add_argument('--stitch-only', action='store_true'); a.add_argument('--labels-only', action='store_true')
    args = a.parse_args()
    py = sys.executable
    if args.stitch_only:   # the second grid only, on a board already routed and stitched by the first
        c = Contract(SRC); path = c.pcb
        b = pcb.LoadBoard(str(path)); stitch(b, 0.0); fill(b); pcb.SaveBoard(str(path), b); restack2(path); render(c); return
    if args.labels_only:   # silk only, on the routed board
        c = Contract(SRC); path = c.pcb
        b = pcb.LoadBoard(str(path)); labels(b); fill(b); pcb.SaveBoard(str(path), b); restack2(path); render(c); return
    subprocess.run([py, str(E / 'tools' / 'gen.py'), str(SRC)], check=True, cwd=E / 'tools')
    c = Contract(SRC); path = c.pcb
    b = pcb.LoadBoard(str(path))
    b.SetCopperLayerCount(2)
    for z in list(b.Zones()): b.RemoveNative(z)
    for t in list(b.GetTracks()): b.RemoveNative(t)
    place(b)
    pcb.SaveBoard(str(path), b); restack2(path)
    if args.place_only:
        render(c); return
    route_and_pour(c, path, args.passes)
    render(c)

# ---------------------------------------------------------------------------- copper
# Power pours on F.Cu only, so B.Cu stays one ground plane under the whole board (the 15 A actuator return and every
# signal reference). 8 mm or more of 1 oz F.Cu carries the 15 A of one XT30 port (post.py judges it).
def poly(*pts): return Polygon(pts)
POWER = {
 'VSUP': [box(50.5, 0.8, 61.0, 14.9)],
 'VBUS_ACT': [box(51.0, 15.4, 76.9, 26.6), box(69.5, 0.8, 78.5, 15.4), box(68.6, 26.6, 75.0, 89.2), box(59.6, 73.5, 68.6, 78.5)],
 'BRAKE_DRAIN': [box(77.4, 0.8, 92.0, 11.0), box(77.4, 11.0, 90.2, 24.0), box(77.4, 24.0, 80.8, 27.2)],
 'PORT_A_POS': [poly((77.2, 49.0), (84.5, 49.0), (84.5, 51.4), (91.5, 51.4), (91.5, 57.0), (77.2, 57.0))],
 'PORT_B_POS': [poly((77.2, 75.0), (84.5, 75.0), (84.5, 76.4), (91.5, 76.4), (91.5, 83.0), (77.2, 83.0))],
}


def add_zone(b, net, layer, geom, name, clearance, priority):
    z = pcb.ZONE(b); z.SetLayer(layer); z.SetNet(b.FindNet(net)); z.SetZoneName(name); z.SetAssignedPriority(priority)
    o = z.Outline(); o.NewOutline()
    for x, y in list(geom.exterior.coords)[:-1]: o.Append(nm(x), nm(y))
    z.SetLocalClearance(nm(clearance)); z.SetMinThickness(nm(0.25)); z.SetPadConnection(pcb.ZONE_CONNECTION_FULL)
    z.SetIslandRemovalMode(pcb.ISLAND_REMOVAL_MODE_ALWAYS); b.Add(z); return z


def track(b, net, a, d, width, layer=pcb.F_Cu):
    t = pcb.PCB_TRACK(b); t.SetStart(vec(*a)); t.SetEnd(vec(*d)); t.SetLayer(layer); t.SetWidth(nm(width)); t.SetNet(b.FindNet(net)); b.Add(t)


def keepout(b, geom, name, layers=(pcb.F_Cu, pcb.B_Cu)):
    z = pcb.ZONE(b); z.SetIsRuleArea(True); z.SetZoneName(name)
    ls = pcb.LSET()
    for layer in layers: ls.AddLayer(layer)
    z.SetLayerSet(ls)
    z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowCopperPour(False)
    z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    o = z.Outline(); o.NewOutline()
    for x, y in list(geom.exterior.coords)[:-1]: o.Append(nm(x), nm(y))
    b.Add(z)


def via(b, net, xy, size=0.8, drill=0.4):
    v = pcb.PCB_VIA(b); v.SetPosition(vec(*xy)); v.SetWidth(nm(size)); v.SetDrill(nm(drill)); v.SetNet(b.FindNet(net)); b.Add(v)


def pad_xy(b, ref, num, pick=min):
    pads = [p for p in b.FindFootprintByReference(ref).Pads() if p.GetNumber() == num]
    p = pick(pads, key=lambda q: q.GetSize().x * q.GetSize().y)
    return mm(p.GetPosition().x), mm(p.GetPosition().y)


def routing_keepouts(b):
    """Keep-outs the router needs (removed again by after_import)."""
    # While routing only: no signal copper on F.Cu inside the power pours, so they stay whole; signals cross them on
    # B.Cu. Removed again before the final fill, so the explicit tracks above are not flagged.
    # Freerouting drops a keep-out that encloses a pin centre, so the pads are cut out and any piece left with a hole
    # is split through the hole.
    pads = unary_union([pad_shape(q).buffer(0.3) for f in b.GetFootprints() for q in f.Pads() if q.IsOnLayer(pcb.F_Cu)])
    n = 0
    for net, geoms in POWER.items():
        todo = list(getattr(g := unary_union(geoms).buffer(0.3, join_style=2).difference(pads), 'geoms', [g]))
        while todo:
            piece = todo.pop()
            if piece.area < 1.0: continue
            if piece.interiors:
                x = piece.interiors[0].centroid.x
                todo += list(split(piece, LineString([(x, -1), (x, H + 1)])).geoms); continue
            keepout(b, piece, f'route keepout {net} {n}', (pcb.F_Cu,)); n += 1
    # The router does not hold the 0.3 mm copper-to-edge rule; strips along the edges keep its tracks and vias 0.9 mm in.
    for k, g in enumerate((box(0, 0, W, 0.9), box(0, H - 0.9, W, H), box(0, 0, 0.9, H), box(W - 0.9, 0, W, H))):
        keepout(b, g, f'route keepout edge {k}')


def after_import(b):
    """After the SES import: drop the routing keep-outs and fix the router's via drills and necked tracks."""
    for z in list(b.Zones()):
        if z.GetIsRuleArea() and z.GetZoneName().startswith('route keepout'): b.RemoveNative(z)
    for v in list(b.GetTracks()):   # the SES import can pair a class 0.4 mm drill with the router's 0.6 mm pad: drill 0.3, as routed
        if v.Type() == pcb.PCB_VIA_T and mm(v.GetWidth(pcb.F_Cu)) - mm(v.GetDrillValue()) < 0.3 - 1e-6:
            v.SetDrill(nm(mm(v.GetWidth(pcb.F_Cu)) - 0.3))
        elif v.Type() != pcb.PCB_VIA_T and mm(v.GetWidth()) < 0.16:   # the router necks down at some pins; JLC's floor is 0.1 mm, ours 0.16
            if v.GetNetname() == 'GND': b.RemoveNative(v)   # widening can break clearance; the pours on both layers join ground pins
            else: v.SetWidth(nm(0.16))


def route_and_pour(c, path, passes):
    b = pcb.LoadBoard(str(path))
    for net, geoms in POWER.items():
        g = unary_union(geoms)
        for i, part in enumerate(getattr(g, 'geoms', [g])): add_zone(b, net, pcb.F_Cu, part, f'{net} F {i + 1}', GAP, 2)
    # TO-263 middle lead: the cathode, joined to its tab (the part joins them inside; the land does not).
    for ref, (dx, dy) in (('D_IN', (0, 1)), ('D_BRAKE_FW', (-1, 0))):
        x, y = pad_xy(b, ref, '2'); track(b, 'VBUS_ACT', (x, y), (x + 4.5 * dx, y + 4.5 * dy), 0.8)
    # Kelvin taps: the sense pads sit inside the power pours, which the router treats as obstacles, so the two sense
    # lines of each ASR are drawn here, pad to filter resistor, as a pair (core practice).
    for s in 'AB':
        for kp, r in (('2', f'R_INA_{s}_P'), ('3', f'R_INA_{s}_N')):
            track(b, f'SH_{s}_K{"P" if kp == "2" else "N"}', pad_xy(b, f'R_SH_{s}', kp), pad_xy(b, r, '1'), 0.25)
    # D_IN anodes (pins 1 and 3) joined round the north of the cathode pin.
    (x1, y1), (x3, _) = pad_xy(b, 'D_IN', '1'), pad_xy(b, 'D_IN', '3')
    for a, d in (((x1, y1), (x1, 8.3)), ((x1, 8.3), (x3, 8.3)), ((x3, 8.3), (x3, y1))): track(b, 'VSUP', a, d, 0.8)
    routing_keepouts(b)
    fill(b); pcb.SaveBoard(str(path), b)
    work = OUT / 'route'; work.mkdir(parents=True, exist_ok=True)
    dsn, ses = work / 'testbed.dsn', work / 'testbed.ses'
    if not pcb.ExportSpecctraDSN(b, str(dsn)): raise RuntimeError('DSN export failed')
    log = work / 'freerouting.log'
    with open(log, 'w') as fh:
        subprocess.run(['java', '-jar', str(jar()), '-de', str(dsn), '-do', str(ses), '-mp', str(passes), '-mt', '8', '--router.optimizer.enabled=false'],
                       stdout=fh, stderr=subprocess.STDOUT, check=True, timeout=3600)
    b = pcb.LoadBoard(str(path))
    if not pcb.ImportSpecctraSES(b, str(ses)): raise RuntimeError('SES import failed')
    after_import(b)
    outline = box(0.4, 0.4, W - 0.4, H - 0.4)
    for layer, name in ((pcb.F_Cu, 'F'), (pcb.B_Cu, 'B')): add_zone(b, 'GND', layer, outline, f'GND {name}', 0.3, 0)
    fill(b)
    stitch(b, 2.5)
    fill(b)
    stitch(b, 0.0)   # the interleaved grid: the port returns share their way to the plane over more barrels
    labels(b)
    fill(b); pcb.SaveBoard(str(path), b); restack2(path)


def stitch(b, off=2.5):
    """Ground vias on a 5 mm grid (offset off) wherever both layers are ground copper, clear of pads, tracks and other vias."""
    import shapely
    def gnd(layer):
        return unary_union([shape(z.GetFilledPolysList(layer)) for z in b.Zones() if z.GetNetname() == 'GND' and z.IsOnLayer(layer)])
    ok = gnd(pcb.F_Cu).intersection(gnd(pcb.B_Cu)).buffer(-0.7)
    obst = []
    for t in b.GetTracks():
        if t.Type() == pcb.PCB_VIA_T: obst.append(Point(mm(t.GetPosition().x), mm(t.GetPosition().y)).buffer(0.4 + 0.5))
        else: obst.append(shapely.geometry.LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]).buffer(mm(t.GetWidth()) / 2 + 0.6))
    for f in b.GetFootprints():
        for p in f.Pads(): obst.append(pad_shape(p).buffer(0.6) if p.GetNetname() != 'GND' else pad_shape(p).buffer(0.3))
        if f.GetReference().startswith(('U_XIAO',)): continue
    blocked = unary_union(obst); n = 0
    for i in range(int(W / 5) + 1):
        for j in range(int(H / 5) + 1):
            pt = Point(off + 5 * i, off + 5 * j)
            if ok.covers(pt) and not blocked.intersects(pt.buffer(0.4)):
                via(b, 'GND', (pt.x, pt.y)); n += 1
    print('stitching vias', n)


if __name__ == '__main__':
    main()
