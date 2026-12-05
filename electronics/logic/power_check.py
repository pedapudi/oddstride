#!/usr/bin/env python3
"""Work out the current in every piece of supply and ground copper on a routed board.

usage: power_check.py BOARD.kicad_pcb [--json OUT] [--drop-vias NET KEEP]

It cuts each net's real copper (tracks, filled pours, vias, plated holes) into small squares,
pushes the worst-case current from source to loads, and reads off voltage drop, the hottest
copper and the current in EACH via. Vias that share a current are never assumed to share it evenly.

Assumptions (change them here, nowhere else):
  copper 70 um outside, 35 um inside (2 oz / 1 oz); resistivity 2.0e-8 ohm m, copper at about 60 C
  via wall 20 um; a via may carry 0.5 A per 0.3 mm hole (about 27 A/mm2, Round 10 ruling; larger holes in proportion).
  A net passes only if its BUSIEST via, with a 1.25 margin, is under that limit. The heat is solved as well.
  The 1.25 covers vias plated thinner than their neighbours: one via may carry 25 % more than solved.
  A 'fault' case is a current that lasts only until a limiter or fuse acts: heat and vias are judged, the voltage drop is not.
  heat leaves through the laminate to the nearest ground plane (0.3 W/mK, 0.21 mm), then to air at 10 W/m2K on both faces
Run with the same Python as the board tools (needs pcbnew, shapely, numpy).
"""
from __future__ import annotations
import argparse, json, math, sys, multiprocessing as mp
import csv
from pathlib import Path
import pcbnew as pcb
try:
    import numpy as np, shapely
    from shapely.geometry import Polygon, Point, LineString
    from shapely.ops import unary_union
except ImportError: shapely = None   # only the solver needs it; preflight() runs without

LAYERS = [pcb.F_Cu, pcb.In1_Cu, pcb.In2_Cu, pcb.In3_Cu, pcb.In4_Cu, pcb.B_Cu]
NAMES = ['F.Cu', 'In1.Cu', 'In2.Cu', 'In3.Cu', 'In4.Cu', 'B.Cu']
THICK = [.07, .035, .035, .035, .035, .07]
DEPTH = [0, .25, .685, .86, 1.295, 1.51]
RHO = 2.0e-5; KCU = .385; PLATE = .020; VIA_J = .5/(math.pi*.3*.020); VIA_UNEVEN = 1.25
H_PLANE = .3e-3/.21; H_AIR = 10e-6*2
DROP_MAX = {'default': .05}; RISE_MAX = 20.0
NECK_REACH = 2.5     # copper this close to a pin of its own net may be narrow; the solver still checks its heat
WIDE_J_RISE = 20.0   # IPC-2221 rise allowed for copper away from pins

# case, net, source, loads (A), optional 'fault'. Every terminal is REF:pins. preflight() compares this list with netlist.csv;
# verify.py compares the totals with its own load figures.
SCREW = .762; B2 = 9.0; IN2 = 4.532   # bank loads at 5 V, and their draw from 12 V (91 %, 11.4 V)
JET = 6.28; JETF = 7.02; LIM5 = 4.56; PTC = 3.0                # Jetson limit, its switch's own limit, 5 V switch limit, PTC trip current (LCSC listing)
LDOMAX = 1.1; CANV = .070; CANIO = .0003; CANI = .0035; CAN5F = .9; VALLEY = 15.87; STRAY = 3.30; SHARE = 1.65; STRAY2 = 6.6   # VALLEY: regulator current limit. STRAY: one USB-C outlet at a 3 A offer, 3.24 A by the power board (F05), rounded up, see the last cases. SHARE (half, good cables) is an estimate
with Path(__file__).with_name('switch_ratings.csv').open(newline='') as f:
    EXP5 = {row['ref']: float(row['five_volt_load_a']) for row in csv.DictReader(f)
            if float(row['five_volt_load_a']) > 0}
BANK1 = {'F_AUX_5V:1': .5, 'U_LDO_3V3_CLEAN:3': .412, 'U_USB_HUB_1:12': .1, 'U_USB_HUB_2:12': .1, 'U_SUP_CANFD_PHY:3': .07, 'D_XIAO_SUP_VBUS:2': .37,
   **{f'D_XIAO_VBUS_{i}:2': .20 for i in (1,2,3,4)}, **{f'{r}:7': a for r,a in EXP5.items()}}
