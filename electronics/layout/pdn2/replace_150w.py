#!/usr/bin/env python3
"""Re-place pdn2 for the 2026-12-07 circuit on a 100 x 64 mm outline, plugs on the top edge.

Owner (2026-12-07): PDN2 stays a separate board and stands on edge on the right side of the body, so every
millimetre of board height is a millimetre of roof; about 100 mm long or less; plugs on the top edge where possible.

Method. The buck core (LM5146, both MOSFETs, input ceramics, shunt, compensation, gate-bias regulator) keeps its
reviewed copper: its footprints, tracks, vias and the zones wholly inside its area move together by (DX, DY). Every
other part is placed from the plan below (q6 in the working notes), the power copper outside the core is redrawn
here, and the board's finisher router joins the remaining connections. The B.Mask thermal windows are regenerated
from the B.Cu copper inside the contact rectangles.

Floor plan (x along the board, y down from the top edge):
- Top edge, mating upward: link power and link signals (left), telemetry GH, 12V EXT and logic XT30PW-F (right).
- Left: input reservoir and its damping resistors under the link plug; the buck core below the link signals.
- Middle: the MTP2915 inductor with both terminals on its west face, the switch-node terminal level with the
  MOSFET midpoint and the raw terminal below it; the raw-rail copper runs east under the inductor body.
- Right of the inductor on the same plate contact: the output disconnect MOSFET and its TPS48111, then the raw
  bank, the protected-rail capacitors and the two outlet eFuses beneath their plugs.

usage (from electronics/): tools/.venv/bin/python layout/pdn2/replace_150w.py [stage1|route|adopt]
"""
import copy, csv, json, math, shutil, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(E / 'tools'), str(HERE)]
from common import Contract, pcb, LAYERS, dump, pad_shape, shape
from gen import schematic
from shapely.geometry import Point, LineString, box, Polygon
from shapely.ops import unary_union
import route
from link_xt30 import drc, summary, fill, dangling, unstub, island_vias, item_shape, text

mm, nm = pcb.ToMM, pcb.FromMM
V = lambda x, y: pcb.VECTOR2I(nm(x), nm(y))
NAME = 'pdn2'
SRC, OUT = E / NAME, E / 'tools/out' / NAME
REF = HERE / 'ref-before-replace'
WORK = OUT / 'replace-work'
L, H = 100.0, 64.0

# Buck core: old-board rectangle and its shift.
CORE = ('U_BUCK C_BUCK_BST C_BUCK_COMP_P C_BUCK_COMP_Z C_BUCK_FF C_BUCK_HF_1 C_BUCK_HF_2 C_BUCK_HF_3 C_BUCK_HF_4 '
        'C_BUCK_HF_5 C_BUCK_HF_6 C_BUCK_HF_7 C_BUCK_HOT C_BUCK_SS C_BUCK_VCC C_BUCK_VIN D_BUCK_VIN R_BUCK_COMP R_BUCK_CS '
        'R_BUCK_EN R_BUCK_EN_PD R_BUCK_FB_B R_BUCK_FB_T R_BUCK_FF R_BUCK_HG R_BUCK_ILIM R_BUCK_LG R_BUCK_RT RT_BUCK '
        'Q_BUCK_HS Q_BUCK_LS U_GATE_BIAS C_GATE_BIAS_IN C_GATE_BIAS_OUT D_GATE_BIAS R_GATE_BIAS_BOTTOM R_GATE_BIAS_TOP '
        'H_THERM_2').split()
CORE_RECT = (21.3, 36.9, 54.15, 75.3)        # old-board coordinates
DX, DY = -21.0, H - .3 - 75.75
CORE_NEW = {'R_BUCK_RT_2': (27.3 + DX, 56.4 + DY, 0.0)}   # second timing resistor beside R_BUCK_RT
LX, LY = 66.95 + DX, 61.5 + DY                           # inductor centre: switch-node pad level with the MOSFETs

PLACE = {   # ref: (x, y, orientation); from the q6 plan (planner output, small parts packed around their anchors)
    'J_LINK_PWR': (11.8, 11.28, 180), 'J_LINK_SIG': (29.5, 3.1, 180), 'J_PDN_TELEM_QWIIC': (40.5, 3.4, 0),
    'J_PDN_EXT_XT30': (64.4, 14.55, 0), 'J_UMBILICAL_PDN': (88.25, 14.55, 0),
    'C_BUCK_IN': (17.6, 20.0, 180), 'D_RAW_CLAMP': (42.0, 29.0, 180), 'L_BUCK': (LX, LY, -90),
    'Q_OVP_FWD': (63.8, 60.2, 180), 'U_OVP': (66.0, 47.0, 0), 'U_OV_CMP': (66.0, 38.5, 0),
    'C_RAW_1': (77.0, 57.4, 0), 'C_RAW_2': (90.2, 57.4, 0), 'C_RAW_3': (77.0, 44.2, 0),
    'C_12V_B': (93.6, 44.2, 90), 'C_12V_C': (93.6, 32.6, 90), 'C_12V_D': (80.9, 32.8, 0),
    'U_LOGIC_EFUSE': (87.5, 21.4, 0), 'D_LOGIC_OUT': (96.2, 21.6, 90), 'U_USBC_EFUSE': (64.5, 21.4, 0),
    'U_LINK_I2C': (28.6, 11.0, 0), 'U_USB_IOX': (41.2, 10.6, 0), 'U_BUCK_TEMP': (26.0, 22.6, 90),
    'U_OTP': (37.0, 19.8, 0), 'U_CUT_REF': (48.0, 15.6, 0),
    'H_MOUNT_1': (4.0, 60.0, 0), 'H_MOUNT_2': (76.3, 21.4, 0), 'H_MOUNT_3': (48.9, 9.6, 0), 'H_MOUNT_4': (4.0, 37.8, 0),
    'H_THERM_1': (11.0, 31.0, 0), 'H_THERM_3': (70.3, 60.6, 0), 'H_THERM_4': (58.0, 32.2, 0),
}
PLAN_JSON = HERE / 'replace-plan.json'      # planner output (scratch q7): positions of the small parts packed around their anchors
# Plate contact rectangles (B.Mask windows over B.Cu copper; one spreader covers them all).
CONTACTS = ((10.5, 40.95, 32.6, 57.45),     # controller and buck switches (old 31.5,53,53.6,69.5 moved)
            (19.2, 32.95, 32.6, 40.95),     # high-side drain and input copper (old 40.2,45,53.6,53 moved)
            (32.3, 41.6, 38.6, 57.4),       # inductor terminals
            (59.8, 56.0, 69.0, 63.6))       # output disconnect MOSFET
