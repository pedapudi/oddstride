#!/usr/bin/env python3
"""Camera USB-C ports 1-2 use the TPS25810's own 3 A switch (owner decision #4, 2026-12-05).

Owner: "yes" to the review finding that the external TPS259470A eFuses, their AO3400A attach FETs and
bleed parts bypass a TPS25810 that already integrates a 34 mOhm current-limited VBUS switch.
The gate (camera_port_gate.py, camera-port-checks/gate.json) shows the TPS25810 holds D29's 5 V 3 A
per port at the hot condition: IOS >= 3.16 A over TJ -40..125 C, modelled TJ 72 C at 40 C bay air.

Circuit (per port k = 1, 2):
  removed  U_EFUSE_PORT_k, R_PORTk_ILM, C_PORTk_DVDT, C_PORTk_IN, R_PORTk_BLEED, R_PORTk_ATTACH_PU,
           R_PORTk_EN_T, R_PORTk_EN_B, Q_PORTk_EN (9 parts; nets PORTk_EN/DVDT/ILM, USBC_PORTk_ATTACH_N)
  TPS25810 OUT (pins 14, 15) -> USBC_DATA_15W_k_VBUS; UFP (pin 19) open (datasheet: leave open
           when unused); the TPS25810's 500 Ohm discharge replaces the 10k bleed.
  C_USBC_15W_VBUS_k 4.7 uF -> 10 uF (same 0805, C15850 Basic): the datasheet asks for 10 uF ceramic
           on OUT once OUT feeds the port.
Board, starting from the committed routed board (copied to ref/pre-camera-port-switch/):
  port 1: the vacated eFuse input landing on F.Cu (5.6-9.0, 77.05-78.0) becomes VBUS and reaches the
          OUT pads, joining the eFuse output landing that already runs to the receptacle;
  port 2: the vacated eFuse input landing (5.6-9.0, 59.05-60.35) becomes VBUS and runs east as a band
          (y 58.7-59.45) to the OUT pads. The REF/REF_RTN vias in that band are removed and both
          nets are rerouted from R_USBC2_REF to their remaining vias by the board's router engine.
  Copper left dangling by the removed parts is trimmed from a DRC run (stage trim).
usage (from electronics/, env from tools/.work/logic-group1/check_env.sh):
  tools/.venv/bin/python layout/logic/camera_port_switch.py sources    # tables + schematic
  tools/.venv/bin/python layout/logic/camera_port_switch.py board      # board edit, writes WORK/logic.kicad_pcb
  tools/.venv/bin/python layout/logic/camera_port_switch.py trim       # after a DRC of WORK into WORK/drc.json
  tools/.venv/bin/python layout/logic/camera_port_switch.py publish
"""
import argparse, csv, json, shutil, sys, time
from shapely.geometry import LineString, Point, Polygon, box
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(HERE), str(E / 'tools'), str(E / 'logic')]
from common import Contract, pcb, nm, mm, vec, hashfile
from gen import schematic

SRC = E / 'logic'
OUT = E / 'tools/out/logic'
REF = HERE / 'ref/pre-camera-port-switch'
WORK = OUT / 'camera-port-work'
CHECKS = HERE / 'camera-port-checks'
SOURCES = ('parts.csv', 'netlist.csv', 'positions.csv', 'switch_ratings.csv', 'placement_notes.md')
RETIRED = [r for k in (1, 2) for r in (f'U_EFUSE_PORT_{k}', f'R_PORT{k}_ILM', f'C_PORT{k}_DVDT', f'C_PORT{k}_IN',
           f'R_PORT{k}_BLEED', f'R_PORT{k}_ATTACH_PU', f'R_PORT{k}_EN_T', f'R_PORT{k}_EN_B', f'Q_PORT{k}_EN')]
RETIRED_NETS = {n for k in (1, 2) for n in (f'PORT{k}_EN', f'PORT{k}_DVDT', f'PORT{k}_ILM', f'USBC_PORT{k}_ATTACH_N')}
TPS_ROW = ('electronic,TPS25810RVCR,USB-C data port {k} 5 V through its own VBUS switch (OUT pins 14-15),3.0,3.64,'
           '"current limit 3.16-3.64 A (CHG = CHG_HI = high), thermal cycling above 135 C, retry",5.2,3.0,6.5,'
           '"recommended continuous OUT current 3 A; IOS min 3.16 A over TJ -40..125 C",1.0,1.0,'
           '"0.41 W at 46 mOhm (TJ <= 85 C); TJ 72 C at 40 C bay air, 92 C at the 55.5 C inlet ceiling",'
           '"TPS25810 sections 6.3 and 6.5; owner decision #4 2026-12-05, one datasheet margin (camera-port-checks/gate.json)",pass')
