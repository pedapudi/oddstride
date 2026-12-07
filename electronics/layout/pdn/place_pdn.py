#!/usr/bin/env python3
"""Board 1 motor core placement (130 x 116 mm). Writes tools/out/pdn/positions.csv.
Run with tools/.venv/bin/python (needs pcbnew for courtyards).
Coordinates: KiCad mm, origin NW corner, x east, y south. All parts top side.

Current path: battery posts (W edge, MINUS N, PLUS S) -> VBAT_RAW -> Q_ID row (heatsink, sources S, tabs N) ->
VBAT_PROT -> R_SHUNT (rotated, current S -> N) -> HS_DRAIN_NODE -> Q_HS row (tabs S, sources N) ->
VBUS_MOTOR (north strip and NE) -> P_OUT_PLUS (NE). Return: P_OUT_MINUS/_2 (E) -> north band (In1-In4) -> P_BAT_MINUS.
The S band (SEQ, precision, dividers) is a ground peninsula fed from the W column only; no return current passes under it.
ANCHOR parts are placed by hand below. FLEX parts get a target and are legalised: the nearest free
spot (0.25 mm grid spiral, two rotations) that keeps the courtyard inside the board, off every other
courtyard, outside the battery-post 14.5 mm circles, the link-post 7.5 mm circles and the reserved
power-copper strips listed in RESERVED."""
import csv, math, sys
from pathlib import Path
E = Path(__file__).resolve().parents[2]
W, H = 130.0, 116.0
P = {}          # anchors: ref -> (x, y, rot)
F = []          # flex: (ref, x, y, rot)

def put(ref, x, y, rot=0):
    assert ref not in P, ref
    P[ref] = (round(x, 3), round(y, 3), rot)

def flex(ref, x, y, rot=0):
    F.append((ref, x, y, rot))

# ---- posts and heatsink -------------------------------------------------------------
put('P_BAT_MINUS', 9, 44); put('P_BAT_PLUS', 9, 89)   # MINUS north: the return runs along the north band
put('P_OUT_PLUS', 118.5, 15); put('P_OUT_MINUS', 118.5, 38); put('P_OUT_MINUS_2', 118.5, 61)
HX0, HY0 = 23.5, 22.5                     # heatsink keep-free area 63 x 60 on the underside
HS_AREA = (HX0, HY0, HX0 + 63, HY0 + 60)
hx = (HX0 + 6.1, HX0 + 6.1 + 50.8); hy = (HY0 + 5.85, HY0 + 5.85 + 48.3)
put('H_HEATSINK_M3_1', hx[0], hy[0]); put('H_HEATSINK_M3_2', hx[1], hy[0])
put('H_HEATSINK_M3_3', hx[0], hy[1]); put('H_HEATSINK_M3_4', hx[1], hy[1])

# ---- FET block -----------------------------------------------------------------------
put('U_BAT_MON', 71.25, 74.5, 90); put('C_BATMON', 71.25, 79.3, 0)   # E column freed by 2+2: VBUS pin on the VBAT_PROT F pour
XS = 55.5                              # current-path axis: shunt column, about the heatsink centre (55)
XF = [XS - 5.75, XS + 5.75]            # D79: 2+2 FETs, symmetric about the shunt so each sees equal copper
YHS = 46.6; YSH = YHS + 13.5; YID = YSH + 13.5
for i, x in enumerate(XF):
    put(f'Q_HS_{i+1}', x, YHS, 270)    # sources N (VBUS), tab S (HS_DRAIN), gate NE corner
    put(f'Q_ID_{i+1}', x, YID, 90)     # tab N (VBAT_PROT), sources S (VBAT_RAW), gate SW corner
    put(f'R_HS_G{i+1}', x + 5.6, 38.2, 270)          # pad 2 S beside the gate pad (NE corner), pad 1 N on the common line
    put(f'R_ID_G{i+1}', x - 4.2, YID + 8.6, 90)       # S of the gate pad
put('R_SHUNT', XS, YSH, 90)         # pad 4 N, pad 1 S, Kelvin pads on the W side
put('Q_CHOP', 38.5, 30.2, 90)          # tab N (BRAKE_DRAIN), source S (PWR_GND), gate SW
put('D_VBUS_NEG', 56.5, 30.5, 0)       # tab VBUS (E), pins GND (W)

