#!/usr/bin/env python3
"""Logic board placement.

Starts from the frozen source placement (logic/positions.csv), applies the fixes listed in
OVERRIDE, then re-places the small passives (R_, C_, D_, Q_ except FIXED) next to the pins
they serve with a greedy legaliser: no courtyard overlap (with SPACE mm extra), board edge,
isolation gap and domain side, silkscreen labels from the notes, close rules (exact pad
distance) and an optional keep-out list.  Writes tools/out/logic/positions.csv.

usage (from electronics/tools, after gen.py):  .venv/bin/python ../layout/logic/place_logic.py
"""
from __future__ import annotations
import sys, json, math, re, csv, fnmatch
from pathlib import Path
E = Path('/home/sunil/git/oddstride/electronics')
sys.path.insert(0, str(E/'tools'))
from common import *          # pcbnew as pcb, shapely, courtyard(), mm(), vec()
import numpy as np
from PIL import Image, ImageDraw

SRC, OUT = E/'logic', E/'tools/out/logic'
BLOCK = json.loads(re.search(r'```json\s*\n(.*?)```', (SRC/'placement_notes.md').read_text(), re.S)[1])
W, H = BLOCK['size_mm']; RES = 0.1; NX, NY = int(W/RES), int(H/RES)
SPACE = 0.15            # extra courtyard spacing around every moved passive (routing room)
GND = {'LOGIC_GND', 'CAN_ISO_GND'}

# ---- fixes to the source placement (big parts); see NOTES.md
OVERRIDE = {

    'U_CAN_PHY_SUP_5': (98.8, 52.45, 90),     # courtyard was 0.19 mm inside the isolation gap; moved 0.3 east and 0.45 south, clear of the CAN2 label
    'U_CAN_ISO_3': (92.0, 61.6, 0),           # 0.35 mm south: room for U_CAN_PHY_SUP_5 below the CAN2 label
    'C_CAN_PHY_VCC_SUP': (102.25, 51.6, 90),  # between the moved PHY and the TVS diode
    'H_LOGIC_HS_M3_5': (102.8, 6.8, 0),
    'H_LOGIC_HS_M3_3': (27.5, 44.6, 0),        # 3 mm copper ring clear of hub 1's cascade pair pins
    'H_LOGIC_HS_M3_7': (22.2, 62.8, 0),        # 3 mm copper ring clear of the port-1 USB pair path       # screw moved 0.8 mm east, 0.7 north: room for C_CAN_PHY_VIO_1 within 5 mm of U_CAN_PHY_1 pin 5 (was 5.87)
    'L_CAN_CMC_1': (102.1, 1.7, 0),          # 0.6 mm north, under the moved screw
    'C_CAN_PHY_VIO_1': (100.0, 10.8, 0),
    'R_ORIN_SNS': (30.5, 17.0, 180),          # turned: input pad faces the fuse clip, sense-side pad faces the switch (no crossing 7 A paths)      # courtyard was 0.19 mm inside the isolation gap; label CAN2 limits the move
}
# passives that keep their source place (matched pairs, the barrier capacitor, module diodes)
FIXED = {'C_Y_ISO1', 'C_CAN_PHY_VCC_SUP', 'C_CAN_PHY_VIO_1', 'Q_SUP_USB_DM', 'Q_SUP_USB_DP', 'R_ORIN_SNS'} | {f'D_XIAO_VBUS_{i}' for i in range(1, 5)} | {'D_XIAO_SUP_VBUS'}
# owner pin of capacitors that only touch supply nets and have no close rule
OWNER = {**{f'C_BUCK5_B1_OUT{i}': ('L_BUCK5_B1', '2') for i in range(1, 9)},
         **{f'C_BUCK5_B2_OUT{i}': ('L_BUCK5_B2', '2') for i in range(1, 9)},
         'C_BUCK5_B1_IN2': ('U_BUCK_5V_BANK1', '2'), 'C_BUCK5_B1_IN3': ('U_BUCK_5V_BANK1', '2'),
         'C_BUCK5_B2_IN2': ('U_BUCK_5V_BANK2', '2'), 'C_BUCK5_B2_IN3': ('U_BUCK_5V_BANK2', '2'), 'C_BUCK5_B2_IN4': ('U_BUCK_5V_BANK2', '2'),
         **{f'C_LED_STRIP_{i}': (f'LED_STRIP_LOGIC_{i}', '4') for i in range(1, 9)},
         'C_USB_HUB1_V5': ('U_USB_HUB_1', '12'), 'C_USB_HUB2_V5': ('U_USB_HUB_2', '12'),
         'C_SYNC_BUF': ('U_SYNC_STAR_BUF', '5'),
         'C_USBC1_IN': ('U_USBC_PORT_1', '2'), 'C_USBC2_IN': ('U_USBC_PORT_2', '2'),
         'C_USBUP_IN': ('U_USBC_UP_CC', '2'), 'C_USBUP_IN_HF': ('U_USBC_UP_CC', '2')}
