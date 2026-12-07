#!/usr/bin/env python3
"""Board-to-board link: Molex Mini-Fit Jr 2x8 (J_LINK) -> XT30(2+2) (J_LINK_PWR) + JST GH 5 (J_LINK_SIG).
On pdn2 the 12 V logic feed J_UMBILICAL_PDN_XT60 also changes from XT60PW-F to XT30PW-F. Rerunnable from
layout/<board>/ref-before-link/.

Owner (2026-12-06): "sure, switch to XT30 2+2 and JST GH." (one fewer connector family: no Mini-Fit terminals,
crimp tool or housings). For the logic feed, "proceed": XT60 leaves Tinfox; the logic board draws about 10.7 A
against the XT30's 15 A drawing rating.

Placement. Both new plugs go on the short edge J_LINK used, mating outward (pdn2 west edge, core east edge).
- XT30PW(2+2)-M: mating face 0.5 mm beyond the edge, as on breakout6, because the female plug's nose reaches
  below the pin axis and no board lip may sit under it. Its pad 1 (VBAT_AUX) lies toward the existing VBAT_AUX
  copper, so the feed copper stays short; pad 2 (ground) and the two loop pins lie on the far side.
- The VBAT_AUX pour is redrawn to reach pad 1 only and to keep away from the loop pins: ground fill surrounds
  them, so a solder bridge from the loop can only reach ground (disarm), never the battery (which would hold the
  loop closed and defeat the e-stop).
- SM05B-GHS-TB: mating face 0.6 mm inside the edge (its mounting pads reach past the face), beside the XT30 on the side nearest the link signal parts, with its
  courtyard clear of the XT30's 23.5 mm hand-space courtyard.
- pdn2 logic feed: the XT30PW-F takes the XT60's pin row and keeps its mating face 0.5 mm inside the east edge,
  as the 12V EXT XT30PW-F above it.
Copper: link-net tracks inside the old J_LINK area are removed with any stubs left dangling, tracks and vias that
clash with the new pads are removed, the VBAT_AUX pours are redrawn and the board's finisher router joins the open
items. Silk labels follow the plugs.

usage (from electronics/): tools/.venv/bin/python layout/pdn2/link_xt30.py pdn2|pdn [--place-only] [--adopt]
  --adopt copies the checked board, schematic and positions into tools/out/<board>/ when DRC is 0/0/0.
"""
import copy, csv, json, shutil, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(E / 'tools')]
from common import Contract, pcb, LAYERS, dump, pad_shape
from gen import schematic
from shapely.geometry import Point, LineString, box
from shapely.ops import unary_union
import route

mm, nm = pcb.ToMM, pcb.FromMM