FIDUCIALS = ((28.6, 61.8), (54.3, 27.6), (98.0, 28.6))


def inside(bb, r):
    return r[0] <= bb[0] and r[1] <= bb[1] and bb[2] <= r[2] and bb[3] <= r[3]


def bbox(item):
    b = item.GetBoundingBox(); return (mm(b.GetLeft()), mm(b.GetTop()), mm(b.GetRight()), mm(b.GetBottom()))


def set_pad_nets(b, c, f, ref, nc_names):
    count = {}
    for p in f.Pads(): count[p.GetNumber()] = count.get(p.GetNumber(), 0) + 1
    seen = {}
    for p in f.Pads():
        num = p.GetNumber()
        if not num: continue
        net = c.pins[ref, num]['net']
        if not net:
            seen[num] = seen.get(num, 0) + 1
            net = nc_names[ref, num] + (f'_{seen[num]}' if count[num] > 1 else '')
        if b.FindNet(net) is None: b.Add(pcb.NETINFO_ITEM(b, net))
        p.SetNet(b.FindNet(net))


def stage1():
    WORK.mkdir(exist_ok=True)
    shutil.copy2(OUT / 'fp-lib-table', WORK / 'fp-lib-table')
    if (WORK / 'lib.pretty').exists(): shutil.rmtree(WORK / 'lib.pretty')
    shutil.copytree(SRC / 'lib.pretty', WORK / 'lib.pretty')
    for n in (f'{NAME}.kicad_pro', f'{NAME}.kicad_dru'): shutil.copy2(REF / n, WORK / n)
    lay = json.loads((REF / 'layout.json').read_text())
    lay['size_mm'] = [L, H]; lay.pop('close', None)
    lay['keepouts'] = []
    for r in ('H_MOUNT_1', 'H_MOUNT_2', 'H_MOUNT_3', 'H_MOUNT_4'):
        x, y, _ = PLACE[r]; lay['keepouts'].append(dict(name=f'{r} copper keepout', rect_mm=[x - 4.6, y - 4.6, x + 4.6, y + 4.6]))
    dump(WORK / 'layout.json', lay)
    c = Contract(SRC); draft = copy.copy(c); draft.out = WORK
    root, meta = schematic(draft)
    path = lambda ref: '/' + root + '/' + meta[ref]['sheet'] + '/' + meta[ref]['uuid']
    parts = {p['ref']: p for p in c.parts}
    plan = json.loads(PLAN_JSON.read_text())['pos']

    b = pcb.LoadBoard(str(REF / f'{NAME}.kicad_pcb'))
    for f in list(b.GetFootprints()):
        r = f.GetReference()
        if r not in parts or f.GetFPID().GetLibItemName() != parts[r]['footprint'].split(':')[1]:
            b.RemoveNative(f)
    # Copper: keep only what lies wholly inside the buck-core rectangle; move it with the core.
    d = V(DX, DY)
    for t in list(b.GetTracks()):
        if inside(bbox(t), CORE_RECT): t.Move(d)
        else: b.RemoveNative(t)
    for z in list(b.Zones()):
        if not z.GetIsRuleArea() and inside(bbox(z), CORE_RECT): z.Move(d)
        else: b.RemoveNative(z)
    for g in list(b.GetDrawings()):
        if g.GetLayer() == pcb.Edge_Cuts or g.GetLayer() == pcb.B_Mask: b.RemoveNative(g); continue
        if isinstance(g, pcb.PCB_TEXT): b.RemoveNative(g); continue
        if inside(bbox(g), CORE_RECT): g.Move(d)
        else: b.RemoveNative(g)
    have = {f.GetReference(): f for f in b.GetFootprints()}
    for ref, p in parts.items():
        if ref in CORE and ref in have:
            f = have[ref]; f.Move(d)
        else:
            if ref in have: f = have[ref]
            else:
                f = c.footprint(p); b.Add(f)
            if ref in CORE_NEW: x, y, o = CORE_NEW[ref]
            else: x, y, o = plan.get(ref) or PLACE[ref]   # includes changed footprints inside the core, moved
            f.SetPosition(V(x, y)); f.SetOrientationDegrees(o)
        f.SetPath(pcb.KIID_PATH(path(ref))); f.SetValue(p['value'])
        if ref not in have: f.Reference().SetVisible(False); f.Value().SetVisible(False)
        set_pad_nets(b, c, f, ref, draft.nc_names)
        a = f.GetAttributes() & ~pcb.FP_DNP
        f.SetAttributes(a | pcb.FP_DNP if p['populate'] == '0' else a)
    # The new 0805 bias-input capacitor is longer than the old one; shift it clear of the 1210 input ceramic.
    b.FindFootprintByReference('C_BUCK_VIN').SetPosition(V(15.0, 39.0))
    # Outline
    for (x0, y0), (x1, y1) in (((0, 0), (L, 0)), ((L, 0), (L, H)), ((L, H), (0, H)), ((0, H), (0, 0))):
        s = pcb.PCB_SHAPE(b); s.SetShape(pcb.SHAPE_T_SEGMENT); s.SetStart(V(x0, y0)); s.SetEnd(V(x1, y1))
        s.SetLayer(pcb.Edge_Cuts); s.SetWidth(nm(.05)); b.Add(s)
    pcb.SaveBoard(str(WORK / 'stage1.kicad_pcb'), b)
    print('stage1 saved', len(list(b.GetFootprints())), 'footprints', len(list(b.GetTracks())), 'tracks/vias', len(list(b.Zones())), 'zones')