# ---- brake cluster (NW): FET, diode, fuse and terminal close together ----------------
put('H_MOUNT_1', 3.5, 3.5); put('H_MOUNT_6', 36.5, 3.5)
put('J_BRAKE_DUMP', 7.5, 18.5, 270)    # pin 1 BRAKE_POS N, pin 2 BRAKE_DRAIN S, wires leave W
put('D_BRAKE_FREEWHEEL', 26.0, 12.0, 90)  # tab (BRAKE_POS) N, anode pins (BRAKE_DRAIN) S
FBX, FBY = 49.0, 12.75                 # brake fuse vertical: R clip (BRAKE_POS) N, L clip (VBUS) S
put('F_BRAKE', FBX, FBY, 90); put('XF_BRAKE_2', FBX, FBY - 6.75, 90); put('XF_BRAKE_1', FBX, FBY + 6.75, 90)
put('LED_FUSE_BRAKE', 58.4, 9.6, 90); put('D_FUSE_BRAKE', 58.4, 13.75, 90); put('R_FUSE_BRAKE', 58.4, 18.55, 90)
flex('R_BRK_PD_1', 57.6, 3.0, 90)
# chopper driver S of the brake drain corridor (it used to sit in that copper)
flex('R_BRAKE_SNUB', 46.6, 24.5, 90); flex('C_BRAKE_SNUB', 46.6, 28.0, 90)
flex('R_CHOP_G', 31.0, 37.6); flex('U_CHOP_DRV', 28.0, 36.4); flex('C_DRV_DEC1', 24.4, 35.0, 90)
flex('Q_VCHOP', 25.0, 38.6, 0); flex('R_VZ', 22.0, 36.0, 90); flex('D_VCHOP', 22.0, 39.6); flex('C_VCHOP', 28.4, 39.8)
flex('TP_VCHOP', 33.4, 40.6); flex('Q_LED_CHOP', 31.0, 43.0); flex('R_CHOP_LEDPU', 28.0, 43.0); flex('LED_CHOP', 25.0, 42.0)
flex('R_LED_CHOP', 25.0, 44.6)

# ---- north strip: VBUS caps and clamps --------------------------------------------
put('C_VBUS_BULK_1', 66.0, 9.0, 0); put('C_VBUS_BULK_2', 80.0, 9.0, 0); put('C_VBUS_BULK_3', 94.0, 9.0, 0)
put('D_TVS_VBUS_1', 69.0, 20.0, 0); put('D_TVS_VBUS_2', 80.0, 20.0, 0)
put('R_BLEED_1', 90.0, 19.5, 0); put('R_BLEED_2', 98.5, 19.5, 0)
put('H_MOUNT_2', 126.5, 3.5); put('H_MOUNT_7', 126.5, 26.5); put('H_MOUNT_8', 126.5, 49.5)
flex('R_LED_VBUS_1', 106.0, 2.0); flex('R_LED_VBUS_2', 106.0, 4.5); flex('LED_VBUS', 109.5, 2.0); flex('TP_VBUS_MOTOR', 106, 8)
flex('C_HS_BST', 36.4, 55.6, 0); flex('C_HS_BST2', 36.4, 57.4, 0)   # BST to VBUS, at the VBUS sense via

# ---- east strip: precharge --------------------------------------------------------
put('Q_PCH', 99.5, 37.0, 270)          # pins N (VBUS), tab S (PCH_DRAIN)
flex('R_PCH_G', 91.0, 29.0, 90)
for i, y in enumerate([47.25, 54.75, 67.25, 74.75]):
    put(f'R_PCH_{i+1}', 98.5, y, 0)    # pin 1 (VBAT_PROT) W, pin 2 (PCH_DRAIN) E; raised 3 mm

