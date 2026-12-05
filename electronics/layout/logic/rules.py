#!/usr/bin/env python3
"""Measure the prose-only placement/copper rules of logic/placement_notes.md on the routed board.

usage (from electronics/tools): .venv/bin/python ../layout/logic/rules.py [board.kicad_pcb] > ../layout/logic/rules.txt
Prints one line per rule: PASS/FAIL, the measured number and the limit.
"""
import sys, math
sys.path.insert(0, '/home/sunil/git/oddstride/electronics/tools')
from common import *
from shapely.geometry import Point, LineString, box
from shapely.ops import unary_union

path = sys.argv[1] if len(sys.argv) > 1 else '/home/sunil/git/oddstride/electronics/tools/out/logic/logic.kicad_pcb'
b = pcb.LoadBoard(path); fill(b)
fps = {f.GetReference(): f for f in b.GetFootprints()}
def xy(f): return mm(f.GetPosition().x), mm(f.GetPosition().y)
def cy(r): return courtyard(fps[r])
out = []
def rule(name, ok, text): out.append(f"{'PASS' if ok else 'FAIL'}  {name}: {text}")

def copper(netpred=lambda n: True, layers=range(6)):
    g = []
    for t in b.GetTracks():
        if not netpred(t.GetNetname()): continue
        if t.Type() == pcb.PCB_VIA_T: g.append(Point(mm(t.GetPosition().x), mm(t.GetPosition().y)).buffer(mm(t.GetWidth(pcb.F_Cu))/2)); continue
        if LAYERS.index(t.GetLayer()) not in layers: continue
        a, e = t.GetStart(), t.GetEnd(); g.append(LineString([(mm(a.x), mm(a.y)), (mm(e.x), mm(e.y))]).buffer(mm(t.GetWidth())/2))
    for z in b.Zones():
        if z.GetIsRuleArea() or not netpred(z.GetNetname()): continue
        for li in layers:
            if z.IsOnLayer(LAYERS[li]): g.append(shape(z.GetFilledPolysList(LAYERS[li])))
    for f in b.GetFootprints():
        for p in f.Pads():
            if netpred(p.GetNetname()) and any(p.IsOnLayer(LAYERS[li]) for li in layers): g.append(pad_shape(p))
    return unary_union([x for x in g if not x.is_empty])

# isolation gap
gaps = [box(88, 0, 96, 102), box(90.8, 102, 93.2, 112)]
cross = sorted(r for r in fps if any(cy(r).intersection(g).area > 1e-6 for g in gaps))
allowed = {'U_CAN_ISO_1', 'U_CAN_ISO_2', 'U_CAN_ISO_3', 'U_CAN_ISO_4', 'U_CAN_ISO_SUP_5', 'C_Y_ISO1'}
extra = [r for r in cross if r not in allowed]
rule('only the five isolators and C_Y_ISO1 cross the gap', not extra,
     f"crossing courtyards {cross}; others: " + ', '.join(f"{r} {cy(r).intersection(unary_union(gaps)).area:.2f} mm2" for r in extra))
cu = copper(lambda n: bool(n))
inside = cu.intersection(unary_union(gaps)).area
rule('no copper on any layer inside the gap', inside < 1e-6, f'{inside:.4f} mm2 of copper inside the gap')

# edges
for r in ('J_USBC_UPSTREAM_DATA', 'J_USBC_DATA_15W_1', 'J_USBC_DATA_15W_2'):
    x0 = cy(r).bounds[0]; rule(f'{r} mouth at the west edge', x0 < .6, f'courtyard west edge at x={x0:.2f} mm (notes: 0.5 mm inside)')
for r in ('J_UMBILICAL_LOGIC_XT60', 'J_ORIN_12V_XT60'):
    y0 = cy(r).bounds[1]; rule(f'{r} at the north edge', y0 < .6, f'courtyard north edge at y={y0:.2f} mm')

