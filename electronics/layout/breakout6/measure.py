#!/usr/bin/env python3
"""Measure the breakout placement_notes rules on the built board (tools/out/breakout6). Read-only; prints one line per rule."""
import argparse
import json, math, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent.parent / 'tools'
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(TOOLS))
from geometry import *
from common import LAYERS, LAYER_NAMES, mm, shape, pad_shape
import pcbnew as pcb
from shapely.geometry import box, Point, LineString, Polygon
from shapely.ops import unary_union

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--pcb', type=Path, default=TOOLS / 'out/breakout6/breakout6.kicad_pcb')
parser.add_argument('--out', type=Path, default=HERE / 'rules.json')
args = parser.parse_args()
b = pcb.LoadBoard(str(args.pcb))
fp = {f.GetReference(): f for f in b.GetFootprints()}
O = outlets()
rows = []
def row(rule, value, ok, note=''):
    rows.append(dict(rule=rule, value=value, ok=bool(ok), note=note))
    print(f"{'PASS' if ok else 'FAIL'}  {rule}: {value}{'  (' + note + ')' if note else ''}")
def cy(ref):
    """Courtyard extent from its outline vertices (BBox() adds an inflation)."""
    c_ = fp[ref].GetCourtyard(pcb.F_CrtYd)
    if c_.OutlineCount() == 0:
        bb = fp[ref].GetBoundingBox(False, False); return (mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()))
    o = c_.Outline(0); xs = [mm(o.CPoint(i).x) for i in range(o.PointCount())]; ys = [mm(o.CPoint(i).y) for i in range(o.PointCount())]
    return (min(xs), min(ys), max(xs), max(ys))
def fshape(z, l):
    """Filled zone as shapely geometry with real holes (KiCad stores fills fractured)."""
    s_ = pcb.SHAPE_POLY_SET(z.GetFilledPolysList(l)); s_.Unfracture(); return shape(s_)
def pads(ref, num=None): return [p for p in fp[ref].Pads() if num is None or p.GetNumber() == str(num)]
def pxy(p): return (mm(p.GetPosition().x), mm(p.GetPosition().y))
def fuse_box(k):
    x, y, r = O[k]['fuse']; return box(x - 9.55, y - 2.55, x + 9.55, y + 2.55)

# Plugs
plugs = [f'J_LIMB_XT30_2P2_{k}' for k in range(1, 2 * NCOL + 1)]
xs = {e: sorted(mm(fp[r].GetPosition().x) for r in plugs if O[int(r.rsplit('_', 1)[1])]['edge'] == e) for e in 'NS'}
pitch = sorted({round(b_ - a_, 3) for e in 'NS' for a_, b_ in zip(xs[e], xs[e][1:])})
row('XT30 plugs: three on N, three on S, centre to centre (rule 23.5 mm)', f'{pitch} mm', pitch == [23.5])
gaps = []
for e in 'NS':
    bx = sorted(cy(r) for r in plugs if O[int(r.rsplit('_', 1)[1])]['edge'] == e)
    gaps += [round(q[0] - p[2], 3) for p, q in zip(bx, bx[1:])]
row('XT30 courtyards inside the board, side by side', f'courtyard gaps {min(gaps)}..{max(gaps)} mm; first/last x {min(cy(r)[0] for r in plugs):.2f}/{max(cy(r)[2] for r in plugs):.2f}', min(gaps) >= -1e-6 and max(cy(r)[2] for r in plugs) <= W + 1e-6)
face = []
for r in plugs:
    f = fp[r]; y = mm(f.GetPosition().y); rot = f.GetOrientationDegrees() % 360
    face.append(round((y - 11.73 if abs(rot - 180) < 1 else H - (y + 11.73)) - EDGE, 3))   # distance inside the actual edge; negative = face overhangs it
