#!/usr/bin/env python3
"""Motor core (pdn): fewer JLC Extended types and the owner's 2026-12-07 decisions, one item at a time.

Owner, 2026-12-07: "core's 39 extended parts: fix this. consult with neon and astra." JLC charges about $3 for each
Extended type per order; Basic and Preferred types carry no fee. Each item edits the sources (pdn/parts.csv,
pdn/netlist.csv) and then the adopted board (tools/out/pdn/pdn.kicad_pcb) in a work folder, checks it with KiCad DRC
and schematic parity after a refill, and is adopted on its own. The board before the first item is in
pdn/superseded/before-core-cuts/.

Items (the records are in pdn/CHANGES.md and pdn/DECISIONS.md):
  handfit  the eleven PA100V22M6X9 radial polymers (C49233038) are fitted by the owner (owner: "sure, i can do
           that"): populate 0, DNP and exclude-from-position on the board, and their pour-joined pads get 0.6 mm
           thermal-relief spokes with a 0.5 mm gap so an ordinary iron heats them.

usage (from electronics/): tools/.venv/bin/python layout/pdn/core_cuts.py ITEM [--sources | --adopt]
  --sources  apply ITEM's parts.csv / netlist.csv edits (idempotent)
  (none)     build ITEM's board in tools/out/pdn/core-cuts-work/ITEM/ from the adopted board and run DRC
  --adopt    copy the work board, sheets and nets into tools/out/pdn/ (needs DRC 0/0/0)
"""
import copy, csv, json, math, shutil, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(E / 'tools'), str(HERE)]
from common import Contract, pcb, dump, pad_shape, shape, LAYERS, LAYER_NAMES
from gen import schematic
from shapely.ops import unary_union

mm, nm = pcb.ToMM, pcb.FromMM
SRC, OUT = E / 'pdn', E / 'tools/out/pdn'
ROOT_WORK = OUT / 'core-cuts-work'                      # ignored by git (tools/.gitignore); gen.py writes only under tools/


def rows(path):
    with path.open(newline='', encoding='utf-8') as f: return list(csv.DictReader(f))


def write(path, head, data):
    with path.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, head, lineterminator='\n'); w.writeheader(); w.writerows(data)


def P(v): return (round(mm(v.x), 3), round(mm(v.y), 3))
def vec(p): return pcb.VECTOR2I(nm(p[0]), nm(p[1]))



# ------------------------------------------------------------------------------------------------ board rework
def rework(c, b, removed=(), moved=None, new=None, refoot_=(), boxed_extra=()):
    """Remove the removed parts and re-place the moved ones (dict ref -> (xy, rot)), add new ones (same form), give
    refoot_ parts their parts.csv land in place; prune the copper this leaves dangling around them (simplify.prune,
    with ground pruned only near the changed parts), and drop copper of nets that no longer exist. The finisher
    (route.route_open) then joins what DRC lists as unconnected."""
    import simplify as S
    moved, new = moved or {}, new or {}
    ref_b = pcb.LoadBoard(str(b.GetFileName()))        # copper already dangling before stays as it was
    before = {S.key(t) for t in ref_b.GetTracks()}
    S.prune(ref_b, set(c.nets), [], boxed=())
    protect = before - {S.key(t) for t in ref_b.GetTracks()}
    box = lambda f, m=2: (lambda bb: (mm(bb.GetX()) - m, mm(bb.GetY()) - m, mm(bb.GetRight()) + m, mm(bb.GetBottom()) + m))(f.GetBoundingBox())
    boxes, nets, ground = list(boxed_extra), set(), []
    for ref in tuple(removed) + tuple(moved):
        f = b.FindFootprintByReference(ref); boxes.append(box(f))
        nets |= {q.GetNetname() for q in f.Pads()}
        ground += [P(q.GetPosition()) for q in f.Pads() if q.GetNetname() == 'PWR_GND']
        b.RemoveNative(f)
    for ref in refoot_:
        f = b.FindFootprintByReference(ref); boxes.append(box(f)); nets |= {q.GetNetname() for q in f.Pads()}
        S.refoot(c, b, ref).SetPath(pcb.KIID_PATH(c.meta_path(ref)))
    fan = sum(S.fanout(b, 'PWR_GND', q) for q in ground)
    live = set(c.nets)
    for t in list(b.GetTracks()):
        if t.GetNetname() and t.GetNetname() not in live: b.RemoveNative(t)
    for z in list(b.Zones()):
        if not z.GetIsRuleArea() and z.GetNetname() and z.GetNetname() not in live: print('  zone of a removed net:', z.GetNetname(), z.GetZoneName())
    nets = {n_ for n_ in nets if n_ in live}
    pcb.ZONE_FILLER(b).Fill(b.Zones())
    pruned = fan + S.prune(b, nets, boxes, protect=protect)
    placed = {}
    for ref, (xy, rot) in {**moved, **new}.items():
        placed[ref] = S.place(c, b, ref, xy, rot, c.meta_path(ref))
    for ref in c.byref:                                 # values and DNP follow parts.csv
        f = b.FindFootprintByReference(ref)
        if f and f.GetValue() != c.byref[ref]['value']: f.SetValue(c.byref[ref]['value'])
    print(f'  rework: removed {len(removed)}, moved {len(moved)}, new {len(new)}, pruned {pruned} copper items')
    return placed


def site(c, b, ref, target, radius=6., rots=(0, 90, 180, 270), step=.25, clear=.2, avoid=(), keep_out=()):
    """Nearest legal place for ref's parts.csv land to target (mm): courtyard clear of every other courtyard and of
    holes and the outline (0.5 mm), pads clear of other nets' tracks, vias and pads by clear. Returns (xy, rot)."""
    from shapely.geometry import box as sbox, Point
    f = c.footprint(c.byref[ref])
    for g in b.GetFootprints(): g.BuildCourtyardCaches()
    crt = lambda g: shape(g.GetCourtyard(pcb.F_CrtYd)) if g.GetCourtyard(pcb.F_CrtYd).OutlineCount() else None
    others = [crt(g) for g in b.GetFootprints() if g.GetReference() not in avoid and crt(g) is not None]
    others = unary_union([o for o in others if o is not None and not o.is_empty])
    edge = b.GetBoardEdgesBoundingBox(); ex0, ey0, ex1, ey1 = mm(edge.GetX()), mm(edge.GetY()), mm(edge.GetRight()), mm(edge.GetBottom())
    holes = unary_union([Point(*P(q.GetPosition())).buffer(mm(q.GetDrillSize().x) / 2 + .5) for g in b.GetFootprints()
                         for q in g.Pads() if q.GetAttribute() == pcb.PAD_ATTRIB_NPTH] or [Point(-99, -99).buffer(.1)])
    cu = {}
    for t in b.GetTracks():
        lay = [pcb.F_Cu] if t.Type() == pcb.PCB_VIA_T else [t.GetLayer()]
        if t.Type() == pcb.PCB_VIA_T: g = Point(*P(t.GetPosition())).buffer(mm(t.GetWidth(pcb.F_Cu)) / 2)
        else:
            from shapely.geometry import LineString
            g = LineString([P(t.GetStart()), P(t.GetEnd())]).buffer(mm(t.GetWidth()) / 2)
        for l in lay: cu.setdefault((l, t.GetNetname()), []).append(g)
    for g in b.GetFootprints():
        for q in g.Pads():
            if q.IsOnLayer(pcb.F_Cu): cu.setdefault((pcb.F_Cu, q.GetNetname()), []).append(pad_shape(q, pcb.F_Cu))
    cu = {k: unary_union(v) for k, v in cu.items()}
    nets = {q.GetNumber(): c.pins[ref, q.GetNumber()]['net'] for q in f.Pads()}
    ko = unary_union([sbox(*k) for k in keep_out]) if keep_out else None
    cands = []
    n = int(radius / step)
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            xy = (round(target[0] + i * step, 3), round(target[1] + j * step, 3))
            if math.dist(xy, target) <= radius: cands.append(xy)
    cands.sort(key=lambda q: math.dist(q, target))
    for xy in cands:
        for rot in rots:
            f.SetPosition(vec(xy)); f.SetOrientationDegrees(rot); f.BuildCourtyardCaches()
            g = crt(f)
            x0, y0, x1, y1 = g.bounds
            if x0 < ex0 + .5 or y0 < ey0 + .5 or x1 > ex1 - .5 or y1 > ey1 - .5: continue
            if g.intersects(others) or g.intersects(holes) or (ko is not None and g.intersects(ko)): continue
            bad = False
            for q in f.Pads():
                ps = pad_shape(q, pcb.F_Cu).buffer(clear)
                for (l, net), geo in cu.items():
                    if l == pcb.F_Cu and net != nets[q.GetNumber()] and ps.intersects(geo): bad = True; break
                if bad: break
            if not bad: return xy, rot
    raise SystemExit(f'no site for {ref} within {radius} mm of {target}')