# oscillator and regulators
osc = 'Y_SUP_CANFD_40M'; regs = [r for r in ('U_BUCK_5V_BANK1', 'U_BUCK_5V_BANK2', 'L_BUCK5_B1', 'L_BUCK5_B2', 'U_LDO_3V3_CLEAN') if r in fps]
for r in regs:
    d = math.dist(xy(fps[osc]), xy(fps[r])); dc = cy(osc).distance(cy(r))
    rule(f'oscillator 25 mm from {r}', d >= 25, f'centre {d:.1f} mm, courtyard gap {dc:.1f} mm')
usbnets = set(('HUB1_UP_DP', 'HUB1_UP_DM', 'HUB_CASCADE2_DP', 'HUB_CASCADE2_DM', 'USB_EXP1_DP', 'USB_EXP1_DM', 'USB_EXP2_DP', 'USB_EXP2_DM',
           'USB_UP_DP_CONN', 'USB_UP_DN_CONN', 'XIAO_SUP_USB_DP', 'XIAO_SUP_USB_DM', 'HUB2_SUP_DP', 'HUB2_SUP_DM', 'USBC_15W_1_DP_CONN', 'USBC_15W_1_DN_CONN',
           'USBC_15W_2_DP_CONN', 'USBC_15W_2_DN_CONN')) | {f'XIAO{i}_USB_D{s}' for i in range(1, 5) for s in 'PM'}
usbcu = copper(lambda n: n in usbnets)
xtals = [r for r in fps if r.startswith('Y_USB_HUB')]
for r in regs:
    du = cy(r).distance(usbcu) if not usbcu.is_empty else float('inf')
    dx = min(cy(r).distance(cy(x)) for x in xtals) if xtals else float('inf')
    rule(f'{r} 10 mm from USB pairs and hub crystals', du >= 10 and dx >= 10, f'USB pair copper {du:.1f} mm, hub crystal {dx:.1f} mm')
for x in xtals:
    hub = 'U_USB_HUB_1' if x.endswith('1') else 'U_USB_HUB_2'
    rule(f'{x} touches its hub', cy(x).distance(cy(hub)) < 1.0, f'courtyard gap {cy(x).distance(cy(hub)):.2f} mm')
d = math.dist(xy(fps['U_BUCK_5V_BANK1']), xy(fps['U_BUCK_5V_BANK2']))
rule('5 V regulators at least 15 mm apart', d >= 15, f'{d:.1f} mm centre to centre')

# hot loop: 100 nF input capacitor within 1.5 mm of the input and ground pads
for n in (1, 2):
    u = fps[f'U_BUCK_5V_BANK{n}']; cap = fps[f'C_BUCK5_B{n}_IN_HF']
    pin = {p.GetNumber(): pad_shape(p) for p in u.Pads()}
    cp = {p.GetNetname(): pad_shape(p) for p in cap.Pads()}
    din = min(cp['+12V_LOGIC'].distance(pin[k]) for k in ('2', '11'))
    dgnd = min(cp['LOGIC_GND'].distance(pin[k]) for k in ('3', '4', '5', '8', '9', '10'))
    rule(f'bank {n}: 100 nF input capacitor within 1.5 mm of input and ground pads', din <= 1.5 and dgnd <= 1.5, f'input {din:.2f} mm, ground {dgnd:.2f} mm (pad edge to pad edge)')
    sw = copper(lambda m: m == f'BUCK5_B{n}_SW')
    lay = sorted({LAYER_NAMES[LAYERS.index(t.GetLayer())] for t in b.GetTracks() if t.GetNetname() == f'BUCK5_B{n}_SW' and t.Type() != pcb.PCB_VIA_T} |
                 {LAYER_NAMES[i] for z in b.Zones() if z.GetNetname() == f'BUCK5_B{n}_SW' for i, l in enumerate(LAYERS) if z.IsOnLayer(l)})
    vias = sum(1 for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T and t.GetNetname() == f'BUCK5_B{n}_SW')
    rule(f'bank {n}: switch node on the top layer only', lay == ['F.Cu'] and vias == 0, f'layers {lay}, {vias} vias, copper area {sw.area:.1f} mm2 incl. pads')
    tv = [t for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T and t.GetNetname() == 'LOGIC_GND' and cy(f'U_BUCK_5V_BANK{n}').buffer(4).contains(Point(mm(t.GetPosition().x), mm(t.GetPosition().y)))]
    rule(f'bank {n}: thermal vias into both ground planes', len(tv) >= 6, f'{len(tv)} ground vias within 4 mm of the package')