LAYER = {n: getattr(pcb, n.replace('.', '_')) for n in ('F.Cu', 'In1.Cu', 'In2.Cu', 'In3.Cu', 'In4.Cu', 'B.Cu')}
OUTER = ('F.Cu', 'B.Cu')


def zone(b, net, layers, polys, prio, name, clear=.2):
    """One zone per layer; polys is a list of rectangles (x0,y0,x1,y1) or point lists, merged."""
    geo = unary_union([box(*q) if len(q) == 4 and not isinstance(q[0], tuple) else Polygon(q) for q in polys])
    for ln in layers:
        for g in getattr(geo, 'geoms', [geo]):
            z = pcb.ZONE(b); z.SetLayer(LAYER[ln]); z.SetNet(b.FindNet(net)); z.SetAssignedPriority(prio)
            z.SetZoneName(f'{name} {ln}'); z.SetPadConnection(pcb.ZONE_CONNECTION_FULL); z.SetMinThickness(nm(.2))
            z.SetLocalClearance(nm(clear if ln in OUTER or clear < .41 else .41)); z.SetIslandRemovalMode(0)
            z.SetThermalReliefGap(nm(.5)); z.SetThermalReliefSpokeWidth(nm(.5))
            o = z.Outline(); o.NewOutline()
            for x, y in list(g.exterior.coords)[:-1]: o.Append(nm(x), nm(y))
            b.Add(z)


def via(b, net, x, y, dia=.8, drill=.4):
    v = pcb.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(nm(dia)); v.SetDrill(nm(drill))
    v.SetLayerPair(pcb.F_Cu, pcb.B_Cu); v.SetNet(b.FindNet(net)); b.Add(v)


def keepout(b, name, pts, layers=tuple(LAYER)):
    z = pcb.ZONE(b); z.SetIsRuleArea(True); ls = pcb.LSET()
    for ln in layers: ls.AddLayer(LAYER[ln])
    z.SetLayerSet(ls); z.SetZoneName(name); z.SetDoNotAllowCopperPour(True)
    z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    o = z.Outline(); o.NewOutline()
    for x, y in pts: o.Append(nm(x), nm(y))
    b.Add(z)


def drill_keepouts(b):
    """Pour clearance around each unplated drill (the 0.30 mm hole clearance plus the drill radius), as on the
    adopted board; the mounting holes also keep their 9.2 mm copper-free square for the screw head and washer."""
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetAttribute() != pcb.PAD_ATTRIB_NPTH: continue
            d = p.GetDrillSize(); r = (.31 + max(mm(d.x), mm(d.y)) / 2) / math.cos(math.pi / 32)
            x, y = mm(p.GetPosition().x), mm(p.GetPosition().y)
            z = pcb.ZONE(b); z.SetIsRuleArea(True); ls = pcb.LSET()
            for ln in LAYER: ls.AddLayer(LAYER[ln])
            z.SetLayerSet(ls); z.SetZoneName(f'{f.GetReference()} drill copper clearance'); z.SetDoNotAllowCopperPour(True)
            z.SetDoNotAllowTracks(False); z.SetDoNotAllowVias(False); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
            z.Outline().NewOutline()
            for k in range(32):
                t = 2 * math.pi * k / 32; z.Outline().Append(nm(x + r * math.cos(t)), nm(y + r * math.sin(t)))
            b.Add(z)
        if f.GetReference().startswith('H_MOUNT'):
            x, y = mm(f.GetPosition().x), mm(f.GetPosition().y)
            keepout(b, f'{f.GetReference()} copper keepout', [(x - 4.6, y - 4.6), (x + 4.6, y - 4.6), (x + 4.6, y + 4.6), (x - 4.6, y + 4.6)])


def mask_windows(b):
    """Copper-backed B.Mask openings per net inside the plate contact rectangles, in half-millimetre strips (as the
    adopted board's d84_board.mask_windows): the mask stays at every gap between nets."""
    contact = unary_union([box(*r) for r in CONTACTS])
    for g in list(b.GetDrawings()):
        if g.GetLayer() == pcb.B_Mask: b.RemoveNative(g)
    for z in b.Zones():
        if z.GetIsRuleArea() or not z.IsOnLayer(pcb.B_Cu): continue
        area = shape(z.GetFilledPolysList(pcb.B_Cu)).buffer(-.23).intersection(contact)
        if area.is_empty: continue
        xl, yl, xr, yr = area.bounds
        for y in range(int(2 * yl) + 1, int(2 * yr)):
            run = None
            for x in range(int(2 * xl) + 1, int(2 * xr) + 1):
                if x < int(2 * xr) and area.covers(box(x / 2, y / 2, (x + 1) / 2, (y + 1) / 2)):
                    if run is None: run = x
                elif run is not None:
                    m = pcb.PCB_SHAPE(b); m.SetShape(pcb.SHAPE_T_RECT); m.SetStart(V(run / 2, y / 2)); m.SetEnd(V(x / 2, (y + 1) / 2))
                    m.SetLayer(pcb.B_Mask); m.SetFilled(True); m.SetWidth(0); b.Add(m); run = None


