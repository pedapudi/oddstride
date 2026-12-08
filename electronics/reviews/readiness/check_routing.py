#!/usr/bin/env python3
"""Routing audit of what DRC cannot know: routed .kicad_pcb x nets-<board>.csv -> ROUTING-AUDIT-<board>.csv.

DRC (0/0/0) and PCB-net = netlist.csv are established; this checks, per net or region:
  current    track-only nets: narrowest track (width x layer copper) against i_cont_a by the
             IPC-2152 basic-chart fit in tools/post.py (ipc2152_rise; isolated conductor:
             conservative), and vias against tools/post.py's per-via figures (0.3 mm 2 A,
             0.4 mm 3 A). Pour-carried nets cite the post.py result for this exact board hash
             (its narrowest-cut IPC figure is a screen; vias over their limit give REVIEW); with
             no post.py result for the current copper the net is REVIEW (not solved here).
  clearance  net pairs whose fault difference reaches 31 V (ranges from nets-<board>.csv; a gate,
             driver or bootstrap net and its own source/switch node are taken as 20 V apart):
             closest copper per layer against IPC-2221B Table 6-1: B1 inner, B4 masked outer
             copper, A6 exposed terminations. Pad pairs inside one footprint are the part's own
             pitch and are skipped. FAIL only below the coated value at the normal difference;
             A6-only shortfalls and fault-only shortfalls are REVIEW (long-term guideline; a
             conformal coat meets A7). Table transcribed second-hand: medium confidence.
  coupling   sensitive_analog and kelvin_sense tracks: length within 0.5 mm of switch_node or
             gate_drive copper on the same layer, or over it on an adjacent layer. REVIEW > 2 mm.
  reference  diff_pair tracks: length with no ground or power pour on an adjacent layer
             (post.py pair_check's method), REVIEW > 2 mm; reported as INFO for DC sense nets.
  kelvin     kelvin_sense nets: carry no pour, and reach a separate sense pad of a 4-terminal
             shunt directly or through one series filter resistor.
  loops      named hot loops (pdn2 buck, pdn brake commutation) through post.py loop_check.
  gate       gate_drive nets: copper length and vias, reported.
  pairs      diff_pair nets paired by name: post.py pair_check (lengths, skew, coupling).
  pads       exposed and power pads on pours: zone connection (solid/thermal) and vias in the pad.
Results: PASS, FAIL, REVIEW (a person judges), INFO. Run with the KiCad venv from W/electronics:
  tools/.venv/bin/python reviews/readiness/check_routing.py <board> [render]
'render' also writes PNG crops of the power stages to reviews/readiness/renders/.
"""
import csv, fnmatch, json, math, re, sys, hashlib
from pathlib import Path
HERE = Path(__file__).resolve().parent; E = HERE.parents[1]
sys.path.insert(0, str(E/'tools'))
import numpy as np, shapely
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union
import post
from post import Board, ipc2152_rise, loop_check, pair_check, LAYERS, LAYER_NAMES, mm

board = sys.argv[1]
pcbf = E/'tools'/'out'/board/f'{board}.kicad_pcb'
sha = hashlib.sha256(pcbf.read_bytes()).hexdigest()
nets = {r['net']: r for r in csv.DictReader(open(HERE/f'nets-{board}.csv'))}
def f(x):
    try: return float(str(x).split('@')[0])
    except ValueError: return None
def vr(n):
    r = nets.get(n, {}); lo, hi = f(r.get('normal_min_v')), f(r.get('normal_max_v'))
    flo, fhi = f(r.get('fault_min_v')), f(r.get('fault_max_v'))
    if lo is None or hi is None: return None
    return lo, hi, lo if flo is None else flo, hi if fhi is None else fhi
cls = lambda n: nets.get(n, {}).get('class', '')

B = Board(pcbf, 0.5)
act = sorted(B.active)
def adj(li):
    i = act.index(li); return [act[j] for j in (i - 1, i + 1) if 0 <= j < len(act)]
out = []
def row(check, net, where, value, limit, result, basis):
    out.append(dict(check=check, net=net, where=where, value=value, limit=limit, result=result, basis=basis))

# geometry per (net, layer): masked copper (tracks, zones, via rings) and bare pads by footprint
G = {}
for li in act:
    for n, g, lab, kind in B.items[li]:
        if not n: continue
        d = G.setdefault((n, li), dict(cu=[], pads={}))
        if kind == 'pad': d['pads'].setdefault(lab.split('.')[0], []).append(g)
        else: d['cu'].append(g)