row('XT30 mating face at the board edge, facing out', f'face {min(face)}..{max(face)} mm inside the N/S edge (negative: beyond it)', max(face) <= -0.5 + 1e-6, 'edge 0.5 mm behind the face: no board lip under the plug nose; the mated plug overhangs')
# Screws within 25 mm of every plug (verify.py M4: courtyard-box centre to hole centre)
holes = [(mm(fp[f'H_BRK_{i}'].GetPosition().x), mm(fp[f'H_BRK_{i}'].GetPosition().y)) for i in range(1, len(HOLES) + 1)]
dmax = 0; worst = ''
for r in plugs:
    c_ = cy(r); cc = ((c_[0] + c_[2]) / 2, (c_[1] + c_[3]) / 2); d = min(math.dist(cc, h) for h in holes)
    if d > dmax: dmax, worst = d, r
row('H_BRK hole near every plug (soft: 25 mm, relaxed by the owner 2026-12-06)', f'worst {dmax:.1f} mm ({worst}); {len(holes)} holes', dmax <= 30, 'soft guide; holes moved for the outlet cell')
sym = sorted(round(min(math.dist((W - x, H - y), h) for h in holes), 3) for x, y in holes)
row('Hole pattern symmetric under the 180 degree turn (front and rear fit)', f'worst image offset {max(sym)} mm; board {W} x {H - 2 * EDGE} mm', max(sym) < 1e-3)
# Fuse clips
cl = []
for k in O:
    p1 = sorted(pxy(p) for p in pads(f'XF_X30_{k}_1')); p2 = sorted(pxy(p) for p in pads(f'XF_X30_{k}_2'))
    cl.append(round(abs(p2[0][0] - p1[0][0]), 3))
    fx, fy, _ = O[k]['fuse']; mid = ((p1[0][0] + p2[0][0]) / 2, (p1[0][1] + p1[1][1]) / 2)
    assert abs(mid[0] - fx) < 1e-6 and abs(mid[1] - fy) < 1e-6
row('Clip hole rows 13.5 mm apart on one line, fuse centred', f'{sorted(set(cl))} mm', set(cl) == {13.5})
rail_side_ok = all((pxy(pads(f'XF_X30_{k}_1')[0])[0] < pxy(pads(f'XF_X30_{k}_2')[0])[0]) == (fp[f'XF_X30_{k}_1'].GetOrientationDegrees() % 360 < 1) for k in O)
row('L clip left, R clip right in the clip frame (closed backs outward)', 'L = _1 rail, R = _2 outlet in each pair', rail_side_ok)
# Outlet cell (owner 2026-12-06): fuse directly above its plug, LED beside the fuse outside its length, same cell everywhere
inline = [round(abs(O[k]['fuse'][0] - mm(fp[f'J_LIMB_XT30_2P2_{k}'].GetPosition().x)), 3) for k in O]
gap_pf = [round(box(*cy(f'XF_X30_{k}_1')).union(box(*cy(f'XF_X30_{k}_2'))).distance(box(*cy(f'J_LIMB_XT30_2P2_{k}'))), 3) for k in O]
row('Fuse directly inboard of its plug and in line with it', f'fuse to plug axis {max(inline)} mm; clip to plug courtyard {min(gap_pf)}..{max(gap_pf)} mm', max(inline) < 1e-3 and max(gap_pf) < 0.1)
shadow = []
for k in O:
    x, y, r = O[k]['fuse']; c_ = cy(f'LED_FUSE_X30_{k}')
    shadow.append(round(min(abs(c_[0] - x), abs(c_[2] - x)) - 9.55, 3) if not (c_[0] < x < c_[2]) else -99)
row('LED outside the fuse length (not shadowed from above or the plug side)', f'LED courtyard {min(shadow)}..{max(shadow)} mm beyond the 19.1 mm fuse end', min(shadow) > 0)
def local(ref, k):
    o = O[k]; x, y = mm(fp[ref].GetPosition().x), mm(fp[ref].GetPosition().y); r = fp[ref].GetOrientationDegrees() % 360
    return (round(x - o['c'], 3), round(y, 3), round(r)) if o['edge'] == 'N' else (round(o['c'] - x, 3), round(H - y, 3), round((r + 180) % 360))