B1 = sum(BANK1.values())
IN1 = math.ceil(B1*5.223/(11.4*.91)*1000)/1000
PORTS = {'U_EFUSE_PORT_1:5': 3.0, 'U_EFUSE_PORT_2:5': 3.0}
VIN = lambda a, b, j: {'U_BUCK_5V_BANK1:2,11': a, 'U_BUCK_5V_BANK2:2,11': b, 'XF_ORIN_1:1,2': j, 'U_EFUSE_SCREW:5': SCREW}
PGND = '3,4,5,8,9,10,12'
UPG = 'J_USBC_UPSTREAM_DATA:A1,B1,A12,B12'
GND_LOADS = {'J_SCREW_LOGIC_12V:2': SCREW, 'J_USBC_DATA_15W_1:A1,B1,A12,B12': 3.0, 'J_USBC_DATA_15W_2:A1,B1,A12,B12': 3.0, 'J_SCREW_LOGIC_5V:2': .5,
   'U_USB_HUB_1:14': .1, 'U_USB_HUB_2:14': .1, 'U_SUP_CANFD_PHY:2': .07, 'U_XIAO_SUP_5:13': .37, **{f'U_XIAO_{i}:13': .15 for i in (1,2,3,4)},
   'J_SCREW_LOGIC_3V3:2': .1, 'U_RECOVERY:8': .0004,
   **{f'R_XIAO_BOOT0_PD_{i}:2': .0004 for i in range(1,5)},
   **{f'U_CAN_ISO_{i}:1,7': .0275 for i in range(1,5)}, **{f'J_EXP_B_{i}:1': .05 for i in range(1,5)},
   **{f'{r}:1,8': a+(.05 if r.startswith('J_EXP_A_') else 0) for r,a in EXP5.items()},
   f'U_BUCK_5V_BANK1:{PGND}': IN1-B1, f'U_BUCK_5V_BANK2:{PGND}': IN2-B2}
