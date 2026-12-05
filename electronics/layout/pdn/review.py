#!/usr/bin/env python3
"""Board 1 motor core: placement review. Loads the generated board, applies positions.csv,
checks the prose placement rules that place.py cannot read, and draws a labelled SVG/PNG.
Usage: tools/.venv/bin/python layout/pdn/review.py [--pcb file] [--png out.png]"""
import sys, math, json, argparse
from pathlib import Path
E = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(E / 'tools'))
from common import *  # noqa
from shapely.geometry import Point, box
from shapely.ops import unary_union
from finish_pdn import trace_shape

W, H = 130, 116
HS = (23.5, 22.5, 86.5, 82.5)            # heatsink keep-free area on the underside (63 x 60)
POSTS_BAT = ['P_BAT_PLUS', 'P_BAT_MINUS']
POSTS_LINK = ['P_OUT_PLUS', 'P_OUT_MINUS', 'P_OUT_MINUS_2']
HS_PARTS = ['Q_ID_1', 'Q_ID_2', 'R_SHUNT', 'Q_HS_1', 'Q_HS_2', 'Q_CHOP']   # D79: 2+2
PRECISION = ['U_REF', 'U_CHOP_REF', 'R_OV_TOP', 'R_OV_T2', 'R_OV_BOT', 'R_CB_B', 'R_CB_T2', 'R_CR_T2']
LIVE = {'VBAT_RAW', 'VBAT_PROT', 'HS_DRAIN_NODE', 'VBUS_MOTOR', 'VBAT_AUX',
        'BRAKE_FEED', 'BRAKE_POS', 'BRAKE_DRAIN', 'CORE_CAP_DAMPED',
        'PCH_DRAIN', 'ID_VS', 'ID_GATE', 'MASTER_SRC',
        'HS_VIN_KELVIN', 'HS_SENSE_KELVIN', 'HS_GATE_COMMON', 'HS_GATE_Q1',
        'HS_GATE_Q2', 'HS_BST', 'PCH_GATE', 'PCH_GATE_Q'}
COLORS = dict(BATIN='#d62728', HOTSWAP='#ff7f0e', SEQ='#2ca02c', PRECHARGE='#8c564b', MOTORBUS='#9467bd',
              LIMB='#17becf', CHOPPER='#e377c2', AUX='#1f77b4', MONITOR='#bcbd22', CAN='#7f7f7f', MOUNT='#000000')


def load(pcbfile=None):
    c = Contract(E / 'pdn')
    b = pcb.LoadBoard(str(pcbfile or c.pcb))
    return c, b


def xy(o):
    p = o.GetPosition(); return (mm(p.x), mm(p.y))


def body_box(footprint):
    """Assembly body bounds for hand-space checks, with a courtyard fallback."""
    outlines = [item.GetBoundingBox() for item in footprint.GraphicalItems()
                if isinstance(item, pcb.PCB_SHAPE) and item.GetLayer() == pcb.F_Fab]
    if not outlines:
        return box(*courtyard(footprint).bounds)
    return box(mm(min(r.GetLeft() for r in outlines)), mm(min(r.GetTop() for r in outlines)),
               mm(max(r.GetRight() for r in outlines)), mm(max(r.GetBottom() for r in outlines)))


def copper_objects(board):
    # The union across all layers preserves the nearest copper boundary to
    # hardware, regardless of which layer carries that copper.
    for t in board.GetTracks():
        yield t.GetNetname(), trace_shape(t)
    for z in board.Zones():
        for layer in LAYERS:
            if not z.GetIsRuleArea() and z.IsOnLayer(layer):
                yield z.GetNetname(), shape(z.GetFilledPolysList(layer))
    for fp in board.GetFootprints():
        for p in fp.Pads():
            if p.GetAttribute() != pcb.PAD_ATTRIB_NPTH and p.IsOnLayer(pcb.F_Cu):
                yield p.GetNetname(), pad_shape(p, pcb.F_Cu)