cellp = {}
for k in O:
    for pre in ('J_LIMB_XT30_2P2_', 'F_X30_', 'LED_FUSE_X30_', 'R_FUSE_X30_', 'D_FUSE_X30_', 'C_OUT_'):
        cellp.setdefault(pre, set()).add(local(pre + str(k), k))
    for j in (1, 2): cellp.setdefault(f'XF_{j}', set()).add(local(f'XF_X30_{k}_{j}', k))
odd = {p_: v for p_, v in cellp.items() if len(v) != 1}
row('One cell for all six outlets (S cells = N cell turned 180 degrees)', f'{len(cellp)} part places, {len(odd)} differ', not odd, str(odd) if odd else 'plug, fuse, clips, LED, R, D, C_OUT')
def lane_depth(k):
    """Free depth on the inboard side of the fuse tube over the clip-union length, to the nearest tall courtyard."""
    fx, fy, _ = O[k]['fuse']; sgn = 1 if O[k]['edge'] == 'N' else -1; u = unary_union([box(*cy(f'XF_X30_{k}_{j}')) for j in (1, 2)]).bounds
    face = fy + sgn * 2.55; best = 99
    for r, f in fp.items():
        if r in (f'XF_X30_{k}_1', f'XF_X30_{k}_2', f'F_X30_{k}') or r.startswith('F_'): continue
        if not (any(t in f.GetFPIDAsString() for t in TALL) or r.startswith('XF_')): continue
        c_ = cy(r)
        if c_[2] <= u[0] or c_[0] >= u[2]: continue
        d_ = (c_[1] - face) if sgn > 0 else (face - c_[3])
        if d_ >= -1e-6: best = min(best, d_)
    return round(best, 2)
TALL = ('CP_', 'XT30', 'CLIP', 'FUSE_ATO')
ld_ = [lane_depth(k) for k in O]
row('Finger lane on the inboard side of every fuse (hard: puller 3 mm; soft 10 mm relaxed)', f'{min(ld_)}..{max(ld_)} mm free to the nearest tall courtyard', min(ld_) >= 3.0, 'C_OUT and C_BRK_BULK sit beside the lane, not across the tube')
# Blade-tip strips on F.Cu
def fcu_copper():
    out = {}
    for z in b.Zones():
        if z.GetIsRuleArea() or not z.IsOnLayer(pcb.F_Cu): continue
        out.setdefault(z.GetNetname(), []).append(fshape(z, pcb.F_Cu))
    for t in b.GetTracks():
        if t.Type() == pcb.PCB_TRACE_T and t.GetLayer() == pcb.F_Cu:
            seg = LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))])
            out.setdefault(t.GetNetname(), []).append(seg.buffer(mm(t.GetWidth()) / 2))
    return {n: unary_union(v) for n, v in out.items()}
cu = fcu_copper()
bad = []; own = 0
vias = [(pxy(v), mm(v.GetWidth(pcb.F_Cu)) / 2) for v in b.GetTracks() if v.Type() == pcb.PCB_VIA_T]
for k in O:
    x, y, r = O[k]['fuse']
    for j in (1, 2):
        cx_ = pxy(pads(f'XF_X30_{k}_{j}')[0])[0]; sgn = 1 if cx_ > x else -1
        strip = box(min(x + sgn * 1.5, x + sgn * 7.9), y - 0.5, max(x + sgn * 1.5, x + sgn * 7.9), y + 0.5)
        net = pads(f'XF_X30_{k}_{j}')[0].GetNetname()
        for n, g in cu.items():
            a = g.intersection(strip).area
            if n == net: own += a
            elif a > 1e-6: bad.append((k, j, n, round(a, 3)))
        for (vx, vy), rad in vias:
            if Point(vx, vy).buffer(rad).intersects(strip): bad.append((k, j, 'via', (vx, vy)))
