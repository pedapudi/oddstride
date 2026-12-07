#!/usr/bin/env python3
"""Place the controller block of pdn_mcu in the space the analog sequencer left.

Each new part has a target: the existing part or pin it serves (placement_notes.md, controller block). The part goes
to the nearest spot, in 0.25 mm steps and four rotations, where its courtyard clears every courtyard already on that
side by GAP (0.1 mm), or by ESC (0.5 mm) for fine-pitch ICs (0.65 mm pitch or less): no via fits between their pins,
and with the courtyard margins ESC leaves about 1 mm beside them, room for a 0.6 mm via and its clearances, so each pin
can drop to the inner layers, which are mostly open ground. (The first layout used GAP for all; the router then left
pins of U_ADC_MUX, U_PERMIT and U_XIAO_5V boxed in on F.Cu.) Decoupling capacitors follow their IC. It keeps 0.5 mm off
battery-side pours (through-hole pads on every layer), stays 0.5 mm inside the board, stays out of rule areas, and its pads clear other-net pads by 0.25 mm.
Battery-side copper (tracks and pours) is kept 0.5 mm from new pads. Other copper that a pad would cover costs 1 mm of distance per item, since that copper must be removed and re-routed.
The XIAO goes first; the area between its socket rows is open for low parts (its courtyard covers only the rows).
Writes positions.json beside this file; build.py reads it.
usage (from electronics/tools): .venv/bin/python ../layout/pdn_mcu/place_mcu.py
"""
import json, math, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(E / 'tools')]
from common import Contract, LAYERS, pcb, pad_shape, shape, courtyard
from shapely.affinity import translate
from shapely.geometry import LineString, Point, box
from shapely.strtree import STRtree
from shapely.ops import unary_union

mm, nm = pcb.ToMM, pcb.FromMM
BOARD = E / 'tools/out/pdn_mcu/build-work/stripped.kicad_pcb'
GAP = .1
ESC = .5


def fine_pitch(pd0):
    """More than three pads at 0.65 mm pitch or less: no via fits between its pins, so its escapes need room outside."""
    if len(pd0) <= 3: return False
    cs = [g.centroid for _, _, g, _ in pd0]
    return min(a.distance(b) for i, a in enumerate(cs) for b in cs[i + 1:]) <= .66
# Fine-pitch parts with many pins leaving: a ring this wide around them stays free for their escape vias.
FANOUT = {'U_PDN_IO_EXP': 1.6}

