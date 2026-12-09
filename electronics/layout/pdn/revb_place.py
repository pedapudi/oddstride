#!/usr/bin/env python3
"""Site search for the rev B sense parts (layout/pdn/revb_sense.py reads revb_sense_positions.json).

Each new part has a target: the comparator pin it feeds, the pour it takes its high-voltage input from, or the part it
pairs with (TARGETS below, with the reason). Candidate sites on a 0.25 mm grid within RADIUS of the target and the four
rotations are legal when the courtyard clears every other courtyard and the board edge, the site is inside BOUNDS, and no
pad lands on a pour's stitching via or a rule area that forbids pads. Among legal sites the cost is the distance to the
target plus the copper the part displaces: each other net whose F.Cu track a pad touches or whose routed via it covers
(that net is re-routed), and other-net pour under a pad. A pad on its own net's F.Cu pour saves a track. Parts are placed in TARGETS order and each
becomes an obstacle for the next.

usage (from electronics/): tools/.venv/bin/python layout/pdn/revb_place.py   (needs tools/out/pdn/revb-work/pdn.kicad_pcb
from revb_sense.py --strip)
"""
import json, math, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(E / 'tools'), str(HERE)]
from common import Contract, pcb, pad_shape, shape, courtyard
from shapely.geometry import Point, LineString, box
from shapely.affinity import rotate, translate
from shapely.strtree import STRtree
from shapely.ops import unary_union