def rules(c, b):
    fps = {f.GetReference(): f for f in b.GetFootprints()}
    cy = {r: courtyard(f) for r, f in fps.items()}
    res = []
    def add(name, ok, value):
        res.append(dict(rule=name, ok=bool(ok), value=value))
    hs = box(*HS)
    # Battery posts: 45.0 mm apart, W edge, 14.5 mm keep-free radius (7.5 mm around the 14 mm pad).
    a, d = xy(fps['P_BAT_PLUS']), xy(fps['P_BAT_MINUS'])
    add('battery posts 45.0 mm apart', abs(math.dist(a, d) - 45) < 0.01, round(math.dist(a, d), 3))
    for r in POSTS_BAT:
        zone = Point(xy(fps[r])).buffer(14.5)
        bad = [o for o in fps if o != r and o not in POSTS_BAT and cy[o].intersects(zone) and not fps[o].IsDNP()]
        bad += [o for o in fps if o != r and fps[o].IsDNP() and o.startswith(('H_', 'TP_')) and cy[o].intersects(zone)]
        add(f'{r}: no part within 14.5 mm of centre (7.5 mm around pad)', not bad, bad)
        add(f'{r}: pad and standoff (7.5 mm) outside heatsink area', not Point(xy(fps[r])).buffer(7.5).intersects(hs), round(Point(xy(fps[r])).buffer(7.5).distance(hs), 2))
    for r in POSTS_LINK:
        center = Point(xy(fps[r]))
        bad = sorted((round(center.distance(cy[o]), 2), o) for o in fps
                     if o not in POSTS_LINK and center.distance(cy[o]) < 14.5)
        add(f'{r}: no part within 14.5 mm of centre (7.5 mm around pad)', not bad, bad)
    pl = [xy(fps[r]) for r in POSTS_LINK]
    add('link pads vector PLUS->MINUS (0,+23)', abs(pl[1][0]-pl[0][0]) < .01 and abs(pl[1][1]-pl[0][1]-23) < .01, (round(pl[1][0]-pl[0][0], 3), round(pl[1][1]-pl[0][1], 3)))
    add('link pads vector MINUS->MINUS_2 (0,+23)', abs(pl[2][0]-pl[1][0]) < .01 and abs(pl[2][1]-pl[1][1]-23) < .01, (round(pl[2][0]-pl[1][0], 3), round(pl[2][1]-pl[1][1], 3)))
    # Clamp within 10 mm of battery pads (pad edge to TVS pad edge).
    for t in ['D_TVS_IN_1', 'D_TVS_IN_2']:
        for pr in POSTS_BAT:
            post = pad_shape([p for p in fps[pr].Pads() if mm(p.GetSize().x) > 10][0])
            dd = min(pad_shape(p).distance(post) for p in fps[t].Pads())
            add(f'{t} to {pr} pad (<=10 mm)', dd <= 10, round(dd, 2))
    # Heatsink area: listed parts inside, nothing on bottom, no THT pins inside.
    for r in HS_PARTS:
        add(f'{r} inside heatsink area', hs.buffer(-1).covers(unary_union([pad_shape(p) for p in fps[r].Pads()])), '')
    tht = []
    for f in fps.values():
        for p in f.Pads():
            if p.GetAttribute() in (pcb.PAD_ATTRIB_PTH, pcb.PAD_ATTRIB_NPTH) and not f.GetReference().startswith('H_HEATSINK'):
                if pad_shape(p, pcb.B_Cu if p.IsOnLayer(pcb.B_Cu) else pcb.F_Cu).intersects(hs): tht.append(f'{f.GetReference()}.{p.GetNumber()}')
    add('no through-hole pins in heatsink area', not tht, tht)
    hp = sorted(xy(fps[f'H_HEATSINK_M3_{i}']) for i in range(1, 5))
    xs = sorted({round(p[0], 3) for p in hp}); ys = sorted({round(p[1], 3) for p in hp})
    add('heatsink holes 50.8 x 48.3', len(xs) == 2 and len(ys) == 2 and abs(xs[1]-xs[0]-50.8) < .01 and abs(ys[1]-ys[0]-48.3) < .01, (xs, ys))
    # C_HS_TMR rules.
    pin9 = [p for p in fps['U_HOTSWAP'].Pads() if p.GetNumber() == '9'][0]
    dtmr = math.dist(xy(pin9), xy(fps['C_HS_TMR']))
    add('C_HS_TMR within 15 mm of U_HOTSWAP pin 9', dtmr <= 15, round(dtmr, 2))
    far = []
    for o, f in fps.items():
        if o.startswith(('J_', 'XF_', 'H_', 'P_')):
            dist = cy['C_HS_TMR'].distance(cy[o]) if not o.startswith('H_') else cy['C_HS_TMR'].distance(Point(xy(f)).buffer(1.6))
            far.append((round(dist, 2), o))
    edge = min(cy['C_HS_TMR'].bounds[0], cy['C_HS_TMR'].bounds[1], W - cy['C_HS_TMR'].bounds[2], H - cy['C_HS_TMR'].bounds[3])
    far.sort()
    add('C_HS_TMR >= 10 mm from plugs, clips, holes, posts', far[0][0] >= 10, far[:3])
    add('C_HS_TMR >= 10 mm from board edge', edge >= 10, round(edge, 2))
    for ref in ('C_HS_TMR', 'R_HS_TMR'):
        add(f'{ref} outside the heatsink keep-out', not hs.intersects(cy[ref]), '')
    copper = [(net, geom) for net, geom in copper_objects(b) if not geom.is_empty]
    for prefix, count, required, nets in (('H_MOUNT_', 8, 4.6, None), ('H_HEATSINK_M3_', 4, 4.5, LIVE)):
        for index in range(1, count + 1):
            ref = f'{prefix}{index}'
            center = Point(xy(fps[ref]))
            radius, net = min((center.distance(geom), net) for net, geom in copper if nets is None or net in nets)
            if nets is not None and any(z.GetZoneName() == f'{ref} insulated fastener clearance' for z in b.Zones()):
                pe = max(mm(p.GetSize().x) / 2 for p in fps[ref].Pads())
                gap = radius - max(pe, 2.75)
                add(f'{ref} insulated fastener gap >= 1.0 mm', gap >= 1, [round(gap, 3), net])
            else:
                add(f'{ref} copper radius >= {required:.1f} mm', radius >= required, [round(radius, 3), net])
    bus_copper = [geom for net, geom in copper if net in ('VBAT_RAW', 'VBAT_PROT', 'HS_DRAIN_NODE', 'VBUS_MOTOR')]
    for ref in ('C_HS_TMR', 'R_HS_TMR'):
        hit = any(cy[ref].intersection(geom).area > 1e-6 for geom in bus_copper)
        add(f'{ref} clear of main-path copper', not hit, '')
    dr = math.dist(xy(fps['R_HS_TMR']), xy(fps['C_HS_TMR']))
    add('R_HS_TMR beside C_HS_TMR (<=4 mm)', dr <= 4, round(dr, 2))
    # Fuse clips: 13.5 mm apart on one line, fuse outline centred.
    for a1, a2, fz in [('XF_AUX_1', 'XF_AUX_2', 'F_AUX'), ('XF_BRAKE_1', 'XF_BRAKE_2', 'F_BRAKE')]:
        p1, p2, pf = xy(fps[a1]), xy(fps[a2]), xy(fps[fz])
        add(f'{a1}/{a2} 13.5 mm apart', abs(math.dist(p1, p2) - 13.5) < .01, round(math.dist(p1, p2), 3))
        add(f'{fz} centred', math.dist(pf, ((p1[0]+p2[0])/2, (p1[1]+p2[1])/2)) < .01, '')
    led = math.dist(xy(fps['LED_FUSE_BRAKE']), xy(fps['F_BRAKE']))
    add('LED_FUSE_BRAKE within 10 mm of F_BRAKE', led <= 10, round(led, 2))
    # Precision cluster close together.
    pts = [xy(fps[r]) for r in PRECISION]
    span = max(math.dist(p, q) for p in pts for q in pts)
    add('precision cluster span (info)', True, round(span, 1))
    for r in ['Q_V5_KILL', 'Q_V5_OK']:
        dd = min(math.dist(xy(fps[r]), xy(fps[u])) for u in ['U_CMP_A', 'U_CMP_B', 'U_CMP_C', 'U_CMP_MID'])
        add(f'{r} near LM2903B (<=15 mm)', dd <= 15, round(dd, 2))
    dd = min(math.dist(xy(fps['U_PDN_TEMP']), xy(fps[u])) for u in ['U_CMP_A', 'U_CMP_B', 'U_CMP_C', 'U_CMP_MID'])
    add('TMP1075 away from LM2903B (>=10 mm)', dd >= 10, round(dd, 2))
    temp = fps['U_PDN_TEMP']
    temp_ground = pad_shape(next(p for p in temp.Pads() if p.GetNumber() == '4'))
    thermal_plane = [shape(z.GetFilledPolysList(pcb.F_Cu)) for z in b.Zones()
                     if z.GetNetname() == 'PWR_GND' and z.IsOnLayer(pcb.F_Cu)]
    direct_contact = any(g.intersection(temp_ground).area > .01 for g in thermal_plane)
    temp_gap = min(cy['U_PDN_TEMP'].distance(cy[r]) for r in ('Q_HS_1', 'Q_HS_2'))
    add('TMP1075 within 3 mm of hot-swap FET courtyard', temp_gap <= 3, round(temp_gap, 2))
    add('TMP1075 pin 4 joins top ground pour directly', direct_contact, direct_contact)
    for r in ['Q_DONE_SNS', 'R_DONE_T', 'R_DONE_PU']:
        dd = math.dist(xy(fps[r]), xy(fps['U_PDN_IO_EXP']))
        add(f'{r} beside U_PDN_IO_EXP (<=8 mm)', dd <= 8, round(dd, 2))
    # Edge items.
    def edge_of(r):
        x0, y0, x1, y1 = cy[r].bounds; return dict(W=x0, N=y0, E=W-x1, S=H-y1)
    for r, e in [('J_BRAKE_DUMP', 'W'), ('J_LINK', 'E'), ('J_BAT_MID', None), ('J_ESTOP_SCREW', None), ('J_MASTER_PWR_SCREW', None),
                 ('SW_ONBOARD_ARM', None), ('SW_ONBOARD_MASTER_PWR', None), ('LED_MASTER', None), ('LED_5V', None), ('J_CAN5V_OUT', None)]:
        if r == 'J_CAN5V_OUT' and r not in fps:
            continue
        ed = edge_of(r); side = e or min(ed, key=ed.get)
        add(f'{r} at {side} edge (<=3 mm)', ed[side] <= 3, round(ed[side], 2))
    # The eastern grip can extend past the board edge. Check the occupied
    # component bodies beside the legacy upright plug when present.
    if 'J_CAN5V_OUT' in fps:
        x0, y0, x1, y1 = body_box(fps['J_CAN5V_OUT']).bounds
        for side, strip in (('W', box(x0 - 10, y0, x0, y1)), ('E', box(x1, y0, x1 + 10, y1))):
            blocked = sorted(r for r, fp in fps.items() if r != 'J_CAN5V_OUT' and not cy[r].is_empty
                             and strip.intersection(body_box(fp)).area > 1e-6)
            add(f'J_CAN5V_OUT: 10 mm hand space at {side} body face', not blocked, blocked)
    # Mounting holes: screw within 40 mm of each plug/terminal, 25 mm of none here.
    mounts = [xy(fps[f'H_MOUNT_{i}']) for i in range(1, 9)]
    for r in ['J_BRAKE_DUMP', 'J_LINK', 'J_BAT_MID', 'J_ESTOP_SCREW', 'J_MASTER_PWR_SCREW', 'J_CAN5V_OUT']:
        if r == 'J_CAN5V_OUT' and r not in fps:
            continue
        dd = min(math.dist(xy(fps[r]), m) for m in mounts)
        add(f'{r}: screw within 40 mm', dd <= 40, round(dd, 1))
    return res