BAND2 = (5.6, 58.70, 12.0, 59.45)          # port 2 VBUS band, board mm
PORT1_LANDING = [(5.6, 77.05), (9.45, 77.05), (9.45, 78.40), (8.55, 78.40), (8.55, 78.0), (5.6, 78.0)]


def backup():
    REF.mkdir(parents=True, exist_ok=True)
    if not (REF / 'logic.kicad_pcb').exists():
        for name in SOURCES:
            shutil.copy2(SRC / name, REF / name)
        for name in ('logic.kicad_pcb', 'logic.kicad_pro', 'logic.kicad_dru', 'positions.csv', 'nc-map.json'):
            shutil.copy2(OUT / name, REF / ('out-positions.csv' if name == 'positions.csv' else name))
    for name in SOURCES:
        shutil.copy2(REF / name, SRC / name)
    shutil.copy2(REF / 'out-positions.csv', OUT / 'positions.csv')


def edit_csv(path, fn):
    with path.open(newline='') as f:
        rows = list(csv.reader(f))
    with path.open('w', newline='') as f:
        csv.writer(f, lineterminator='\n').writerows(fn(rows))


def sources():
    gone = set(RETIRED)

    def parts(rows):
        out = [r for r in rows if r[0] not in gone]
        for r in out:
            if r[0].startswith('C_USBC_15W_VBUS_'):
                r[1:4] = ['10uF 25V X5R', 'CL21A106KAYNNNE', 'C15850']
                r[8] = 'TPS25810 OUT capacitor, 10 uF ceramic per the datasheet (8.2.1.1.1)'
            if r[0] in ('U_USBC_PORT_1', 'U_USBC_PORT_2'):
                r[8] = 'Own VBUS switch feeds the port: OUT 14-15 to VBUS, 3 A Rp, limit 3.16-3.64 A; UFP open'
        return out

    def netlist(rows):
        out = [r for r in rows if r[0] not in gone]
        for r in out:
            if r[0] in ('U_USBC_PORT_1', 'U_USBC_PORT_2'):
                k = r[0][-1]
                if r[1] in ('14', '15'):
                    r[3] = f'USBC_DATA_15W_{k}_VBUS'
                elif r[1] == '19':
                    r[3] = ''
        assert not any(r[3] in RETIRED_NETS for r in out)
        return out

    def ratings(rows):
        out = [r for r in rows if r[0] not in gone]
        for i, r in enumerate(out):
            if r[0] in ('U_USBC_PORT_1', 'U_USBC_PORT_2'):
                out[i] = [r[0]] + next(csv.reader([TPS_ROW.format(k=r[0][-1])]))
        return out

    edit_csv(SRC / 'parts.csv', parts)
    edit_csv(SRC / 'netlist.csv', netlist)
    edit_csv(SRC / 'positions.csv', lambda rows: [r for r in rows if r[0] not in gone])
    edit_csv(OUT / 'positions.csv', lambda rows: [r for r in rows if r[0] not in gone])
    edit_csv(SRC / 'switch_ratings.csv', ratings)
    # placement_notes.md close rules: drop the eFuse neighbours, tie the port capacitor to the OUT pin
    pn = SRC / 'placement_notes.md'
    text = pn.read_text()
    a = text.index('```json') + len('```json')
    z = text.index('```', a)
    cfg = json.loads(text[a:z])
    keep = []
    for rule in cfg['close']:
        if rule.get('ref') in gone:
            continue
        if rule.get('target', '').startswith('U_EFUSE_PORT_'):
            rule = dict(rule, target='U_USBC_PORT_' + rule['target'][-1], pad='14')
        keep.append(rule)
    cfg['close'] = keep
    assert 'U_EFUSE_PORT_' not in json.dumps(cfg) and not any(r in json.dumps(cfg) for r in gone)
    text = text[:a] + '\n' + json.dumps(cfg, indent=1) + '\n' + text[z:]
    row = ('| TPS259470A on Orange Pi and each camera port | 10 nF DVDT, 0.20 V/ms typical, 4.7 µF fitted per port | '
           '0.94 mA per board port, plus 0.20 mA per µF in the attached device. At 470 µF total, about 0.094 A typical. |')
    assert text.count(row) == 1
    text = text.replace(row, '| TPS259470A on the Orange Pi port | 10 nF DVDT, 0.20 V/ms typical, 4.7 µF fitted | '
                        '0.94 mA on the board, plus 0.20 mA per µF in the attached device. At 470 µF total, about 0.094 A typical. |\n'
                        '| TPS25810 on each camera port (L71) | OUT rise 1.2 ms minimum (0.5 to 4.5 V), 10 µF fitted per port | '
                        '33 mA on the board, plus 3.3 mA per µF in the attached device. At 470 µF total, about 1.6 A at the fastest '
                        'rise, inside the 3.16 A minimum current limit. |')
    pn.write_text(text)