def copper(b):
    """Power copper outside the moved core, ground fills, thermal vias, keep-outs and fiducials."""
    # The core's input-side VBAT_AUX pours (they reached the old input bank) give way to the new input pour.
    for z in list(b.Zones()):
        bb = bbox(z)
        if z.GetNetname() == 'VBAT_AUX' and (bb[0] < 1 or (bb[0] > 5.5 and bb[2] < 14.5)): b.RemoveNative(z)
    # Outer-layer battery copper needs 0.6 mm to every other net (pdn2.kicad_dru); pours take their local clearance,
    # so the outer ground fill and the switch-node and shunt pours that meet battery pads keep 0.61 mm in that area.
    full = [(.5, .5, L - .5, H - .5)]
    hv = (.5, .5, 53.5, 47.0)
    for ln in ('In1.Cu', 'In4.Cu'): zone(b, 'GND', [ln], full, 0, 'GND plane')
    for ln in ('In2.Cu', 'In3.Cu'): zone(b, 'GND', [ln], full, 1, 'GND fill')
    rest = Polygon([(.5, .5), (L - .5, .5), (L - .5, H - .5), (.5, H - .5)]).difference(box(*hv))
    zone(b, 'GND', list(OUTER), [list(rest.exterior.coords)[:-1]], 1, 'GND fill')
    zone(b, 'GND', list(OUTER), [hv], 2, 'GND fill near battery', .61)
    for z in b.Zones():
        if z.GetNetname() in ('BUCK_SW', 'BUCK_LS_SOURCE') and (z.IsOnLayer(pcb.F_Cu) or z.IsOnLayer(pcb.B_Cu)):
            z.SetLocalClearance(nm(max(.61, mm(z.GetLocalClearance() or 0))))
    # Battery input: link pin 1 -> reservoir pin 1 -> input ceramics and high-side drain -> raw clamp tab. The pour
    # stays east of the link ground pin so the loop pins see only ground (link_xt30.py).
    vb = [(14.0, 9.0, 21.4, 24.6), (9.0, 24.6, 34.0, 33.0), (9.0, 33.0, 16.0, 37.0), (29.0, 24.2, 46.5, 35.0)]
    zone(b, 'VBAT_AUX', ['F.Cu', 'B.Cu'], vb, 33, 'VBAT_AUX input', .61)
    zone(b, 'VBAT_AUX', ['In3.Cu'], vb, 33, 'VBAT_AUX input', .41)
    # Switch node: high-side source pins and low-side drain to the inductor's west terminal (upper).
    zone(b, 'BUCK_SW', ['F.Cu'], [(30.2, 39.25, 37.3, 50.85)], 57, 'BUCK_SW', .61)
    zone(b, 'BUCK_SW', ['B.Cu'], [(31.0, 41.8, 37.3, 51.1)], 57, 'BUCK_SW land', .2)
    for x in (33.45, 34.75, 36.05):
        for y in (43.15, 44.45, 45.75): via(b, 'BUCK_SW', x, y)
    # Raw rail: inductor west terminal (lower) east under the inductor body to the disconnect drain on four layers;
    # In2 continues to the raw bank, the overvoltage sense and north to the clamp anodes.
    raw = [(32.3, 51.8, 65.6, 63.4)]
    zone(b, 'BUCK_RAW', ['F.Cu', 'B.Cu'], raw, 50, 'BUCK_RAW', .24)
    zone(b, 'BUCK_RAW', ['In3.Cu'], [(32.3, 51.8, 60.2, 63.4)], 50, 'BUCK_RAW', .24)
    zone(b, 'BUCK_RAW', ['In2.Cu'], [(32.3, 51.8, 92.5, 63.4), (46.5, 24.5, 53.0, 51.8), (73.5, 41.0, 80.5, 51.8),
                                     (58.5, 38.5, 73.5, 47.0)], 50, 'BUCK_RAW', .24)
    for x in (33.45, 34.75, 36.05):
        for y in (53.15, 54.45, 55.75): via(b, 'BUCK_RAW', x, y)
    for x in (61.85, 63.15, 64.45):
        for y in (58.9, 60.2, 61.5): via(b, 'BUCK_RAW', x, y)
    # Protected rail: disconnect source -> In3 plane over the right half -> capacitors, eFuse inputs.
    zone(b, 'BUCK_RAW' if False else '+12V_SUP', ['F.Cu', 'B.Cu'], [(65.8, 56.0, 68.7, 63.4)], 52, '+12V_SUP source', .2)
    for y in (57.0, 58.3, 59.6, 60.9, 62.2): via(b, '+12V_SUP', 67.95, y)
    zone(b, '+12V_SUP', ['In3.Cu'], [(60.6, 17.0, 99.5, 63.5)], 30, '+12V_SUP plane', .23)
    for cx in (64.5, 87.5):      # eFuse input landings with vias in the exposed input pad
        zone(b, '+12V_SUP', ['F.Cu'], [(cx - 2.5, 19.9, cx + 2.4, 21.55)], 50, f'+12V_SUP eFuse input {cx:g}', .2)
        for dx in (-.9, 0., .9): via(b, '+12V_SUP', cx + dx, 20.8, .6, .3)
    # Outlets.
    zone(b, '+12V_EXT', ['F.Cu'], [(59.8, 12.5, 67.2, 19.95), (65.9, 19.95, 67.6, 20.85)], 50, '+12V_EXT', .2)
    zone(b, '+12V_LOGIC', ['F.Cu'], [(83.8, 12.5, 90.0, 19.95), (89.9, 19.95, 97.6, 25.3)], 50, '+12V_LOGIC', .2)
    zone(b, '+12V_LOGIC', ['B.Cu'], [(83.8, 12.5, 90.0, 18.9)], 50, '+12V_LOGIC', .2)
    for x in (86.0, 86.9, 87.8, 88.7): via(b, '+12V_LOGIC', x, 18.35, .6, .3)
    drill_keepouts(b)
    for i, (x, y) in enumerate(FIDUCIALS):
        for layer, r in ((pcb.F_Cu, .5), (pcb.F_Mask, 1.0)):
            s = pcb.PCB_SHAPE(b); s.SetShape(pcb.SHAPE_T_CIRCLE); s.SetCenter(V(x, y)); s.SetEnd(V(x + r, y))
            s.SetLayer(layer); s.SetFilled(True); s.SetWidth(0); b.Add(s)
        keepout(b, f'Fiducial {i + 1} clearance', [(x + 1.2 * math.cos(2 * math.pi * k / 32), y + 1.2 * math.sin(2 * math.pi * k / 32)) for k in range(32)], ('F.Cu',))