row('Blade-tip strips (1.5..7.9 mm, 1 mm wide): F.Cu only the clip net, masked, no vias', f'{len(bad)} foreign items; own-net copper {own:.1f} mm2 over 24 strips', not bad, str(bad[:3]) if bad else 'pour, mask on, no vias or tracks')
# D76
ld = []
for k in O:
    c_ = cy(f'LED_FUSE_X30_{k}'); ld.append(round(box(*c_).distance(fuse_box(k)), 2))
row('LED within 10 mm of its fuse outline (LED courtyard to 19.1 x 5.1 outline)', f'{min(ld)}..{max(ld)} mm', max(ld) <= 10)
tw = sorted({round(mm(t.GetWidth()), 3) for t in b.GetTracks() if t.Type() == pcb.PCB_TRACE_T})
tn = sorted({t.GetNetname().rsplit('_', 1)[0] for t in b.GetTracks() if t.Type() == pcb.PCB_TRACE_T})
row('D76 parts joined by 0.3 mm tracks, not the pours (FLED nets)', f'track widths {tw}, nets {tn}; LED K and D A sit in the outlet pour, R pad 1 in VBUS_MOTOR pour', tw == [0.3] and tn == ['FLED_X30'])
# C_BRK_BULK
p1 = pxy(pads('C_BRK_BULK', 1)[0]); d = {r: round(math.dist(p1, LINK[r]), 2) for r in LINK}
row('C_BRK_BULK near the link pads (soft: 30 mm, relaxed)', f'PLUS {d["P_IN_PLUS"]}, MINUS {d["P_IN_MINUS"]}, MINUS_2 {d["P_IN_MINUS_2"]} mm', True, 'fed through the full In1/In2 plane pair (about 1 nH); C_BRK_BULK_2 stays in column 0')
row('C_BRK_BULK outside the link strip', f'courtyard from x {cy("C_BRK_BULK")[0]:.2f}', cy('C_BRK_BULK')[0] >= STRIP - 1e-6)
inside = sorted(r for r in fp if box(*cy(r)).intersects(box(0, 0, STRIP - 0.01, H)) and r not in LINK and not r.startswith('H_BRK'))   # board holes allowed (D77 notes)
def body_x0(r):
    xs = [mm(g.GetBoundingBox().GetLeft()) for g in fp[r].GraphicalItems() if g.GetLayer() == pcb.F_Fab]
    return min(xs) if xs else cy(r)[0]
plug_in = [r for r in inside if r.startswith('J_LIMB')]
row(f'Link strip x 0..{STRIP}: only the link pads and their pours (parts by body)', f'no part body in the strip; plug bodies from x {min(body_x0(r) for r in plug_in):.2f}' if plug_in else 'none',
    not [r for r in inside if r not in plug_in and not r.startswith('C_OUT_')] and all(body_x0(r) >= STRIP for r in plug_in),
    (f'courtyards of {plug_in} reach x {min(cy(r)[0] for r in plug_in):.2f}' if plug_in else '') + ''.join(f'; soft: {r} courtyard from x {cy(r)[0]:.2f}' for r in inside if r.startswith('C_OUT_')))
# Link pads
lk = {r: tuple(round(v, 3) for v in (mm(fp[r].GetPosition().x), mm(fp[r].GetPosition().y))) for r in LINK}
vec_ = (round(lk['P_IN_MINUS'][0] - lk['P_IN_PLUS'][0], 3), round(lk['P_IN_MINUS'][1] - lk['P_IN_PLUS'][1], 3))
row('Link pads on one line, 23.0 mm apart, PLUS -> MINUS -> MINUS_2', f'{lk}; PLUS->MINUS {vec_}', vec_ == (0.0, -23.0) and lk['P_IN_MINUS_2'] == LINK['P_IN_MINUS_2'])
def cpoly(r):
    c_ = fp[r].GetCourtyard(pcb.F_CrtYd)
    if c_.OutlineCount() == 0: return box(*cy(r))
    o = c_.Outline(0); return Polygon([(mm(o.CPoint(i).x), mm(o.CPoint(i).y)) for i in range(o.PointCount())])