U = {}
def geo(n, li, part):
    k = (n, li, part)
    if k not in U:
        d = G.get((n, li))
        if not d: U[k] = None
        elif part == 'cu': U[k] = unary_union(d['cu']) if d['cu'] else None
        elif part == 'pads': U[k] = unary_union([g for gs in d['pads'].values() for g in gs]) if d['pads'] else None
        else: U[k] = unary_union(d['cu'] + [g for gs in d['pads'].values() for g in gs])
    return U[k]
tracks = {}
for t in B.b.GetTracks():
    if t.Type() == post.pcb.PCB_VIA_T: continue
    a, b = t.GetStart(), t.GetEnd()
    tracks.setdefault(t.GetNetname(), []).append((LAYERS.index(t.GetLayer()), LineString([(mm(a.x), mm(a.y)), (mm(b.x), mm(b.y))]), mm(t.GetWidth())))
vias = {}
for v in B.barrels:
    if v['kind'] == 'via': vias.setdefault(v['net'], []).append(v['drill_mm'])
zoned = {z.GetNetname() for z in B.b.Zones() if not z.GetIsRuleArea()}

# ---- current
cited = {}
for p in sorted((E/'layout'/board).rglob('*post*.json')):
    try: d = json.loads(p.read_text())
    except Exception: continue
    if isinstance(d, dict) and d.get('board_sha256') == sha:
        for x in d.get('dc', []):
            cited.setdefault(x['net'], []).append((p.relative_to(E), x))
VIA_A = {0.3: 2.0, 0.4: 3.0}
for n, r in sorted(nets.items()):
    I = f(r.get('i_cont_a'))
    if not I or I < 0.5 or cls(n) in ('digital', 'diff_pair', 'sensitive_analog', 'kelvin_sense'): continue
    if n in cited:
        paths = [(p, x, q) for p, x in cited[n] for q in x.get('paths', [])]
        rises = [q.get('narrowest', {}).get('ipc2152_fit_rise_c') for _, _, q in paths]
        over = sorted({(v['label'], v['amps'], v['limit_a']) for _, x, _ in paths for v in (x.get('vias') or {}).get('top', []) if v['amps'] > v['limit_a']})
        amps = [q.get('amps') for _, _, q in paths]
        row('current', n, f'pour; post.py paths at {amps} A', f'narrowest-cut IPC-2152 screen {rises} K; vias over their limit: {over or "none"}',
            f'{I} A', 'REVIEW' if over else 'INFO',
            f'cited {paths[0][0]} (post.py on this board hash); its narrowest-cut IPC figure is a screen, its grid thermal model is the board estimate')
    ts = tracks.get(n, [])
    if ts and n not in zoned and n not in cited:
        li, s, w = min(ts, key=lambda x: x[2]*B.st['t_mm'][x[0]])
        a = w*B.st['t_mm'][li]/0.0254**2
        rise = ipc2152_rise(I, a)
        c = s.centroid
        row('current', n, f'narrowest track {w:.3f} mm on {LAYER_NAMES[li]} at ({c.x:.1f},{c.y:.1f})',
            f'{rise:.1f} K at {I} A', '20 K', 'PASS' if rise <= 20 else ('INFO' if n in zoned else 'REVIEW'),
            'IPC-2152 basic-chart fit (post.ipc2152_rise), whole net current through the narrowest segment (upper bound: a branch may carry less)'
            + ('; net also has pours' if n in zoned else ''))
    if n in vias and not n in zoned:
        cap = sum(VIA_A.get(round(d, 1), 2.0 if d < .35 else 3.0) for d in vias[n])
        row('vias', n, f'{len(vias[n])} vias, drills {sorted(set(round(d, 2) for d in vias[n]))}', f'{cap:.1f} A total',
            f'{I} A', 'PASS' if cap >= I else 'REVIEW', 'post.py via_limits_a (0.3 mm 2 A, 0.4 mm 3 A); all vias assumed in parallel at one layer change')
    if n in zoned and n not in cited:
        older = sorted(str(p.relative_to(E)) for p in (E/'layout'/board).rglob('*post*.json') if 'superseded' not in str(p))
        row('current', n, 'pour', 'no post.py result for this board hash', f'{I} A', 'REVIEW',
            'pour-carried net; post.py results exist only for earlier copper: ' + ', '.join(older[:4]))
    if not ts and n not in zoned and n not in cited:
        row('current', n, 'no tracks, no pour', '', f'{I} A', 'REVIEW', 'pad-to-pad only?')

