#!/usr/bin/env python3
"""Board 2 (computer power), 76 x 142 mm placement. Writes layout.json and positions.csv into tools/out/pdn2.
Origin NW, x east, y south. Local cluster geometry (stages, fan chip, e-fuse, sense pairs) is reused from the
115 x 90 attempt (ref-115x90/place_pdn2.py) as rigid groups: each group is translated, never re-arranged."""
import csv, json, sys, importlib.util
from pathlib import Path
E = Path('/home/sunil/git/oddstride/electronics'); OUT = E / 'tools/out/pdn2'
spec = importlib.util.spec_from_file_location('old', E / 'layout/pdn2/ref-115x90/place_pdn2.py'); old = importlib.util.module_from_spec(spec); spec.loader.exec_module(old)
OP = old.P
H, L = 76.0, 142.0
GX = 35.95                       # centre of the isolation strip
P = {}
def put(ref, x, y, rot=0):
    if ref in P: raise SystemExit(f'duplicate {ref}')
    P[ref] = (round(x, 3), round(y, 3), rot)
def shift(refs, dx, dy):
    for r in refs:
        x, y, rot = OP[r]; put(r, x + dx, y + dy, rot)

# ---------------- holes (unplated M3) ----------------
HOLES = {'H_MOUNT_1': (4.0, 4.0), 'H_MOUNT_2': (4.0, 72.0), 'H_MOUNT_3': (80.0, 3.5), 'H_MOUNT_4': (115.0, 72.5),
         'H_MOUNT_5': (110.0, 4.0), 'H_MOUNT_6': (138.0, 46.8)}
for r, (x, y) in HOLES.items(): put(r, x, y)

# ---------------- motor side (W of the gap) ----------------
JY = 40.7
put('J_LINK', 14.44, JY, 90)                 # courtyard x 0..22.3, y 8.1..44.0; VBAT pins 1,2,3,9,10 at the S end
put('C_ISO12_IN', 6.95, 58.1, 270)           # centre (6.95, 60.6): pad 1 VBAT N, pad 2 GND S; 10 mm below J_LINK
put('Q_BRICK', 20.55, 70.0, 0)
put('R_BRICK_PD', 15.8, 62.3, 90)
BX, BY = 57.65, 55.7
put('U_ISO_12V', BX, BY, 0)                  # inputs x 32.25, outputs x 83.05
# N block (isolator, buffer, telemetry, fans, fan chip): rigid shift so the isolator sits on the strip
N = ['U_PDN_I2C_ISO', 'C_PDN_ISO_VDD1', 'C_PDN_ISO_VDD2', 'J_PDN_NOCTUA_FAN_1', 'J_PDN_NOCTUA_FAN_2', 'J_PDN_TELEM_QWIIC', 'U_I2C_BUF',
     'C_I2C_BUF_A', 'C_I2C_BUF_B', 'R_ISOB_SDA', 'R_ISOB_SCL', 'U_FAN_EFUSE_1', 'C_FAN_1', 'R_FAN_ILM_1', 'R_FAN_ILM_B_1', 'U_FAN_EFUSE_2', 'C_FAN_2',
     'R_FAN_ILM_2', 'R_FAN_ILM_B_2', 'R_FAN_EN_T', 'R_FAN_EN_B', 'U_PDN_FAN_CTRL', 'C_EMC2302_DEC', 'Q_FAN_I_1', 'Q_FAN_1', 'R_FAN_B_1', 'R_FAN_BPD_1',
     'Q_FAN_2', 'Q_FAN_I_2', 'R_FAN_B_2', 'R_FAN_BPD_2', 'Q_FAN_T_1', 'R_FAN_TACH_PU_1', 'Q_FAN_T_2', 'R_FAN_TACH_PU_2', 'R_FAN_PU_1', 'R_FAN_PU_2']
DXN = GX - 24.5
shift(N, DXN, 0)
IOX = ['U_USB_IOX', 'C_USB_IOX', 'C_USB_HB', 'D_USB_P1', 'D_USB_P2', 'C_USB_ALIVE', 'R_USB_ALIVE', 'Q_USB_CC1', 'Q_USB_CC2', 'R_USB_CCOFF', 'R_USB_CCG']
shift(IOX, DXN, -3.8)
CUT = ['U_USB_CUT', 'U_CUT_REF', 'R_CUT_REF', 'C_USB_CUT', 'R_IMON_S', 'C_IMON', 'R_PD2_EN']
shift(CUT, 35.0, -14.0)