BOARDS = {
    'pdn2': dict(
        # XT30 face at x -0.5 (cx = -0.5 + 11.78); pad 1 at y 27.18, pad 2 at 32.18, loop pins at y 36.03.
        # GH face 0.6 mm inside the edge (cx 3.1): its mounting pads reach 0.25 mm past the face and need the board's
        # 0.3 mm copper-to-edge clearance. Courtyard y 8.81-19.59: south of the H_MOUNT_1 keep-out (8.6), north of
        # the XT30 courtyard (19.64).
        place={'J_LINK_PWR': (11.28, 31.6, -90.0), 'J_LINK_SIG': (3.1, 14.2, -90.0)},
        # Same pin row as the XT60 it replaces; contacts 14.1 mm behind the mating face, face 0.45 mm inside x 124.
        replace={'J_UMBILICAL_PDN_XT60': (109.45, 35.5, -90.0)},
        old_rect=(0.0, 7.5, 22.6, 44.5),
        link_nets={'+5V_LINK', 'PDN_PRI_I2C_SDA', 'PDN_PRI_I2C_SCL', 'AUX_EN', 'LINK_LOOP'},
        # VBAT_AUX F/In3/B pour (was x 4-28, y 30-58.8): a tongue north to pad 1, a notch around pad 2 and the loop pins.
        vbat={((4.0, 30.0), (28.0, 30.0), (28.0, 58.8), (4.0, 58.8)):
              [(8.6, 24.6), (28.0, 24.6), (28.0, 58.8), (4.0, 58.8), (4.0, 39.2), (13.9, 39.2), (13.9, 29.9), (8.6, 29.9)]},
        no_track=None,
        drop_text={'VBAT+  1/2/3/9/10', 'GND  4/7/11/12/15', 'LINK TO BOARD 1  20 A'},
        # Label along the plug body, east of its pin-1 '+' and north of the ceramics at y 44 (the longer
        # 'LINK TO BOARD 1  20 A' read as '1+' against the mark and ran into them).
        add_text=[('LINK PWR  20 A', (15.3, 31.6), 90.0, 1.2), ('LINK SIG', (7.6, 14.2), 90.0, 1.0)],
        drc_out='routing-drc.json'),
    'pdn': dict(
        # XT30 face at x 130.5 (cx = 130.5 - 11.78); pad 1 at y 95.72 beside the VBAT_AUX junction, pad 2 at 90.72,
        # loop pins at y 86.87. Courtyard y 79.68-103.26, south of the button parts (to 79.47).
        # GH face 0.6 mm inside the edge (cx 126.9, as on pdn2), courtyard y 103.61-114.39.
        place={'J_LINK_PWR': (118.72, 91.3, 90.0), 'J_LINK_SIG': (126.9, 109.0, 90.0)},
        replace={},
        old_rect=(107.0, 79.5, 130.0, 116.0),
        link_nets={'+5V_LINK', 'PDN_PRI_I2C_SDA', 'PDN_PRI_I2C_SCL', 'AUX_EN', 'ESTOP_LOOP_L', 'ESTOP_LOOP_A'},
        # VBAT_AUX F/In3/B pour: the old 13 x 14.3 mm block north of the junction becomes a 6 mm band
        # (F + B + In3 at half = 15 mm of 2 oz equivalent, against 10.7 mm needed at 30 A) east to pad 1.
        vbat={((117.6, 79.3), (104.6, 79.3), (104.6, 90.6), (94.2, 90.6), (94.2, 98.4), (104.6, 98.4), (104.6, 93.6), (117.6, 93.6)):
              [(94.2, 90.6), (104.6, 90.6), (104.6, 92.9), (121.2, 92.9), (121.2, 98.9), (104.6, 98.9), (104.6, 98.4), (94.2, 98.4)]},
        no_track=('No tracks: VBAT_AUX approach',
                  [(101.2, 88.25), (108.5, 88.25), (108.5, 92.9), (121.2, 92.9), (121.2, 98.9), (95.2, 98.9), (95.2, 97.2),
                   (93.95, 97.2), (93.95, 90.5), (101.2, 90.5)]),
        drop_text={'LINK'},
        add_text=[('LINK PWR', (115.75, 91.3), 90.0, 1.0), ('LINK SIG', (122.85, 109.0), 90.0, 1.0)],
        drc_out='checks-drc.json'),
}
POWER_PADS = {'J_LINK_PWR': ('1', '2')}


def drc(work, name, tag):
    report = work / f'drc-{tag}.json'
    subprocess.run(['kicad-cli', 'pcb', 'drc', '--format', 'json', '--schematic-parity', '--severity-all',
                    '-o', str(report), str(work / f'{name}.kicad_pcb')], check=True, capture_output=True)
    return json.loads(report.read_text())


def summary(rep):
    return (sum(v['severity'] == 'error' for v in rep['violations']), len(rep['unconnected_items']),
            len(rep['schematic_parity']), sum(v['severity'] == 'warning' for v in rep['violations']))


def fill(b):
    pcb.ZONE_FILLER(b).Fill(b.Zones())


def outline(z):
    o = z.Outline(); return tuple((round(mm(o.CVertex(i).x), 2), round(mm(o.CVertex(i).y), 2)) for i in range(o.TotalVertices()))


def set_outline(z, pts):
    o = z.Outline(); o.RemoveAllContours(); o.NewOutline()
    for x, y in pts: o.Append(nm(x), nm(y))


def item_shape(t):
    if t.Type() == pcb.PCB_VIA_T:
        p = t.GetPosition(); return Point(mm(p.x), mm(p.y)).buffer(mm(t.GetWidth(pcb.F_Cu)) / 2)
    a, e = t.GetStart(), t.GetEnd()
    return LineString([(mm(a.x), mm(a.y)), (mm(e.x), mm(e.y))]).buffer(mm(t.GetWidth()) / 2)


def dangling(b):
    b.BuildConnectivity(); cn = b.GetConnectivity()
    return {t.m_Uuid.AsString() for t in b.GetTracks() if cn.TestTrackEndpointDangling(t, False)}


def unstub(b, base):
    k = 0
    while True:
        now = dangling(b) - base
        dead = [t for t in b.GetTracks() if t.m_Uuid.AsString() in now]
        if not dead: return k
        for t in dead: b.RemoveNative(t)
        k += len(dead)