mm = pcb.ToMM
RADIUS = 7.0
# ref: (x, y, why). Coordinates in mm, board origin top left.
TARGETS = {
    # brake backup reference on the ADR02A's site, beside U_CHOP_COMP's REF_CHOP pins
    'U_CHOP_REF': (40.0, 101.0, 'ADR02A site'), 'R_CHOP_REF': (38.0, 103.0, 'feeds U_CHOP_REF from VCHOP'),
    # brake relative stage: the sense region has no free SOT-23 site after the rev A parts leave, so the stage sits in
    # the free PWR_GND pour between P_BAT_MINUS and D_TVS_IN (x 1-18, y 53-62): ground on F.Cu, VBUS_MOTOR on B.Cu
    # below, VBAT_RAW at the TVS row; BK_OUT and REF_CHOP run to U_CHOP_COMP along the x 20 chopper channel
    'Q_BK': (8.0, 57.5, 'matched pair'), 'Q_BKC': (11.5, 57.5, 'cascode beside Q_BK'),
    'Q_BK_SINK': (15.0, 57.5, 'sink, base on REF_CHOP'), 'R_BK_K1': (5.0, 55.5, 'Q_BK bias'),
    'R_BK_K2': (5.0, 59.5, 'Q_BK bias'), 'R_BK_E': (8.0, 60.5, 'Q_BK emitter 2'),
    'D_BK_BUS': (4.0, 61.0, 'bus-side emitter diode'), 'D_BK_RAW': (4.0, 54.0, 'raw-side emitter diode'),
    'R_BK_S': (15.0, 60.5, 'sink emitter'), 'R_BK_C': (12.0, 60.5, 'collector resistor, 1206'),
    'C_BK_FR': (2.0, 57.0, 'filter capacitor at the stage, so the input track is filtered'),
    'C_BK_FB': (8.0, 54.0, 'filter capacitor at the stage'), 'R_BK_FB': (11.0, 54.0, 'VBUS_MOTOR via to B.Cu'),
    'R_BK_FR': (8.0, 76.0, 'pad on the VBAT_RAW pour south of D_TVS_IN'),
    'R_BK_HYS': (21.0, 54.5, 'east of the stage, toward the CHOP_DRV_OUT B.Cu track at x 28.25: BK_OUT stays local and the driver stub is short'),
    'R_RAW_BLEED': (17.0, 67.5, 'beside C_RAW_HF, between the VBAT_RAW and PWR_GND pours'),
    'R_BK_L': (45.0, 98.5, 'at U_CHOP_COMP pin 2'), 'C_BK': (46.0, 97.5, 'at U_CHOP_COMP pin 2'),
    # precharge-ready: high-voltage end on the VBAT_PROT pour east of the FETs, load at U_CMP_B pin 2 (PR_SNS)
    'R_PR_E': (70.0, 79.0, 'VBAT_PROT pour'), 'Q_PR': (70.5, 82.5, 'beside R_PR_E'), 'R_PR_B': (72.5, 83.5, 'base'),
    'R_PR_C': (69.0, 86.5, 'collector resistor'), 'R_PR_L': (69.5, 89.5, 'load at the stage: no 0603 site near U_CMP_B pin 2 has In1 ground, and with C_PR the PR_SNS track is low impedance'),
    'C_PR': (71.5, 89.0, 'beside R_PR_L'),
    # weak pack, upper half: high-voltage end on the open VBAT_PROT pour north of C_PROT (x 69-82, y 50-58.5, no
    # track crosses it on F.Cu); TOP_SNS and BAT_MID_IN run south to U_CMP_MID and R_MID_T. Load at U_CMP_MID pin 5.
    'R_TOP_E': (70.5, 52.0, 'VBAT_PROT pour'), 'D_TOPC': (73.5, 52.0, 'anode on VBAT_PROT'),
    'R_TOP_E2': (70.5, 54.5, 'emitter'), 'D_TOP': (73.5, 55.0, 'clamp'), 'Q_TOP': (76.5, 53.0, 'sense transistor'),
    'R_TOP_BIAS': (79.5, 53.0, 'base bias'), 'Q_TOPN': (76.5, 56.5, 'follower, base on BAT_MID_IN'),
    'D_TOPB': (79.5, 56.5, 'clamp to BAT_MID_IN'),
    'R_TOP_L': (64.0, 103.5, 'at U_CMP_MID pin 5'), 'C_TOP': (65.0, 101.5, 'at U_CMP_MID pin 5'),
    # window end beside C_WIN; second timer capacitor beside the first
    'Q_WIN_END': (79.0, 91.0, 'beside R_DONE_T and Q_DONE_SNS (DONE_G)'), 'R_WIN_END': (72.0, 91.0, 'to VCW'),
    'C_PCH_TIMER_2': (94.5, 46.25, 'beside C_PCH_TIMER'),
    # P62 precise guards (placed with --add on the built work board, so the parts above keep their sites)
    'U_REF': (35.0, 95.0, 'REF3425 on the LM4040A\'s rev A site, on the REF25 chain'), 'C_REF_IN': (33.0, 93.0, 'REF3425 input'),
    'C_REF': (32.25, 98.5, 'REF3425 output; west of U_REF, clear of the REF_CHOP run along y 100.15 to the brake stage'),
    # The comparator field (y 89-116) has no free 0603 site; the series and parallel legs go to the nearest free
    # ground pour with In1 ground, on their high-impedance intermediate nets (C_UV_FILT and C_MID filter the ends).
    'R_UV_SER2': (17.0, 106.5, 'free ground pour west of the chain, beside C_UV_FILT (HS_UVLO_NODE)'),
    'R_UV_SER3': (17.0, 104.5, 'beside R_UV_SER2'),
    'R_UV_14S2': (13.0, 106.5, 'free ground pour west of the chain'), 'R_UV_14S3': (13.0, 104.5, 'beside R_UV_14S2'),
    'R_UV_14S4': (11.0, 104.5, 'beside R_UV_14S2'), 'R_UV_14S5': (11.0, 106.5, 'beside R_UV_14S2'),
    'R_MID_T2': (76.7, 96.0, 'R_MID_T string'),
    'R_MID_T3': (79.0, 84.75, 'free ground pour north of Q_LWEAK; the pour north of U_CMP_B (68.75, 82) lies over the B.Cu '
                              'DONE run and the In3 WIN and PR_C runs, which leave its pad no via'),
    'R_MID_T4': (72.5, 84.5, 'beside R_PR_B; turned 180 so MID_T_B faces R_MID_T5 and MID_SNS faces R_MID_B2 '
                             '(its west pad has no escape past R_PR_B and the PR_B via)'),
    'R_MID_T5': (76.0, 85.0, 'beside R_MID_T4, east of R_PR_B, whose PR_B via sits at (74.2, 84.75)'),
    'R_MID_B2': (73.75, 88.75, 'MID_SNS to ground, south of R_MID_T4 with MID_SNS (pad 1) to the north; keeps the '
                               'pour north of Q_LWEAK free'),
    # upper stage: U_TOP on the free VBAT_PROT pour west of C_PROT (x 60-74, y 59-68), its supply switch on the
    # VBAT_PROT pour east of it (x 83-95, y 59-63); In1 is ground under both except x 60-67
    'U_TOP': (69.0, 64.0, 'op amp on the free VBAT_PROT pour'), 'R_TOP_IN': (72.5, 60.5, 'op amp input from BAT_MID_IN'),
    'C_TOP_V': (72.5, 66.5, 'op amp supply decoupling'), 'R_TOP_E3': (72.0, 57.5, 'R_TOP_E string to TOP_X'),
    'R_TOP_E4': (70.0, 57.5, 'R_TOP_E string to TOP_X'), 'R_PRS_T': (64.0, 62.0, 'presence divider at U_TOP'),
    'R_PRS_B': (64.0, 64.5, 'presence divider at U_TOP'), 'Q_TOPS': (86.0, 61.0, 'supply switch, emitter on VBAT_PROT'),
    'Q_TOPG': (89.0, 61.0, 'supply switch driver'), 'R_TOPS_E': (92.0, 61.0, 'supply switch pull-up'),
    'R_TOPS_B': (84.0, 61.5, 'supply switch base'),
    'Q_LWEAK': (82.0, 86.0, 'free ground pour north of U_PDN_IO_EXP, whose pins 7 and 10 carry FAULT_N and MODE14'),
}
ADD_BOUNDS = (58.0, 46.0, 98.0, 70.0)   # upper-stage parts added by P62: around the existing stage
# Fixed rotations: R_BK_FB.1 (VBUS_MOTOR) faces east, where its via to the B.Cu pour clears the stage's pads.
ROTATIONS = {'R_BK_FB': (180,), 'R_MID_T4': (180,), 'R_MID_B2': (270,)}
POUR_NETS = {'VBAT_RAW', 'VBAT_PROT', 'VBUS_MOTOR', 'PWR_GND'}
# Site bounds (xmin, ymin, xmax, ymax). Parts with a ground pad stay where In1 is ground. The FET field (x 22-67, y 70-90)
# is VBAT_RAW or VBAT_PROT on every layer, so a ground via there reaches no ground.
BOUNDS = {'R_BK_HYS': (17.0, 50.0, 27.0, 62.0),
          **{r: (68.5, 49.5, 83.0, 58.5) for r in ('R_TOP_E', 'D_TOPC', 'R_TOP_E2', 'D_TOP', 'Q_TOP', 'R_TOP_BIAS', 'Q_TOPN', 'D_TOPB')},
          'R_PR_L': (68.0, 0, 999, 999), 'C_PR': (68.0, 0, 999, 999), 'Q_WIN_END': (69.0, 0, 999, 999),
          'R_WIN_END': (69.0, 0, 999, 999)}