# ---- clearance
def ipc(dv):
    # IPC-2221B Table 6-1: B1 internal, A6 external component lead/termination uncoated (sea level-3050 m),
    # B4 external with permanent polymer coating (solder mask taken as B4). Transcribed via pcb-toolkit's
    # IPC-2221C table (its A7 = 2221B A6); medium confidence, check against the standard.
    for lim, b1, a6, b4 in ((15, .05, .13, .05), (30, .05, .25, .05), (50, .1, .4, .13), (100, .1, .5, .13),
                            (150, .2, .8, .4), (300, .2, .8, .4), (500, .25, 1.5, .8)):
        if dv <= lim: return b1, a6, b4
    return .5, 3.0, 1.6
# nets that ride on another net (gate, bootstrap and driver outputs on their source or switch node):
# their mutual difference is the drive voltage, bounded by the drivers' supplies (20 V used)
import collections
NL = collections.defaultdict(dict)
src_dir = {'pdn': 'pdn', 'pdn2': 'pdn2', 'logic': 'logic', 'breakout6': 'pdn/breakout6'}[board]
for r_ in csv.DictReader(open(E/src_dir/'netlist.csv')):
    if r_['pad']: NL[r_['ref']][r_['pin_name'].upper()] = r_['net']
DRV = ('G', 'GATE', 'HO', 'HG', 'LO', 'PU', 'PD', 'BST', 'HB', 'BOOT', 'CB')
REFP = ('S', 'SRC', 'SW', 'HS', 'PH', 'LX', 'SOURCE')
riders = set()
for ref, pins in NL.items():
    d_ = [n for k, n in pins.items() if k in DRV and n]; r_ = [n for k, n in pins.items() if k in REFP and n]
    for a_ in d_:
        for b_ in r_ + d_:
            if a_ != b_: riders.add(frozenset((a_, b_)))
changed = True
while changed:   # a gate net reached through a series resistor rides on the same source
    changed = False
    for ref, pins in NL.items():
        if ref.startswith('R') and len(pins) == 2:
            x_, y_ = list(pins.values())
            for pr_ in list(riders):
                for a_ in pr_:
                    if x_ == a_ and y_ and y_ not in pr_ and cls(y_) == 'gate_drive':
                        other = next(iter(pr_ - {a_}), a_); new_ = frozenset((y_, other))
                        if new_ not in riders and len(new_) == 2: riders.add(new_); changed = True
hv = [n for n in nets if vr(n) and (vr(n)[3] >= 31 or vr(n)[2] <= -31)]
for a in sorted(hv):
    for b in sorted(nets):
        if b == a or (b in hv and b < a) or not vr(b): continue
        ra, rb = vr(a), vr(b)
        dvn = max(ra[1] - rb[0], rb[1] - ra[0]); dvf = max(ra[3] - rb[2], rb[3] - ra[2])
        if frozenset((a, b)) in riders: dvn = dvf = min(dvf, 20.0)
        if dvf < 31: continue
        for li in act:
            if (a, li) not in G or (b, li) not in G: continue
            ga, gb = geo(a, li, 'all'), geo(b, li, 'all')
            if ga.distance(gb) > 1.3: continue
            outer = li in (0, 5)
            dm = geo(a, li, 'cu').distance(geo(b, li, 'cu')) if geo(a, li, 'cu') and geo(b, li, 'cu') else 99
            dp = 99
            for x, y in ((a, b), (b, a)):
                for ref, gs in G[(x, li)]['pads'].items():
                    other = [g for r2, g2 in G[(y, li)]['pads'].items() if r2 != ref for g in g2] + G[(y, li)]['cu']
                    if other: dp = min(dp, unary_union(gs).distance(unary_union(other)))
            b1, b2, b4 = ipc(dvn); f1, f2, f4 = ipc(dvf)
            checks = [('copper', dm, b1 if not outer else b4, f1 if not outer else f4), ('pad', dp, b1 if not outer else b2, f1 if not outer else f2)]
            for kind, d, need, needf in checks:
                if d >= 99: continue
                res = 'FAIL' if d < need else 'REVIEW' if d < needf else 'PASS'
                # An exposed termination below A6 but above the coated value (B4/A7, 0.13 mm to 100 V) is a
                # long-term contamination guideline, not a first-power failure; a conformal coat meets it.
                if kind == 'pad' and res == 'FAIL' and outer and d >= ipc(dvn)[2]: res = 'REVIEW'
                if res != 'PASS' or d < 1.0:
                    pa, pb = shapely.ops.nearest_points(geo(a, li, 'all'), geo(b, li, 'all'))
                    row('clearance', f'{a} / {b}', f'{LAYER_NAMES[li]} {kind} near ({pa.x:.1f},{pa.y:.1f})', f'{d:.3f} mm',
                        f'{need} mm at {dvn:g} V ({needf} at fault {dvf:g} V)', res,
                        'IPC-2221B Table 6-1 ' + ('B1 internal' if not outer else 'A6 uncoated termination (guideline; coated A7/B4 is 0.13 mm to 100 V)' if kind == 'pad' else 'B4 masked external')
                        + ('; rides on its source/switch node, difference taken as 20 V' if frozenset((a, b)) in riders else ''))