# ---- tongue (W of the shunt): hot-swap controller and sensors ----------------------------
put('U_HOTSWAP', 45.3, YSH, 180)          # rot 180: Kelvin pins (17-20) W, control pins (1-10) E toward the block channel
put('U_PDN_TEMP', 36.6, 49.5, 90)      # beside the Q_HS_1 drain copper, GND pins on a pour (notes: stays here)
flex('C_TMP', 34.0, 49.5, 90)
for r, x, y, a in [('R_HS_SET', 39.2, YSH + 4.2, 0), ('R_HS_ISCP', 39.2, YSH + 5.6, 0), ('C_HS_VIN', 42.0, YSH + 5.2, 0),
                   ('R_HS_IWRN', 50.0, YSH - 4.6, 90), ('R_INA_FILT_P', 39.2, YSH - 4.2, 0),
                   ('R_INA_FILT_N', 39.2, YSH - 5.6, 0), ('C_INA_DIFF', 42.0, YSH - 5.2, 0),
                   ('C_HS_TMR', 48.8, YSH + 4.9, 90), ('R_HS_TMR', 45.6, YSH + 5.2, 90),
                   ('U_PDN_INA238', 33.0, 62.5, 90), ('C_INA_VS', 30.4, 62.5, 90), ('R_INA_VBUS', 35.0, 45.0, 90)]:
    flex(r, x, y, a)

# ---- LM5050 (W of the Q_ID row) and VBAT_PROT capacitors ---------------------------
# E of the block: IN pin onto the R band E end, OUT toward VBAT_PROT, GATE straight W along the R_ID_G row
# (no track crosses the VBAT_RAW entry W of the block)
put('U_IDEAL_DIODE', 76.6, 81.9, 270)
flex('R_ID_VS', 80.6, 83.2); flex('C_ID_VS', 82.6, 81.0, 90); flex('D_ID_GND', 80.4, 81.0, 90)
for i, (x, y) in enumerate([(76.5, 62.5), (81.0, 62.5), (76.5, 68.0), (81.0, 68.0)]):
    put(f'C_PROT_{i+1}', x, y, 90)
flex('C_PROT_HF', 85.0, 65.0, 90); flex('TP_VBAT_PROT', 85.0, 70.0)

# ---- battery input --------------------------------------------------------------
put('D_TVS_IN_1', 5.6, 67.5, 90); put('D_TVS_IN_2', 12.4, 67.5, 90)   # pad 1 (VBAT_RAW) S toward PLUS
flex('C_RAW_HF', 18.0, 67.0, 90); flex('TP_VBAT_RAW', 18.5, 72.0); flex('TP_PWR_GND', 18.5, 61.0)
flex('R_CR_T', 30.0, 99.0, 90)

# ---- east edge: link plug, AUX fuse, CAN 5 V ---------------------------------------
put('J_LINK', 115.3, 83.0, 270)
FAX, FAY = 97.45, 89.0                 # AUX fuse vertical: L clip (VBAT_PROT) N, R clip (VBAT_AUX) S
put('F_AUX', FAX, FAY, 270); put('XF_AUX_1', FAX, FAY - 6.75, 270); put('XF_AUX_2', FAX, FAY + 6.75, 270)
put('J_CAN5V_OUT', 124.0, 72.0, 0)
flex('U_CAN5V_SW', 113.5, 72.5); flex('R_CAN5_SET', 113.5, 76.0); flex('C_CAN5', 117.5, 76.0); flex('C_CAN5_IN', 110.0, 76.0, 90)
for i in range(4):
    flex(f'R_LINK5_{i+1}', 105.5, 101.0 + 2.0 * i, 0)
put('C_PROT_BULK', 100.5, 110.0, 90)
put('H_MOUNT_4', 90.5, 112.5)
for r, x, y in [('R_PDN_PRI_SDA_PU', 105.5, 96.0), ('R_PDN_PRI_SCL_PU', 105.5, 98.0), ('R_AUX_EN', 105.5, 109.0),
                ('D_AUX_OFF', 103.5, 106.0), ('Q_PCOFF', 105, 104.5), ('Q_PCOFF_BLK', 103.5, 101.0),
                ('R_PCOFF_S', 87.0, 96.5), ('R_PCOFF_PD', 87.0, 98.5)]:
    flex(r, x, y)

# ---- IO expander and monitors in the low-part lane W of the AUX fuse -------------------------
put('U_PDN_IO_EXP', 85.0, 90.0, 0)
for r, x, y in [('C_IOX', 86.0, 86.0), ('Q_DONE_SNS', 82.5, 93.5), ('R_DONE_T', 82.5, 96.5), ('R_DONE_PU', 85.5, 93.5),
                ('R_SOFT_DISARM_PD', 89.5, 93.5), ('Q_SOFT_DISARM', 89.5, 96.5), ]:
    flex(r, x, y)