def island_vias(b):
    """A ground via for each outer-layer GND fill island that holds a GND pad but no via or through-hole pin.
    New signal tracks can wall off a small pad's fill (pdn2: C_LINK_5V between +5V_LINK and the new I2C runs)."""
    from common import shape
    b.BuildConnectivity()
    vias = [t for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T]
    anchors = [Point(mm(v.GetPosition().x), mm(v.GetPosition().y)) for v in vias if v.GetNetname() == 'GND']
    anchors += [Point(mm(q.GetPosition().x), mm(q.GetPosition().y)) for f in b.GetFootprints() for q in f.Pads() if q.GetNetname() == 'GND' and q.GetDrillSize().x]
    gpads = [Point(mm(q.GetPosition().x), mm(q.GetPosition().y)) for f in b.GetFootprints() for q in f.Pads() if q.GetNetname() == 'GND']
    other = []
    for f in b.GetFootprints():
        for q in f.Pads():
            if q.GetNetname() != 'GND':
                other += [pad_shape(q, l) for l in LAYERS if q.IsOnLayer(l)]
            if q.GetDrillSize().x: other.append(Point(mm(q.GetPosition().x), mm(q.GetPosition().y)).buffer(mm(q.GetDrillSize().x) / 2 + .05))
    other += [item_shape(t) for t in b.GetTracks() if t.GetNetname() != 'GND' or t.Type() == pcb.PCB_VIA_T]
    other += [shape(z.Outline()) for z in b.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowVias()]
    other = unary_union(other)
    added = []
    for z in b.Zones():
        if z.GetIsRuleArea() or z.GetNetname() != 'GND': continue
        for l in (pcb.F_Cu, pcb.B_Cu):
            if not z.IsOnLayer(l): continue
            g = shape(z.GetFilledPolysList(l))
            for part in getattr(g, 'geoms', [g]):
                if part.is_empty or any(part.contains(a) for a in anchors) or not any(part.contains(q) for q in gpads): continue
                room = part.buffer(-.3).difference(other.buffer(.3 + .2))
                if room.is_empty: print(' island at', [round(v, 1) for v in part.bounds], 'has no room for a via'); continue
                c = room.representative_point()
                v = pcb.PCB_VIA(b); v.SetPosition(pcb.VECTOR2I(nm(c.x), nm(c.y))); v.SetWidth(nm(.6)); v.SetDrill(nm(.3))
                v.SetLayerPair(pcb.F_Cu, pcb.B_Cu); v.SetNet(b.FindNet('GND')); b.Add(v)
                anchors.append(c); added.append((round(c.x, 2), round(c.y, 2)))
    return added


def inside(pt, r):
    return r[0] <= pt[0] <= r[2] and r[1] <= pt[1] <= r[3]


def new_footprint(c, b, ref, xy, rot, path, nc_names):
    f = c.footprint(c.byref[ref])
    f.SetPosition(pcb.VECTOR2I(nm(xy[0]), nm(xy[1]))); f.SetOrientationDegrees(rot)
    f.SetPath(pcb.KIID_PATH(path)); f.Reference().SetVisible(False); f.Value().SetVisible(False)
    b.Add(f)
    count = {}
    for p in f.Pads(): count[p.GetNumber()] = count.get(p.GetNumber(), 0) + 1
    seen = {}
    for p in f.Pads():
        num = p.GetNumber(); row = c.pins[ref, num]; net = row['net']
        p.SetPinFunction(row['pin_name']); p.SetPinType('passive' if net else 'no_connect')
        if not net:
            seen[num] = seen.get(num, 0) + 1
            net = nc_names[ref, num] + (f'_{seen[num]}' if count[num] > 1 else '')
            if b.FindNet(net) is None: b.Add(pcb.NETINFO_ITEM(b, net, max(b.GetNetsByNetcode().keys()) + 1))
        if num in POWER_PADS.get(ref, ()):
            p.SetLocalZoneConnection(pcb.ZONE_CONNECTION_FULL)   # 20 A feed and return straight into the pours, as J_LINK
        p.SetNet(b.FindNet(net))
    return f


def text(b, s, xy, angle, size):
    t = pcb.PCB_TEXT(b); t.SetText(s); t.SetLayer(pcb.F_SilkS)
    t.SetTextSize(pcb.VECTOR2I(nm(size), nm(size))); t.SetTextThickness(nm(.15 if size <= 1.0 else .25))
    t.SetHorizJustify(pcb.GR_TEXT_H_ALIGN_CENTER); t.SetVertJustify(pcb.GR_TEXT_V_ALIGN_CENTER)
    t.SetTextAngleDegrees(angle); t.SetPosition(pcb.VECTOR2I(nm(xy[0]), nm(xy[1]))); b.Add(t)