def main():
    """--add: place only the TARGETS not yet on the built work board (revb_sense.py without --strip) and merge them into
    revb_sense_positions.json, so the parts already placed keep their sites."""
    add = '--add' in sys.argv
    c = Contract(E / 'pdn')
    b = pcb.LoadBoard(str(E / 'tools/out/pdn/revb-work/pdn.kicad_pcb'))
    onboard = {f.GetReference() for f in b.GetFootprints()}
    edge = shape_edge(b)
    cys = [courtyard(f) for f in b.GetFootprints()]
    tracks, vias = [], []
    ends = {}
    for t in b.GetTracks():
        if t.Type() == pcb.PCB_VIA_T: continue
        for q in (t.GetStart(), t.GetEnd()): ends.setdefault(t.GetNetname(), set()).add((round(mm(q.x), 2), round(mm(q.y), 2)))
        if t.GetLayer() == pcb.F_Cu:
            a, d = t.GetStart(), t.GetEnd()
            tracks.append((t.GetNetname(), LineString([(mm(a.x), mm(a.y)), (mm(d.x), mm(d.y))]).buffer(mm(t.GetWidth()) / 2 + .2)))
    for t in b.GetTracks():
        if t.Type() != pcb.PCB_VIA_T: continue
        p = t.GetPosition(); x, y = mm(p.x), mm(p.y); n = t.GetNetname()
        routed = any(abs(x - u) < .3 and abs(y - v) < .3 for u, v in ends.get(n, ()))
        vias.append((n, routed, Point(x, y).buffer(mm(t.GetWidth(pcb.F_Cu)) / 2 + .2)))
    pours = {}
    for z in b.Zones():
        if z.GetIsRuleArea():
            if z.IsOnLayer(pcb.F_Cu) and (z.GetDoNotAllowPads() or z.GetDoNotAllowFootprints()): pours.setdefault('_rule', []).append(shape(z.Outline()))
            continue
        if z.IsOnLayer(pcb.F_Cu): pours.setdefault(z.GetNetname(), []).append(shape(z.GetFilledPolysList(pcb.F_Cu)))
    pours = {n: unary_union(v) for n, v in pours.items()}
    t_tree = STRtree([g for _, g in tracks]); v_tree = STRtree([g for *_, g in vias])
    placed = json.loads((HERE / 'revb_sense_positions.json').read_text()) if add else {}
    for ref, (tx, ty, why) in TARGETS.items():
        if add and (ref in onboard or ref not in c.byref): continue
        radius = 9.0 if add else RADIUS
        bounds = BOUNDS.get(ref, ADD_BOUNDS if add and ty < 66 else (0, 0, 999, 999))
        f = c.footprint(c.byref[ref]); f.SetPosition(pcb.VECTOR2I(0, 0)); f.SetOrientationDegrees(0)
        cy0 = courtyard(f)
        pads0 = [(p.GetNumber(), c.pins[ref, p.GetNumber()]['net'], pad_shape(p, pcb.F_Cu)) for p in f.Pads()]
        cy_tree = STRtree(cys)
        best = None
        n = int(radius / .25)
        for i in range(-n, n + 1):
            for j in range(-n, n + 1):
                x, y = tx + i * .25, ty + j * .25
                dist = math.hypot(x - tx, y - ty)
                x0, y0, x1, y1 = bounds
                if not (x0 <= x <= x1 and y0 <= y <= y1): continue
                if dist > radius or (best and dist - 4 >= best[0]): continue
                for rot in ROTATIONS.get(ref, (0, 90, 180, 270)):
                    cy = translate(rotate(cy0, -rot, origin=(0, 0)), x, y)
                    if not edge.contains(cy): continue
                    if any(cys[k].intersection(cy).area > 1e-4 for k in cy_tree.query(cy)): continue
                    cost = dist; ok = True; nets_hit = set()
                    for num, net, ps in pads0:
                        g = translate(rotate(ps, -rot, origin=(0, 0)), x, y)
                        if '_rule' in pours and pours['_rule'].intersects(g): ok = False; break
                        for k in v_tree.query(g):
                            vn, routed, vg = vias[k]
                            if vn != net and vg.intersects(g):
                                if routed: nets_hit.add(vn)
                                else: ok = False; break   # stitching vias of the pours stay
                        if not ok: break
                        for k in t_tree.query(g):
                            if tracks[k][0] != net and tracks[k][1].intersects(g): nets_hit.add(tracks[k][0])
                        for pn, pg in pours.items():
                            if pn == '_rule': continue
                            if pn != net and pg.intersects(g): cost += .3
                            if pn == net and net in POUR_NETS and net != 'PWR_GND' and pg.intersects(g): cost -= 2
                    if not ok: continue
                    cost += 4 * len(nets_hit)
                    if best is None or cost < best[0]: best = (cost, x, y, rot, sorted(nets_hit))
        if best is None: raise SystemExit(f'{ref}: no legal site within {radius} mm of {tx, ty}')
        cost, x, y, rot, hit = best
        placed[ref] = [round(x, 3), round(y, 3), rot]
        cys.append(translate(rotate(cy0, -rot, origin=(0, 0)), x, y))
        print(f'{ref:14s} ({x:6.2f}, {y:6.2f}) rot {rot:3d}  {math.hypot(x - tx, y - ty):4.1f} mm from target; re-routes {hit}', flush=True)
    (HERE / 'revb_sense_positions.json').write_text(json.dumps(placed, indent=1) + '\n')


def shape_edge(b):
    bb = b.GetBoardEdgesBoundingBox()
    return box(mm(bb.GetLeft()) + .5, mm(bb.GetTop()) + .5, mm(bb.GetRight()) - .5, mm(bb.GetBottom()) - .5)


if __name__ == '__main__':
    main()