# ---------------- NE: two stages, USB-C sockets on the E edge ----------------
DXE = L - 115.0
YC = {1: 14.0, 2: 32.0}; STG = {1: (79.5 + DXE, YC[1] + 4.0), 2: (79.5 + DXE, YC[2] + 5.3)}
def stage(k):
    X, Y = STG[k]; yc = YC[k]; s = f'PD{k}'
    for ref in [r for r in OP if (r.startswith(('U_PDN_PD_', 'L_PD_')) and r.endswith(f'_{k}')) or (f'_{s}_' in r)]:
        pass
    ox, oy = old.STAGES_OLD[k] if hasattr(old, 'STAGES_OLD') else ((79.5, 20.5) if k == 1 else (79.5, 39.8))
    refs = [r for r in OP if (f'_{s}_' in r or r == f'U_PDN_PD_{k}' or r == f'L_PD_{k}') and r not in CUT]
    shift(refs, X - ox, Y - oy)
    put(f'J_PDN_USBC_PD_{k}', X + 31.32, yc, 90)
stage(1); stage(2)
# USB-C branch e-fuse group moves with stage 2
shift(['U_USBC_EFUSE', 'C_USBC_EN', 'R_USBC_EN_B', 'R_USBC_EN_T', 'C_USBC_DVDT', 'R_USBC_ILM', 'R_USBC_ILM2'], STG[2][0] - 79.5, STG[2][1] - 39.8)

# ---------------- brick output: caps, logic e-fuse group, XT60 ----------------
XT_Y = 63.6                                # courtyard top 11 mm below USB-C 2 (screw H_MOUNT_6 sits in the gap)
dyE = XT_Y - 62.45
shift(['J_UMBILICAL_PDN_XT60', 'U_LOGIC_EFUSE', 'R_LOGIC_ILM', 'R_LOGIC_ILM_B', 'C_LOGIC_RTRY', 'R_IMON', 'R_IMON2', 'R_LED_12V', 'LED_12V',
       'C_LOGIC_DVDT', 'D_LOGIC_OUT', 'TP_12V_LOGIC'], DXE, dyE)
put('TP_LOGIC_GND', 121.0, 74.0)
put('C_ISO12_OUT_B', 96.5, 69.0, 270); put('C_ISO12_OUT_C', 105.9, 69.0, 270)
put('C_ISO12_OUT_D', 97.0, 51.3, 90)
put('C_ISO12_OUT_1', 90.5, 59.6, 0); put('C_ISO12_OUT_2', 95.2, 59.6, 0)
missing = None


def layout():
    motor = ['PWR_GND', 'VBAT_AUX', 'ISO_VINN', 'LINK_LOOP', '+5V_LINK', 'PDN_PRI_*', 'AUX_EN']
    logic = ['LOGIC_*', '+12V_*', 'PDN_ISO_*', 'PDN_ISOB_*', 'PDN_PD*', 'FAN*', 'NOCTUA_*', 'USB*', 'IMON*', 'CUT_REF', 'LED_12V_A']
    dom = [motor, logic]
    iso = [{'rect_mm': [GX - 1.3, 0, GX + 1.3, 8.4], 'domains': dom, 'min_mm': 2.5},
           {'rect_mm': [GX - 1.7, 8.4, GX + 1.7, H], 'domains': dom, 'min_mm': 2.5}]
    keep = []
    for ref in [r for r in P if r.startswith('H_MOUNT')]:
        x, y, _ = P[ref]; r = 1.6 + 3.0
        keep.append({'name': f'{ref} copper keepout', 'rect_mm': [round(x - r, 3), round(y - r, 3), round(x + r, 3), round(y + r, 3)]})
    close = []
    for k in (1, 2):
        u = f'U_PDN_PD_{k}'
        for c in (f'C_PD{k}_HF', f'C_PD{k}_IN1'): close.append({'ref': c, 'target': u, 'pad': '1', 'max_mm': 5.0})
        for c in (f'C_PD{k}_O3', f'C_PD{k}_O2'): close.append({'ref': c, 'target': u, 'pad': '3', 'max_mm': 5.0})
    close.append({'ref': 'C_EMC2302_DEC', 'target': 'U_PDN_FAN_CTRL', 'pad': '21', 'max_mm': 4.5})
    return {'size_mm': [L, H], 'isolation': iso, 'bridges': ['U_PDN_I2C_ISO', 'U_ISO_12V'], 'zones': [], 'keepouts': keep, 'bom_from_footprint': True,
            'extra_rules': ["(rule \"58.8 V spacing, outer\" (layer outer) (condition \"A.Net != B.Net && (A.NetName == 'VBAT_AUX' || A.NetName == 'ISO_VINN' || B.NetName == 'VBAT_AUX' || B.NetName == 'ISO_VINN')\") (constraint clearance (min 0.6mm)))"],
            'close': close}

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'layout.json').write_text(json.dumps(layout(), indent=2) + '\n')
    with open(OUT / 'positions.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['ref', 'x', 'y', 'rotation', 'side'])
        for ref, (x, y, r) in sorted(P.items()): w.writerow([ref, x, y, r, 'top'])
    parts = [r['ref'] for r in csv.DictReader(open(E / 'pdn2/parts.csv'))]
    print(f'{len(P)} positions; missing {sorted(set(parts) - set(P))}; extra {sorted(set(P) - set(parts))}')
if __name__ == '__main__': main()