CANCH = ('SUP_5', '1', '2', '3', '4')   # CAN chip supply (70 mA), its logic supply (0.3 mA), isolator bus side (3.5 mA at 10 Mbit/s, 3.4 steady): sheet maxima
CASES = [
 ('12 V in, all loads', '+12V_LOGIC', 'J_UMBILICAL_LOGIC_XT60:1', VIN(IN1, IN2, JET)),
 ('12 V in, Jetson sensor dead', '+12V_LOGIC', 'J_UMBILICAL_LOGIC_XT60:1', VIN(IN1, IN2, JETF), 'fault'),
 ('Jetson fuse to shunt', '+12V_ORIN_IN', 'XF_ORIN_2:1,2', {'R_ORIN_SNS:1': JET}),
 ('Jetson fuse to shunt, sensor dead', '+12V_ORIN_IN', 'XF_ORIN_2:1,2', {'R_ORIN_SNS:1': JETF}, 'fault'),
 ('Jetson shunt to switch', '+12V_ORIN_SNS', 'R_ORIN_SNS:2', {'U_EFUSE_ORIN:5': JET}),
 ('Jetson shunt to switch, sensor dead', '+12V_ORIN_SNS', 'R_ORIN_SNS:2', {'U_EFUSE_ORIN:5': JETF}, 'fault'),
 ('Jetson out', '+12V_ORIN_OUT', 'U_EFUSE_ORIN:6', {'J_ORIN_12V_XT60:1': JET}),
 ('Jetson out, sensor dead', '+12V_ORIN_OUT', 'U_EFUSE_ORIN:6', {'J_ORIN_12V_XT60:1': JETF}, 'fault'),
 ('12 V terminal', '+12V_SCREW', 'U_EFUSE_SCREW:6', {'J_SCREW_LOGIC_12V:1': SCREW}),
 ('5 V bank 1', '+5V_SYS', 'L_BUCK5_B1:2', BANK1),
 ('5 V bank 1, terminal overloaded', '+5V_SYS', 'L_BUCK5_B1:2', {**BANK1, 'F_AUX_5V:1': PTC}, 'fault'),
 *[(f'5 V expansion short at {r}.7', '+5V_SYS', 'L_BUCK5_B1:2', {f'{r}:7': VALLEY}, 'fault') for r in EXP5],
 ('5 V bank 2, SBC by USB', '+5V_USBC_BANK2', 'L_BUCK5_B2:2', {**PORTS, 'U_EFUSE_SBC_USB:5': 3.0}),
 ('5 V bank 2, SBC by header', '+5V_USBC_BANK2', 'L_BUCK5_B2:2', {**PORTS, 'U_EFUSE_SBC_HDR:5': 3.0}),
 *[(f'5 V bank 2, {k} overloaded', '+5V_USBC_BANK2', 'L_BUCK5_B2:2', {**PORTS, 'U_EFUSE_SBC_USB:5': 3.0, f'U_EFUSE_{k}:5': LIM5}, 'fault') for k in ('PORT_1', 'PORT_2', 'SBC_USB')],
 ('5 V bank 2, SBC_HDR overloaded', '+5V_USBC_BANK2', 'L_BUCK5_B2:2', {**PORTS, 'U_EFUSE_SBC_HDR:5': LIM5}, 'fault'),
 ('SBC header', '+5V_SBC_HDR', 'U_EFUSE_SBC_HDR:6', {'J_SBC_GPIO_5V:1,2': 3.0}),
 ('SBC header, limit', '+5V_SBC_HDR', 'U_EFUSE_SBC_HDR:6', {'J_SBC_GPIO_5V:1,2': LIM5}, 'fault'),
 ('SBC USB-C', 'USB_HOST_VBUS_RAW', 'U_EFUSE_SBC_USB:6', {'J_USBC_UPSTREAM_DATA:A4,A9,B4,B9': 3.0}),
 ('SBC USB-C, limit', 'USB_HOST_VBUS_RAW', 'U_EFUSE_SBC_USB:6', {'J_USBC_UPSTREAM_DATA:A4,A9,B4,B9': LIM5}, 'fault'),
 *[(f'camera port {i}', f'USBC_DATA_15W_{i}_VBUS', f'U_EFUSE_PORT_{i}:6', {f'J_USBC_DATA_15W_{i}:A4,A9,B4,B9': 3.0}) for i in (1, 2)],
 *[(f'camera port {i}, limit', f'USBC_DATA_15W_{i}_VBUS', f'U_EFUSE_PORT_{i}:6', {f'J_USBC_DATA_15W_{i}:A4,A9,B4,B9': LIM5}, 'fault') for i in (1, 2)],
 ('5 V terminal', '+5V_AUX', 'F_AUX_5V:2', {'J_SCREW_LOGIC_5V:1': .3, 'J_SUP_RGB_GPIO:1': .2}),
 ('5 V terminal, trip current', '+5V_AUX', 'F_AUX_5V:2', {'J_SCREW_LOGIC_5V:1': PTC}, 'fault'),
 ('5 V header, trip current', '+5V_AUX', 'F_AUX_5V:2', {'J_SUP_RGB_GPIO:1': PTC}, 'fault'),
 ('backup battery in', 'LIPO_IN', 'J_LIPO_UPS_BACKUP:1', {'F_LIPO:1': .5}),
 ('backup battery in, trip current', 'LIPO_IN', 'J_LIPO_UPS_BACKUP:1', {'F_LIPO:1': PTC}, 'fault'),
 ('backup battery fused', 'LIPO_UPS_VBAT_BUS', 'F_LIPO:2', {'POGO_SUP_VBAT:1': .5}),
 ('backup battery fused, trip current', 'LIPO_UPS_VBAT_BUS', 'F_LIPO:2', {'POGO_SUP_VBAT:1': PTC}, 'fault'),
 ('bank 1 switch node', 'BUCK5_B1_SW', 'U_BUCK_5V_BANK1:6,7', {'L_BUCK5_B1:1': B1}),
 ('bank 1 switch node, limit', 'BUCK5_B1_SW', 'U_BUCK_5V_BANK1:6,7', {'L_BUCK5_B1:1': VALLEY}, 'fault'),
 ('bank 2 switch node', 'BUCK5_B2_SW', 'U_BUCK_5V_BANK2:6,7', {'L_BUCK5_B2:1': B2}),
 ('bank 2 switch node, limit', 'BUCK5_B2_SW', 'U_BUCK_5V_BANK2:6,7', {'L_BUCK5_B2:1': VALLEY}, 'fault'),
 ('3.3 V', '+3V3_CLEAN', 'U_LDO_3V3_CLEAN:2', {'J_SCREW_LOGIC_3V3:1': .1, 'Q_REC_BOOT:2':.0016, 'R_REC_BOOT_PU:1':.0004, **{f'U_CAN_ISO_{i}:3': .0275 for i in (1,2,3,4)}, **{f'J_EXP_A_{i}:2': .05 for i in (1,2,3,4)}}),
 ('3.3 V, limit into the terminal', '+3V3_CLEAN', 'U_LDO_3V3_CLEAN:2', {'J_SCREW_LOGIC_3V3:1': LDOMAX}, 'fault'),
 ('3.3 V, limit into the SBC header', '+3V3_CLEAN', 'U_LDO_3V3_CLEAN:2', {'J_SBC_GPIO_5V:6': LDOMAX}, 'fault'),
 ('CAN 5 V', '+5V_CAN_ISO_BUS', 'J_CAN5V_IN:1,3', {k: a for i in CANCH for k, a in ((f'U_CAN_PHY_{i}:3', CANV), (f'U_CAN_PHY_{i}:5', CANIO), (f'U_CAN_ISO_{i}:14', CANI))}),
 ('CAN 5 V, limit', '+5V_CAN_ISO_BUS', 'J_CAN5V_IN:1,3', {'U_CAN_PHY_4:3': CAN5F}, 'fault'),
 ('CAN 5 V, limit into chip logic pin', '+5V_CAN_ISO_BUS', 'J_CAN5V_IN:1,3', {'U_CAN_PHY_4:5': CAN5F}, 'fault'),
 ('CAN 5 V, limit into isolator', '+5V_CAN_ISO_BUS', 'J_CAN5V_IN:1,3', {'U_CAN_ISO_4:14': CAN5F}, 'fault'),
 ('CAN ground', 'CAN_ISO_GND', 'J_CAN5V_IN:2,4', {k: a for i in CANCH for k, a in ((f'U_CAN_PHY_{i}:2', CANV+CANIO), (f'U_CAN_ISO_{i}:9,16', CANI))}),
 ('CAN ground, limit', 'CAN_ISO_GND', 'J_CAN5V_IN:2,4', {'U_CAN_PHY_4:2': CAN5F}, 'fault'),
 ('CAN ground, limit from isolator', 'CAN_ISO_GND', 'J_CAN5V_IN:2,4', {'U_CAN_ISO_4:9,16': CAN5F}, 'fault'),
 ('ground, all loads, SBC by USB', 'LOGIC_GND', 'J_UMBILICAL_LOGIC_XT60:2', {**GND_LOADS, 'J_ORIN_12V_XT60:2': JET, UPG: 3.0}),
 ('ground, all loads, SBC by header', 'LOGIC_GND', 'J_UMBILICAL_LOGIC_XT60:2', {**GND_LOADS, 'J_ORIN_12V_XT60:2': JET, 'J_SBC_GPIO_5V:3,4': 3.0}),
 ('ground, Jetson sensor dead', 'LOGIC_GND', 'J_UMBILICAL_LOGIC_XT60:2', {**GND_LOADS, 'J_ORIN_12V_XT60:2': JETF, UPG: 3.0}, 'fault'),
 # F05: a laptop charged by the power board and plugged in here sends part of its charging current back through this ground.
 # The computer runs from the header in these cases, so the two currents add at the 12 V plug. A camera port's own load and a charging current may share one plug.
 ('ground, laptop return, good cables', 'LOGIC_GND', 'J_UMBILICAL_LOGIC_XT60:2', {**GND_LOADS, 'J_ORIN_12V_XT60:2': JET, 'J_SBC_GPIO_5V:3,4': 3.0, UPG: SHARE}),
 ('ground, laptop return, charging ground open', 'LOGIC_GND', 'J_UMBILICAL_LOGIC_XT60:2', {**GND_LOADS, 'J_ORIN_12V_XT60:2': JET, 'J_SBC_GPIO_5V:3,4': 3.0, UPG: STRAY}, 'fault'),
 ('ground, two charging grounds open', 'LOGIC_GND', 'J_UMBILICAL_LOGIC_XT60:2', {**GND_LOADS, 'J_ORIN_12V_XT60:2': JET, 'J_SBC_GPIO_5V:3,4': 3.0, UPG: STRAY2}, 'fault'),
 *[(f'ground, device on camera port {i} also charged, ground open', 'LOGIC_GND', 'J_UMBILICAL_LOGIC_XT60:2', {**GND_LOADS, 'J_ORIN_12V_XT60:2': JET, 'J_SBC_GPIO_5V:3,4': 3.0,
   f'J_USBC_DATA_15W_{i}:A1,B1,A12,B12': 3.0+STRAY}, 'fault') for i in (1, 2)],
]
def preflight(rows, cases=None):
    """rows: netlist.csv as dicts. Returns every terminal that is missing or sits on another net, and every case that is not well formed."""
    net = {(r['ref'], r['pad']): r['net'] for r in rows}; refs = {r['ref'] for r in rows}; bad = []
    for c in CASES if cases is None else cases:
        for t in [c[2]]+list(c[3]):
            ref, _, nums = t.partition(':')
            if not nums: bad.append(f'{c[0]}: {t} names no pins')
            elif ref not in refs: bad.append(f'{c[0]}: no part {ref}')
            else: bad += [f'{c[0]}: {ref}.{k} is on {net.get((ref, k), "nothing")}, not {c[1]}' for k in nums.split(',') if net.get((ref, k)) != c[1]]
        if sum(c[3].values()) <= 0 or c[2] in c[3]: bad.append(f'{c[0]}: no current flows')
    return bad