# ------------------------------------------------------------------------------------------------------ handfit
POLYMERS = ['C_VBUS_BULK_3'] + [f'C_BRAKE_BULK_{k}' for k in range(1, 11)]
HAND_NOTE = ('User fitted, through-hole, hand solder (2026-12-07, owner: "sure, i can do that"): removes the last JLC '
             'through-hole type, its Extended loading fee and the through-hole soldering charge; see HAND-FIT.md. '
             'Fallback: back to populate 1 (JLC fits it). ')
SPOKE, GAP = .6, .5


def sources_handfit():
    path = SRC / 'parts.csv'
    parts = rows(path); head = list(parts[0])
    for r in parts:
        if r['ref'] in POLYMERS and r['populate'] != '0':
            r['populate'] = '0'; r['value'] += ', user fitted'; r['notes'] = HAND_NOTE + r['notes']
    write(path, head, parts)
    print('sources: handfit', len(POLYMERS), 'parts')


def ipc_width(amps, temp=20):
    """IPC-2221 external-layer width (mm) of 2 oz copper for amps at a temp K rise."""
    area = (amps / (.048 * temp ** .44)) ** (1 / .725)
    return area / (2 * 1.378) * .0254


def pad_connections(b, refs):
    """Width of own-net copper crossed by a loop 0.25 mm outside each pad (inside the relief gap), per layer, and its
    2 oz equivalent (outer layers 2 oz, inner 1 oz)."""
    cu, out = {}, {}
    for r in refs:
        f = b.FindFootprintByReference(r); res = []
        for p in f.Pads():
            n = p.GetNetname()
            if not n or n.startswith('unconnected'): continue
            per = []
            for li, l in enumerate(LAYERS):
                if (n, li) not in cu:
                    g = [shape(z.GetFilledPolysList(l)) for z in b.Zones()
                         if not z.GetIsRuleArea() and z.GetNetname() == n and z.IsOnLayer(l)]
                    cu[n, li] = unary_union([x for x in g if not x.is_empty]) if g else None
                c = cu[n, li]; loop = pad_shape(p, l).buffer(.25).exterior.buffer(.005)
                per.append(0. if c is None or c.is_empty else round(c.intersection(loop).area / .01, 2))
            res.append(dict(pad=p.GetNumber(), net=n, by_layer=dict(zip(LAYER_NAMES, per)),
                            equivalent_2oz_mm=round(sum(w * (1 if li in (0, 5) else .5) for li, w in enumerate(per)), 2)))
        out[r] = res
    return out


def board_handfit(c, b, work):
    # Before: every ground pin already had the planes' 0.6 mm relief except C_VBUS_BULK_3 pin 2 (solid to all six
    # layers); the + pins were solid to F.Cu (2 oz) and In3 (C_BRAKE_BULK_1/2) or to In1 and In4 (C_BRAKE_BULK_4..10).
    # Those get spokes. C_BRAKE_BULK_3 and C_VBUS_BULK_3 pin 1 join one 1 oz inner pour only and solder easily, as the
    # 47 uF cans' + pins (HAND-FIT.md); relieving C_VBUS_BULK_3 pin 1 left its narrow In1 neck without a spoke.
    keep = {('C_BRAKE_BULK_3', '1'), ('C_VBUS_BULK_3', '1')}
    done = []
    for ref in POLYMERS:
        f = b.FindFootprintByReference(ref)
        f.SetValue(c.byref[ref]['value'])
        f.SetAttributes(f.GetAttributes() | pcb.FP_DNP | pcb.FP_EXCLUDE_FROM_POS_FILES)
        for p in f.Pads():
            if p.GetAttribute() != pcb.PAD_ATTRIB_PTH or (ref, p.GetNumber()) in keep: continue
            if p.GetNetname() == 'PWR_GND' and ref != 'C_VBUS_BULK_3': continue     # already the planes' relief
            p.SetLocalZoneConnection(pcb.ZONE_CONNECTION_THERMAL)
            p.SetLocalThermalSpokeWidthOverride(nm(SPOKE)); p.SetThermalGap(nm(GAP))
            if ref == 'C_VBUS_BULK_3': p.SetThermalSpokeAngleDegrees(45)          # In4 tracks leave room at 45 deg
            done.append(f'{ref}.{p.GetNumber()}')
    return dict(relieved=done)


def check_handfit(b, work):
    conn = pad_connections(b, POLYMERS)
    # D88/P45: worst can ripple 108 % of the 2.6 A rating at the tolerance corner, 2.8 A
    need = round(ipc_width(2.8), 2)
    for r, res in conn.items():
        print(f'{r:16s} need {need} mm  ' + '  '.join(f"{x['pad']}:{x['net'][:12]} {x['equivalent_2oz_mm']}" for x in res))
    dump(work / 'polymer-pads.json', dict(spoke_mm=SPOKE, gap_mm=GAP, ripple_a=2.8, need_2oz_mm=need, pads=conn))
    return min(x['equivalent_2oz_mm'] for r, res in conn.items() for x in res if (r, x['pad']) != ('C_VBUS_BULK_3', '1')) >= need


HANDFIT_DRU = ('(rule "hand-fit core polymer ground pin: In4 tracks leave room for one spoke; five other layers carry it"\n'
               '  (condition "A.memberOfFootprint(\'C_VBUS_BULK_3\') || B.memberOfFootprint(\'C_VBUS_BULK_3\')")\n'
               '  (constraint min_resolved_spokes 1))\n')

# ---------------------------------------------------------------------------------------------------------- gh3
GH3 = 'Connector_JST:JST_GH_SM03B-GHS-TB_1x03-1MP_P1.25mm_Horizontal'
GH3_NOTE = ('pin 1 MASTER_CONTACT, pin 2 LED (+5V_PRI through R_BTN_LED 1 kohm and D_BTN_LED, about 2.3 mA into a red '
            'LED to pin 3, lit while the master is on), pin 3 ground: an external momentary normally open button from '
            'pin 1 to pin 3, and its lamp, if any, from pin 2 to pin 3. Owner 2026-12-07: "proceed with the jst gh 3 pin". '
            'Same genuine JST type as J_ESTOP, so no added fee. Cross-plugging is harmless (D104): the E-stop lead here '
            'joins pins 1 and 2, and D_BTN_LED blocks MASTER_CONTACT (about 15 V idle) from the LED feed, so there is '
            'no press; the button lead in J_ESTOP joins ARM_LOOP_B to the open pin 3 when pressed and puts its lamp '
            'from LOOP_SENSE to the open pin, so the loop stays open and the motors cannot arm. The 4-pin battery lead '
            'fits neither 3-pin socket. Mating face at the board edge; print beside it: POWER BTN. Lead: pre-crimped '
            'GH 1.25 wires in a GHR-03V-S housing. Fallback (PARTS-ALTERNATIVES.csv): C54582898 XY-SM03B-GHS-TB '
            '(Extended, 3,142 in stock; XY-SM03B: GH-compatible; check housing fit)')