def clean(b, rep):
    """Remove tracks and vias that DRC finds shorting, crowding or inside a keep-out; pads and zones stay."""
    bad = set()
    for v in rep['violations']:
        if v['severity'] != 'error': continue
        if v['type'] not in ('shorting_items', 'clearance', 'hole_clearance', 'items_not_allowed', 'copper_edge_clearance',
                             'hole_to_hole', 'tracks_crossing', 'courtyards_overlap'): continue
        for it in v['items']: bad.add(it['uuid'])
    n = 0
    for t in list(b.GetTracks()):
        if t.m_Uuid.AsString() in bad: b.RemoveNative(t); n += 1
    return n


def stage2():
    c = Contract(SRC); c.out = WORK; c.pcb = WORK / f'{NAME}.kicad_pcb'
    b = pcb.LoadBoard(str(WORK / 'stage1.kicad_pcb'))
    copper(b)
    fill(b); pcb.SaveBoard(str(WORK / f'{NAME}.kicad_pcb'), b)
    rep = drc(WORK, NAME, 'placed'); print('placed: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep), flush=True)
    for k in range(4):
        n = clean(b, rep)
        if not n: break
        fill(b); pcb.SaveBoard(str(WORK / f'{NAME}.kicad_pcb'), b)
        rep = drc(WORK, NAME, f'clean{k}'); print(f'clean {k}: removed {n};', 'errors %d, unconnected %d, parity %d, warnings %d' % summary(rep), flush=True)
    pcb.SaveBoard(str(WORK / 'stage2.kicad_pcb'), b)


def track(b, net, layer, pts, w):
    for a, e in zip(pts, pts[1:]):
        t = pcb.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*e)); t.SetWidth(nm(w)); t.SetLayer(LAYER[layer])
        t.SetNet(b.FindNet(net)); b.Add(t)


def drop(b, test):
    n = 0
    for t in list(b.GetTracks()):
        if test(t): b.RemoveNative(t); n += 1
    return n


def seg_in(t, r):
    return inside(bbox(t), r)


def fix():
    """Hand-made corrections after the first finisher run, where it found no legal path or broke the 0.6 mm battery
    spacing (the router's obstacle model knows class clearances, not the outer-layer battery rule)."""
    shutil.copy2(WORK / 'finished1.kicad_pcb', WORK / f'{NAME}.kicad_pcb')     # first finisher result
    rep = drc(WORK, NAME, 'prefix')
    b = pcb.LoadBoard(str(WORK / f'{NAME}.kicad_pcb'))
    # Tracks (not vias, not battery copper) that sit inside 0.6 mm of battery copper: removed, routed again below with
    # the battery class held at 0.61 mm.
    bad = {i['uuid'] for v in rep['violations'] if v['severity'] == 'error' and v['type'] == 'clearance'
           and any('VBAT_AUX' in i['description'] for i in v['items']) for i in v['items']}
    print('battery-spacing tracks', drop(b, lambda t: t.m_Uuid.AsString() in bad and t.Type() == pcb.PCB_TRACE_T and t.GetNetname() != 'VBAT_AUX'))
    # Raw clamp anodes: two vias beside each leg into the In2 raw pour (widened to reach them); the fiducial moves east.
    for z in b.Zones():
        if z.GetNetname() == 'BUCK_RAW' and z.IsOnLayer(pcb.In2_Cu) and shape(z.Outline()).contains(Point(50, 30)):
            g = unary_union([shape(z.Outline()), box(46.5, 24.5, 54.6, 33.0)])
            z.Outline().RemoveAllContours(); z.Outline().NewOutline()
            for x, y in list(g.exterior.coords)[:-1]: z.Outline().Append(nm(x), nm(y))
    drop(b, lambda t: t.GetNetname() == 'THERM_STOP_THRESHOLD' and t.GetLayer() == pcb.In2_Cu
         and box(*bbox(t)).intersects(box(52.0, 24.5, 55.0, 33.0)))      # crosses the new anode vias; routed again
    for y in (26.45, 31.55):
        track(b, 'BUCK_RAW', 'F.Cu', [(51.0, y), (53.8, y)], 1.0)
        for x in (52.8, 53.8): via(b, 'BUCK_RAW', x, y)
    for g in list(b.GetDrawings()):
        if isinstance(g, pcb.PCB_SHAPE) and g.GetShape() == pcb.SHAPE_T_CIRCLE and abs(mm(g.GetCenter().x) - 54.3) < .01:
            b.RemoveNative(g)
    for z in list(b.Zones()):
        if z.GetZoneName() == 'Fiducial 2 clearance': b.RemoveNative(z)
    x, y = 55.4, 29.0
    for layer, r in ((pcb.F_Cu, .5), (pcb.F_Mask, 1.0)):
        s = pcb.PCB_SHAPE(b); s.SetShape(pcb.SHAPE_T_CIRCLE); s.SetCenter(V(x, y)); s.SetEnd(V(x + r, y))
        s.SetLayer(layer); s.SetFilled(True); s.SetWidth(0); b.Add(s)
    keepout(b, 'Fiducial 2 clearance', [(x + 1.2 * math.cos(2 * math.pi * k / 32), y + 1.2 * math.sin(2 * math.pi * k / 32)) for k in range(32)], ('F.Cu',))
    # TPS48111 source pin and bootstrap capacitor: one short track to a via into the In3 protected-rail plane; the
    # gate track the router had wrapped round them is routed again.
    drop(b, lambda t: t.GetNetname() in ('OVP_GATE', '+12V_SUP') and seg_in(t, (60.0, 46.0, 72.5, 59.5))
         and t.Type() != pcb.PCB_VIA_T and t.GetLayer() == pcb.F_Cu)
    track(b, '+12V_SUP', 'F.Cu', [(68.6, 48.25), (71.95, 48.25)], .25); via(b, '+12V_SUP', 71.95, 48.25, .6, .3)
    # Telemetry expander to the GH plug: SDA on F.Cu straight up to plug pin 3; SCL drops to In2 inside the package
    # and comes up beside pin 4; 3.3 V reaches plug pin 2 through In3.
    drop(b, lambda t: t.GetNetname() in ('PDN_I2C_SDA', 'PDN_I2C_SCL', '+3V3_TELEM') and seg_in(t, (37.0, 4.0, 45.0, 10.2))
         and t.GetLayer() in (pcb.F_Cu, pcb.B_Cu) or (t.Type() == pcb.PCB_VIA_T and t.GetNetname() in ('PDN_I2C_SDA', 'PDN_I2C_SCL') and seg_in(t, (38.5, 6.0, 42.0, 8.5))))
    for t in b.GetTracks():
        if t.GetNetname() == 'PDN_I2C_SCL' and t.GetLayer() == pcb.In2_Cu and abs(mm(t.GetStart().x) - 41.2) < .01: t.SetStart(V(42.3, 7.0))
    track(b, 'PDN_I2C_SDA', 'F.Cu', [(43.4, 8.97), (41.12, 8.97), (41.12, 5.6)], .2)
    track(b, 'PDN_I2C_SCL', 'F.Cu', [(43.4, 9.62), (42.6, 9.62), (42.3, 9.9)], .2); via(b, 'PDN_I2C_SCL', 42.3, 9.9, .6, .3)
    track(b, 'PDN_I2C_SCL', 'In2.Cu', [(42.3, 9.9), (42.3, 7.0)], .2); via(b, 'PDN_I2C_SCL', 42.3, 7.0, .6, .3)
    track(b, 'PDN_I2C_SCL', 'F.Cu', [(42.3, 7.0), (42.38, 5.6)], .2)
    track(b, '+3V3_TELEM', 'F.Cu', [(43.45, 8.32), (43.25, 7.7)], .2)
    track(b, '+3V3_TELEM', 'F.Cu', [(39.88, 5.6), (39.88, 7.8)], .2); via(b, '+3V3_TELEM', 39.88, 7.8, .6, .3)
    track(b, '+3V3_TELEM', 'In3.Cu', [(39.88, 7.8), (43.25, 7.8), (43.25, 7.7)], .2)
    # 12V EXT eFuse: the slew and retry capacitors swap places so both leave the east pins without crossing; the
    # output clamp diode takes its 12V EXT feed on B.Cu from a via in the outlet pour.
    drop(b, lambda t: t.GetNetname() in ('+12V_EXT', 'USBC_RTRY', 'USBC_DVDT') and seg_in(t, (64.8, 20.0, 71.5, 27.0)))
    b.FindFootprintByReference('C_USBC_DVDT').SetPosition(V(69.5, 23.0))
    b.FindFootprintByReference('C_USBC_RTRY').SetPosition(V(68.5, 25.4))
    track(b, 'USBC_DVDT', 'F.Cu', [(66.6, 21.65), (67.4, 21.65), (68.72, 22.97)], .2)
    track(b, 'USBC_RTRY', 'F.Cu', [(65.0, 23.95), (66.35, 23.95), (67.72, 25.32)], .2)
    track(b, '+12V_EXT', 'F.Cu', [(70.99, 27.24), (70.99, 28.45)], .4); via(b, '+12V_EXT', 70.99, 28.45, .6, .3)
    track(b, '+12V_EXT', 'B.Cu', [(70.99, 28.45), (71.25, 28.2), (71.25, 19.6), (66.6, 19.6)], .4); via(b, '+12V_EXT', 66.6, 19.6, .6, .3)
    fill(b); pcb.SaveBoard(str(WORK / 'fixed.kicad_pcb'), b)