# ---- coupling and reference
aggr = [n for n in nets if cls(n) in ('switch_node', 'gate_drive')]
refn = [n for n in nets if cls(n) in ('ground', 'power')]
REF = {li: unary_union([g for n, g, _, k in B.items[li] if k == 'zone' and n in refn] or [Polygon()]) for li in act}
AG = {li: unary_union([geo(n, li, 'all') for n in aggr if geo(n, li, 'all') is not None] or [Polygon()]) for li in act}
for n in sorted(nets):
    c = cls(n)
    if c not in ('sensitive_analog', 'kelvin_sense', 'diff_pair'): continue
    near = 0.0; unref = 0.0; worst = 99.0; total = 0.0
    for li, s, w in tracks.get(n, []):
        ds = np.arange(.05, s.length, .1) if s.length > .1 else np.array([s.length/2]); step = s.length/len(ds)
        P = shapely.points([s.interpolate(d).coords[0] for d in ds]); total += s.length
        if c != 'diff_pair':
            same = shapely.distance(P, AG[li]) - w/2 if not AG[li].is_empty else np.full(len(ds), 99.)
            over = np.zeros(len(ds), bool)
            for a2 in adj(li):
                if not AG[a2].is_empty: over |= shapely.distance(P, AG[a2]) <= w/2
            near += float(((same < .5) | over).sum()*step); worst = min(worst, float(same.min()))
        ok = np.zeros(len(ds), bool)
        for a2 in adj(li):
            if not REF[a2].is_empty: ok |= shapely.contains_xy(REF[a2], shapely.get_x(P), shapely.get_y(P))
        unref += float((~ok).sum()*step)
    if not tracks.get(n): continue
    if c != 'diff_pair':
        row('coupling', n, f'{total:.1f} mm of track; closest aggressor {worst:.2f} mm same layer', f'{near:.1f} mm near/over',
            '2 mm screen', 'REVIEW' if near > 2 else 'PASS', 'switch_node and gate_drive nets from nets file; same layer within 0.5 mm or adjacent-layer overlap')
    row('reference', n, f'{total:.1f} mm of track', f'{unref:.1f} mm without adjacent pour', '2 mm screen (diff pairs)',
        ('REVIEW' if unref > 2 else 'PASS') if c == 'diff_pair' else 'INFO',
        'pours of ground/power class nets on the adjacent copper layer(s); judged only for diff pairs, whose return current follows the plane; '
        'DC sense nets are screened by the coupling check instead')

# ---- kelvin
def shunt_pads(n, depth=1):
    """4-terminal shunt pads reached from net n directly or through `depth` series resistors."""
    hit = []
    for k, ps in B.pads.items():
        ref = k.split('.')[0]
        if not any(p.GetNetname() == n for p in ps) or not ref.startswith('R'): continue
        if len([q for q in B.pads if q.startswith(ref + '.')]) >= 4: hit.append(k)
        elif depth and len(NL.get(ref, {})) == 2:
            for m in NL[ref].values():
                if m != n and m: hit += shunt_pads(m, depth - 1)
    return hit