def total(c): return sum(a for a in c[3].values())

def mm(v): return v/1e6
def polys(sp):
    out = []
    for i in range(sp.OutlineCount()):
        o = sp.Outline(i); ring = [(mm(o.CPoint(k).x), mm(o.CPoint(k).y)) for k in range(o.PointCount())]
        if len(ring) < 3: continue
        holes = [[(mm(h.CPoint(k).x), mm(h.CPoint(k).y)) for k in range(h.PointCount())] for h in (sp.Hole(i, j) for j in range(sp.HoleCount(i)))]
        out.append(Polygon(ring, holes).buffer(0))
    return unary_union(out) if out else Polygon()
def pad_poly(p, l): s = pcb.SHAPE_POLY_SET(); p.TransformShapeToPolygon(s, l, 0, 2000, pcb.ERROR_INSIDE); return polys(s)

class Net:
    def __init__(self, b, name, g):
        self.name, self.g = name, g
        self.pads = [p for f in b.GetFootprints() for p in f.Pads() if p.GetNetname() == name]
        self.tracks = [t for t in b.GetTracks() if t.GetNetname() == name and t.Type() != pcb.PCB_VIA_T]
        self.vias = [t for t in b.GetTracks() if t.GetNetname() == name and t.Type() == pcb.PCB_VIA_T]
        self.zones = [z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == name]
    def build(self):
        g = self.g; shp = []
        for l in LAYERS:
            s = [pad_poly(p, l) for p in self.pads if p.IsOnLayer(l)]
            for t in self.tracks:
                if t.IsOnLayer(l):
                    a, e = t.GetStart(), t.GetEnd(); s.append(LineString([(mm(a.x), mm(a.y)), (mm(e.x), mm(e.y))]).buffer(mm(t.GetWidth())/2))
            for v in self.vias: s.append(Point(mm(v.GetPosition().x), mm(v.GetPosition().y)).buffer(mm(v.GetWidth(pcb.F_Cu))/2))
            for z in self.zones:
                if z.IsOnLayer(l): s.append(polys(z.GetFilledPolysList(l)))
            shp.append(unary_union([q for q in s if not q.is_empty]) if s else Polygon())
        bx = [q.bounds for q in shp if not q.is_empty]; x0 = min(q[0] for q in bx); y0 = min(q[1] for q in bx); x1 = max(q[2] for q in bx); y1 = max(q[3] for q in bx)
        self.x0, self.y0 = math.floor(x0/.1)*.1, math.floor(y0/.1)*.1; self.nx = int((x1-self.x0)/g)+2; self.ny = int((y1-self.y0)/g)+2
        cx = self.x0+(np.arange(self.nx)+.5)*g; cy = self.y0+(np.arange(self.ny)+.5)*g; X, Y = np.meshgrid(cx, cy)
        self.idx = -np.ones((6, self.ny, self.nx), int); n = 0
        for li in range(6):
            if shp[li].is_empty: continue
            shapely.prepare(shp[li]); m = shapely.contains_xy(shp[li], X, Y); k = int(m.sum()); self.idx[li][m] = np.arange(n, n+k); n += k
        self.n = n; ei, ej, es = [], [], []
        for li in range(6):
            I = self.idx[li]; s = THICK[li]/RHO
            for A, B in ((I[:, :-1], I[:, 1:]), (I[:-1], I[1:])):
                m = (A >= 0) & (B >= 0); ei.append(A[m]); ej.append(B[m]); es.append(np.full(m.sum(), s))
        self.edge_lat = sum(len(e) for e in ei); self.lat_layer_t = None
        # vias and plated holes: one barrel piece between each pair of neighbouring copper layers this net has there
        self.barrels = []
        def barrel(x, y, d1, d2, label, isvia):
            r = min(d1, d2)/2+.05; per = math.pi*(d1+d2)/2; i0 = int((x-self.x0)/g); j0 = int((y-self.y0)/g); rr = int((max(d1, d2)/2+.16)/g)+1; here = []
            for li in range(6):
                cells = []
                for j in range(max(0, j0-rr), min(self.ny, j0+rr+1)):
                    for i in range(max(0, i0-rr), min(self.nx, i0+rr+1)):
                        if self.idx[li, j, i] >= 0 and math.hypot(self.x0+(i+.5)*g-x, self.y0+(j+.5)*g-y) <= max(d1, d2)/2+.16: cells.append(self.idx[li, j, i])
                if cells: here.append((li, cells))
            nodes = [None]*len(here)
            for k, (li, cells) in enumerate(here):
                nodes[k] = self.n; self.n += 1
                ei.append(np.array(cells)); ej.append(np.full(len(cells), nodes[k])); es.append(np.full(len(cells), 8*THICK[li]/RHO))
            for k in range(len(here)-1):
                L = DEPTH[here[k+1][0]]-DEPTH[here[k][0]]; self.barrels.append((label, x, y, per*PLATE, isvia, nodes[k], nodes[k+1], here[k][0], here[k+1][0]))
                ei.append(np.array([nodes[k]])); ej.append(np.array([nodes[k+1]])); es.append(np.array([per*PLATE/(RHO*L)]))
        for v in self.vias: d = mm(v.GetDrillValue()); barrel(mm(v.GetPosition().x), mm(v.GetPosition().y), d, d, f'via {mm(v.GetPosition().x):.1f},{mm(v.GetPosition().y):.1f}', True)
        for p in self.pads:
            d = p.GetDrillSize()
            if d.x: barrel(mm(p.GetPosition().x), mm(p.GetPosition().y), mm(d.x), mm(d.y), f'{p.GetParentFootprint().GetReference()}.{p.GetNumber()}', mm(min(d.x, d.y)) < .5)
        self.ei, self.ej, self.es = ei, ej, es; self.X, self.Y = X, Y; self.shp = shp
    def terminal(self, spec):
        ref, _, nums = spec.partition(':'); nums = set(nums.split(',')) if nums else None; cells = []
        for p in self.pads:
            if p.GetParentFootprint().GetReference() != ref or (nums and p.GetNumber() not in nums): continue
            for li, l in enumerate(LAYERS):
                if not p.IsOnLayer(l): continue
                q = pad_poly(p, l)
                if q.is_empty: continue
                x0, y0, x1, y1 = q.bounds; a = slice(max(0, int((y0-self.y0)/self.g)-1), int((y1-self.y0)/self.g)+2); c = slice(max(0, int((x0-self.x0)/self.g)-1), int((x1-self.x0)/self.g)+2)
                m = shapely.contains_xy(q, self.X[a, c], self.Y[a, c]) & (self.idx[li][a, c] >= 0); cells.append(self.idx[li][a, c][m])
        cells = np.concatenate(cells) if cells else np.array([], int)
        if not len(cells): raise SystemExit(f'{self.name}: no copper at {spec}')
        node = self.n; self.n += 1; self.ei.append(cells); self.ej.append(np.full(len(cells), node)); self.es.append(np.full(len(cells), 4*.07/RHO)); return node