GH3_NEW = {
    'R_BTN_LED': (dict(value='1kohm 1%', mpn='0603WAF1001T5E', lcsc='C21190', footprint='Resistor_SMD:R_0603_1608Metric',
                       subsystem='AUX', populate='1', **{'class': 'Basic'},
                       notes='Power-button lamp feed from +5V_PRI: (5 - 0.7 - 2.0) V / 1 kohm = 2.3 mA into a red LED; '
                             '5 mA and 25 mW if pin 2 is shorted to ground. Fallback (PARTS-ALTERNATIVES.csv): C21190 '
                             'is Basic; any 1 kohm 0603'),
                  [('1', '1', '+5V_PRI'), ('2', '2', 'BTN_LED_A')]),
    'D_BTN_LED': (dict(value='1N4148WS', mpn='1N4148WS', lcsc='C2128', footprint='Diode_SMD:D_SOD-323', subsystem='AUX',
                       populate='1', **{'class': 'Basic'},
                       notes='Blocks the power-button lamp feed: an E-stop lead plugged into J_MASTER_PWR joins '
                             'MASTER_CONTACT (about 15 V idle) to pin 2; the diode keeps the 5 V feed from pulling it '
                             'down, so no press is seen. The board\'s D_OFF_EDGE type. Fallback (PARTS-ALTERNATIVES.csv): as '
                             'D_OFF_EDGE: C437156 1N4148WS (Preferred, 859,431 in stock)'),
                  [('1', 'K', 'BTN_LED'), ('2', 'A', 'BTN_LED_A')]),
}


def sources_gh3():
    parts = rows(SRC / 'parts.csv'); head = list(parts[0])
    nl = rows(SRC / 'netlist.csv'); nhead = list(nl[0])
    for r in parts:
        if r['ref'] == 'J_MASTER_PWR':
            r.update(value='JST GH 3 right angle: external momentary power button and lamp', mpn='SM03B-GHS-TB(LF)(SN)',
                     lcsc='C514175', footprint=GH3, notes=GH3_NOTE)
    parts = [r for r in parts if r['ref'] not in GH3_NEW] + [dict(ref=ref, **row) for ref, (row, _) in GH3_NEW.items()]
    nl = [r for r in nl if r['ref'] not in ('J_MASTER_PWR', *GH3_NEW)]
    nl += [dict(ref='J_MASTER_PWR', pad=a, pin_name=b_, net=n_) for a, b_, n_ in
           (('1', 'PUSH', 'MASTER_CONTACT'), ('2', 'LED', 'BTN_LED'), ('3', 'GROUND', 'PWR_GND'), ('MP', 'mount', ''))]
    for ref, (_, pins) in GH3_NEW.items():
        nl += [dict(ref=ref, pad=a, pin_name=b_, net=n_) for a, b_, n_ in pins]
    write(SRC / 'parts.csv', head, parts); write(SRC / 'netlist.csv', nhead, nl)
    print('sources: gh3')


def board_gh3(c, b, work):
    # The 3-pin plug is 1.25 mm wider than the 2-pin one: its courtyard needs 8.3 mm between SW_ONBOARD_MASTER_PWR
    # (east edge 59.99) and the LED_MASTER / C_RAC / R_LED_M1 column (west edges 68.22-68.28), which had 8.23 mm.
    # The plug keeps its row on the south edge, its west courtyard edge 0.03 mm from the switch's, and the three small
    # parts are placed again east of it, nearest their old places, with the two new lamp-feed parts.
    old = b.FindFootprintByReference('J_MASTER_PWR')
    y = mm(old.GetPosition().y)
    f = c.footprint(c.byref['J_MASTER_PWR']); f.SetPosition(vec((0, y))); f.BuildCourtyardCaches()
    g = shape(f.GetCourtyard(pcb.F_CrtYd)); dx = 60.02 - g.bounds[0]
    olds = {r: (P(b.FindFootprintByReference(r).GetPosition()), b.FindFootprintByReference(r).GetOrientationDegrees())
            for r in ('LED_MASTER', 'C_RAC', 'R_LED_M1')}
    placed = rework(c, b, removed=tuple(olds), moved={'J_MASTER_PWR': ((round(dx, 3), y), 0)})
    nc_nets(c, b, placed['J_MASTER_PWR'], work)
    clear_under(c, b, placed['J_MASTER_PWR'])
    new = {}
    for ref, target, rots in (('LED_MASTER', olds['LED_MASTER'][0], (0, 180)), ('C_RAC', olds['C_RAC'][0], (0, 90, 180, 270)),
                              ('R_LED_M1', olds['R_LED_M1'][0], (90, 270, 0, 180)),
                              ('D_BTN_LED', (65.0, 108.6), (0, 90, 180, 270)), ('R_BTN_LED', (65.0, 108.6), (0, 90, 180, 270))):
        texts = [(60.77, 108.06, 68.83, 109.64), (71.6, 107.04, 73.24, 115.36)] if 'BTN' in ref else []  # 'POWER BTN', 'MASTER ON'
        new[ref] = site(c, b, ref, target, radius=25 if ref == 'R_BTN_LED' else 16, rots=rots, keep_out=texts)
        S_place(c, b, ref, *new[ref])
        print('  ', ref, 'at', new[ref])
    return dict(new=new)


def clear_under(c, b, f, clear=.25):
    """Remove other nets' tracks and vias that a newly placed part's pads would hit (with the hole rule for vias),
    then prune what that leaves dangling; the finisher routes those nets again."""
    import simplify as S
    from shapely.geometry import LineString, Point
    pads = [(q.GetNetname(), pad_shape(q, pcb.F_Cu)) for q in f.Pads()]
    gone, nets = [], set()
    for t in b.GetTracks():
        if t.Type() == pcb.PCB_VIA_T:
            g = Point(*P(t.GetPosition())).buffer(mm(t.GetWidth(pcb.F_Cu)) / 2 + .1)
        elif t.GetLayer() == pcb.F_Cu:
            g = LineString([P(t.GetStart()), P(t.GetEnd())]).buffer(mm(t.GetWidth()) / 2)
        else: continue
        if any(n_ != t.GetNetname() and ps.buffer(clear).intersects(g) for n_, ps in pads):
            gone.append(t); nets.add(t.GetNetname())
    for t in gone: b.RemoveNative(t)
    pcb.ZONE_FILLER(b).Fill(b.Zones())
    n = S.prune(b, nets, [])
    print(f'  cleared {len(gone)} items of {sorted(nets)} under {f.GetReference()}, pruned {n}')


def nc_nets(c, b, f, work):
    """Unconnected pads (mounting pads) take the schematic's no-connect net names, for parity."""
    names = {(r['ref'], r['pad']): r['kicad_net'] for r in json.loads((work / 'nc-map.json').read_text())}
    seen = {}
    for q in sorted(f.Pads(), key=lambda q: P(q.GetPosition())):
        n_ = names.get((f.GetReference(), q.GetNumber()))
        if n_ and sum(1 for x in f.Pads() if x.GetNumber() == q.GetNumber()) > 1:      # KiCad suffixes repeated pads
            seen[n_] = seen.get(n_, 0) + 1; n_ = f'{n_}_{seen[n_]}'
        if n_ and not q.GetNetname():
            if not b.FindNet(n_): b.Add(pcb.NETINFO_ITEM(b, n_))
            q.SetNet(b.FindNet(n_))


def S_place(c, b, ref, xy, rot):
    import simplify as S
    return S.place(c, b, ref, xy, rot, c.meta_path(ref))


# ---------------------------------------------------------------------------------------------------- fet3 (+ item 4)
# Owner 2026-12-08 on OVERLOAD-OPTIONS.md: "go with D": a third HYG015N10NS1TA per stage, each with its own gate
# resistor, so the busiest transistor carries 2/3 of the 2+2 share and lasts the longest overload wait at the highest
# short trip. Owner 2026-12-07 (item 4): the TMP1075 goes and the INA237's die sensor takes its job; the TMP1075 sat
# where the third high-side transistor now goes, and the INA237 at (33, 62.5) ends up about 9 mm from Q_ID_3's tab.
FET3 = {'Q_HS_3': ((38.5, 46.6), -90), 'Q_ID_3': ((38.5, 73.6), 90)}      # 11.25 mm west of Q_x_1, inside the heatsink
FET3_DX = 38.5 - 49.75
# Same-net extensions of the four power bands (x 37.5-68) west over the new transistors' pads.
FET3_ZONES = {'VBUS_MOTOR': (39.4, 44.2), 'HS_DRAIN_NODE': (44.2, 54.0), 'VBAT_PROT': (66.5, 75.2), 'VBAT_RAW': (75.2, 81.0)}
FET3_X = (33.2, 37.6)
ITEM4_GONE = ('U_PDN_TEMP', 'C_TMP')