def svg(c, b, path, extra=None):
    fps = list(b.GetFootprints())
    s = 6.0
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{(W+4)*s}" height="{(H+4)*s}" viewBox="-2 -2 {W+4} {H+4}" font-family="sans-serif">',
           '<rect x="-2" y="-2" width="134" height="120" fill="white"/>',
           f'<rect x="0" y="0" width="{W}" height="{H}" fill="#f4f4f0" stroke="black" stroke-width="0.2"/>',
           f'<rect x="{HS[0]}" y="{HS[1]}" width="{HS[2]-HS[0]}" height="{HS[3]-HS[1]}" fill="#dde8ff" stroke="#3060c0" stroke-width="0.25" stroke-dasharray="1,0.6"/>']
    for f in fps:
        r = f.GetReference()
        if r in POSTS_BAT:
            x, y = xy(f); out.append(f'<circle cx="{x}" cy="{y}" r="14.5" fill="none" stroke="#c00" stroke-width="0.2" stroke-dasharray="0.8,0.5"/>')
        if r in POSTS_LINK:
            x, y = xy(f); out.append(f'<circle cx="{x}" cy="{y}" r="14.5" fill="none" stroke="#c80" stroke-width="0.15" stroke-dasharray="0.4,0.6"/>')
    netcol = lambda n: {'VBAT_RAW': '#e41a1c', 'VBAT_PROT': '#ff7f00', 'HS_DRAIN_NODE': '#a65628', 'VBUS_MOTOR': '#984ea3',
                        'PWR_GND': '#4daf4a', 'BRAKE_POS': '#f781bf', 'BRAKE_DRAIN': '#e7298a', 'VBAT_AUX': '#377eb8',
                        'PCH_DRAIN': '#666600', 'CHASSIS_PE': '#000'}.get(n, '#999')
    for f in fps:
        r = f.GetReference(); sub = c.byref[r]['subsystem']
        cy = courtyard(f)
        if not cy.is_empty:
            for poly in (cy.geoms if cy.geom_type == 'MultiPolygon' else [cy]):
                pts = ' '.join(f'{x:.2f},{y:.2f}' for x, y in poly.exterior.coords)
                out.append(f'<polygon points="{pts}" fill="{COLORS.get(sub,"#888")}" fill-opacity="0.12" stroke="{COLORS.get(sub,"#888")}" stroke-width="0.12"/>')
        for p in f.Pads():
            ps = pad_shape(p, pcb.F_Cu if p.IsOnLayer(pcb.F_Cu) else pcb.B_Cu)
            for poly in (ps.geoms if ps.geom_type == 'MultiPolygon' else [ps]):
                if poly.is_empty: continue
                pts = ' '.join(f'{x:.2f},{y:.2f}' for x, y in poly.exterior.coords)
                out.append(f'<polygon points="{pts}" fill="{netcol(p.GetNetname())}" fill-opacity="0.85"/>')
        x, y = xy(f)
        if cy.is_empty: x0 = x
        fs = 1.6 if any(r.startswith(k) for k in ('Q_', 'U_', 'J_', 'P_', 'XF', 'R_SHUNT', 'D_BRAKE', 'D_VBUS', 'R_PCH', 'C_VBUS_B', 'C_PROT_B', 'L_')) else 0.75
        out.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{fs}" text-anchor="middle" dominant-baseline="middle" fill="black">{r}</text>')
    for item in (extra or []): out.append(item)
    out.append('</svg>')
    Path(path).write_text('\n'.join(out))
    import cairosvg
    cairosvg.svg2png(url=str(path), write_to=str(Path(path).with_suffix('.png')), output_width=2000)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--pcb'); ap.add_argument('--out', default='/tmp/claude-1000/-home-sunil-git-oddstride/ea76f761-6ea2-407b-967b-0ad9f9799a4a/scratchpad/layout/pdn/review.svg')
    ap.add_argument('--json'); a = ap.parse_args()
    c, b = load(a.pcb)
    res = rules(c, b)
    for r in res: print(('PASS ' if r['ok'] else 'FAIL ') + r['rule'], r['value'])
    ov = overlaps(b)
    print('courtyard overlaps:', len(ov), ov[:40])
    if a.json: Path(a.json).write_text(json.dumps(dict(rules=res, overlaps=ov), indent=1))
    svg(c, b, a.out)

if __name__ == '__main__': main()