for n in sorted(x for x in nets if cls(x) == 'kelvin_sense'):
    pads = [k for k, ps in B.pads.items() for p in ps if p.GetNetname() == n]
    shunt = sorted(set(shunt_pads(n)))
    res = 'PASS' if shunt and n not in zoned else 'REVIEW'
    row('kelvin', n, ' '.join(sorted(pads)), f'pour: {"yes" if n in zoned else "no"}; 4-terminal shunt sense pad (direct or via one series R): {" ".join(shunt) or "none"}',
        'separate sense pad, no pour', res, 'footprint pads; a 2-pad shunt cannot separate sense from power')

# ---- loops, gate drive, pairs, pads
LOOPS = {'pdn2': [dict(name=f'buck hot loop via C_BUCK_HF_{i}', pads=[f'C_BUCK_HF_{i}.1', 'Q_BUCK_HS.5', 'Q_BUCK_HS.1', 'Q_BUCK_LS.5',
                       'Q_BUCK_LS.1', 'R_BUCK_CS.1', 'R_BUCK_CS.2', f'C_BUCK_HF_{i}.2'], width_mm=1.0) for i in range(1, 8)],
         'pdn': [dict(name=f'brake chopper loop via C_BRAKE_HF_{i}', pads=[f'C_BRAKE_HF_{i}.1', 'D_BRAKE_FREEWHEEL.2', 'D_BRAKE_FREEWHEEL.1',
                      'Q_CHOP.3', 'Q_CHOP.2', f'C_BRAKE_HF_{i}.2'], width_mm=2.0) for i in (1, 2)]}
for lp in loop_check(B, dict(loops=LOOPS.get(board, [])), 18):
    row('loop', lp['name'], '; '.join(lp['segments']), f"{lp['area_mm2']} mm2, {lp['perimeter_mm']} mm, {lp['inductance_nh']} nH",
        '', 'INFO', 'post.loop_check: projected polygon through pad centres, copper paths between parts')
for n in sorted(x for x in nets if cls(x) == 'gate_drive'):
    L = sum(s.length for _, s, _ in tracks.get(n, []))
    row('gate', n, f"layers {sorted({LAYER_NAMES[li] for li, _, _ in tracks.get(n, [])})}", f'{L:.1f} mm track, {len(vias.get(n, []))} vias',
        '', 'INFO', 'track length of the gate net; the return is the source net (see renders)')
dp = sorted(x for x in nets if cls(x) == 'diff_pair')
def mate(n):
    for a, b in (('DP', 'DM'), ('_P', '_N'), ('CANH', 'CANL'), ('_H', '_L'), ('H_', 'L_'), ('D+', 'D-')):
        if a in n: return n.replace(a, b)
spec = [dict(name=n, nets=[n, mate(n)], ref_nets=[x for x in refn], coupled_max_gap_mm=.5) for n in dp if mate(n) in nets and n < mate(n)]
for pr in pair_check(B, dict(pairs=spec), []):
    if 'error' in pr: row('pair', pr['name'], '', pr['error'], '', 'REVIEW', 'post.pair_check'); continue
    sd = pr['sides']
    row('pair', '/'.join(pr['nets']), '; '.join(f"{k}: {v['length_mm']} mm, {v['vias']} vias, uncoupled {v['uncoupled_mm']:.1f}, unreferenced {v['unreferenced_mm']:.1f}" for k, v in sd.items()),
        f"skew {pr['skew_mm']} mm", 'full-speed USB and CAN: a few mm of skew is harmless', 'INFO', 'post.pair_check (coupled within 0.5 mm gap)')
for fp in B.b.GetFootprints():
    for p in fp.Pads():
        n = p.GetNetname(); s = p.GetSize(); area = mm(s.x)*mm(s.y)
        if n not in zoned or area < 4 or p.GetAttribute() != post.pcb.PAD_ATTRIB_SMD: continue
        zs = [z for z in B.b.Zones() if z.GetNetname() == n and not z.GetIsRuleArea() and z.IsOnLayer(p.GetLayer())]
        modes = sorted({str(p.GetLocalZoneConnection()) if p.GetLocalZoneConnection() != post.pcb.ZONE_CONNECTION_INHERITED else str(z.GetPadConnection()) for z in zs})
        poly = post.pad_shape(p, p.GetLayer())
        nv = sum(1 for v in B.barrels if v['kind'] == 'via' and v['net'] == n and poly.contains(shapely.Point(v['x'], v['y'])))
        name = {'1': 'thermal', '2': 'solid', '0': 'none', '3': 'thermal-THT-only'}
        mtxt = ','.join(name.get(m, m) for m in modes) or 'no pour on pad layer'
        row('pad', n, f'{fp.GetReference()}.{p.GetNumber()} {area:.1f} mm2', f'zone connection {mtxt}; {nv} vias in pad', '', 'INFO',
            'KiCad zone/pad connection setting (0 none, 1 thermal, 2 solid)')