def sources_fet3():
    parts = rows(SRC / 'parts.csv'); head = list(parts[0])
    nl = rows(SRC / 'netlist.csv'); nhead = list(nl[0])
    by = {r['ref']: r for r in parts}
    parts = [r for r in parts if r['ref'] not in ITEM4_GONE + ('Q_ID_3', 'Q_HS_3', 'R_ID_G3', 'R_HS_G3')]
    nl = [r for r in nl if r['ref'] not in ITEM4_GONE + ('Q_ID_3', 'Q_HS_3', 'R_ID_G3', 'R_HS_G3')]
    for st in ('ID', 'HS'):
        for a, b_ in ((f'Q_{st}_1', f'Q_{st}_3'), (f'R_{st}_G1', f'R_{st}_G3')):
            parts.append(dict(by[a], ref=b_))
            for r in rows(SRC / 'netlist.csv'):
                if r['ref'] == a:
                    nl.append(dict(r, ref=b_, net=r['net'].replace('_Q1', '_Q3')))
    write(SRC / 'parts.csv', head, parts); write(SRC / 'netlist.csv', nhead, nl)
    print('sources: fet3 and item 4')


def extend_zone(b, z, rect):
    """Grow power zone z by rect (x0, y0, x1, y1): its outline becomes the union (same layers, priority, settings)."""
    from shapely.geometry import Polygon, box as sbox
    ol = z.Outline(); assert ol.OutlineCount() == 1
    c0 = ol.Outline(0)
    poly = Polygon([(mm(c0.CPoint(i).x), mm(c0.CPoint(i).y)) for i in range(c0.PointCount())])
    u = poly.union(sbox(*rect)).simplify(.001)
    ol.RemoveAllContours(); ol.NewOutline()
    for x, y in list(u.exterior.coords)[:-1]: ol.Append(nm(round(x, 4)), nm(round(y, 4)))


def gnd_via(b, pad, net='PWR_GND'):
    """One 0.6/0.3 via 0.9-1.5 mm from pad, clear of other nets' copper on every layer by 0.25 mm and of other holes,
    with nothing between it and the pad, so the pour around the pad joins it (no track: some pours are no-track areas)."""
    from shapely.geometry import LineString, Point
    px, py = P(pad.GetPosition())
    other = []
    for t in b.GetTracks():
        if t.GetNetname() == net: 
            if t.Type() == pcb.PCB_VIA_T: other.append(Point(*P(t.GetPosition())).buffer(.3))   # hole to hole
            continue
        other.append(Point(*P(t.GetPosition())).buffer(mm(t.GetWidth(pcb.F_Cu)) / 2) if t.Type() == pcb.PCB_VIA_T
                     else LineString([P(t.GetStart()), P(t.GetEnd())]).buffer(mm(t.GetWidth()) / 2))
    for f in b.GetFootprints():
        for q in f.Pads():
            if q.GetNetname() != net or q.GetAttribute() == pcb.PAD_ATTRIB_NPTH:
                other += [pad_shape(q, l) for l in (pcb.F_Cu, pcb.B_Cu) if q.IsOnLayer(l)]
    other = unary_union(other)
    for r in (.9, 1.1, 1.3, 1.5):
        for k in range(16):
            a = k * math.pi / 8
            xy = (round(px + r * math.cos(a), 2), round(py + r * math.sin(a), 2))
            if Point(*xy).buffer(.3 + .25).intersects(other): continue
            if LineString([(px, py), xy]).buffer(.15 + .2).difference(pad_shape(pad, pcb.F_Cu).buffer(.05)).intersects(other): continue
            v = pcb.PCB_VIA(b); v.SetPosition(vec(xy)); v.SetWidth(nm(.6)); v.SetDrill(nm(.3)); v.SetNet(b.FindNet(net))
            v.SetLayerPair(pcb.F_Cu, pcb.B_Cu); b.Add(v)
            print('  ground via for', pad.GetParentFootprint().GetReference(), 'at', xy)
            return xy
    raise SystemExit(f'no ground via beside {pad.GetParentFootprint().GetReference()}')