def regenerate_schematic():
    c = Contract(SRC)
    WORK.mkdir(exist_ok=True)
    out = c.out
    c.out = WORK
    root, paths = schematic(c)
    c.out = out
    return c, root, paths


def lookup_net(b, name):
    n = b.FindNet(name)
    if n is None:
        n = pcb.NETINFO_ITEM(b, name)
        b.Add(n)
    return n


def key(p):
    return tuple(round(v, 4) for v in p)


def remove_segments(b, net, layer, ends):
    want = {frozenset(key(p) for p in e) for e in ends}
    found = []
    for t in b.GetTracks():
        if t.GetNetname() == net and t.Type() == pcb.PCB_TRACE_T and t.GetLayer() == layer:
            k = frozenset((key((mm(t.GetStart().x), mm(t.GetStart().y))), key((mm(t.GetEnd().x), mm(t.GetEnd().y)))))
            if k in want:
                found.append((k, t))
    missing = want - {k for k, _ in found}
    assert not missing, (net, missing)
    for _, t in found:
        b.RemoveNative(t)


def remove_via(b, net, at):
    v = [t for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T and t.GetNetname() == net
         and abs(mm(t.GetPosition().x) - at[0]) < 2e-3 and abs(mm(t.GetPosition().y) - at[1]) < 2e-3]
    assert len(v) == 1, (net, at, len(v))
    b.RemoveNative(v[0])


def set_outline(z, pts):
    o = z.Outline(); o.RemoveAllContours(); o.NewOutline()
    for x, y in pts:
        o.Append(nm(x), nm(y))
    z.CacheBoundingBox()        # the filler selects knockouts by the cached box


def landing(b, net, prio, box):
    x0, y0 = box
    hit = [z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == net and z.GetAssignedPriority() == prio
           and z.IsOnLayer(pcb.F_Cu) and abs(mm(z.GetBoundingBox().GetX()) - x0) < .05
           and abs(mm(z.GetBoundingBox().GetY()) - y0) < .05]
    assert len(hit) == 1, (net, prio, len(hit))
    return hit[0]