# ---- buck (S, W of the bulk capacitor) ------------------------------------------------
put('L_BUCK5', 80.0, 109.5, 0); put('U_BUCK_5V', 79.0, 101.0, 0)
for r, x, y, a in [('C_AUX_1', 88.0, 100.5, 90), ('C_AUX_2', 91.0, 100.5, 90), ('C_AUX_HF', 84.5, 99.8, 0),
                   ('R_RON', 84.5, 102.0, 0), ('C_B5_VCC', 86.5, 104.0, 90), ('C_B5_BST', 89.0, 104.0, 0),
                   ('R_RIP', 72.0, 106.0, 90), ('C_RIP', 72.0, 109.5, 90), ('C_RAC', 72.0, 113.0, 0),
                   ('R_B5_T', 74.5, 105.0, 0), ('R_B5_B', 74.5, 103.0, 0), ('C_B5_OUT1', 88.0, 115.0, 0),
                   ('C_B5_OUT2', 84.0, 115.0, 0), ('TP_5V_PRI', 87.0, 101.0, 0), ('R_LED_5V', 94.0, 106.0, 0)]:
    flex(r, x, y, a)
put('LED_5V', 97.0, 115.2, 0)

# ---- south edge: battery ID, E-stop, arm, master ------------------------------------
put('H_MOUNT_3', 3.5, 112.5); put('J_BAT_MID', 13.0, 112.9, 0); put('J_ESTOP', 22.0, 112.9, 0)   # GH side entry, face 0.6 mm inside the edge (D104)
put('SW_ONBOARD_ARM', 33.0, 113.2, 0); put('H_MOUNT_5', 43.5, 112.5)
put('SW_ONBOARD_MASTER_PWR', 54.0, 113.2, 0); put('J_MASTER_PWR', 64.47, 112.9, 0)
put('LED_MASTER', 69.8, 115.0, 0)
for r, x, y in [('R_LED_M1', 69.0, 111.0), ('R_LED_M2', 69.0, 109.0), ('R_LED_MB', 66.0, 106.0), ('Q_LED_M', 69.5, 106.0),
                ('TP_SYS_PWR_EN', 60.0, 106.0), ('R_SYS_EN_PD', 57.0, 106.0), ('R_MSTR', 62.0, 104.0), ('D_MSTR', 57.0, 103.0)]:
    flex(r, x, y)

# ---- precision pocket (SW of the S band; slotted ground) ---------------------------------
put('U_REF', 35.0, 95.0, 0); put('U_CHOP_REF', 40.0, 101.0, 0); put('U_CHOP_COMP', 48.0, 101.0, 0)
put('U_CMP_C', 42.0, 93.5, 0)
POCKET = [('R_REF', 35.0, 92.0), ('R_OV_TOP', 38.0, 92.0), ('R_OV_T2', 38.0, 94.5), ('R_OV_BOT', 38.0, 97.0),
          ('C_OV', 35.0, 98.0), ('R_OV_10S', 41.0, 97.0), ('Q_OV_14S', 45.0, 97.0), ('R_CB_T1', 33.0, 104.0),
          ('R_CB_T2', 36.0, 104.0), ('R_CB_B', 36.0, 101.5), ('C_CB', 36.0, 106.0), ('R_CHOP_HYS', 44.0, 105.0),
          ('R_CR_T2', 33.0, 101.5), ('R_CR_B', 33.0, 99.0), ('C_CR', 33.0, 106.5), ('C_CHOP_REF', 40.0, 105.0),
          ('C_CHOP_REFIN', 42.0, 107.0), ('R_CHOP_PULLUP', 48.0, 105.0)]
for r, x, y in POCKET:
    flex(r, x, y)

# ---- SEQ (S band, middle) -------------------------------------------------------
put('U_CMP_A', 52.0, 92.0, 0); put('U_CMP_B', 62.0, 92.0, 0); put('U_CMP_MID', 60.0, 100.0, 0)
SEQ = ['Q_V5_OK', 'Q_V5_KILL', 'R_V5_KILL', 'C_CMP_A', 'R_FAULT_PU', 'R_WIN_PU', 'R_RUNB_PU', 'R_DONE', 'R_LATCH',
       'D_SET', 'D_CLR', 'R_CW_T', 'C_WIN', 'R_CW_DIS', 'Q_ARM', 'R_VB_T', 'R_VB_B', 'C_VB', 'R_VP_T1', 'R_VP_T2', 'R_VP_B',
       'C_VP', 'TP_DONE', 'C_CMP_MID', 'R_MIDOK_PU', 'R_M14_PU', 'TP_MODE14', 'R_MID_T', 'R_MID_B', 'C_MID', 'Q_MID_OFF',
       'R_VW_T1', 'R_VW_T2', 'R_VW_T3', 'R_VW_M', 'R_VW_B', 'C_VW', 'R_ID_PU', 'R_ID_G', 'D_IDZ', 'C_ID', 'Q_UV_14SB',
       'R_UV_14SB', 'R_LOOP_1', 'R_LOOP_2', 'D_LOOP', 'R_LOOP_WET', 'R_ARM_PD', 'R_UV_SER', 'R_UV_BOT', 'R_UV_14S', 'Q_UV_14S']