MOVE_ISO = {'R_CAN_TERMB_1', 'R_CAN_TERM_1', 'D_CAN_TVS_1', 'C_ISO_VCC2_1'}   # re-placed around the moved screw H5 and choke
KEEPOUT = [             # copper corridors kept free of moved passives (mm)
    (20.4, 7.6, 28.2, 13.95),     # Jetson 12 V out: switch west end -> XT60 pin 1
    (25.2, 14.95, 26.75, 17.3),   # Jetson sensed 12 V: switch east end -> shunt
    (31.4, 18.95, 35.2, 20.3),    # Jetson 12 V in: fuse clip -> shunt
    # 480 Mbit/s USB pairs: straight room from each protection chip / hub pin row
    (14.9, 34.9, 20.5, 37.1),     # upstream: U_USB_ESD -> hub 1 west pins 10/11
    (27.5, 38.4, 36.3, 40.0), (34.0, 40.0, 37.4, 43.0), (35.0, 43.0, 36.4, 50.1), (33.4, 49.0, 36.4, 50.4), (33.4, 49.0, 34.7, 58.0), (31.1, 56.4, 34.7, 58.0),   # cascade: hub 1 pins 1/2 -> east of LED 8 (crossover) -> hub 2 pins 10/11
    (14.9, 53.2, 24.1, 54.8),     # port 2: ESD_2 -> hub 2 pins 1/2
    (15.6, 54.85, 24.1, 55.75), (15.6, 54.85, 17.1, 73.3), (14.9, 70.7, 17.1, 73.3),   # port 1: ESD_1 -> hub 2 pins 3/4
]


def rd(p): return list(csv.DictReader(open(p, newline='')))