def board(c, root, paths):
    b = pcb.LoadBoard(str(REF / 'logic.kicad_pcb'))
    fps = {f.GetReference(): f for f in b.GetFootprints()}
    def outline(z):
        o = z.Outline()
        return Polygon([(mm(o.CVertex(i).x), mm(o.CVertex(i).y)) for i in range(o.TotalVertices())]).buffer(0)

    def pad_poly(p):
        s = pcb.SHAPE_POLY_SET(); p.TransformShapeToPolygon(s, pcb.F_Cu, 0, 2000, pcb.ERROR_INSIDE); o = s.Outline(0)
        return Polygon([(mm(o.CPoint(j).x), mm(o.CPoint(j).y)) for j in range(o.PointCount())])
    gone_pads = [(p.GetNetname(), pad_poly(p)) for r in RETIRED for p in fps[r].Pads() if p.IsOnLayer(pcb.F_Cu)]
    for r in RETIRED:
        b.RemoveNative(fps.pop(r))
    # Small F.Cu pad landings left serving only removed pads: a leaf zone (under 1.5 mm2, joined to at most one
    # via or track of its net) that touches a removed pad of its net and no remaining pad. Sheets and
    # landings that join other copper are kept; DRC (0 unconnected) checks nothing else depended on them.
    kept_pads = [(p.GetNetname(), pad_poly(p)) for f in fps.values() for p in f.Pads() if p.IsOnLayer(pcb.F_Cu)]
    def item(t):
        if t.Type() == pcb.PCB_VIA_T:
            return Point(mm(t.GetPosition().x), mm(t.GetPosition().y)).buffer(mm(t.GetWidth(pcb.F_Cu)) / 2)
        return LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]).buffer(mm(t.GetWidth()) / 2)
    items = [(t.GetNetname(), item(t)) for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T or t.GetLayer() == pcb.F_Cu]
    orphan = []
    for z in list(b.Zones()):
        if z.GetIsRuleArea() or not z.IsOnLayer(pcb.F_Cu) or z.GetAssignedPriority() == 0:
            continue
        g, n = outline(z), z.GetNetname()
        if (g.area < 1.5 and any(n == m and g.intersects(q) for m, q in gone_pads)
                and not any(n == m and g.intersects(q) for m, q in kept_pads)
                and sum(n == m and g.intersects(q) for m, q in items) <= 1):
            orphan.append((n, z.GetAssignedPriority(), [round(v, 2) for v in g.bounds])); b.RemoveNative(z)
    print('landings of removed pads', orphan)
    for t in list(b.GetTracks()):
        n = t.GetNetname()
        if n in RETIRED_NETS or n.startswith('unconnected-(U_EFUSE_PORT_'):
            b.RemoveNative(t)
    for z in list(b.Zones()):
        n = z.GetNetname()
        if not z.GetIsRuleArea() and (n in RETIRED_NETS or n.startswith('unconnected-(U_EFUSE_PORT_')):
            b.RemoveNative(z)
    # pad nets and schematic links of the two controllers, and the capacitor values
    nc = {(e['ref'], e['pad']): e['kicad_net'] for e in json.loads((WORK / 'nc-map.json').read_text())}
    for ref in ('U_USBC_PORT_1', 'U_USBC_PORT_2', 'C_USBC_15W_VBUS_1', 'C_USBC_15W_VBUS_2'):
        fp = fps[ref]
        fp.SetValue(c.byref[ref]['value'])
        p = paths[ref]
        fp.SetPath(pcb.KIID_PATH(f"/{root}/{p['sheet']}/{p['uuid']}"))
        for pad in fp.Pads():
            row = c.pins.get((ref, pad.GetNumber()))
            want = (row['net'] if row else '') or nc.get((ref, pad.GetNumber()))
            if want and want != pad.GetNetname():
                pad.SetNet(lookup_net(b, want))
                if row:
                    pad.SetPinFunction(row['pin_name'])

    # port 1: the vacated eFuse input landing joins the OUT pads to the eFuse output landing
    z = landing(b, '+5V_SYS', 236, (5.601, 77.05))
    z.SetNet(b.FindNet('USBC_DATA_15W_1_VBUS')); z.SetZoneName('USBC_DATA_15W_1_VBUS pad connection')
    set_outline(z, PORT1_LANDING)

    # port 2: clear the REF/REF_RTN band crossings, then the landing becomes a VBUS band to the OUT pads
    F, IN3 = pcb.F_Cu, pcb.In3_Cu
    remove_segments(b, 'USBC2_REF', F, [((9.37, 58.8806), (9.37, 59.48)), ((9.37, 59.48), (8.625, 60.225))])
    remove_segments(b, 'USBC2_REF', IN3, [((10.7279, 57.3418), (10.4567, 57.3418)), ((10.4567, 57.3418), (9.37, 58.4285)),
                                          ((9.37, 58.4285), (9.37, 58.8806))])
    remove_via(b, 'USBC2_REF', (9.37, 58.8806))
    remove_segments(b, 'USBC2_REF_RTN', F, [((10.6, 59.85), (10.95, 59.5)), ((10.6, 59.85), (10.275, 60.225))])
    remove_segments(b, 'USBC2_REF_RTN', IN3, [((11.0, 59.3), (11.0, 58.4)), ((11.0, 58.4), (12.0, 57.4)), ((12.0, 57.4), (12.0, 57.2)),
                                              ((12.0, 57.2), (12.1, 57.2)), ((12.1, 57.2), (12.1, 56.9)), ((12.1, 56.9), (12.8, 56.2)),
                                              ((12.8, 56.2), (12.8, 55.9))])
    remove_via(b, 'USBC2_REF_RTN', (10.95, 59.5))
    remove_via(b, '+5V_USBC_BANK2', (6.808267, 59.617502))      # fed the eFuse input landing only
    z = landing(b, '+5V_USBC_BANK2', 236, (5.6, 59.051))
    o = z.Outline()
    old = Polygon([(mm(o.CVertex(i).x), mm(o.CVertex(i).y)) for i in range(o.TotalVertices())])
    band = old.union(box(*BAND2)).simplify(.001)
    z.SetNet(b.FindNet('USBC_DATA_15W_2_VBUS')); z.SetZoneName('USBC_DATA_15W_2_VBUS pad connection')
    z.SetAssignedPriority(250)                                   # above the shell ground landing (243)
    set_outline(z, list(band.exterior.coords)[:-1])
    # shell-ground landings the band now crosses keep only their connected copper
    for g in b.Zones():
        if (not g.GetIsRuleArea() and g.GetNetname() == 'LOGIC_GND' and g.IsOnLayer(F)
                and g.GetZoneName().endswith('pad connection')):
            bb = g.GetBoundingBox()
            if box(mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())).intersects(box(*BAND2)):
                g.SetIslandRemovalMode(pcb.ISLAND_REMOVAL_MODE_ALWAYS)
    pcb.ZONE_FILLER(b).Fill(b.Zones())

    # reroute REF and REF_RTN from the resistor to their remaining vias
    from route_cuts import engine, shield_for, IN2, B
    from route_logic import search, F as RF, IN3 as RIN3
    from patch_dec05 import point_cells, pinmap
    import route_cuts
    en = engine(c, b, shield_for(b).buffer(.37))
    # the router treats pours as soft; keep the new VBUS band whole (tracks and vias)
    en.poly(box(BAND2[0], BAND2[1], BAND2[2], 59.6), -1, RF, 0, kind=3)
    pads = pinmap(b)
    added, faults = [], []
    mask = (1 << RF) | (1 << IN2) | (1 << RIN3) | (1 << B)
    for term, via in (('R_USBC2_REF.1', (10.7279, 57.3418)), ('R_USBC2_REF.2', (12.85, 55.7))):
        pad = pads[term]; n = pad.GetNetname()
        targets = point_cells([via], RF) | point_cells([via], RIN3)
        path, why = search(en, pad.GetNetCode(), c.classes[n], en.seeds(pad, mask), targets, mask,
                           deadline=time.monotonic() + 20, paddings=(1.7, 3))
        if not path:
            faults.append((term, why)); continue
        route_cuts.R.lay(b, en, n, c.classes[n], path, added)
    # Port 2's IN pins (2-8) now carry the port's 3 A (3.64 A at the limit). Before, they drew only the
    # controller's supply, through thin F.Cu tracks and two 0.3 mm vias from the In3 bank-2 plane. A via
    # near the pins would take most of the current, and only one or two fit there (the pins, the ESD part,
    # the input capacitors and the USB_EXP1 pair's In1 reference strip leave no more room), against
    # 0.4 A per 0.3 mm via with the 1.25 sharing margin. So the feed is an F.Cu pour from the bank-2 via
    # cluster at x 9-13, y 66-70 (1.0-1.05 mm drills) up the east side of the pins, and the two small
    # vias by the pins (15.1, 55.6) and (13.95, 63.15) are removed. The pour takes priority over the
    # top-layer ground strip at y 64.4-65.2 (it holds no ground pad or via) and leaves the ground via at
    # (15.51, 64.86) its landing; it overlaps the via cluster's landing at y 66.4-67 and joins the west
    # bank-2 sheet below the 10 uF input capacitor, so that sheet no longer feeds the pins only through
    # the 0.34 mm strip left above the capacitor's ground pad once the old eFuse input landing became VBUS.
    from route_logic import add_zone, F as LF
    remove_via(b, '+5V_USBC_BANK2', (15.1, 55.6))
    remove_via(b, '+5V_USBC_BANK2', (13.946345, 63.146745))
    from shapely.ops import unary_union
    feed = unary_union([box(14.95, 55.9, 15.85, 61.6), box(13.6, 61.0, 15.85, 66.4), box(11.6, 62.5, 13.6, 67.0), box(9.9, 63.0, 11.6, 67.0)]).difference(box(14.6, 64.6, 15.9, 65.7))
    z = add_zone(b, c, '+5V_USBC_BANK2', LF, feed, 165, minw=.16)
    z.SetZoneName('+5V_USBC_BANK2 port 2 input feed')
    # The 10 uF input capacitor C_USBC2_IN reached the west bank-2 sheet only through a 0.38 mm landing
    # looped over its ground pad. In parallel with the feed pour that loop would carry ~3 A (26 C by
    # IPC-2221); the capacitor's bank-2 pad now sits on the feed pour, so the loop is removed.
    b.RemoveNative(landing(b, '+5V_USBC_BANK2', 241, (8.31, 60.91)))
    en.close()
    assert not faults, faults
    pcb.ZONE_FILLER(b).Fill(b.Zones())
    for name in ('logic.kicad_pro', 'logic.kicad_dru', 'fp-lib-table'):
        shutil.copy2(OUT / name if name == 'fp-lib-table' else REF / name, WORK / name)
    shutil.copytree(SRC / 'lib.pretty', WORK / 'lib.pretty', dirs_exist_ok=True)
    pcb.SaveBoard(str(WORK / 'logic.kicad_pcb'), b)
    for name in ('logic.kicad_pro', 'logic.kicad_dru'):          # SaveBoard rewrites the project file
        shutil.copy2(REF / name, WORK / name)
    refill()
    print('board staged', hashfile(WORK / 'logic.kicad_pcb')[:12], 'routes', len(added))