# ref: (target x, y, search radius mm, rotations or None for all four)
XC = None   # XIAO centre, set after it is placed
WISH = [
    # The module stands on two vertical socket rows (x = 50.4 and 65.6) with its USB-C to the south edge. Its north
    # pins stay 1.3 mm from the VBAT_RAW pour that ends at y = 90; the strap slots sit at x = 47.5 and 68.5.
    # Between the rows the board is free for parts under 7 mm (the module is 8.5 mm up on its sockets).
    ('U_XIAO', (58.0, 99.8), 0, (270,)),
    # The chopper comparator leaves the west row for the space between the rows, still beside its divider and reference.
    # Larger parts first, then the passives, which may spill outside the rows.
    ('U_CHOP_COMP', (54.5, 104.5), 4, (0, 180)),
    ('U_XIAO_5V', ('P', '14', 4, -1), 10, None), ('U_PERMIT', ('P', '10', 6.5, 0), 10, None), ('C_PERMIT', ('U_PERMIT', 0, -2.5), 5, None), ('U_ADC_MUX', ('P', '1', -4, 0), 14, None), ('C_MUX', ('U_ADC_MUX', 0, -2.5), 5, None),
    # 5 V switch beside the converter (before the module's pull resistors, which may go anywhere on their nets)
    ('Q_5V_SW', (73, 94), 25, None), ('Q_5V_SW_DRV', ('Q_5V_SW', 0, -3), 30, None), ('R_5V_SW_PU', ('Q_5V_SW', -2, 2), 30, None), ('R_PH', ('Q_5V_SW', 0, -6), 30, None), ('TP_5V_SW', (78, 96), 50, None),
    ('D_PERMIT', ('P', '10', 9.5, -2), 14, None), ('D_INP', ('P', '11', 9, 2), 14, None), ('D_BTN', ('P', '2', -3.5, -1), 14, None),
    ('R_CHOP_PULLUP', ('U_CHOP_COMP', 0, 4), 14, None),
    # west row: D7 BRAKE_ACT_N, D8 CAN_TX, D9 ARM_REQ, D10 MAIN_REQ, 3V3, GND, 5V (north to south)
    ('R_ARM_REQ_PD', ('P', '10', 3, 0), 14, None), ('R_MAIN_PD', ('P', '11', 3, 0), 14, None),
    ('R_PERMIT', ('P', '10', 6.5, -3), 14, None), ('R_INP', ('P', '11', 6, 2), 14, None), ('R_RAIL_PU', ('P', '11', 9, 4), 14, None),
    # east row: D0 ADC_IN, D1 BUTTON, D2 CAN_RX, D3 EXP_INT_N, D4 SDA, D5 SCL, D6 MUX_SEL (south to north)
    ('R_BTN_PU', ('P', '2', -3.5, -3), 14, None),
    ('R_I2C3_SDA_PU', ('P', '5', -3, 0), 14, None), ('R_I2C3_SCL_PU', ('P', '6', -3, 0), 14, None),
    # test pads outside the module so a probe reaches them with it fitted
    ('TP_PERMIT', (45.5, 94), 14, None), ('TP_3V3', (45.5, 106), 14, None), ('TP_SYS_PWR_EN', (45.5, 100), 14, None),
    ('C_MID', (55, 109), 14, None),
    # I2C repeater between the controller bus and the link bus
    ('U_I2C_RPT', (91, 102), 12, None), ('C_RPT_A', ('U_I2C_RPT', -4, 0), 25, None), ('C_RPT_B', ('U_I2C_RPT', 4, 0), 25, None),
    # expander neighbourhood
    ('R_EXP_RST_PU', (88, 95), 14, None), ('R_HOLD_OK_PU', (86, 95), 14, None), ('R_LOOP_SNS', (82, 94), 14, None),
    ('LED_STAT', (91, 96), 14, None), ('R_LED_STAT', ('LED_STAT', 0, -3), 30, None),
    # hold-off: a slow RC (4.5 to 9.7 s), so it may sit wherever there is room near U_CMP_C
    ('C_HOLD', (46.5, 91.5), 40, None), ('R_HOLD', ('C_HOLD', 0, 2.5), 20, None), ('Q_HOLD_DIS', ('C_HOLD', 3, 0), 20, None), ('R_HOLD_DIS', ('C_HOLD', 3, 2.5), 20, None),
    # battery identity read-back beside D_IDZ and R_ID_PU
    ('Q_BATID_SNS', (31, 94), 25, None), ('R_ID_14S_PU', (33, 96), 25, None),
    # LM5050 ground switch
    ('Q_LM5050_GSW', (82, 79), 35, None), ('R_LM5050_GSW', ('Q_LM5050_GSW', -2, -2), 35, None),
    # button
    ('R_MC_PU', (68, 108), 25, None), ('Q_PRESS', (98, 74), 25, None), ('Q_BTN_DIS', (101, 67), 25, None),
    # CAN beside the link plugs, mouth to the south edge like J_ESTOP
    ('J_CAN', (117, 112), 25, (0,)), ('R_CAN_TERM', (116, 106), 25, None), ('U_CAN', (112, 104), 25, None), ('C_CAN_VCC', (110, 108), 25, None), ('C_CAN_VIO', (114, 108), 25, None),
    # E-stop loop feed beside the link plug
    ('R_LOOP_FEED', (112, 84), 25, None),
]


HV_PREFIX = ('VBAT_', 'VBUS_', 'BRAKE_', 'HS_DRAIN', 'PCH_DRAIN', 'PCH_OUT', 'PCH_SENSE')


def hv_net(n): return n.startswith(HV_PREFIX)


def footprint_geometry(c, ref, rot):
    f = c.footprint(c.byref[ref]); f.SetPosition(pcb.VECTOR2I(0, 0)); f.SetOrientationDegrees(rot)
    cy = courtyard(f)
    pads = []
    for p in f.Pads():
        net = c.pins[ref, p.GetNumber()]['net']
        L = [l for l in LAYERS if p.IsOnLayer(l)]
        if L: pads.append((net, L, pad_shape(p, L[0]), bool(p.GetDrillSize().x)))
    return cy, pads