# Kelvin shunt
sense = {}
for net in ('ORIN_SNS_P', 'ORIN_SNS_N'):
    tr = [t for t in b.GetTracks() if t.GetNetname() == net and t.Type() != pcb.PCB_VIA_T]
    sense[net] = unary_union([LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]) for t in tr]) if tr else None
pads = {p.GetNumber(): p.GetNetname() for p in fps['R_ORIN_SNS'].Pads()}
ok = pads.get('3') == 'ORIN_SNS_P' and pads.get('4') == 'ORIN_SNS_N' and all(sense.values())
txt = ', '.join(f'{n}: {g.length:.1f} mm' for n, g in sense.items() if g)
if all(sense.values()): txt += f'; tracks {sense["ORIN_SNS_P"].distance(sense["ORIN_SNS_N"]):.2f} mm apart at the closest'
rule('Kelvin sense from R_ORIN_SNS pads 3/4 to U_ORIN_MON (separate nets, no copper join)', ok, txt)

# mounting holes
holes = [r for r in fps if r.startswith('H_LOGIC_HS_M3')]
rule('seven M3 holes', len(holes) == 7, f'{len(holes)} holes')
for h in holes:
    d = cu.distance(Point(*xy(fps[h]))) - 1.6
    rule(f'{h}: copper 3 mm from the hole', d >= 3 - 1e-3, f'{d:.2f} mm')

# spring contacts: no via in pad
pogo = unary_union([pad_shape(p) for r, f in fps.items() if r.startswith('POGO') for p in f.Pads()])
vin = [t for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T and pogo.intersects(Point(mm(t.GetPosition().x), mm(t.GetPosition().y)).buffer(.3))]
rule('spring contacts: no via in the pad', not vin, f'{len(vin)} vias touching contact pads')

# 3.3 V regulator tab copper
g = copper(lambda n: n == '+3V3_CLEAN', layers=[0, 2])
tab = [p for p in fps['U_LDO_3V3_CLEAN'].Pads() if p.GetNetname() == '+3V3_CLEAN']
area = sum(c.area for c in (g.geoms if g.geom_type == 'MultiPolygon' else [g]) if any(c.intersects(pad_shape(p)) or c.distance(pad_shape(p)) < 1 for p in tab))
rule('U_LDO_3V3_CLEAN: 400 mm2 of copper on its tab', area >= 400, f'{area:.0f} mm2 (F.Cu + In2 pieces touching the tab or its vias)')

# antenna end: metal/copper within 10 mm past the end opposite the USB end
for r in [r for r in fps if r.startswith('U_XIAO')]:
    f = fps[r]; x0, y0, x1, y1 = cy(r).bounds; rot = round(f.GetOrientationDegrees()) % 360
    zone = box(x0-10, y0, x0, y1) if rot == 0 else box(x1, y0, x1+10, y1) if rot == 180 else None
    if zone is None: continue
    parts = sorted(q for q in fps if q != r and not q.startswith('POGO') and cy(q).intersects(zone))
    cuin = cu.intersection(zone).area
    rule(f'{r}: 10 mm past the antenna end free of metal and copper', not parts and cuin < 1e-3, f'region x {zone.bounds[0]:.1f}-{zone.bounds[2]:.1f}: parts {parts}, copper {cuin:.0f} mm2')
print('\n'.join(out))