with open(HERE/f'ROUTING-AUDIT-{board}.csv', 'w', newline='') as fh:
    w = csv.DictWriter(fh, list(out[0])); w.writeheader(); w.writerows(out)
from collections import Counter
print(board, sha[:12], Counter((r['check'], r['result']) for r in out))

if len(sys.argv) > 2 and sys.argv[2] == 'render':
    from PIL import Image, ImageDraw
    (HERE/'renders').mkdir(exist_ok=True)
    REG = {'pdn2': {'buck': 'U_BUCK Q_BUCK_HS Q_BUCK_LS R_BUCK_CS L_BUCK C_BUCK_HF_1', 'ovp': 'U_OVP Q_OVP_FWD Q_OVP_FWD_2'},
           'pdn': {'chopper': 'Q_CHOP D_BRAKE_FREEWHEEL U_CHOP_DRV C_BRAKE_HF_1', 'hotswap': 'U_HOTSWAP R_SHUNT Q_HS_1 Q_HS_2',
                   'buck5': 'U_BUCK_5V L_BUCK5', 'precharge': 'Q_PCH U_PCH_LIMIT R_PCH_SENSE'},
           'logic': {'buck5': 'U_BUCK_5V_BANK1 L_BUCK5_B1 U_BUCK_5V_BANK2 L_BUCK5_B2', 'xiao_sup': 'U_XIAO_SUP_5'},
           'breakout6': {'outlet1': 'J_LIMB_XT30_2P2_1 XF_X30_1_1 XF_X30_1_2'}}.get(board, {})
    COL = [(220, 60, 40), (40, 160, 60), (60, 90, 220), (200, 160, 30), (160, 60, 200), (40, 170, 190)]
    for name, refs in REG.items():
        bb = unary_union([g for li in act for n, g, lab, k in B.items[li] if k == 'pad' and lab.split('.')[0] in refs.split()]).bounds
        x0, y0, x1, y1 = bb[0] - 4, bb[1] - 4, bb[2] + 4, bb[3] + 4; s = 40
        tiles = []
        for li in act:
            im = Image.new('RGB', (int((x1 - x0)*s), int((y1 - y0)*s)), 'white'); dr = ImageDraw.Draw(im)
            for n, g, lab, k in B.items[li]:
                if g.is_empty or not g.intersects(shapely.box(x0, y0, x1, y1)): continue
                c = cls(n); col = {'switch_node': (230, 40, 40), 'gate_drive': (240, 140, 0), 'sensitive_analog': (30, 120, 230),
                                   'kelvin_sense': (150, 40, 200), 'ground': (170, 170, 170), 'power': (90, 170, 90)}.get(c, (60, 60, 60))
                for poly in getattr(g, 'geoms', [g]):
                    if poly.geom_type != 'Polygon': continue
                    dr.polygon([((x - x0)*s, (y - y0)*s) for x, y in poly.exterior.coords], fill=col)
                    for h in poly.interiors: dr.polygon([((x - x0)*s, (y - y0)*s) for x, y in h.coords], fill='white')
            for v in B.barrels:
                if x0 < v['x'] < x1 and y0 < v['y'] < y1: dr.ellipse([((v['x'] - x0)*s - 3, (v['y'] - y0)*s - 3), ((v['x'] - x0)*s + 3, (v['y'] - y0)*s + 3)], fill='black')
            dr.text((5, 5), LAYER_NAMES[li], fill='black'); tiles.append(im)
        W = max(t.width for t in tiles); H = max(t.height for t in tiles); cols = 3
        sheet = Image.new('RGB', (W*cols, H*math.ceil(len(tiles)/cols)), 'white')
        for i, t in enumerate(tiles): sheet.paste(t, ((i % cols)*W, (i//cols)*H))
        sheet.save(HERE/'renders'/f'{board}-{name}.png')