def cg(n, ei, ej, es, rhs, agg, extra=None, fix=None, tol=1e-7, itmax=20000):
    # conjugate gradients; each step also solves a coarse copy of the board exactly, which makes large pours settle quickly
    diag = np.bincount(ei, es, n)+np.bincount(ej, es, n)+(extra if extra is not None else 0); diag[diag == 0] = 1; Minv = 1/diag
    if fix is not None: rhs = rhs.copy(); rhs[fix] = 0
    def A(v):
        if fix is not None: v = v.copy(); v[fix] = 0
        d = es*(v[ei]-v[ej]); y = np.bincount(ei, d, n)-np.bincount(ej, d, n)
        if extra is not None: y = y+extra*v
        if fix is not None: y[fix] = 0
        return y
    u, agg = np.unique(agg, return_inverse=True); m = len(u); free = np.ones(n); 
    if fix is not None: free[fix] = 0
    Ac = np.zeros(m*m); fi, fj = free[ei], free[ej]
    for a, c, w in ((agg[ei], agg[ei], es*fi), (agg[ej], agg[ej], es*fj), (agg[ei], agg[ej], -es*fi*fj), (agg[ej], agg[ei], -es*fi*fj)): Ac += np.bincount(a*m+c, w, m*m)
    Ac = Ac.reshape(m, m); dg = np.bincount(agg, (extra if extra is not None else 0)*free+0*free, m); Ac[np.arange(m), np.arange(m)] += dg
    Ac[np.arange(m), np.arange(m)] += 1e-9*max(1e-12, Ac.diagonal().max())
    Ci = np.linalg.inv(Ac)
    def M(r):
        z = Minv*r+(Ci@np.bincount(agg, r, m))[agg]
        if fix is not None: z[fix] = 0
        return z
    x = np.zeros(n); r = rhs.copy(); z = M(r); p = z.copy(); rz = r@z; r0 = math.sqrt(rhs@rhs)
    for it in range(itmax):
        q = A(p); a = rz/(p@q); x += a*p; r -= a*q
        if math.sqrt(r@r) < tol*r0: break
        z = M(r); rn = r@z; p = z+rn/rz*p; rz = rn
    else: raise SystemExit('solver did not settle')
    return x