def board_fet3(c, b, work):
    """Q_x_3 11.25 mm west of Q_x_1, with Q_x_1's drain-tab and source via fields, its gate resistor in the same place
    relative to it and the same short gate track; the four power bands grow west over the new pads. Parts in the way
    are placed again nearby; other nets' copper that the new pads, vias or the grown F.Cu pours hit is removed, and
    the finisher routes those nets again."""
    import simplify as S
    from shapely.geometry import box as sbox, LineString, Point
    gates = {'R_HS_G3': ((44.65, 38.2), -90), 'R_ID_G3': ((34.3, 82.2), 90)}   # Q_HS_1/R_HS_G1 pattern, clear of Q_CHOP
    placed_new = {**FET3, **gates}
    new_crt = []
    for ref, (xy, rot) in placed_new.items():
        f = c.footprint(c.byref[ref]); f.SetPosition(vec(xy)); f.SetOrientationDegrees(rot); f.BuildCourtyardCaches()
        new_crt.append(shape(f.GetCourtyard(pcb.F_CrtYd)))
    blocked = unary_union(new_crt)
    keep = {}
    for g in b.GetFootprints():
        g.BuildCourtyardCaches()
        if g.GetReference() in ITEM4_GONE: continue
        cr = g.GetCourtyard(pcb.F_CrtYd)
        if cr.OutlineCount() and shape(cr).intersects(blocked):
            keep[g.GetReference()] = (P(g.GetPosition()), g.GetOrientationDegrees(), g.GetAttributes())
    print('  in the way:', sorted(keep))
    rects = {n_: (FET3_X[0], y0, FET3_X[1], y1) for n_, (y0, y1) in FET3_ZONES.items()}
    zones = [b.GetArea(i) for i in range(b.GetAreaCount())]
    for z in zones:
        bb = z.GetBoundingBox()
        if z.GetNetname() in rects and abs(mm(bb.GetX()) - 37.5) < .05 and abs(mm(bb.GetRight()) - 68.0) < .05:
            extend_zone(b, z, rects[z.GetNetname()])
    for z in zones:                                 # the TMP1075's own ground islands (P10) go with it
        if z.GetZoneName() == 'TMP1075 thermal ground': b.RemoveNative(z)
    placed = rework(c, b, removed=ITEM4_GONE + tuple(keep), new=placed_new)
    # Q_x_1's via fields in its source and drain pads, copied 11.25 mm west.
    newvias = []
    holes = [P(t.GetPosition()) for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T]
    for st in ('HS', 'ID'):
        f1 = b.FindFootprintByReference(f'Q_{st}_1')
        own = [(q.GetNetname(), pad_shape(q, pcb.F_Cu)) for q in f1.Pads() if q.GetNumber() in ('2', '3')]
        for t in list(b.GetTracks()):
            if t.Type() != pcb.PCB_VIA_T: continue
            x, y = P(t.GetPosition())
            if any(n_ == t.GetNetname() and ps.contains(Point(x, y)) for n_, ps in own):
                xy3 = (round(x + FET3_DX, 3), y)
                if any(math.dist(xy3, h) < .6 for h in holes): continue      # a via already there (hole to hole)
                v = pcb.PCB_VIA(b); v.SetPosition(vec(xy3)); v.SetWidth(t.GetWidth(pcb.F_Cu))
                v.SetDrill(t.GetDrillValue()); v.SetNet(t.GetNet()); v.SetViaType(t.GetViaType())
                v.SetLayerPair(pcb.F_Cu, pcb.B_Cu); b.Add(v); newvias.append(v)
    print('  copied', len(newvias), 'tab and source vias')
    # Gate tracks as Q_x_1's, and R_HS_G3's tie to the In2 HS_GATE_COMMON run at y 37.38 (as R_HS_G1's via at 56.45).
    cu = []
    def track(net, pts, w, layer=pcb.F_Cu):
        for a_, d_ in zip(pts, pts[1:]):
            t = pcb.PCB_TRACK(b); t.SetStart(vec(a_)); t.SetEnd(vec(d_)); t.SetWidth(nm(w)); t.SetLayer(layer)
            t.SetNet(b.FindNet(net)); b.Add(t); cu.append(t)
    gp = lambda r, n_: P(next(q for q in placed[r].Pads() if q.GetNumber() == n_).GetPosition())
    track('HS_GATE_Q3', [gp('Q_HS_3', '1'), (gp('Q_HS_3', '1')[0], 39.62), gp('R_HS_G3', '2')], .3)
    track('ID_GATE_Q3', [gp('Q_ID_3', '1'), gp('R_ID_G3', '2')], .3)
    track('ID_GATE', [gp('R_ID_G3', '1'), (gp('R_ID_G3', '1')[0], 83.25), (46.0, 83.25)], .2)
    via_xy = (45.75, 37.38)
    v = pcb.PCB_VIA(b); v.SetPosition(vec(via_xy)); v.SetWidth(nm(.6)); v.SetDrill(nm(.3)); v.SetNet(b.FindNet('HS_GATE_COMMON'))
    v.SetLayerPair(pcb.F_Cu, pcb.B_Cu); b.Add(v); newvias.append(v)
    track('HS_GATE_COMMON', [gp('R_HS_G3', '1'), via_xy], .3)
    # Other nets' copper hit by the new pads, vias and tracks (all layers for vias), or lying in the grown F.Cu pours.
    hit = [(n_, pad_shape(q, pcb.F_Cu).buffer(.25), True) for r in placed_new for q in placed[r].Pads() for n_ in [q.GetNetname()]]
    hit += [(v_.GetNetname(), Point(*P(v_.GetPosition())).buffer(.6), False) for v_ in newvias]
    hit += [(t.GetNetname(), LineString([P(t.GetStart()), P(t.GetEnd())]).buffer(mm(t.GetWidth()) / 2 + .25), True) for t in cu]
    hit += [(n_, sbox(*r), False) for n_, r in rects.items()]       # other nets' tracks would split the grown pours
    mine = {x.m_Uuid.AsString() for x in newvias + cu}
    gone, nets = [], set()
    for t in b.GetTracks():
        if t.m_Uuid.AsString() in mine: continue
        isvia = t.Type() == pcb.PCB_VIA_T
        g = (Point(*P(t.GetPosition())).buffer(mm(t.GetWidth(pcb.F_Cu)) / 2 + .05) if isvia
             else LineString([P(t.GetStart()), P(t.GetEnd())]).buffer(mm(t.GetWidth()) / 2))
        onF = isvia or t.GetLayer() == pcb.F_Cu
        if any(n_ != t.GetNetname() and (onF or not fonly) and g.intersects(h) for n_, h, fonly in hit):
            gone.append(t); nets.add(t.GetNetname())
    for t in gone: b.RemoveNative(t)
    # The controller's SRC pin (13) ran on In2 north through the new drain pour to the source band; it now turns at
    # (38.4, 58.85) to the boot capacitors' VBUS_MOTOR via at (37.25, 54.55), which sits on the west B.Cu VBUS_MOTOR pour.
    for t in b.GetTracks():
        if (t.Type() != pcb.PCB_VIA_T and t.GetNetname() == 'VBUS_MOTOR' and t.GetLayer() == pcb.In2_Cu
                and math.dist(P(t.GetStart()), (41.375, 58.85)) < .01):
            t.SetEnd(vec((38.4, 58.85)))
    track('VBUS_MOTOR', [(38.4, 58.85), (37.25, 57.7), (37.25, 54.55)], .3, pcb.In2_Cu)
    pcb.ZONE_FILLER(b).Fill(b.Zones())
    n = S.prune(b, nets, [])
    print(f'  removed {len(gone)} copper items of {sorted(nets)}; pruned {n}')
    new = {}
    fixed = {'C_HS_VIN': ((42.0, 64.85), 270),    # VS bypass: 0.45 mm north of where it was, VS pin toward the VS via
             'R_INA_FILT_N': ((45.32, 54.85), 180)}  # IN- filter resistor: sense end east (shunt), filtered end west (C_INA_DIFF)
    for ref, (xy, rot, attrs) in sorted(keep.items()):
        new[ref] = fixed.get(ref) or site(c, b, ref, xy, radius=14, rots=(rot, 0, 90, 180, 270), keep_out=[r for r in rects.values()])
        f = S_place(c, b, ref, *new[ref]); f.SetAttributes(attrs); print('  ', ref, 'at', new[ref])
        if ref in fixed: clear_under(c, b, f)
    # C_HS_VIN (VS bypass) turned so its VS pin faces the VS via at (41.4, 62.9), 0.45 mm north of where it was.
    cv = next(q for q in b.FindFootprintByReference('C_HS_VIN').Pads() if q.GetNumber() == '1')
    track('HS_VIN_KELVIN', [P(cv.GetPosition()), (41.4, 62.9)], .25)
    # R_INA_FILT_N: filtered end to C_INA_DIFF pin 2 on F.Cu; sense end by a via down to the shunt's S- Kelvin run on
    # In1 (y 59.4, shunt to the controller's CS- via), which it joins as a T (no current flows in the Kelvin line).
    rn = {q.GetNumber(): P(q.GetPosition()) for q in b.FindFootprintByReference('R_INA_FILT_N').Pads()}
    cd = {q.GetNumber(): P(q.GetPosition()) for q in b.FindFootprintByReference('C_INA_DIFF').Pads()}
    track('INA_IN_MINUS_FILT', [rn['2'], cd['2']], .2)
    kv = (rn['1'][0], round(rn['1'][1] + 1.25, 3))
    v = pcb.PCB_VIA(b); v.SetPosition(vec(kv)); v.SetWidth(nm(.6)); v.SetDrill(nm(.3)); v.SetNet(b.FindNet('HS_SENSE_KELVIN'))
    v.SetLayerPair(pcb.F_Cu, pcb.B_Cu); b.Add(v)
    track('HS_SENSE_KELVIN', [rn['1'], kv], .2)
    track('HS_SENSE_KELVIN', [kv, (45.3, kv[1] + .75), (45.3, 59.4)], .2, pcb.In1_Cu)   # west of the HS_TMR via (46.0, 58.9)
    # C_VCHOP's ground pin sits on an F.Cu ground island at its new place: one ground via beside it.
    gnd_via(b, next(q for q in b.FindFootprintByReference('C_VCHOP').Pads() if q.GetNetname() == 'PWR_GND'))
    # The battery-entry no-track area ended at the old band edge (x 37.5); it now ends west of Q_ID_3 (x 33.0) so
    # Q_ID_3's gate track and resistor sit outside it, and the entry pour up to the transistor stays unbroken.
    for i in range(b.GetAreaCount()):
        z = b.GetArea(i)
        if z.GetIsRuleArea() and z.GetZoneName() == 'No tracks: VBAT_RAW entry':
            ol = z.Outline()
            for k in range(ol.TotalVertices()):
                q = ol.CVertex(k)
                if abs(mm(q.x) - 37.5) < .01: ol.SetVertex(k, pcb.VECTOR2I(nm(33.0), q.y))
    return dict(new=new)