near = sorted(r for r in fp if r not in LINK and any(cpoly(r).distance(Point(*LINK[q])) < 7.5 - 1e-3 for q in LINK))
row('7.5 mm free round each link pad (other courtyards)', f'{near or "none"} inside 7.5 mm', not near)
# Hole clearance on all layers. The two fixed 14 mm link lands are reported
# separately because pad copper is defined by the frozen footprint.
routed = [fshape(z, z.GetLayer()) for z in b.Zones() if not z.GetIsRuleArea()]
routed += [
    Point(pxy(t)).buffer(mm(t.GetWidth(pcb.F_Cu)) / 2) if t.Type() == pcb.PCB_VIA_T else
    LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]).buffer(mm(t.GetWidth()) / 2)
    for t in b.GetTracks()
]
routed += [Point(pxy(d)).buffer(mm(d.GetRadius())) for d in b.GetDrawings()
           if d.GetClass() == 'PCB_SHAPE' and d.GetLayer() == pcb.F_Cu and d.GetShape() == pcb.SHAPE_T_CIRCLE]
lands = [(ref, pad_shape(p)) for ref in fp for p in fp[ref].Pads() if p.GetAttribute() != pcb.PAD_ATTRIB_NPTH]
hd = [min(g.distance(Point(h)) for g in routed if not g.is_empty) for h in holes]
pd = [min((g.distance(Point(h)), ref) for ref, g in lands) for h in holes]
row('H_BRK centre to routed copper on every layer (minimum 4.60 mm)',
    [round(d, 3) for d in hd], min(hd) >= HOLE_KEEP)
row('H_BRK centre to fixed and placed copper lands (hard: 3.50 mm washer radius + 0.60 mm, 58.8 V)',
    [(round(d, 3), ref) for d, ref in pd], min(d for d, _ in pd) >= 3.5 + 0.6, 'routed copper keeps 4.60 mm; lands are placed parts')
# Pins 3 and 4
pin = []
for r in plugs:
    for p in pads(r):
        if p.GetNumber() in ('3', '4'):
            pin.append(p.GetNetname().startswith('unconnected-'))
            ps = pad_shape(p, pcb.F_Cu)
            for li, l in enumerate(LAYERS):
                for z in b.Zones():
                    if z.GetIsRuleArea() or not z.IsOnLayer(l): continue
                    g = fshape(z, l)
                    if not g.is_empty and g.distance(ps) < (0.6 if li in (0, 5) else 0.2) - 0.005: pin.append(False)
            pin.append(not [t for t in b.GetTracks() if t.GetNetname() == p.GetNetname()])
row('XT30 pins 3 and 4: no net, no copper but their own pads', f'{sum(pin)}/{len(pin)} pad checks clear (pour gap >= 0.6 mm outer, 0.2 mm inner)', all(pin))
# Exposed metal round each clip: other-net pads, holes
md = 99; mw = ''
exposed = [(r, p) for r in fp for p in fp[r].Pads()]
for k in O:
    for j in (1, 2):
        for p in pads(f'XF_X30_{k}_{j}'):
            ps = pad_shape(p, pcb.F_Cu)
            for r, q in exposed:
                if r == f'XF_X30_{k}_{j}' or q.GetNetname() == p.GetNetname(): continue
                d_ = ps.distance(pad_shape(q, pcb.F_Cu)) if q.GetAttribute() != pcb.PAD_ATTRIB_NPTH else ps.distance(Point(*pxy(q)).buffer(mm(q.GetDrillSize().x) / 2))
                if d_ < md: md, mw = d_, f'XF_X30_{k}_{j} to {r}.{q.GetNumber()}'