def build(name, cfg):
    SRC, OUT = E / name, E / 'tools/out' / name
    REF = E / 'layout' / name / 'ref-before-link'; WORK = OUT / 'link-work'
    WORK.mkdir(exist_ok=True)
    for n in ('fp-lib-table',): shutil.copy2(OUT / n, WORK / n)
    if (WORK / 'lib.pretty').exists(): shutil.rmtree(WORK / 'lib.pretty')
    shutil.copytree(OUT / 'lib.pretty', WORK / 'lib.pretty')
    for n in (f'{name}.kicad_pro', f'{name}.kicad_dru'): shutil.copy2(REF / n, WORK / n)
    c = Contract(SRC); draft = copy.copy(c); draft.out = WORK
    root, meta = schematic(draft)          # writes the schematic, schematic.net, nc-map.json and schematic-check.json
    path = lambda ref: '/' + root + '/' + meta[ref]['sheet'] + '/' + meta[ref]['uuid']

    b = pcb.LoadBoard(str(REF / f'{name}.kicad_pcb'))
    base = dangling(b)
    # Old parts and their hole rule areas.
    b.RemoveNative(b.FindFootprintByReference('J_LINK'))
    for z in list(b.Zones()):
        if z.GetIsRuleArea() and z.GetZoneName().startswith('J_LINK '): b.RemoveNative(z)
    new = []
    for ref, (x, y, a) in cfg['place'].items():
        new.append(new_footprint(c, b, ref, (x, y), a, path(ref), draft.nc_names))
    for ref, (x, y, a) in cfg['replace'].items():
        old = b.FindFootprintByReference(ref); p = old.GetPath().AsString(); b.RemoveNative(old)
        new.append(new_footprint(c, b, ref, (x, y), a, p, draft.nc_names))
    # Link-net copper inside the old plug area goes; so does any other-net copper on the new pads.
    blocks = {li: [] for li in range(len(LAYERS))}
    for f in new:
        for p in f.Pads():
            for li, l in enumerate(LAYERS):
                if p.IsOnLayer(l): blocks[li].append((p.GetNetname(), pad_shape(p, l).buffer(.35)))
    gone = 0; cut = set()
    for t in list(b.GetTracks()):
        n = t.GetNetname(); s, e = t.GetStart(), t.GetEnd()
        ends = [(mm(s.x), mm(s.y)), (mm(e.x), mm(e.y))]
        kill = n in cfg['link_nets'] and any(inside(q, cfg['old_rect']) for q in ends)
        if not kill:
            g = item_shape(t)
            lis = range(len(LAYERS)) if t.Type() == pcb.PCB_VIA_T else [LAYERS.index(t.GetLayer())]
            kill = any(pn != n and g.intersects(ps) for li in lis for pn, ps in blocks[li])
        if kill:
            if n in cfg['link_nets']: cut |= {(n, q) for q in ends if not inside(q, cfg['old_rect'])}
            b.RemoveNative(t); gone += 1
    # Stubs stay until after routing: the finisher may join a new pad to the cut end of an existing route.
    # route.py treats the ends of a track on a layer it does not route (In1, In4) as via points; a cut end that
    # used to land on the Mini-Fit's through-hole pin has no via, so give it one.
    vias = 0
    for t in list(b.GetTracks()):
        if t.Type() == pcb.PCB_VIA_T or t.GetLayer() not in (pcb.In1_Cu, pcb.In4_Cu): continue
        for q in (t.GetStart(), t.GetEnd()):
            if (t.GetNetname(), (mm(q.x), mm(q.y))) in cut:
                v = pcb.PCB_VIA(b); v.SetPosition(q); v.SetWidth(nm(.6)); v.SetDrill(nm(.3))
                v.SetLayerPair(pcb.F_Cu, pcb.B_Cu); v.SetNet(t.GetNet()); b.Add(v); vias += 1
    print(name, 'removed', gone, 'tracks and vias; vias at inner-layer cut ends', vias)
    # Pours.
    for z in b.Zones():
        if z.GetIsRuleArea() or z.GetNetname() != 'VBAT_AUX': continue
        o = outline(z)
        for was, now in cfg['vbat'].items():
            if o == tuple((round(x, 2), round(y, 2)) for x, y in was): set_outline(z, now); print(' VBAT_AUX pour redrawn on', b.GetLayerName(z.GetFirstLayer()))
    if cfg['no_track']:
        rule = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetZoneName() == cfg['no_track'][0]]
        assert len(rule) == 1; set_outline(rule[0], cfg['no_track'][1])
    # The loop leaves and returns through the plug on pdn2: join its two pins beside the plug.
    if name == 'pdn2':
        f = b.FindFootprintByReference('J_LINK_PWR'); p3, p4 = (q for q in f.Pads() if q.GetNumber() in ('3', '4'))
        t = pcb.PCB_TRACK(b); t.SetStart(p3.GetPosition()); t.SetEnd(p4.GetPosition()); t.SetLayer(pcb.F_Cu)
        t.SetWidth(nm(.3)); t.SetNet(b.FindNet('LINK_LOOP')); b.Add(t)
    # Labels.
    for g in list(b.GetDrawings()):
        if isinstance(g, pcb.PCB_TEXT) and g.GetLayer() == pcb.F_SilkS and g.GetText() in cfg['drop_text']:
            c0 = g.GetPosition()
            if inside((mm(c0.x), mm(c0.y)), (cfg['old_rect'][0] - 3, cfg['old_rect'][1] - 3, cfg['old_rect'][2] + 3, cfg['old_rect'][3] + 3)):
                b.RemoveNative(g)
    for s, xy, a, size in cfg['add_text']: text(b, s, xy, a, size)
    fill(b)
    tmp = WORK / f'{name}.kicad_pcb'; pcb.SaveBoard(str(tmp), b)
    rep = drc(WORK, name, 'placed'); print('placed: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep), flush=True)
    if '--place-only' in sys.argv: return
    c.out = OUT; c.config['max_expansions'] = 80_000_000
    for attempt in range(3):
        if not rep['unconnected_items']: break
        b = pcb.LoadBoard(str(tmp)); eng = route.Engine(c, b); added = []
        failed = route.route_open(c, b, eng, rep, time.monotonic() + 500, added); eng.close()
        print('finisher pass', attempt + 1, 'added', len(added), 'items; failed', len(failed), failed, flush=True)
        fill(b); pcb.SaveBoard(str(tmp), b)
        rep = drc(WORK, name, f'routed{attempt}'); print('routed: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep), flush=True)
    b = pcb.LoadBoard(str(tmp)); print('stubs removed', unstub(b, base)); fill(b)
    print('ground island vias', island_vias(b)); fill(b); pcb.SaveBoard(str(tmp), b)
    rep = drc(WORK, name, 'final'); print('final: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep), flush=True)
    return rep


def adopt(name, cfg):
    """Copy the checked board and its schematic into tools/out/<name>/, update positions and the manifest."""
    OUT = E / 'tools/out' / name; WORK = OUT / 'link-work'
    rep = json.loads((WORK / 'drc-final.json').read_text())
    if summary(rep)[:3] != (0, 0, 0): raise SystemExit(f'not adopted: final DRC {summary(rep)}')
    for src in [WORK / f'{name}.kicad_pcb', *WORK.glob('*.kicad_sch'), WORK / 'schematic.net', WORK / 'nc-map.json', WORK / 'schematic-check.json']:
        shutil.copy2(src, OUT / src.name)
    shutil.copy2(WORK / 'drc-final.json', OUT / cfg['drc_out'])
    rows = {**cfg['place'], **cfg['replace']}
    for p in [OUT / 'positions.csv'] + ([HERE / 'positions.csv'] if name == 'pdn2' else []):
        with p.open(newline='') as f: old = list(csv.DictReader(f))
        out = []
        for r in old:
            if r['ref'] == 'J_LINK':
                out += [dict(ref=k, x=v[0], y=v[1], rotation=v[2], side='top') for k, v in cfg['place'].items()]
            elif r['ref'] in rows:
                x, y, a = rows[r['ref']]; out.append(dict(r, x=x, y=y, rotation=a))
            else: out.append(r)
        with p.open('w', newline='') as f:
            w = csv.DictWriter(f, ['ref', 'x', 'y', 'rotation', 'side'], lineterminator='\n'); w.writeheader(); w.writerows(out)
    c = Contract(E / name)
    m = json.loads(c.manifest.read_text())
    m.update(inputs=c.input_hashes(), parts=len(c.parts), pins=len(c.pins), nets=len(c.nets))
    dump(c.manifest, m)
    print(name, 'adopted')


if __name__ == '__main__':
    name = sys.argv[1]
    if '--adopt' in sys.argv: adopt(name, BOARDS[name])
    else: build(name, BOARDS[name])