# ------------------------------------------------------------------------------------------------------- brake (fee)
# Fee cuts in and around the brake: same lands except three added 0603 parts. Each keeps its function and limit:
#  D_TVS_* 5 kW 5.0SMDJ60CA -> 3 kW SMDJ60CA (Preferred): same 60 V standoff, 66.7-73.7 V breakdown and SMC land; the
#    pair's slope rises from 0.224 to 0.373 ohm, which verify.py P08 and sim.py now take from the part.
#  Q_VCHOP PZTA42 (300 V) -> BCP56-16 (80 V, 1.33 W, Preferred, same SOT-223 pinout): VCE is at most the motor rail
#    less 14.3 V.
#  C_CB 820 pF C0G (7 in stock) -> two Basic 330 pF C0G in parallel (660 pF, 5 %).
#  R_CB_T2 8.87k 0.1 % -> the board's 10k 0.1 % (C95204), with the board's Basic 100 ohm (R_CB_TRIM) under R_CB_B:
#    the fixed brake divider keeps its ratio (110k / 10.1k against 108.87k / 10k).
#  R_CHOP_HYS 6.2M -> 5.1M (Preferred) + the board's Basic 1M (R_CHOP_HYS_2) in series, 6.1M; the 1M sits on the
#    driver-output route, where there is room (CHOP_HYS_M is a slow node: its far end feeds the 660 pF through 5.1M).
BRAKE_FB = 'Fallback: see PARTS-ALTERNATIVES.csv'
BRAKE_SWAP = {
    'D_TVS': dict(value='SMDJ60CA bidirectional', mpn='SMDJ60CA', lcsc='C42394438', **{'class': 'Preferred'},
                  notes='3 kW, 60 V standoff, 66.7-73.7 V breakdown, 96.8 V at 31 A: 0.745 ohm slope each, used by '
                        'verify.py P08 and sim.py. Replaces the 5 kW 5.0SMDJ60CA (Extended) on the same SMC land (P54)'),
    'Q_VCHOP': dict(value='BCP56-16 80V NPN', mpn='BCP56-16', lcsc='C41375109', **{'class': 'Preferred'},
                    notes='80 V VCEO, 1 A, 1.33 W at 25 C, SOT-223 B-C(tab)-E as the PZTA42 it replaces (P54). VCE is the '
                          'motor rail less 14.3 V: 66.8 V at the 81.1 V hot clamp knee. Fallback: C82085 PZTA42T1G '
                          '(Extended, 300 V)'),
    'C_CB': dict(value='330pF 50V C0G 5%', mpn='CL10C331JB8NNNC', lcsc='C1664', **{'class': 'Basic'},
                 notes='Brake sense filter, one of two in parallel with C_CB_2 (660 pF, 5 %, C0G holds it over temperature '
                       'and bias); sets the brake switching rate (sim.py). Replaces the 820 pF C519474, 7 in stock (P54)'),
    'R_CB_T2': dict(value='10kohm 0.1%', mpn='RT0603BRD0710KL', lcsc='C95204', **{'class': 'Extended'},
                    notes='Fixed brake level, top leg with R_CB_T1: 110k over R_CB_B + R_CB_TRIM 10.1k keeps the old '
                          '108.87k / 10k ratio (P54); the board\'s R_CB_B type. Fallback (PARTS-ALTERNATIVES.csv): as R_CB_B'),
    'R_CHOP_HYS': dict(value='5.1Mohm 1%', mpn='0603WAF5104T5E', lcsc='C13320', **{'class': 'Preferred'},
                       notes='Brake comparator hysteresis, comparator end of the 6.1M leg with R_CHOP_HYS_2 (P54; was one '
                             '6.2M; 5.1M alone gives 0.31 V, more than the tracking level clears a 30 V pack). Fallback: '
                             'C2906532 6.2M alone'),
}
BRAKE_NEW = {
    'C_CB_2': (dict(value='330pF 50V C0G 5%', mpn='CL10C331JB8NNNC', lcsc='C1664', footprint='Capacitor_SMD:C_0603_1608Metric',
                    subsystem='CHOPPER', populate='1', **{'class': 'Basic'}, notes='Brake sense filter, parallel with C_CB (P54)'),
               [('1', '1', 'VBUS_SNS'), ('2', '2', 'PWR_GND')]),
    'R_CB_TRIM': (dict(value='100ohm 1%', mpn='0603WAF1000T5E', lcsc='C22775', footprint='Resistor_SMD:R_0603_1608Metric',
                       subsystem='CHOPPER', populate='1', **{'class': 'Basic'},
                       notes='Fixed brake level trim under R_CB_B (P54): 1 % of 100 ohm is 0.01 % of the leg'),
                  [('1', '1', 'CB_B_LO'), ('2', '2', 'PWR_GND')]),
    'R_CHOP_HYS_2': (dict(value='1Mohm 1%', mpn='0603WAF1004T5E', lcsc='C22935', footprint='Resistor_SMD:R_0603_1608Metric',
                          subsystem='CHOPPER', populate='1', **{'class': 'Basic'},
                          notes='Brake comparator hysteresis, driver end of the 6.1M leg with R_CHOP_HYS (P54); the board\'s '
                                'R_ARM_PD type'),
                     [('1', '1', 'CHOP_DRV_OUT'), ('2', '2', 'CHOP_HYS_M')]),
}
BRAKE_RENET = {('R_CB_B', '2'): 'CB_B_LO', ('R_CHOP_HYS', '1'): 'CHOP_HYS_M'}


def sources_brake():
    parts = rows(SRC / 'parts.csv'); head = list(parts[0])
    nl = rows(SRC / 'netlist.csv'); nhead = list(nl[0])
    for r in parts:
        k = 'D_TVS' if r['ref'].startswith('D_TVS_') else r['ref']
        if k in BRAKE_SWAP: r.update(BRAKE_SWAP[k])
    parts = [r for r in parts if r['ref'] not in BRAKE_NEW] + [dict(ref=ref, **row) for ref, (row, _) in BRAKE_NEW.items()]
    nl = [r for r in nl if r['ref'] not in BRAKE_NEW]
    for r in nl:
        if (r['ref'], r['pad']) in BRAKE_RENET: r['net'] = BRAKE_RENET[r['ref'], r['pad']]
    for ref, (_, pins) in BRAKE_NEW.items():
        nl += [dict(ref=ref, pad=a, pin_name=b_, net=n_) for a, b_, n_ in pins]
    write(SRC / 'parts.csv', head, parts); write(SRC / 'netlist.csv', nhead, nl)
    print('sources: brake')