def main():
    c = Contract(E / 'pdn_mcu')
    b = pcb.LoadBoard(str(BOARD))
    edge = box(.5, .5, 129.5, 115.5)
    cys = [courtyard(f).buffer(FANOUT.get(f.GetReference(), GAP)) for f in b.GetFootprints() if not f.IsFlipped() and not courtyard(f).is_empty]
    # Power pours other than ground and the switched 5 V carry battery current; a part dropped into one cuts the path.
    hv_f = unary_union([shape(z.GetFilledPolysList(pcb.F_Cu)) for z in b.Zones() if not z.GetIsRuleArea() and z.IsOnLayer(pcb.F_Cu)
                        and z.GetNetname() not in ('PWR_GND', '+5V_SW', '')])
    hv_all = unary_union([shape(z.GetFilledPolysList(l)) for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() not in ('PWR_GND', '+5V_SW', '')
                          for l in LAYERS if z.IsOnLayer(l)])
    rules = [shape(z.Outline()) for z in b.Zones() if z.GetIsRuleArea() and z.IsOnLayer(pcb.F_Cu) and (z.GetDoNotAllowTracks() or z.GetDoNotAllowFootprints())]
    pads = []   # (net, geom, all-layer)
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.IsOnLayer(pcb.F_Cu) or p.GetDrillSize().x:
                pads.append((p.GetNetname(), pad_shape(p, pcb.F_Cu if p.IsOnLayer(pcb.F_Cu) else LAYERS[0]), bool(p.GetDrillSize().x)))
    cu_f, cu_all = [], []
    for t in b.GetTracks():
        if t.Type() == pcb.PCB_VIA_T:
            g = Point(mm(t.GetPosition().x), mm(t.GetPosition().y)).buffer(mm(t.GetWidth(pcb.F_Cu)) / 2)
            cu_f.append((t.GetNetname(), g)); cu_all.append((t.GetNetname(), g))
        else:
            g = LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]).buffer(mm(t.GetWidth()) / 2)
            (cu_f if t.GetLayer() == pcb.F_Cu else cu_all).append((t.GetNetname(), g))
            if t.GetLayer() == pcb.F_Cu: cu_all.append((t.GetNetname(), g))
    out = {}
    xc = None; xpads = {}
    for ref, tgt, rad, rots in WISH:
        if tgt[0] == 'X': tgt = (xc[0] + tgt[1], xc[1] + tgt[2])
        elif tgt[0] == 'P': tgt = (xpads[tgt[1]][0] + tgt[2], xpads[tgt[1]][1] + tgt[3])
        elif isinstance(tgt[0], str): tgt = (out[tgt[0]][0] + tgt[1], out[tgt[0]][1] + tgt[2])
        cy_tree = STRtree(cys); pad_tree = STRtree([g for _, g, _ in pads])
        f_tree = STRtree([g for _, g in cu_f]); all_tree = STRtree([g for _, g in cu_all])
        best = None
        for rot in (rots or (0, 90, 180, 270)):
            cy0, pd0 = footprint_geometry(c, ref, rot)
            st = max(.25, rad / 40)   # coarser steps for the wide searches
            steps = int(rad / st)
            for i in range(-steps, steps + 1):
                for j in range(-steps, steps + 1):
                    x, y = tgt[0] + i * st, tgt[1] + j * st
                    d = math.hypot(x - tgt[0], y - tgt[1])
                    if d > rad or (best and d >= best[0]): continue
                    if rad == 0: best = (0, x, y, rot, translate(cy0, x, y), pd0); continue   # fixed position, checked by hand
                    cy = translate(cy0, x, y) if not cy0.is_empty else None
                    if cy is not None:
                        if not edge.contains(cy): continue
                        cye = cy.buffer(ESC - GAP) if fine_pitch(pd0) else cy
                        if any(cys[k].intersects(cye) for k in cy_tree.query(cye)): continue
                        if any(r.intersects(cy) for r in rules): continue
                        if hv_f.intersects(cy.buffer(.5)): continue
                    if any(t and hv_all.intersects(translate(g0, x, y).buffer(.5)) for _, _, g0, t in pd0): continue
                    cost = d; ok = True
                    for net, L, g0, tht in pd0:
                        g = translate(g0, x, y)
                        for k in pad_tree.query(g.buffer(.25)):
                            pn, pg, ptht = pads[k]
                            if pn != net and pg.distance(g) < .25: ok = False; break
                        if not ok: break
                        tree, items = (all_tree, cu_all) if tht else (f_tree, cu_f)
                        near = [k for k in tree.query(g.buffer(.5)) if items[k][0] != net and items[k][1].distance(g) < .5]
                        if any(hv_net(items[k][0]) for k in near): ok = False; break   # battery-side copper is never moved
                        cost += sum(1 for k in near if items[k][1].distance(g) < .2)
                        if best and cost >= best[0]: ok = False; break
                    if ok and (best is None or cost < best[0]): best = (cost, x, y, rot, cy, pd0)
        if best is None: raise SystemExit(f'no place for {ref} near {tgt}')
        cost, x, y, rot, cy, pd0 = best
        out[ref] = [round(x, 3), round(y, 3), rot]
        print(f'{ref:14s} ({x:7.2f}, {y:7.2f}) rot {rot:3d}  cost {cost:5.2f}  target ({tgt[0]:.1f}, {tgt[1]:.1f})', flush=True)
        if cy is not None: cys.append(cy.buffer(ESC if fine_pitch(pd0) else GAP))
        for net, L, g0, tht in pd0: pads.append((net, translate(g0, x, y), tht))
        if ref == 'U_XIAO':
            xc = (x, y)
            f = c.footprint(c.byref[ref]); f.SetPosition(pcb.VECTOR2I(nm(x), nm(y))); f.SetOrientationDegrees(rot)
            xpads = {p.GetNumber(): (mm(p.GetPosition().x), mm(p.GetPosition().y)) for p in f.Pads() if p.GetNumber()}
    (HERE / 'positions.json').write_text(json.dumps(out, indent=1) + '\n')


if __name__ == '__main__':
    main()