def ipc_rise(i, area, inner): return (i/((.024 if inner else .048)*(area/.0254**2)**.725))**(1/.44) if i > 0 else 0

def solve(b, case, net, src, loads, kind, g):
    N = Net(b, net, g); N.build(); s = N.terminal(src); L = {k: N.terminal(k) for k in loads}
    ei, ej, es = map(np.concatenate, (N.ei, N.ej, N.es)); n = N.n
    # keep only copper joined to the source
    lab = np.arange(n)
    while True:   # join labels at their roots, then flatten: settles in a few rounds even for long thin copper
        a, c = lab[ei], lab[ej]; d = a != c
        if not d.any(): break
        np.minimum.at(lab, np.maximum(a[d], c[d]), np.minimum(a[d], c[d]))
        while True:
            q = lab[lab]
            if (q == lab).all(): break
            lab = q
    off = [k for k, v in L.items() if lab[v] != lab[s]]
    if off: return dict(case=case, net=net, fail=[f'{k} is not joined to {src}' for k in off])
    keep = lab == lab[s]; mp = -np.ones(n, int); mp[keep] = np.arange(keep.sum()); ek = keep[ei]; ei2, ej2, es2 = mp[ei[ek]], mp[ej[ek]], es[ek]; nk = int(keep.sum())
    # coarse blocks
    cells = sum(int((q >= 0).sum()) for q in N.idx); bs = max(4, math.ceil(math.sqrt(cells/1100))); ag = -np.ones(n, int)
    for li in range(6):
        jj, ii = np.nonzero(N.idx[li] >= 0); ag[N.idx[li][jj, ii]] = li*10**7+(jj//bs)*3000+ii//bs
    for a, c in ((ej, ei), (ei, ej)):   # nodes of vias, holes and pins join a neighbour's block
        m = (ag[a] < 0) & (ag[c] >= 0); ag[a[m]] = ag[c[m]]
    ag[ag < 0] = 10**9; agk = ag[keep]
    I = np.zeros(nk)
    for k, a in loads.items(): I[mp[L[k]]] -= a
    tot = sum(loads.values())
    v = cg(nk, ei2, ej2, es2, I, agk, fix=np.array([mp[s]]))
    V = np.zeros(n); V[keep] = v
    drop = float(max(-V[L[k]] for k in loads))
    # current density (A/mm) in each cell and heat
    worst = []; power = float(np.sum(es2*(v[ei2]-v[ej2])**2)); Pn = np.zeros(n); d2 = es*(V[ei]-V[ej])**2; np.add.at(Pn, ei, d2/2); np.add.at(Pn, ej, d2/2)
    T = np.zeros(n); kk = np.concatenate([np.full(len(a), 1.0) for a in N.ei]); kth = es*RHO*KCU   # same shape, heat instead of charge
    cellh = np.zeros(n)
    for li in range(6): q = N.idx[li]; cellh[q[q >= 0]] = g*g*H_PLANE
    plane = net in ('LOGIC_GND', 'CAN_ISO_GND')
    if plane: cellh[cellh > 0] = g*g*5e-6   # a plane has no other plane to cool to: air only, half of one face per layer
    if True:
        t = cg(nk, ei2, ej2, kth[ek], Pn[keep], agk, extra=cellh[keep], tol=1e-5); T[keep] = t
    allpads = unary_union([pad_poly(p, l).buffer(.0) for p in N.pads for l in LAYERS if p.IsOnLayer(l)])
    padtree = shapely.STRtree(list(allpads.geoms) if hasattr(allpads, 'geoms') else [allpads])
    pin = wide = None; res = dict(case=case, net=net, amps=round(sum(a for a in loads.values() if a > 0), 2), drop_mV=round(drop*1e3, 2), heat_mW=round(power*1e3, 1), rise_C=round(float(T.max()), 2))
    for li in range(6):
        q = N.idx[li]
        if not (q >= 0).any(): continue
        sv = np.where(q >= 0, V[np.maximum(q, 0)], np.nan); sh = THICK[li]/RHO
        gx = np.zeros_like(sv); gy = np.zeros_like(sv); dx = (sv[:, 1:]-sv[:, :-1])*sh/g; dy = (sv[1:]-sv[:-1])*sh/g; dx = np.nan_to_num(dx); dy = np.nan_to_num(dy)
        gx[:, 1:] = np.abs(dx); gx[:, :-1] = np.maximum(gx[:, :-1], np.abs(dx)); gy[1:] = np.abs(dy); gy[:-1] = np.maximum(gy[:-1], np.abs(dy)); J = np.hypot(gx, gy)
        # away from pins: judge the current that really passes through each 5 mm window and the copper in it
        cand = np.argsort(J, axis=None)[::-1]; got = False
        for c in cand[:20000]:
            j, i = divmod(int(c), q.shape[1])
            if q[j, i] < 0 or J[j, i] <= 0: break
            pt = Point(N.X[j, i], N.Y[j, i]); k = padtree.nearest(pt); dist = padtree.geometries[k].distance(pt)
            if 0 < dist < NECK_REACH:
                rec = (float(J[j, i]), NAMES[li], round(float(pt.x), 2), round(float(pt.y), 2), li); pin = max(pin or rec, rec); break
        w = max(3, int(5/g)); has = (q >= 0).astype(float); pad0 = np.zeros((J.shape[0]+w, J.shape[1]+w)); pads_ = lambda A: (lambda B: (B.__setitem__((slice(w//2, w//2+A.shape[0]), slice(w//2, w//2+A.shape[1])), A), B)[1])(pad0.copy())
        box = lambda A: (lambda S: S[w:, w:]-S[:-w, w:]-S[w:, :-w]+S[:-w, :-w])(np.pad(pads_(A).cumsum(0).cumsum(1), ((1, 0), (1, 0))))
        cur = box(J*g)*g/(w*g); wid = box(has)*g*g/(w*g); m = wid > .15
        risebox = np.where(m, (cur/((.024 if li not in (0, 5) else .048)*(np.maximum(wid, .05)*THICK[li]/.0254**2)**.725))**(1/.44), 0)
        j, i = np.unravel_index(int(risebox.argmax()), risebox.shape); rec = (float(risebox[j, i]), NAMES[li], round(float(N.x0+(i-w//2+w/2)*g), 1), round(float(N.y0+(j-w//2+w/2)*g), 1), float(cur[j, i]), float(wid[j, i]))
        wide = max(wide or rec, rec)
    I0 = res['amps']
    if pin: res['pin_neck'] = dict(j_A_mm=round(pin[0], 2), layer=pin[1], at=pin[2:4], equal_width_mm=round(I0/pin[0], 2))
    if wide: res['wide'] = dict(ipc_rise_C=round(wide[0], 1), layer=wide[1], near=wide[2:4], amps_in_5mm=round(wide[4], 2), copper_mm=round(wide[5], 2))
    bars = sorted(((abs(V[p]-V[q])*a/(RHO*(DEPTH[l2]-DEPTH[l1])), a, label) for label, x, y, a, isvia, p, q, l1, l2 in N.barrels if isvia and keep[p]), reverse=True)
    hi = {}
    for i, a, label in bars: hi[label] = max(hi.get(label, (0, a)), (i, a))
    act = sorted(((i, a, lab_) for lab_, (i, a) in hi.items()), reverse=True); used = [x for x in act if x[0] > .02*(act[0][0] if act else 1)]
    if act: res['via'] = dict(busiest_A=round(float(act[0][0]), 3), limit_A=round(act[0][1]*VIA_J, 3), where=act[0][2], carrying=len(used), vias=len(act), over=[(round(float(i), 3), w) for i, a, w in act if i*VIA_UNEVEN > a*VIA_J])
    f = res['fail'] = []
    if act and res['via']['over']: f.append(f"{len(res['via']['over'])} via(s) over the limit, worst {act[0][0]:.2f} A x {VIA_UNEVEN} against {act[0][1]*VIA_J:.3f} A at {act[0][2]}")
    if kind == 'steady' and drop > DROP_MAX['default']: f.append(f'voltage drop {drop*1e3:.0f} mV over {DROP_MAX["default"]*1e3:.0f}')
    if res['rise_C'] > RISE_MAX: f.append(f"copper {res['rise_C']} C hotter than the plane")
    if wide and res['wide']['ipc_rise_C'] > WIDE_J_RISE: f.append(f"copper away from pins: {res['wide']['ipc_rise_C']} C by IPC-2221 near {wide[2:4]} {wide[1]}")
    return res

def job(j): return solve(BOARD, *j[0][:4], j[0][4] if len(j[0]) > 4 else 'steady', j[1])

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('pcb'); ap.add_argument('--json'); ap.add_argument('--net'); ap.add_argument('--grid', type=float, default=.1); ap.add_argument('--drop-vias', nargs=2); a = ap.parse_args()
    if shapely is None: raise SystemExit('numpy or shapely is missing')
    pre = preflight(list(csv.DictReader(open(Path(__file__).with_name('netlist.csv'), newline=''))))
    if pre:
        print('\n'.join('FAIL preflight '+x for x in pre))
        print(f'{len(pre)} terminal mismatches; 0 of {len(CASES)} copper cases solved')
        return 1
    b = pcb.LoadBoard(a.pcb); bad = 0; out = []
    if a.drop_vias:
        vs = [t for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T and t.GetNetname() == a.drop_vias[0]]; vs.sort(key=lambda t: (t.GetPosition().x, t.GetPosition().y))
        for t in vs[int(a.drop_vias[1]):]: b.RemoveNative(t)
        print(f'removed {len(vs)-int(a.drop_vias[1])} of {len(vs)} vias on {a.drop_vias[0]}'); a.net = a.drop_vias[0]
    jobs = [(c, .2 if c[1] == 'LOGIC_GND' else a.grid) for c in CASES if not a.net or c[1] == a.net]
    global BOARD; BOARD = b
    with mp.get_context('fork').Pool(min(len(jobs), 12)) as pool: results = pool.map(job, jobs, chunksize=1)
    for r in results:
        case, net = r['case'], r['net']; out.append(r); bad += bool(r['fail'])
        if 'amps' in r: print(f"{'FAIL' if r['fail'] else 'ok  '} {case:24s} {net:22s} {r['amps']:5.2f} A  drop {r['drop_mV']:6.1f} mV  heat {r['heat_mW']:6.0f} mW  rise {r['rise_C']:5.1f} C  pins {r.get('pin_neck')}  away {r.get('wide')}  via {({k: v for k, v in r['via'].items() if k != 'over'}) if 'via' in r else None}", flush=True)
        for f in r['fail']: print('     FAIL', net, f, flush=True)
    tw = sum(r.get('heat_mW', 0) for r in out)/1e3; print(f'copper heat, all nets: {tw:.2f} W; whole board warms {tw/(H_AIR*110*112):.1f} C from copper alone (parts not counted)'); print('FAILED CASES', bad)
    if a.json: json.dump(out, open(a.json, 'w'), indent=1)
    return 1 if bad else 0
if __name__ == '__main__': sys.exit(main())