def board_brake(c, b, work):
    """R_CB_B keeps its place with pad 2 on CB_B_LO (its old ground copper there is cleared); C_CB_2 and R_CB_TRIM take
    the nearest legal sites. R_CHOP_HYS stays as it is: R_CHOP_HYS_2 is spliced into the existing driver-output run on
    B.Cu at x 20.3 (no 0603 site within 16 mm of R_CHOP_HYS), and the run from there to R_CHOP_HYS becomes CHOP_HYS_M."""
    from shapely.geometry import Point
    keep = {r: (P(b.FindFootprintByReference(r).GetPosition()), b.FindFootprintByReference(r).GetOrientationDegrees())
            for r in ('R_CB_B', 'C_CB')}
    placed = rework(c, b, moved={'R_CB_B': keep['R_CB_B']})     # the swapped parts keep land and copper; values follow
    clear_under(c, b, placed['R_CB_B'])
    new = {}
    for ref, near in (('C_CB_2', 'C_CB'), ('R_CB_TRIM', 'R_CB_B')):
        # 8 mm finds nothing for the trim (simplify.py found the same). CB_B_LO is DC, 100 ohm above ground, so a longer
        # track costs nothing; the second filter capacitor stays within 10 mm of C_CB, on the node it filters.
        new[ref] = site(c, b, ref, keep[near][0], radius=10 if ref == 'C_CB_2' else 25,
                        keep_out=[(31.4, 108.5, 34.6, 110.3)])           # the 'ARM' silk label
        f_ = S_place(c, b, ref, *new[ref]); print('  ', ref, 'at', new[ref])
        f_.BuildCourtyardCaches(); cy = shape(f_.GetCourtyard(pcb.F_CrtYd)).bounds
        for d in b.GetDrawings():                       # a silk label it covers moves west, clear of the courtyard
            if hasattr(d, 'GetText') and d.GetLayer() == pcb.F_SilkS:
                bb = d.GetBoundingBox(); x0, y0, x1, y1 = mm(bb.GetX()), mm(bb.GetY()), mm(bb.GetRight()), mm(bb.GetBottom())
                if x0 < cy[2] and cy[0] < x1 and y0 < cy[3] and cy[1] < y1:
                    d.Move(vec((-(x1 - cy[0] + .2), 0))); print('   moved silk', repr(d.GetText()), 'west', round(x1 - cy[0] + .2, 2), 'mm')
        pcb.ZONE_FILLER(b).Fill(b.Zones())
        gnd_via(b, next(q for q in f_.Pads() if q.GetNetname() == 'PWR_GND'))   # its ground pad may sit on a cut-off F.Cu island
    # Splice: the B.Cu CHOP_DRV_OUT run (20.3, 68.7)-(20.3, 90.8). The resistor stands along it (90 deg), a via under
    # each end joins its pad to the cut run; everything on the far side (to R_CHOP_HYS pad 1) is renamed CHOP_HYS_M.
    run = next(t for t in b.GetTracks() if t.Type() != pcb.PCB_VIA_T and t.GetNetname() == 'CHOP_DRV_OUT'
               and t.GetLayer() == pcb.B_Cu and {P(t.GetStart()), P(t.GetEnd())} == {(20.3, 68.7), (20.3, 90.8)})
    # Through vias on the run itself would hit VCHOP on In3 and FAULT_N on F.Cu, so the run is cut with a gap and the
    # finisher joins the resistor's pads to the two cut ends.
    xy, rot_ = site(c, b, 'R_CHOP_HYS_2', (20.3, 80.0), radius=8)
    f = S_place(c, b, 'R_CHOP_HYS_2', xy, rot_)
    pads = {q.GetNetname(): P(q.GetPosition()) for q in f.Pads()}
    if (rot_ % 180 == 90 and pads['CHOP_DRV_OUT'][1] > pads['CHOP_HYS_M'][1]) or (rot_ % 180 == 0 and pads['CHOP_DRV_OUT'][0] > pads['CHOP_HYS_M'][0]):
        rot_ = (rot_ + 180) % 360; b.RemoveNative(f); f = S_place(c, b, 'R_CHOP_HYS_2', xy, rot_)   # driver end towards 68.7
    new['R_CHOP_HYS_2'] = (xy, rot_)
    b.RemoveNative(run)
    def seg(net, a_, d_, layer, w):
        t = pcb.PCB_TRACK(b); t.SetStart(vec(a_)); t.SetEnd(vec(d_)); t.SetWidth(nm(w)); t.SetLayer(layer)
        t.SetNet(b.FindNet(net)); b.Add(t)
    w = mm(run.GetWidth())
    if not b.FindNet('CHOP_HYS_M'): b.Add(pcb.NETINFO_ITEM(b, 'CHOP_HYS_M'))
    y_cut = min(max(xy[1], 72.0), 88.0)
    seg('CHOP_DRV_OUT', (20.3, 68.7), (20.3, y_cut - 1.0), pcb.B_Cu, w)
    seg('CHOP_HYS_M', (20.3, y_cut + 1.0), (20.3, 90.8), pcb.B_Cu, w)
    # rename the rest of the run: copper of CHOP_DRV_OUT connected to (20.3, 90.8) without passing the splice
    hys = b.FindFootprintByReference('R_CHOP_HYS'); hp = next(q for q in hys.Pads() if q.GetNumber() == '1')
    hp.SetNet(b.FindNet('CHOP_HYS_M'))
    frontier, seen = [(20.3, 90.8)], set()
    while frontier:
        pt = frontier.pop()
        for t in b.GetTracks():
            if t.GetNetname() != 'CHOP_DRV_OUT' or t.m_Uuid.AsString() in seen: continue
            ends = [P(t.GetPosition())] if t.Type() == pcb.PCB_VIA_T else [P(t.GetStart()), P(t.GetEnd())]
            if any(math.dist(e, pt) < .01 for e in ends):
                seen.add(t.m_Uuid.AsString()); t.SetNet(b.FindNet('CHOP_HYS_M')); frontier += ends
    seg_hys = [t for t in b.GetTracks() if t.Type() != pcb.PCB_VIA_T and t.GetNetname() == 'CHOP_HYS_M'
               and P(t.GetStart()) == (20.3, round(y_cut + 1.0, 3))]
    for t in seg_hys: seen.discard(t.m_Uuid.AsString())
    print('   R_CHOP_HYS_2 at', xy, rot_, 'renamed', len(seen), 'items to CHOP_HYS_M')
    return dict(new=new)


# ------------------------------------------------------------------------------------------------------- chop (P55)
# Owner 2026-12-08: "I don't understand why you wouldn't just populate it and use a more commodity 100V part though.
# Including the gate resistor, possibly." Q_CHOP becomes the board's HYG015N10NS1TA (same TOLL land, pads 1 G, 2 S,
# 3 D), R_CHOP_G 20 ohm Basic slows its edge, and the snubber resistor is a Basic 1206 sized from C V^2 f
# (layout/pdn/brake_edge.py and CHANGES.md give the numbers).
CHOP_SWAP = {
    'Q_CHOP': dict(value='HYG015N10NS1TA 100V 1.5mohm', mpn='HYG015N10NS1TA', lcsc='C2979263', **{'class': 'Extended'},
                   notes='Brake chopper, the main path\'s type (P55; IPT025N15NM6 150 V before). ngspice (brake_edge.py, fitted '
                         'diode, HF capacitors, snubber, brake bank and choke, 20 ohm gate): 77.9 V drain peak at the 27.1 nH '
                         'routed-loop estimate, 69.6 V at the 10 nH copper estimate; x1.2 is 93.5 V against 100 V. EAS 718 mJ '
                         'is a backstop, not the basis. Fallback: C30698831 IPT025N15NM6 (Extended, 150 V; R_CHOP_G 10 ohm)'),
    'R_CHOP_G': dict(value='20ohm 1% 0.25W', mpn='1206W4F200JT5E', lcsc='C17955', **{'class': 'Basic'},
                     notes='Brake gate resistor (P55): 20 ohm slows the HYG015N10NS1TA turn-off so its drain peak stays at '
                           '77.9 V (87.3 V with 10 ohm) at the 27.1 nH loop; gate heat 53 mW at 11.5 kHz'),
    'R_BRAKE_SNUB': dict(value='10ohm 1% 0.25W', mpn='1206W4F100JT5E', lcsc='C17903', footprint='Resistor_SMD:R_1206_3216Metric',
                         **{'class': 'Basic'},
                         notes='Snubber resistor with C_BRAKE_SNUB 1 nF (P55): C V^2 f = 1 nF x 61.4 V^2 x 11.5 kHz = 43 mW '
                               '(1.9 uJ per edge) against 0.15 W, a 0.25 W 1206 derated to a 105 C site. Was a 2 W 2512'),
}


def sources_chop():
    parts = rows(SRC / 'parts.csv'); head = list(parts[0])
    for r in parts:
        if r['ref'] in CHOP_SWAP: r.update(CHOP_SWAP[r['ref']])
    write(SRC / 'parts.csv', head, parts)
    print('sources: chop')


def board_chop(c, b, work):
    """Same places; R_BRAKE_SNUB takes the 1206 land centred where the 2512 was (its copper is pruned around it and the
    finisher joins it again)."""
    xy = P(b.FindFootprintByReference('R_BRAKE_SNUB').GetPosition())
    rot = b.FindFootprintByReference('R_BRAKE_SNUB').GetOrientationDegrees()
    placed = rework(c, b, moved={'R_BRAKE_SNUB': (xy, rot)})
    return dict(moved=placed)

ITEMS = {
    'handfit': dict(sources=sources_handfit, board=board_handfit, check=check_handfit, dru=HANDFIT_DRU),
    'gh3': dict(sources=sources_gh3, board=board_gh3),
    'fet3': dict(sources=sources_fet3, board=board_fet3),
    'brake': dict(sources=sources_brake, board=board_brake),
    'chop': dict(sources=sources_chop, board=board_chop),
}