def main(first=(), tries=0):
    failed = []
    pos = {r['ref']: [float(r['x']), float(r['y']), float(r['rotation']), r['side']] for r in rd(SRC/'positions.csv')}
    SRCPOS = {r: tuple(v[:2]) for r, v in pos.items()}
    for r, (x, y, a) in OVERRIDE.items(): pos[r][:3] = [x, y, a]
    b = pcb.LoadBoard(str(OUT/'logic.kicad_pcb')); fps = {f.GetReference(): f for f in b.GetFootprints()}
    rigid = BLOCK['rigid']; kids = {c for g in rigid.values() for c in g}
    def put(ref, x, y, a):
        f = fps[ref]; f.SetPosition(vec(x, y)); f.SetOrientationDegrees(a)
    for r, (x, y, a, s) in pos.items(): put(r, x, y, a)
    for m, g in rigid.items():
        x0, y0, a = pos[m][:3]; t = math.radians(a)
        for c, (dx, dy) in g.items(): put(c, x0+dx*math.cos(t)+dy*math.sin(t), y0-dx*math.sin(t)+dy*math.cos(t), a)
    close = {}
    for c in BLOCK['close']: close.setdefault(c['ref'], []).append(c)
    # bus-side passives keep the source places (they pass); only the logic side is re-placed, plus listed exceptions
    movable = sorted(r for r in pos if r.startswith(('R_', 'C_', 'D_', 'Q_')) and r not in FIXED and (pos[r][0] < 88 or MOVE_ISO == 'all' or r in MOVE_ISO))
    # ---- isolation domains
    iso = BLOCK['isolation'][0]['domains']
    def dom(ref):
        ns = {p.GetNetname() for p in fps[ref].Pads() if p.GetNetname()}
        s = {i for i, pats in enumerate(iso) for n in ns for pt in pats if fnmatch.fnmatchcase(n, pt)}
        return s.pop() if len(s) == 1 else None
    # ---- raster helpers
    def raster(polys, grow):
        im = Image.new('L', (NX, NY), 0); d = ImageDraw.Draw(im)
        for g in polys:
            g = g.buffer(grow, join_style=2) if grow else g
            for p in ([g] if g.geom_type == 'Polygon' else list(g.geoms)):
                if p.is_empty: continue
                d.polygon([(x/RES, y/RES) for x, y in p.exterior.coords], fill=1, outline=1)
        return np.array(im, dtype=np.int16)
    def rect(x0, y0, x1, y1): return box(x0, y0, x1, y1)
    fixed_shapes = [courtyard(fps[r]) for r in fps if r not in movable and not courtyard(fps[r]).is_empty]
    occ = raster(fixed_shapes, SPACE); occ0 = raster(fixed_shapes, 0)
    SV = BLOCK['service']
    def lrect(l):
        w, h = (l['w_mm'], l['h_mm']) if l.get('rot', 0) == 0 else (l['h_mm'], l['w_mm'])
        return rect(l['x']-w/2, l['y']-h/2, l['x']+w/2, l['y']+h/2)
    forb = [lrect(l) for l in SV['labels'].values()] + [lrect(l) for l in SV.get('shunts', {}).get('JP_CAN_JOIN_ALL', [])] + [lrect(m) for m in SV.get('marks', {}).values()]
    forb += [rect(*k) for k in KEEPOUT]
    from shapely.geometry import Point as _P   # notes: copper 3 mm from the 3.2 mm holes -> no moved part within 4.6 mm of a hole centre
    forb += [_P(mm(fps[h].GetPosition().x), mm(fps[h].GetPosition().y)).buffer(3.0 if h == 'H_LOGIC_HS_M3_5' else 4.8) for h in fps if h.startswith('H_LOGIC_HS_M3')]   # H5: the CAN 1 choke (fixed) already sits 3.5 mm from it
    gaps = [g['rect_mm'] for g in BLOCK['isolation']]
    hard = raster(forb + [rect(*g) for g in gaps], 0.05); occ += hard; occ0 += hard
    # domain masks: logic side may not pass the west face of the gap, bus side may not pass its east face
    dmask = {0: raster([rect(gaps[0][0], 0, W, gaps[0][3]), rect(gaps[1][0], gaps[1][1], W, H)], 0),
             1: raster([rect(0, 0, gaps[0][2], gaps[0][3]), rect(0, gaps[1][1], gaps[1][2], H)], 0), None: np.zeros((NY, NX), np.int16)}
    # ---- per-part geometry for the four turns (courtyard box and pad offsets relative to the part origin)
    def geom(ref):
        f = fps[ref]; out = {}
        x0, y0 = mm(f.GetPosition().x), mm(f.GetPosition().y); a0 = f.GetOrientationDegrees()
        for a in (0, 90, 180, 270):
            f.SetPosition(vec(0, 0)); f.SetOrientationDegrees(a)
            cb = courtyard(f).bounds
            pads = [(p.GetNetname(), mm(p.GetPosition().x), mm(p.GetPosition().y)) for p in f.Pads()]
            out[a] = (cb, pads)
        f.SetPosition(vec(x0, y0)); f.SetOrientationDegrees(a0)
        return out
    G = {r: geom(r) for r in movable}
    def padxy(ref, num): p = [p for p in fps[ref].Pads() if p.GetNumber() == str(num)][0]; return mm(p.GetPosition().x), mm(p.GetPosition().y)
    netpads = {}
    for r, f in fps.items():
        for p in f.Pads():
            if p.GetNetname(): netpads.setdefault(p.GetNetname(), []).append((r, p))
    def partners(ref, net):
        """points the pad on `net` should be near, and their weight"""
        own = OWNER.get(ref) or ((close[ref][0]['target'], close[ref][0]['pad']) if ref in close else None)
        others = [(r, p) for r, p in netpads.get(net, []) if r != ref]
        if own:
            mine = [(r, p) for r, p in others if r == own[0]]
            if mine: return [(mm(p.GetPosition().x), mm(p.GetPosition().y)) for _, p in mine], (0.4 if net in GND else 1.0)
        if net in GND or len(others) > 6: return [], 0
        return [(mm(p.GetPosition().x), mm(p.GetPosition().y)) for _, p in others], 1.0
    def remove(ref):
        cb = courtyard(fps[ref]).bounds
        occ[:] -= raster([rect(*cb)], SPACE); occ0[:] -= raster([rect(*cb)], 0)
    def add(ref):
        cb = courtyard(fps[ref]).bounds
        occ[:] += raster([rect(*cb)], SPACE); occ0[:] += raster([rect(*cb)], 0)
    def place(ref, first):
        if not first: remove(ref)
        for level in (occ, occ0):
            best = search(ref, level)
            if best: break
        if best is None:
            failed.append(ref); add(ref); return
        _, x, y, a = best
        pos[ref][:3] = [round(x, 3), round(y, 3), a]; put(ref, x, y, a); add(ref)
    def search(ref, level):
        o = level + dmask[dom(ref)]
        S = np.zeros((NY+1, NX+1), np.int32); S[1:, 1:] = (o > 0).astype(np.int32).cumsum(0).cumsum(1)
        rules = close.get(ref, [])
        anchors = []
        for net in {n for n, _, _ in G[ref][0][1] if n}:
            pts, w = partners(ref, net)
            anchors += pts
        if rules: centre = padxy(rules[0]['target'], rules[0]['pad'])
        elif anchors: centre = (sum(p[0] for p in anchors)/len(anchors), sum(p[1] for p in anchors)/len(anchors))
        else: centre = tuple(pos[ref][:2])
        best = None
        for R in (6, 12, 24, 60):
            g = np.arange(-R, R+1e-9, 0.25)
            CX, CY = np.meshgrid(centre[0]+g, centre[1]+g); CX = CX.ravel(); CY = CY.ravel()
            for a in (0, 90, 180, 270):
                cb, pads = G[ref][a]
                j0 = np.floor((CX+cb[0])/RES).astype(int); j1 = np.ceil((CX+cb[2])/RES).astype(int)
                i0 = np.floor((CY+cb[1])/RES).astype(int); i1 = np.ceil((CY+cb[3])/RES).astype(int)
                ok = (j0 >= 2) & (i0 >= 2) & (j1 <= NX-2) & (i1 <= NY-2)
                j0c, j1c, i0c, i1c = [np.clip(v, 0, n) for v, n in ((j0, NX), (j1, NX), (i0, NY), (i1, NY))]
                s = S[i1c, j1c]-S[i0c, j1c]-S[i1c, j0c]+S[i0c, j0c]
                ok &= s == 0
                for rule in rules:
                    tx, ty = padxy(rule['target'], rule['pad'])
                    ok &= np.hypot(CX-tx, CY-ty) <= rule['max_mm']-0.15
                if not ok.any(): continue
                cost = (0.3 if SRCPOS[ref][0] > 88 else 0.02)*np.hypot(CX-SRCPOS[ref][0], CY-SRCPOS[ref][1])
                for net, dx, dy in pads:
                    if not net: continue
                    pts, w = partners(ref, net)
                    if not pts or not w: continue
                    P = np.array(pts)
                    d = np.hypot((CX+dx)[:, None]-P[None, :, 0], (CY+dy)[:, None]-P[None, :, 1]).min(1)
                    cost = cost + w*d
                cost = np.where(ok, cost, np.inf); k = int(np.argmin(cost))
                if best is None or cost[k] < best[0]: best = (float(cost[k]), float(CX[k]), float(CY[k]), a)
            if best: break
        return best
    order = sorted(movable, key=lambda r: (r not in first, 0 if r in close else 1, min((c['max_mm'] for c in close.get(r, [])), default=99), r))
    for r in order: place(r, True)
    for r in order: place(r, False)
    print('try', tries, 'not placed:', sorted(set(failed)), flush=True)
    return sorted(set(failed)), pos, len(movable)


def write(pos, n):
    with open(OUT/'positions.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['ref', 'x', 'y', 'rotation', 'side'])
        for r, (x, y, a, s) in pos.items(): w.writerow([r, x, y, int(a) if float(a).is_integer() else a, s])
    print('wrote', OUT/'positions.csv', len(pos), 'parts;', n, 'passives placed')


if __name__ == '__main__':
    first, best = (), None
    for t in range(6):
        failed, pos, n = main(first, t)
        if best is None or len(failed) < len(best[0]): best = (failed, pos, n)
        if not failed: break
        first = tuple(dict.fromkeys(list(first)+failed))
    print('not placed:', best[0]); write(best[1], best[2])
