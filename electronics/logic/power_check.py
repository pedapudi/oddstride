#!/usr/bin/env python3
"""Work out the current in every piece of supply and ground copper on a routed board.

usage: power_check.py BOARD.kicad_pcb [--json OUT] [--drop-vias NET KEEP]

It cuts each net's real copper (tracks, filled pours, vias, plated holes) into small squares,
pushes the worst-case current from source to loads, and reads off voltage drop, the hottest
copper and the current in EACH via. Vias that share a current are never assumed to share it evenly.

Assumptions (change them here, nowhere else):
  copper thickness and layer depths read from the board file's stackup (D6: 1 oz outside, 0.5 oz inside since 2026-12-07);
  resistivity 2.0e-8 ohm m, copper at about 60 C
  via wall 20 um. Steady rating: 1.0 A per 0.3 mm hole (larger holes in proportion to barrel area). IPC-2152 puts an
  outer-layer 0.3 mm via with about 18 um plating near 1.5 A for a 10 C rise; 1.0 A is two thirds of that, which also
  covers a via plated thinner than its neighbours. Moderate confidence: board stack, neighbours and airflow move the
  IPC figure by tens of percent. (Was 0.5 A with a 1.25 sharing margin, Round 10; re-derived 2026-12-06.)
  Fault rating: a 'fault' case lasts only until a limiter or fuse acts (the pdn2 eFuse's 17.5 A is its fault limit, not
  a load). Its vias are judged at the current that would hold a via about 45 C over the board if it lasted:
  1.5 A x (45/10)^0.44 = 2.9 A per 0.3 mm hole, which keeps a 60 C board under the laminate's 130 C glass point.
  Low-to-moderate confidence; the fault ends long before steady state. Heat is judged as well; the drop is not.
  A net passes only if its BUSIEST via, from the solved per-via currents, is under its rating.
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
THICK = [.07, .035, .035, .035, .035, .07]   # replaced by the board's stackup in main()
DEPTH = [0, .25, .685, .86, 1.295, 1.51]     # top of each copper layer, mm from the top face
RHO = 2.0e-5; KCU = .385; PLATE = .020; VIA_J = 1.0/(math.pi*.3*.020); VIA_UNEVEN = 1.0; VIA_FAULT = 2.9/1.0   # fault rating over steady
H_PLANE = .3e-3/.21; H_AIR = 10e-6*2
# Steady drop limits. 5 V rails keep 50 mV of the USB VBUS budget. The 12 V inlet's only budget is the bank input
# current, computed at the 11.4 V low line (IN1, IN2 below): a drop of 1 % of that line raises the input current
# 1 %, inside D3's margin; the RT6243B stages start at 7.21 V and run from 4.5 V (L78, 2026-12-07; was 50 mV).
DROP_MAX = {'default': .05, '+12V_LOGIC': .114}; RISE_MAX = 20.0
NECK_REACH = 2.5     # copper this close to a pin of its own net may be narrow; the solver still checks its heat
# IPC-2221 width screen for copper away from pins: treats each 5 mm window as an isolated trace in still air.
# Reported, not a failure since L78 (2026-12-07): solve() computes the same copper's rise over its plane
# (RISE_MAX), and layout/copper_weight.py the mounted board temperature. At 1/0.5 oz the screen reads 21-54 C
# where the solved rise is 1-7 K; a 0.81 mm, 35 um trace at 3 A over a plane 0.18 mm away rises about 3 K by hand.
WIDE_J_RISE = 20.0

# case, net, source, loads (A), optional 'fault'. Every terminal is REF:pins. preflight() compares this list with netlist.csv;
# verify.py compares the totals with its own load figures.
PTC = 3.0  # ARGB PTC trip at 25 C
ARGB = .8    # ARGB header continuous budget (placement_notes.md "ARGB header")
SUPMOD = .55 # supervisor module alone at 5 V: C5 radio peak 408 mA at 3.3 V through its 85 % buck at 4.6 V, plus its 200 mA charger
SUP3 = {'J_EXP_SUP:2': .05, 'J_LOGIC_OLED_I2C:2': .05, 'J_QWIIC_SUP_PDN:2': .01, 'U_SUP_CANFD_PHY:5': .001, 'U_RECOVERY:16': .001,
        'R_LED_CANFD1_ACT:1': .004}   # the supervisor's board loads, moved to the clean rail (any-XIAO rework)
FAN = 10/12; FAN_D84 = 2.0; FANLIM = 3334/1200*1.11/.99   # one fan header: two daisy-chained 5 W fans fitted; D84 2 A continuous; its eFuse's highest limit
IOS = 3.64   # TPS25810 OUT current limit maximum, CHG = CHG_HI = high (SLVSCR1C 6.5): camera ports and the Orange Pi port
LDOMAX = 1.7; INLET_LIMIT = 17.5; RAW5_PEAK = 17.5; VALLEY = 15.87
CANV = .070; CANIO = .0003  # TCAN1042HGV dominant supply and I/O maxima per chip
CANCH = (1, 2, 3, 4)
LDO_LOAD = .202 + sum(SUP3.values()) + len(CANCH)*CANIO

PORTS = {'U_USBC_PORT_1:2,3': 3.0, 'U_USBC_PORT_2:2,3': 3.0}
BANK1 = {'F_AUX_5V:1': ARGB, 'U_LDO_3V3_CLEAN:3': LDO_LOAD, 'U_USB_HUB_1:12': .1, 'U_USB_HUB_2:12': .1, 'U_SUP_CANFD_PHY:3': .07, 'D_XIAO_SUP_VBUS:2': SUPMOD,
   **{f'D_XIAO_VBUS_{i}:2': .20 for i in (1,2,3,4)}, **{f'U_CAN_PHY_{i}:3': CANV for i in CANCH}}
BANK2 = {'U_USBC_PORT_1:2,3': PORTS['U_USBC_PORT_1:2,3'], 'U_USBC_PORT_2:2,3': PORTS['U_USBC_PORT_2:2,3'], 'U_USBC_UP_CC:2,3': 3.012}   # L79: port 1 on bank 2
B1, B2 = sum(BANK1.values()), sum(BANK2.values())
IN1, IN2 = (math.ceil(amps*5.223/(11.4*.91)*1000)/1000 for amps in (B1,B2))
VIN = lambda a, b, f1, f2: {'U_BUCK_5V_BANK1:2,11': a, 'U_BUCK_5V_BANK2:2,11': b, 'U_EFUSE_FAN_1:5': f1, 'U_EFUSE_FAN_2:5': f2}
PGND = '3,4,5,8,9,10,12'
UPG = 'J_USBC_UPSTREAM_DATA:A1,B1,A12,B12'
GND_LOADS = {'J_USBC_DATA_15W_1:A1,B1,A12,B12': 3.0, 'J_USBC_DATA_15W_2:A1,B1,A12,B12': 3.0, 'J_ARGB_GND:1': ARGB, 'J_EXP_SUP:1,8': .05, 'J_LOGIC_OLED_I2C:1': .05, 'J_QWIIC_SUP_PDN:1': .01,
   'U_USB_HUB_1:14': .1, 'U_USB_HUB_2:14': .1, 'U_SUP_CANFD_PHY:2': .07, 'U_XIAO_SUP_5:13': SUPMOD, **{f'U_XIAO_{i}:13': .15 for i in (1,2,3,4)},
   'U_USBC_UP_CC:12,21': .007, 'R_UP_VBUS_BLEED:2': .0005223, 'LED_LOGIC_5V:1': .005, 'U_LDO_3V3_CLEAN:1': .001,
   'U_RECOVERY:8': .0004, 'J_FAN_1:1': FAN, 'J_FAN_2:1': FAN,
   **{f'R_XIAO_BOOT0_PD_{i}:2': .0004 for i in range(1,5)},
   **{f'U_CAN_PHY_{i}:2': CANV+CANIO for i in CANCH}, **{f'J_EXP_B_{i}:1': .05 for i in range(1,5)},
   **{f'J_EXP_A_{i}:1,8': .05 for i in range(1,5)},
   f'U_BUCK_5V_BANK1:{PGND}': IN1-B1, f'U_BUCK_5V_BANK2:{PGND}': IN2-B2}
CASES = [
 ('12 V in, all loads', '+12V_LOGIC', 'J_UMBILICAL_LOGIC:1', VIN(IN1, IN2, FAN, FAN)),
 *[(f'12 V in, fan header {i} at its eFuse limit', '+12V_LOGIC', 'J_UMBILICAL_LOGIC:1', VIN(IN1, IN2, *((FANLIM, FAN) if i == 1 else (FAN, FANLIM))), 'fault') for i in (1, 2)],
 ('12 V tap short', '+12V_LOGIC', 'J_UMBILICAL_LOGIC:1', {'TP_TAP_12V:1': INLET_LIMIT}, 'fault'),
 *[(f'fan header {i}, D84 2 A', f'FAN{i}_12V', f'U_EFUSE_FAN_{i}:6', {f'J_FAN_{i}:2': FAN_D84}) for i in (1, 2)],
 *[(f'fan header {i}, eFuse limit', f'FAN{i}_12V', f'U_EFUSE_FAN_{i}:6', {f'J_FAN_{i}:2': FANLIM}, 'fault') for i in (1, 2)],
 ('5 V bank 1', '+5V_SYS', 'L_BUCK5_B1:2', BANK1),
 ('5 V bank 1, ARGB header overloaded', '+5V_SYS', 'L_BUCK5_B1:2', {**BANK1, 'F_AUX_5V:1': PTC}, 'fault'),
 ('5 V raw tap short', '+5V_SYS', 'L_BUCK5_B1:2', {'TP_TAP_5V:1': RAW5_PEAK}, 'fault'),
 ('5 V bank 2, Orange Pi USB-C', '+5V_USBC_BANK2', 'L_BUCK5_B2:2', BANK2),
 ('5 V bank 2, PORT_1 overloaded', '+5V_USBC_BANK2', 'L_BUCK5_B2:2', {**BANK2, 'U_USBC_PORT_1:2,3': IOS}, 'fault'),
 ('5 V bank 2, PORT_2 overloaded', '+5V_USBC_BANK2', 'L_BUCK5_B2:2', {**BANK2, 'U_USBC_PORT_2:2,3': IOS}, 'fault'),
 ('5 V bank 2, Orange Pi port overloaded', '+5V_USBC_BANK2', 'L_BUCK5_B2:2', {**BANK2, 'U_USBC_UP_CC:2,3': IOS+.012}, 'fault'),
 ('Orange Pi USB-C', 'USB_HOST_VBUS_RAW', 'U_USBC_UP_CC:14,15', {'J_USBC_UPSTREAM_DATA:A4,A9,B4,B9': 3.0}),
 ('Orange Pi USB-C, limit', 'USB_HOST_VBUS_RAW', 'U_USBC_UP_CC:14,15', {'J_USBC_UPSTREAM_DATA:A4,A9,B4,B9': IOS}, 'fault'),
 *[(f'camera port {i}', f'USBC_DATA_15W_{i}_VBUS', f'U_USBC_PORT_{i}:14,15', {f'J_USBC_DATA_15W_{i}:A4,A9,B4,B9': 3.0}) for i in (1, 2)],
 *[(f'camera port {i}, limit', f'USBC_DATA_15W_{i}_VBUS', f'U_USBC_PORT_{i}:14,15', {f'J_USBC_DATA_15W_{i}:A4,A9,B4,B9': IOS}, 'fault') for i in (1, 2)],
 ('5 V ARGB header', '+5V_AUX', 'F_AUX_5V:2', {'J_ARGB:1': ARGB}),
 ('5 V ARGB header, trip current', '+5V_AUX', 'F_AUX_5V:2', {'J_ARGB:1': PTC}, 'fault'),
 ('bank 1 switch node', 'BUCK5_B1_SW', 'U_BUCK_5V_BANK1:6,7', {'L_BUCK5_B1:1': B1}),
 ('bank 1 switch node, limit', 'BUCK5_B1_SW', 'U_BUCK_5V_BANK1:6,7', {'L_BUCK5_B1:1': VALLEY}, 'fault'),
 ('bank 2 switch node', 'BUCK5_B2_SW', 'U_BUCK_5V_BANK2:6,7', {'L_BUCK5_B2:1': B2}),
 ('bank 2 switch node, limit', 'BUCK5_B2_SW', 'U_BUCK_5V_BANK2:6,7', {'L_BUCK5_B2:1': VALLEY}, 'fault'),
 ('3.3 V', '+3V3_CLEAN', 'U_LDO_3V3_CLEAN:2', {'Q_REC_BOOT:2':.0016, 'R_REC_BOOT_PU:1':.0004, **SUP3, **{f'U_CAN_PHY_{i}:5': CANIO for i in CANCH}, **{f'J_EXP_A_{i}:2': .05 for i in (1,2,3,4)}}),
 ('3.3 V, tap overload (1.7 A model)', '+3V3_CLEAN', 'U_LDO_3V3_CLEAN:2', {'TP_TAP_3V3:1': LDOMAX}, 'fault'),
 ('ground, all loads, Orange Pi USB-C', 'LOGIC_GND', 'J_UMBILICAL_LOGIC:2', {**GND_LOADS, UPG: 3.0}),
 ('ground, Orange Pi at port current limit', 'LOGIC_GND', 'J_UMBILICAL_LOGIC:2', {**GND_LOADS, UPG: IOS}, 'fault'),
 *[(f'wire tap return {i}, 12 V short', 'LOGIC_GND', 'J_UMBILICAL_LOGIC:2', {f'TP_TAP_GND_{i}:1': INLET_LIMIT}, 'fault') for i in (1, 2)],
 *[(f'ground, camera {i} at port current limit', 'LOGIC_GND', 'J_UMBILICAL_LOGIC:2',
   {**GND_LOADS, UPG: 3.0, f'J_USBC_DATA_15W_{i}:A1,B1,A12,B12': IOS}, 'fault')
   for i in (1, 2)],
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
        # Prefix-sum subtraction can give a negative roundoff residual for a
        # window whose integrated current magnitude is physically zero.
        cur = np.maximum(box(J*g), 0)*g/(w*g)
        wid = box(has)*g*g/(w*g); m = wid > .15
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
    VJ = VIA_J*(VIA_FAULT if kind == 'fault' else 1)
    if act: res['via'] = dict(busiest_A=round(float(act[0][0]), 3), limit_A=round(act[0][1]*VJ, 3), where=act[0][2], carrying=len(used), vias=len(act), over=[(round(float(i), 3), w) for i, a, w in act if i*VIA_UNEVEN > a*VJ])
    f = res['fail'] = []
    if act and res['via']['over']: f.append(f"{len(res['via']['over'])} via(s) over the limit, worst {act[0][0]:.2f} A x {VIA_UNEVEN} against {act[0][1]*VJ:.3f} A at {act[0][2]}")
    dmax = DROP_MAX.get(net, DROP_MAX['default'])
    if kind == 'steady' and drop > dmax: f.append(f'voltage drop {drop*1e3:.0f} mV over {dmax*1e3:.0f}')
    if res['rise_C'] > RISE_MAX: f.append(f"copper {res['rise_C']} C hotter than the plane")
    if wide and res['wide']['ipc_rise_C'] > WIDE_J_RISE: res['wide']['note'] = f'IPC-2221 screen over {WIDE_J_RISE:g} C; judged by rise_C'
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
    global THICK, DEPTH
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools')); from post import stackup
    st = stackup(a.pcb); THICK = [float(t) for t in st['t_mm']]; DEPTH = [float(z) for z in st['ztop']]
    print('copper um', [round(t*1e3, 1) for t in THICK], 'layer depth mm', [round(z, 3) for z in DEPTH])
    if a.drop_vias:
        vs = [t for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T and t.GetNetname() == a.drop_vias[0]]; vs.sort(key=lambda t: (t.GetPosition().x, t.GetPosition().y))
        for t in vs[int(a.drop_vias[1]):]: b.RemoveNative(t)
        print(f'removed {len(vs)-int(a.drop_vias[1])} of {len(vs)} vias on {a.drop_vias[0]}'); a.net = a.drop_vias[0]
    jobs = [(c, .2 if c[1] == 'LOGIC_GND' else a.grid) for c in CASES if not a.net or c[1] == a.net]
    global BOARD; BOARD = b
    with mp.get_context('fork').Pool(min(len(jobs), 3)) as pool: results = pool.map(job, jobs, chunksize=1)
    for r in results:
        case, net = r['case'], r['net']; out.append(r); bad += bool(r['fail'])
        if 'amps' in r: print(f"{'FAIL' if r['fail'] else 'ok  '} {case:24s} {net:22s} {r['amps']:5.2f} A  drop {r['drop_mV']:6.1f} mV  heat {r['heat_mW']:6.0f} mW  rise {r['rise_C']:5.1f} C  pins {r.get('pin_neck')}  away {r.get('wide')}  via {({k: v for k, v in r['via'].items() if k != 'over'}) if 'via' in r else None}", flush=True)
        for f in r['fail']: print('     FAIL', net, f, flush=True)
    tw = sum(r.get('heat_mW', 0) for r in out)/1e3; print(f'copper heat, all nets: {tw:.2f} W; whole board warms {tw/(H_AIR*110*112):.1f} C from copper alone (parts not counted)'); print('FAILED CASES', bad)
    if a.json: json.dump(out, open(a.json, 'w'), indent=1)
    return 1 if bad else 0
if __name__ == '__main__': sys.exit(main())