# -------------------------------------------------------------------------------------------------- build / adopt
def drc(work, tag):
    report = work / f'drc-{tag}.json'
    subprocess.run(['kicad-cli', 'pcb', 'drc', '--format', 'json', '--schematic-parity', '--severity-all',
                    '-o', str(report), str(work / 'pdn.kicad_pcb')], check=True, capture_output=True)
    return json.loads(report.read_text())


def summary(rep):
    return (sum(v['severity'] == 'error' for v in rep['violations']), len(rep['unconnected_items']),
            len(rep['schematic_parity']), sum(v['severity'] == 'warning' for v in rep['violations']))


def build(item):
    import route
    spec = ITEMS[item]; work = ROOT_WORK / item
    work.mkdir(parents=True, exist_ok=True)
    base = work / 'base' / 'pdn.kicad_pcb'                              # the adopted board this item starts from, with
    if not base.exists():                                                 # its project and rules (LoadBoard reads the
        base.parent.mkdir(exist_ok=True)                                  # design rules from the .kicad_pro beside it)
        for n_ in ('pdn.kicad_pcb', 'pdn.kicad_pro', 'pdn.kicad_dru'): shutil.copy2(OUT / n_, base.parent / n_)
    shutil.copy2(OUT / 'fp-lib-table', work / 'fp-lib-table')
    if (work / 'lib.pretty').exists(): shutil.rmtree(work / 'lib.pretty')
    shutil.copytree(OUT / 'lib.pretty', work / 'lib.pretty')
    for n_ in ('pdn.kicad_pro', 'pdn.kicad_dru'): shutil.copy2(OUT / n_, work / n_)
    if spec.get('dru') and spec['dru'] not in (work / 'pdn.kicad_dru').read_text():
        with (work / 'pdn.kicad_dru').open('a') as f: f.write(spec['dru'])
    c = Contract(SRC); draft = copy.copy(c); draft.out = work
    root, meta = schematic(draft)
    c.meta_path = lambda ref: '/' + root + '/' + meta[ref]['sheet'] + '/' + meta[ref]['uuid']
    b = pcb.LoadBoard(str(base))
    info = spec['board'](c, b, work)
    pcb.SaveBoard(str(work / 'pdn.kicad_pcb'), b)
    b = pcb.LoadBoard(str(work / 'pdn.kicad_pcb'))      # fill from a fresh load
    pcb.ZONE_FILLER(b).Fill(b.Zones()); pcb.SaveBoard(str(work / 'pdn.kicad_pcb'), b)
    tag = 'placed'; rep = drc(work, tag)
    print('placed: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep), flush=True)
    if '--placed' in sys.argv:                          # stop before the finisher, to look at the placement
        for v in rep['violations']:
            if v['severity'] == 'error': print('  ', v['type'], [i['description'] for i in v['items']])
        return rep
    c.out = work; c.config['max_expansions'] = 80_000_000
    for attempt in range(3):
        if not rep['unconnected_items']: break
        b = pcb.LoadBoard(str(work / 'pdn.kicad_pcb')); eng = route.Engine(c, b); added = []
        failed = route.route_open(c, b, eng, rep, time.monotonic() + 600, added); eng.close()
        print('finisher pass', attempt + 1, 'added', len(added), 'items; failed', len(failed), failed, flush=True)
        pcb.ZONE_FILLER(b).Fill(b.Zones()); pcb.SaveBoard(str(work / 'pdn.kicad_pcb'), b)
        tag = f'routed{attempt}'; rep = drc(work, tag)
        print('routed: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep), flush=True)
    # Finisher or pruning leftovers that the adopted board did not have: a dangling via goes (tracks meeting at it on
    # one layer stay joined), and a dangling track goes.
    dang = lambda r: [(v['type'], i['pos']) for v in r['violations'] if v['type'] in ('via_dangling', 'track_dangling') for i in v['items']]
    old_d = [d for _, d in dang(json.loads((OUT / 'checks-drc.json').read_text()))]
    near = lambda a, d: math.dist(a, (d['x'], d['y'])) < .02
    dangling = [(k, d) for k, d in dang(rep) if not any(near((d['x'], d['y']), o) for o in old_d)]
    if dangling:
        b = pcb.LoadBoard(str(work / 'pdn.kicad_pcb')); n_ = 0
        for t in list(b.GetTracks()):
            isvia = t.Type() == pcb.PCB_VIA_T
            if any(k == 'via_dangling' and isvia and near(P(t.GetPosition()), d) for k, d in dangling) or any(
                    k == 'track_dangling' and not isvia and (near(P(t.GetStart()), d) or near(P(t.GetEnd()), d)) for k, d in dangling):
                b.RemoveNative(t); n_ += 1
        if n_:
            pcb.ZONE_FILLER(b).Fill(b.Zones()); pcb.SaveBoard(str(work / 'pdn.kicad_pcb'), b)
            tag = 'cleaned'; rep = drc(work, tag)
            print(f'removed {n_} new dangling items: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep), flush=True)
    shutil.copy2(work / f'drc-{tag}.json', work / 'drc-final.json')
    for v in rep['violations']:
        if v['severity'] == 'error': print('  ', v['type'], v['description'], [i['description'] for i in v['items']])
    for v in rep['schematic_parity']: print('   parity', v.get('description'), [i['description'] for i in v.get('items', [])])
    if spec.get('check'):
        ok = spec['check'](pcb.LoadBoard(str(work / 'pdn.kicad_pcb')), work); print('item check:', 'pass' if ok else 'FAIL')
    return rep


def adopt(item):
    spec = ITEMS[item]; work = ROOT_WORK / item
    rep = json.loads((work / 'drc-final.json').read_text())
    if summary(rep)[:3] != (0, 0, 0): raise SystemExit(f'not adopted: final DRC {summary(rep)}')
    for src in [work / 'pdn.kicad_pcb', work / 'pdn.kicad_dru', *work.glob('*.kicad_sch'), work / 'schematic.net',
                work / 'nc-map.json', work / 'schematic-check.json']:
        if src.exists(): shutil.copy2(src, OUT / src.name)
    shutil.copy2(work / 'drc-final.json', OUT / 'checks-drc.json')
    b = pcb.LoadBoard(str(OUT / 'pdn.kicad_pcb'))
    p = OUT / 'positions.csv'
    with p.open(newline='') as f: pos = list(csv.DictReader(f))
    pos = {r['ref']: r for r in pos if r['ref'] in {f.GetReference() for f in b.GetFootprints()}}
    for f in b.GetFootprints():                       # new or moved parts take the board's place
        ref = f.GetReference(); x, y = round(mm(f.GetPosition().x), 3), round(mm(f.GetPosition().y), 3)
        r = pos.get(ref)
        if r and abs(float(r['x']) - x) < 1e-3 and abs(float(r['y']) - y) < 1e-3 and abs(float(r['rotation']) - f.GetOrientationDegrees()) < 1e-3: continue
        pos[ref] = dict(ref=ref, x=x, y=y, rotation=f.GetOrientationDegrees(), side='bottom' if f.IsFlipped() else 'top')
    pos = list(pos.values())                          # dicts keep the file's order; new parts at the end
    with p.open('w', newline='') as f:
        w = csv.DictWriter(f, ['ref', 'x', 'y', 'rotation', 'side'], lineterminator='\n'); w.writeheader(); w.writerows(pos)
    c = Contract(SRC)
    m = json.loads(c.manifest.read_text())
    m.update(inputs=c.input_hashes(), parts=len(c.parts), pins=len(c.pins), nets=len(c.nets))
    dump(c.manifest, m)
    print('pdn adopted:', item)


if __name__ == '__main__':
    item = sys.argv[1]
    if '--sources' in sys.argv: ITEMS[item]['sources']()
    elif '--adopt' in sys.argv: adopt(item)
    else: build(item)