def finish(src='stage2.kicad_pcb'):
    c = Contract(SRC); c.out = WORK; c.pcb = WORK / f'{NAME}.kicad_pcb'; c.config['max_expansions'] = 80_000_000
    c.classes['VBAT_AUX']['clearance'] = .61      # outer-layer battery spacing (pdn2.kicad_dru), held on every layer here
    tmp = WORK / f'{NAME}.kicad_pcb'
    b = pcb.LoadBoard(str(WORK / src))
    gone = [t for t in b.GetTracks() if t.GetNetname() not in c.classes]      # nets the 150 W circuit removed
    print('tracks on removed nets', len(gone), sorted({t.GetNetname() for t in gone}))
    for t in gone: b.RemoveNative(t)
    base = dangling(b); fill(b); pcb.SaveBoard(str(tmp), b)
    rep = drc(WORK, NAME, 'start')
    for cycle in range(3):
        for attempt in range(3):
            if not rep['unconnected_items']: break
            b = pcb.LoadBoard(str(tmp)); eng = route.Engine(c, b); added = []
            failed = route.route_open(c, b, eng, rep, time.monotonic() + 900, added); eng.close()
            print('finisher pass', attempt + 1, 'added', len(added), 'items; failed', len(failed), failed[:12], flush=True)
            if not added: break
            fill(b); pcb.SaveBoard(str(tmp), b)
            rep = drc(WORK, NAME, f'routed{cycle}{attempt}'); print('routed: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep), flush=True)
        b = pcb.LoadBoard(str(tmp)); print('stubs removed', unstub(b, base)); fill(b)
        print('ground island vias', island_vias(b)); fill(b); mask_windows(b); pcb.SaveBoard(str(tmp), b)
        rep = drc(WORK, NAME, 'final'); print('final: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep), flush=True)
        if not rep['unconnected_items'] or not added: break


LABELS = (('LINK PWR 5.2A', (22.4, 6.5), 90, 1.0), ('LINK SIG', (29.5, 7.3), 0, 1.0), ('I2C 3.3V', (46.0, 3.6), 90, 1.0),
          ('12V EXT 5.7A', (56.4, 5.4), 90, .8), ('12V LOGIC 8.5A', (97.6, 7.4), 90, .8), ('12 V', (87.65, 38.6), 0, 1.0))


def touches_only_at_one_end(b, t):
    """True when every same-net copper touching track t meets it at one end only, so removing t opens nothing
    (a via that KiCad finds dangling joins fewer than two layers and goes)."""
    if t.Type() == pcb.PCB_VIA_T: return True
    g = item_shape(t); ends = [Point(mm(t.GetStart().x), mm(t.GetStart().y)), Point(mm(t.GetEnd().x), mm(t.GetEnd().y))]
    r = mm(t.GetWidth()) / 2 + .01; hit = [False, False]
    others = [item_shape(o) for o in b.GetTracks() if o.GetNetCode() == t.GetNetCode() and o.m_Uuid != t.m_Uuid
              and (o.Type() == pcb.PCB_VIA_T or o.GetLayer() == t.GetLayer())]
    others += [pad_shape(p, t.GetLayer()) for f in b.GetFootprints() for p in f.Pads() if p.GetNetCode() == t.GetNetCode() and p.IsOnLayer(t.GetLayer())]
    others += [shape(z.GetFilledPolysList(t.GetLayer())) for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetCode() == t.GetNetCode() and z.IsOnLayer(t.GetLayer())]
    for o in others:
        if not o.intersects(g): continue
        near = [o.distance(e) <= r for e in ends]
        if not any(near): return False                      # joined part-way along
        for k in (0, 1): hit[k] |= near[k]
    return not all(hit)


def tidy():
    """Remove dangling stubs and vias left by the hand edits where that keeps every connection (a stub the
    finisher joined part-way stays), merge a router via that crowds an anode via, add the plug labels and
    raw-capacitor polarity marks, regenerate the plate windows."""
    tmp = WORK / f'{NAME}.kicad_pcb'
    shutil.copy2(WORK / 'refinished.kicad_pcb', tmp)        # load under the project name so its rules apply to fills
    b = pcb.LoadBoard(str(tmp))
    drop(b, lambda t: t.Type() == pcb.PCB_VIA_T and abs(mm(t.GetPosition().x) - 53.1) < .01 and abs(mm(t.GetPosition().y) - 31.8) < .01)
    # The link-signal GH's mounting pads sat 0.35 mm from the top edge (0.5 mm copper-to-edge rule): the plug moves
    # 0.2 mm down and the track ends on its pins move with it.
    f = b.FindFootprintByReference('J_LINK_SIG'); d = V(0, .2)
    pads = [p for p in f.Pads()]
    for t in b.GetTracks():
        if t.Type() == pcb.PCB_VIA_T: continue
        for get, put in ((t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)):
            if any(p.GetNetCode() == t.GetNetCode() and p.HitTest(get()) for p in pads): put(get() + d)
    f.Move(d)
    removed = 0
    while True:
        d = dangling(b)
        cand = [t for t in b.GetTracks() if t.m_Uuid.AsString() in d and touches_only_at_one_end(b, t)]
        if not cand: break
        for t in cand: b.RemoveNative(t); removed += 1
    print('dangling removed', removed, 'left (joined part-way)', len(dangling(b)))
    for s_, xy, a, h in LABELS: text(b, s_, xy, a, h)
    for r in ('C_RAW_1', 'C_RAW_2', 'C_RAW_3'):
        p1 = [p for p in b.FindFootprintByReference(r).Pads() if p.GetNumber() == '1'][0].GetPosition()
        text(b, '+', (mm(p1.x), mm(p1.y) - 3.2), 0, 1.0)
    fill(b); mask_windows(b); pcb.SaveBoard(str(tmp), b)
    rep = drc(WORK, NAME, 'tidy-final'); print('tidy final: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep), flush=True)


def vias():
    """Via budget for the 12 V current paths (about 2 A per 0.4 mm via for a 10 K barrel rise, 1.5 A per 0.3 mm;
    estimate for JLC plating of about 20 um): disconnect source to the In3 plane 7 x 0.4 mm for 12.5 A; each eFuse
    exposed input pad 3 x 0.4 mm, and the logic eFuse three more beside its input pins for its 8.5-10.8 A limit;
    the disconnect drain pad gets the 4 x 4 heat-via grid of the adopted board."""
    tmp = WORK / f'{NAME}.kicad_pcb'
    b = pcb.LoadBoard(str(tmp))
    near = lambda t, x0, y0, x1, y1: t.Type() == pcb.PCB_VIA_T and x0 <= mm(t.GetPosition().x) <= x1 and y0 <= mm(t.GetPosition().y) <= y1
    drop(b, lambda t: t.GetNetname() == '+12V_SUP' and (near(t, 67.5, 56, 68.5, 63.5) or near(t, 62, 20.5, 89, 21.1)))
    drop(b, lambda t: t.GetNetname() == 'BUCK_RAW' and near(t, 60.8, 57.8, 65.5, 62.6))
    for k in range(7): via(b, '+12V_SUP', 67.95, 56.7 + k * 1.0)
    for cx in (64.5, 87.5):
        for dx in (-.95, 0., .95): via(b, '+12V_SUP', cx + dx, 20.8)
    for dx in (-2.35, -1.25, -.15, .95):
        for dy in (-1.55, -.45, .65, 1.75): via(b, 'BUCK_RAW', 63.8 + dx, 60.2 + dy)
    # Logic eFuse: C_FAN_EN moves 1.1 mm west to make room for three input vias beside pins 1-3.
    f = b.FindFootprintByReference('C_FAN_EN')
    drop(b, lambda t: t.GetNetname() in ('FAN_EN',) and box(*bbox(t)).intersects(box(81.0, 18.0, 85.6, 23.4)))
    f.Move(V(-1.1, 0))
    for y in (19.75, 20.65, 21.55): via(b, '+12V_SUP', 84.25, y)
    for z in b.Zones():
        if z.GetZoneName() == '+12V_SUP eFuse input 87.5 F.Cu':
            z.Outline().RemoveAllContours(); z.Outline().NewOutline()
            for x, y in ((83.7, 19.3), (89.9, 19.3), (89.9, 21.55), (83.7, 21.55)): z.Outline().Append(nm(x), nm(y))
    fill(b); pcb.SaveBoard(str(tmp), b)
    rep = drc(WORK, NAME, 'vias'); print('vias: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep), flush=True)


def swap():
    """2026-12-07 Basic-part swaps (electronics/PARTS-ALTERNATIVES.csv): D_BUCK_VIN SOD-123 -> SM4007PL SOD-123F,
    C_BUCK_VCC 0805 -> 1206 (0.7 mm east, clear of the LM5146 courtyard and its low-side gate track). Same spot; their tracks are routed again."""
    tmp = WORK / f'{NAME}.kicad_pcb'
    shutil.copy2(WORK / 'vias.kicad_pcb', tmp)
    c = Contract(SRC); draft = copy.copy(c); draft.out = WORK
    root, meta = schematic(draft)
    b = pcb.LoadBoard(str(tmp)); parts = {p['ref']: p for p in c.parts}
    for ref, shift in (('D_BUCK_VIN', (0, 0)), ('C_BUCK_VCC', (.7, 0))):
        old = b.FindFootprintByReference(ref); pos, o = old.GetPosition(), old.GetOrientationDegrees()
        nets = {p.GetNetname() for p in old.Pads()}
        drop(b, lambda t: t.GetNetname() in nets and t.Type() != pcb.PCB_VIA_T and t.GetLayer() == pcb.F_Cu and any(p.HitTest(t.GetStart()) or p.HitTest(t.GetEnd()) for p in old.Pads()))
        b.RemoveNative(old)
        f = c.footprint(parts[ref]); b.Add(f); f.SetPosition(pos + V(*shift)); f.SetOrientationDegrees(o)
        f.SetPath(pcb.KIID_PATH('/' + root + '/' + meta[ref]['sheet'] + '/' + meta[ref]['uuid'])); f.SetValue(parts[ref]['value'])
        f.Reference().SetVisible(False); f.Value().SetVisible(False)
        set_pad_nets(b, c, f, ref, draft.nc_names)
    fill(b); pcb.SaveBoard(str(tmp), b)
    rep = drc(WORK, NAME, 'swap'); print('swap: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep), flush=True)


def retouch(tag='tidy-final'):
    """Remove the tracks and vias a hand step left crowding and route the open connections again."""
    tmp = WORK / f'{NAME}.kicad_pcb'
    rep = json.loads((WORK / f'drc-{tag}.json').read_text())
    b = pcb.LoadBoard(str(tmp)); print('removed', clean(b, rep)); fill(b); pcb.SaveBoard(str(WORK / 'tidied.kicad_pcb'), b)
    finish('tidied.kicad_pcb')


def final():
    """Schematic and footprint values from the current parts list, positions, final DRC."""
    tmp = WORK / f'{NAME}.kicad_pcb'
    c = Contract(SRC); draft = copy.copy(c); draft.out = WORK
    root, meta = schematic(draft)
    b = pcb.LoadBoard(str(tmp)); parts = {p['ref']: p for p in c.parts}
    for f in b.GetFootprints():
        r = f.GetReference(); f.SetValue(parts[r]['value'])
        f.SetPath(pcb.KIID_PATH('/' + root + '/' + meta[r]['sheet'] + '/' + meta[r]['uuid']))
    fill(b); mask_windows(b); pcb.SaveBoard(str(tmp), b)
    with (WORK / 'positions.csv').open('w', newline='') as fh:
        w = csv.writer(fh, lineterminator='\n'); w.writerow(['ref', 'x', 'y', 'rotation', 'side'])
        for f in sorted(b.GetFootprints(), key=lambda f: f.GetReference()):
            w.writerow([f.GetReference(), round(mm(f.GetPosition().x), 4), round(mm(f.GetPosition().y), 4),
                        round(f.GetOrientationDegrees(), 1), 'top' if f.GetLayer() == pcb.F_Cu else 'bottom'])
    rep = drc(WORK, NAME, 'final'); print('final: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep), flush=True)


def adopt():
    rep = json.loads((WORK / 'drc-final.json').read_text())
    if summary(rep)[:3] != (0, 0, 0): raise SystemExit(f'not adopted: final DRC {summary(rep)}')
    old = OUT / 'superseded' / 'before-replace-2026-12-07'; old.mkdir(parents=True, exist_ok=True)
    oldh = HERE / 'superseded' / 'before-replace-2026-12-07'; oldh.mkdir(parents=True, exist_ok=True)
    for n in (f'{NAME}.kicad_pcb', 'schematic.net', 'nc-map.json', 'schematic-check.json', 'routing-drc.json', 'positions.csv',
              'layout.json', *[q.name for q in OUT.glob('*.kicad_sch')]):
        if (OUT / n).exists(): shutil.copy2(OUT / n, old / n)
    for n in ('positions.csv', 'layout.json'):
        if (HERE / n).exists(): shutil.copy2(HERE / n, oldh / n)
    for q in [WORK / f'{NAME}.kicad_pcb', *WORK.glob('*.kicad_sch'), WORK / 'schematic.net', WORK / 'nc-map.json',
              WORK / 'schematic-check.json', WORK / 'positions.csv', WORK / 'layout.json']:
        shutil.copy2(q, OUT / q.name)
    for stale in OUT.glob('sheet_*.kicad_sch'):
        if not (WORK / stale.name).exists(): shutil.move(stale, old / stale.name)
    shutil.copy2(WORK / 'drc-final.json', OUT / 'routing-drc.json')
    shutil.copy2(WORK / 'positions.csv', HERE / 'positions.csv'); shutil.copy2(WORK / 'layout.json', HERE / 'layout.json')
    c = Contract(SRC)
    m = json.loads(c.manifest.read_text())
    m.update(inputs=c.input_hashes(), parts=len(c.parts), pins=len(c.pins), nets=len(c.nets))
    dump(c.manifest, m)
    print(NAME, 'adopted; previous files in', old.relative_to(E), 'and', oldh.relative_to(E))


if __name__ == '__main__':
    # stage1 -> stage2 -> finish -> fix -> refinish (finish from fixed.kicad_pcb)
    {'stage1': stage1, 'stage2': stage2, 'finish': finish, 'fix': fix,
     'refinish': lambda: finish('fixed.kicad_pcb'), 'tidy': tidy, 'retouch': retouch, 'vias': vias, 'swap': swap,
     'retouch-swap': lambda: retouch('swap'), 'final': final, 'adopt': adopt}[sys.argv[1] if len(sys.argv) > 1 else 'stage1']()