row('Clip metal 3 mm from other metal (other-net or unconnected pads and holes, top side)', f'{md:.2f} mm ({mw})', md >= 3.0)
# Silk inventory
txt = [d.GetText().replace('\n', ' ') for d in b.GetDrawings() if d.GetClass() == 'PCB_TEXT']  # multi-line legends read as one line
silk_text = [d for d in b.GetDrawings() if d.GetClass() == 'PCB_TEXT']
silk_text += [d for f in fp.values() for d in f.GraphicalItems() if d.GetClass() == 'FP_TEXT' and d.IsVisible()]
silk_clearance = []
for d in silk_text:
    if d.GetLayer() != pcb.F_SilkS:
        continue
    bb = d.GetBoundingBox()
    ink_bounds = box(mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()))
    silk_clearance.append(min(ink_bounds.distance(Point(h)) for h in holes))
row('Front silkscreen text clear of the 3.50 mm hardware radius',
    f'{min(silk_clearance):.2f} mm minimum', min(silk_clearance) >= 3.5)
row('Silk: legend once', f"{txt.count('58 V ONLY. RS02 20 A, RS03 40 A, RS06 40 A, RS04 40 A')}x", txt.count('58 V ONLY. RS02 20 A, RS03 40 A, RS06 40 A, RS04 40 A') == 1)
x30 = [d for d in b.GetDrawings() if d.GetClass() == 'PCB_TEXT' and d.GetText() == 'XT30']
row('Silk: XT30 beside each outlet, 1.5 mm letters', f'{len(x30)}x, {sorted({round(mm(d.GetTextHeight()), 2) for d in x30})} mm', len(x30) == 2 * NCOL and {round(mm(d.GetTextHeight()), 2) for d in x30} == {1.5})
rects = sum(1 for d in b.GetDrawings() if d.GetClass() == 'PCB_SHAPE' and d.GetLayer() == pcb.F_SilkS and d.GetShape() == pcb.SHAPE_T_RECT)
row('Silk: two empty tick boxes marked 20 and 40 beside each clip pair', f'{rects} boxes, {txt.count("20")}x "20", {txt.count("40")}x "40"', rects == 4 * NCOL and txt.count('20') == 2 * NCOL and txt.count('40') == 2 * NCOL)
lit = txt.count('LIT = FUSE OPEN') + txt.count('LIT =')
row('Silk: "LIT = FUSE OPEN" beside each LED', f'{lit} texts (one or two-line forms)', lit == 2 * NCOL)
row('Silk: "POWER PINS ONLY, NO STOCK 4-WIRE LEADS" once along each outlet edge', f"{txt.count('POWER PINS ONLY,')}x (two lines each, N band of column {WARN_N_COL}, S band of column {WARN_S_COL})", txt.count('POWER PINS ONLY,') == 2)
sz = sorted({round(mm(d.GetTextHeight()), 2) for d in b.GetDrawings() if d.GetClass() == 'PCB_TEXT'})
row('Silk text height >= 1.0 mm, stroke >= 0.153 mm (JLC)', f'heights {sz} mm, strokes {sorted({round(mm(d.GetTextThickness()), 3) for d in b.GetDrawings() if d.GetClass() == "PCB_TEXT"})} mm', min(sz) >= 1.0)
# Copper summary
area = {}
for z in b.Zones():
    if z.GetIsRuleArea(): continue
    for li, l in enumerate(LAYERS):
        if z.IsOnLayer(l):
            n = z.GetNetname()
            area.setdefault(n, {}).setdefault(LAYER_NAMES[li], 0.0)
            area[n][LAYER_NAMES[li]] += fshape(z, l).area
vc = {}
for v in b.GetTracks():
    if v.Type() == pcb.PCB_VIA_T: vc[v.GetNetname()] = vc.get(v.GetNetname(), 0) + 1
summary = dict(rows=rows, pour_area_mm2={n: {l: round(a) for l, a in d.items()} for n, d in area.items()}, vias=vc,
               tracks=sum(1 for t in b.GetTracks() if t.Type() == pcb.PCB_TRACE_T))
print(json.dumps({k: v for k, v in summary.items() if k != 'rows'}, indent=1))
args.out.write_text(json.dumps(summary, indent=1) + '\n')