def refill():
    # An in-session fill after the outline edits left stale knockouts; a fill of the reloaded board is exact.
    b = pcb.LoadBoard(str(WORK / 'logic.kicad_pcb'))
    pcb.ZONE_FILLER(b).Fill(b.Zones())
    pcb.SaveBoard(str(WORK / 'logic.kicad_pcb'), b)
    for name in ('logic.kicad_pro', 'logic.kicad_dru'):
        shutil.copy2(REF / name, WORK / name)


def trim():
    """Remove copper that served only the removed parts: dangling tracks and vias reported by DRC
    inside the two port areas. Run after a DRC of WORK/logic.kicad_pcb into WORK/drc.json; repeat until none."""
    drc = json.loads((WORK / 'drc.json').read_text())
    area = [(0, 50, 22, 68), (0, 70, 22, 95)]
    before = {v['items'][0]['uuid'] for v in json.loads((CHECKS / 'before-drc.json').read_text())['violations']
              if v['type'] in ('track_dangling', 'via_dangling')}       # dangling before this change: left alone
    dang = set()
    for v in drc['violations']:
        if v['type'] in ('track_dangling', 'via_dangling'):
            p = v['items'][0]['pos']
            if any(x0 <= p['x'] <= x1 and y0 <= p['y'] <= y1 for x0, y0, x1, y1 in area):
                dang.add(v['items'][0]['uuid'])
    dang -= before
    b = pcb.LoadBoard(str(WORK / 'logic.kicad_pcb'))
    n = 0
    for t in list(b.GetTracks()):
        if t.m_Uuid.AsString() in dang:
            b.RemoveNative(t); n += 1
    pcb.ZONE_FILLER(b).Fill(b.Zones())
    pcb.SaveBoard(str(WORK / 'logic.kicad_pcb'), b)
    for name in ('logic.kicad_pro', 'logic.kicad_dru'):
        shutil.copy2(REF / name, WORK / name)
    print('trimmed', n)


def publish(c):
    for p in WORK.iterdir():
        if p.suffix == '.kicad_sch' or p.name in ('schematic.net', 'schematic-check.json', 'nc-map.json', 'logic.kicad_pcb'):
            shutil.copy2(p, OUT / p.name)
    for name in ('logic.kicad_pro', 'logic.kicad_dru'):
        shutil.copy2(REF / name, OUT / name)
    m = json.loads((OUT / 'manifest.json').read_text())
    m.update(inputs=c.input_hashes(), parts=len(c.parts), pins=len(c.pins), nets=len(c.nets))
    (OUT / 'manifest.json').write_text(json.dumps(m, indent=2, sort_keys=True) + '\n')
    print('published', hashfile(OUT / 'logic.kicad_pcb')[:12])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('stage', choices=('sources', 'board', 'trim', 'publish'))
    s = ap.parse_args().stage
    if s == 'sources':
        backup(); sources(); regenerate_schematic()
    elif s == 'board':
        c, root, paths = regenerate_schematic()
        board(c, root, paths)
    elif s == 'trim':
        trim()
    else:
        publish(Contract(SRC))


if __name__ == '__main__':
    main()