for i, r in enumerate(SEQ[:38]):
    flex(r, 50.0 + (i % 7) * 3.0, 91.0 + (i // 7) * 2.6)
for j, r in enumerate(SEQ[38:]):           # E-stop loop and 14S UV group: the freed pocket W of the precision parts
    flex(r, 24.5 + (j % 3) * 3.0, 92.0 + (j // 3) * 2.8)
flex('C_PE_YCAP', 85.4, 28.4, 90)   # beside H_HEATSINK_M3_2; GND pad drops to the inner planes

# ---- reserved strips (flex parts stay out; copper or hand space) --------------------
RESERVED = [
    (37.0, 80.6, 74.5, 90.0),          # VBAT_RAW source strip under the Q_ID row
    (74.5, 83.6, 78.6, 85.2),          # ID_GATE run from U_IDEAL_DIODE into the R band
    (21.0, 69.0, 37.5, 90.0),          # VBAT_RAW entry W of the block (no-track area)
    (0.5, 16.8, 27.5, 33.2),           # brake drain corridor J_BRAKE_DUMP -> Q_CHOP
    (27.5, 16.8, 32.8, 22.8),
    (32.0, 36.6, 78.0, 38.4),          # In2 HS_GATE_COMMON run N of the Q_HS row
    (71.4, 97.6, 72.6, 116.0),         # ground slot between the S-band peninsula and the SE power ground
    (71.4, 97.6, 90.6, 98.6),
    (89.4, 84.0, 90.6, 98.6),
    (38.0, 53.4, 51.0, 54.2),          # HS_DRAIN F.Cu between Q_HS_1 tab and the tongue
    (56.0, 24.0, 78.0, 33.0),          # VBUS F.Cu from the Q_HS sources to the north strip
    (73.5, 44.0, 91.0, 58.0),          # VBUS/HS_DRAIN/VBAT_PROT F.Cu E of the FET block
    (73.5, 58.0, 86.0, 60.5),
    (111.5, 64.0, 121.0, 79.0),        # J_CAN5V_OUT hand space W of the plug (low parts only, keep clear)
]

P_CSV = E / 'tools/out/pdn/positions.csv'

# S-band closing placement, applied to the routed snapshot. Coordinates use the
# comparator pin rows, the south connector clearances and the AUX power corridor.
CLOSE_POSITIONS = {
    'U_BAT_MON': (78.98, 87.18, 90), 'C_BATMON': (78.6, 91.1, 0),
    'R_DONE_PU': (86.20, 93.76, 180),
    'R_CHOP_LEDPU': (81.95, 85.68, 90),
    'R_REF': (35.65, 91.78, 270),
    'Q_PCOFF': (86.59, 97.9, 180),
    'R_PCOFF_S': (89.12, 94.32, 90), 'R_PCOFF_PD': (88.30, 86.48, 0),
    'R_PDN_PRI_SCL_PU': (86.05, 95.42, 0),
    'R_PDN_PRI_SDA_PU': (94.75, 113.25, 90),
    'C_B5_VCC': (82.93, 97.56, 180),
    'C_B5_BST': (84.20, 99.56, 0),
    'R_MID_B': (57.93, 109.12, 0),
    'C_CMP_MID': (57.84, 103.48, 0),
    'R_VW_B': (57.42, 107.59, 0),
    'R_VW_T3': (73.43, 85.03, 0), 'R_VW_M': (70.4, 84.98, 0),
    'Q_UV_14S': (39.54, 108.69, 0), 'R_UV_14S': (36.76, 108.55, 90),
    'Q_MID_OFF': (27.18, 106.69, 90),
    'C_CMP_A': (56.74, 91.85, 90),
    'R_V5_KILL': (59.25, 95.7, 0),
    'R_LATCH': (54.55, 106.91, 90),
    'R_VB_T': (69.65, 89.1, 0), 'R_VB_B': (72.7, 89.1, 0),
    'C_VB': (70.9, 87.35, 0),
    'C_VP': (67.77, 99.15, 0),
    'R_FAULT_PU': (62.31, 95.49, 180),
    'R_LOOP_2': (24.95, 98.0, 0),
}


def closing_placement(board):
    """Apply only the new footprint positions and write actual positions.csv."""
    from common import mm, vec

    actual = {}
    for footprint in board.GetFootprints():
        ref = footprint.GetReference()
        if ref in CLOSE_POSITIONS:
            x, y, angle = CLOSE_POSITIONS[ref]
            footprint.SetOrientationDegrees(angle)
            footprint.SetPosition(vec(x, y))
        point = footprint.GetPosition()
        actual[ref] = (mm(point.x), mm(point.y), footprint.GetOrientationDegrees() % 360)
    write(actual)


def legalise():
    sys.path.insert(0, str(E / 'tools'))
    from common import Contract, courtyard, pcb, mm
    from shapely.geometry import Point, box
    from shapely import affinity
    c = Contract(E / 'pdn'); b = pcb.LoadBoard(str(c.pcb))
    local = {}
    for f in b.GetFootprints():
        f.SetOrientationDegrees(0); f.SetPosition(pcb.VECTOR2I(0, 0))
        local[f.GetReference()] = courtyard(f)
    def shape(ref, x, y, a):
        g = local[ref]
        if g.is_empty: return g
        return affinity.translate(affinity.rotate(g, -a, origin=(0, 0)), x, y)
    board = box(0.05, 0.05, W - 0.05, H - 0.05)
    forbid = [Point(*P['P_BAT_MINUS'][:2]).buffer(14.5), Point(*P['P_BAT_PLUS'][:2]).buffer(14.5)]
    forbid += [Point(118.5, y).buffer(7.5) for y in (15, 38, 61)]
    forbid += [box(*r) for r in RESERVED]
    placed = [shape(r, *v) for r, v in P.items()]
    placed = [g for g in placed if not g.is_empty]
    out = {}
    moved = []
    for ref, x0, y0, a0 in F:
        best = None
        for rad in [i * 0.25 for i in range(0, 121)]:
            n = max(1, int(2 * math.pi * rad / 0.25))
            cands = [(x0, y0)] if rad == 0 else [(x0 + rad * math.cos(2 * math.pi * k / n), y0 + rad * math.sin(2 * math.pi * k / n)) for k in range(n)]
            for (x, y) in cands:
                for a in (a0, (a0 + 90) % 360):
                    g = shape(ref, x, y, a)
                    if not board.contains(g): continue
                    gg = g.buffer(0.05)
                    if any(gg.intersects(z) and gg.intersection(z).area > 1e-6 for z in forbid): continue
                    if any(gg.intersects(z) and gg.intersection(z).area > 1e-6 for z in placed): continue
                    best = (round(x, 2), round(y, 2), a); break
                if best: break
            if best: break
        if not best:
            print('NO SPOT', ref); best = (x0, y0, a0)
        if math.dist(best[:2], (x0, y0)) > 3: moved.append((ref, round(math.dist(best[:2], (x0, y0)), 1)))
        out[ref] = best
        placed.append(shape(ref, *best))
    print('moved > 3 mm:', moved)
    return out


def write(allp):
    with P_CSV.open('w', newline='') as f:
        w = csv.writer(f); w.writerow(['ref', 'x', 'y', 'rotation', 'side'])
        for r, (x, y, rot) in allp.items(): w.writerow([r, x, y, rot, 'top'])


if __name__ == '__main__':
    parts = [r['ref'] for r in csv.DictReader(open(E / 'pdn/parts.csv'))]
    names = set(P) | {f[0] for f in F}
    dup = [f[0] for f in F if f[0] in P]
    missing = [r for r in parts if r not in names]
    extra = [r for r in names if r not in parts]
    assert not dup and not missing and not extra, (dup, missing, extra)
    allp = dict(P); allp.update(legalise())
    write(allp)
    print(f'{len(P)} anchors, {len(F)} flex, {len(allp)} written')
