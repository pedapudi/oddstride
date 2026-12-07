#!/usr/bin/env python3
"""Motor core: the three KF128 screw terminals on the south edge become JST GH side-entry plugs (D104).

Owner (2026-12-06), on J_BAT_MID: "yes, proceed with the screw terminal swap for this and the neighboring two
screw terminals to be JST."

    J_BAT_MID     GH 4 (SM04B-GHS-TB)  1 BAT_MID_IN (about 21 V through 1 kohm in the adapter), 2 BAT_ID, 3-4 open
    J_ESTOP       GH 3 (SM03B-GHS-TB)  1 ARM_LOOP_B, 2 LOOP_SENSE, 3 open           (was J_ESTOP_SCREW)
    J_MASTER_PWR  GH 2 (HCTL HC-GH-2PWT, JST SM02B land pattern)  1 ground, 2 MASTER_CONTACT  (was J_MASTER_PWR_SCREW)

Different pin counts so no lead fits another of these sockets; the battery socket has the most pins, so the lead that
carries the middle wire fits neither other socket. Pin 1 and 2 keep their old meanings.

Placement: each plug sits where its terminal was, mating face 0.6 mm inside the south edge (y 116), as J_LINK_SIG on
the east edge (its mounting pads reach 0.25 mm past the face and need the 0.3 mm copper-to-edge clearance).
- J_BAT_MID at x 13.0 and J_ESTOP at x 22.0, the old centres.
- J_MASTER_PWR at x 64.47: its courtyard clears C_VW's by 0.005 mm on the west and its east mounting pad clears the
  LED_M_K via (67.95, 114.1) by 0.205 mm (0.2 mm rule). That 0.01 mm window is the whole room between the parts.

Copper: only the short signal tracks that ended in the old through-hole pads change. The SMD pads are on F.Cu, so
each net that reached its old pad on an inner or bottom layer gets one via just north of its pad; at the button
the via sits 0.1 mm off its pad, south of the In2 +5V_PRI track at y 109.1, and the ground pad gets a stitch via
to its west. Two ground stitch
vias under the battery plug's mounting pads move 1.75 mm north. Pours keep their outlines and are refilled.

usage (from electronics/): tools/.venv/bin/python layout/pdn/gh_signals.py [--adopt]
  The board is rebuilt from pdn/superseded/before-gh-signals/ into tools/out/pdn/gh-work/ and checked;
  --adopt copies the checked board, schematic and positions into tools/out/pdn/ when DRC shows 0 errors, 0 unconnected
  and 0 parity items.
"""
import copy, csv, json, shutil, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(E / 'tools')]
from common import Contract, pcb, dump
from gen import schematic

mm, nm = pcb.ToMM, pcb.FromMM
SRC, OUT = E / 'pdn', E / 'tools/out/pdn'
BEFORE = E / 'pdn/superseded/before-gh-signals'
WORK = OUT / 'gh-work'
FY = 112.9                      # footprint origin y: mating face at FY + 2.5 = 115.4, 0.6 mm inside the edge
OLD = {'J_BAT_MID': 'J_BAT_MID', 'J_ESTOP_SCREW': 'J_ESTOP', 'J_MASTER_PWR_SCREW': 'J_MASTER_PWR'}
PLACE = {'J_BAT_MID': (13.0, FY), 'J_ESTOP': (22.0, FY), 'J_MASTER_PWR': (64.47, FY)}
W = {'PWR_GND': .25}            # GNDMAIN class minimum; the signal nets use the SIG class 0.2 mm
# (net, layer, start, end) to remove; ends match to 0.01 mm.
REMOVE = [
    ('BAT_MID_IN', 'B.Cu', (13.7, 110.45), (13.35, 110.8)), ('BAT_MID_IN', 'B.Cu', (13.35, 110.8), (12.65, 110.8)),
    ('BAT_ID', 'In3.Cu', (15.2, 111.5), (15.35, 111.5)), ('BAT_ID', 'In3.Cu', (15.35, 111.5), (27.45, 99.4)),
    ('ARM_LOOP_B', 'F.Cu', (21.65, 104.0), (21.65, 110.8)),
    ('LOOP_SENSE', 'F.Cu', (24.2, 111.5), (25.7, 111.5)), ('LOOP_SENSE', 'F.Cu', (25.7, 111.5), (28.8, 108.4)),
    ('MASTER_CONTACT', 'In2.Cu', (64.12, 110.15), (65.77, 111.8)),
]
# New copper: (net, layer, [points]) polylines and (net, point) vias. Pad centres: J_BAT_MID 1-4 at x 11.125,
# 12.375, 13.625, 14.875; J_ESTOP 1-3 at 20.75, 22.0, 23.25; J_MASTER_PWR 1-2 at 63.845, 65.095; all at y 111.05.
ADD = [
    ('BAT_MID_IN', 'F.Cu', [(11.125, 111.05), (11.125, 109.6)]),
    ('BAT_MID_IN', 'B.Cu', [(11.125, 109.6), (11.125, 110.45), (13.7, 110.45)]),
    ('BAT_ID', 'F.Cu', [(12.375, 111.05), (12.375, 109.6)]),
    ('BAT_ID', 'In3.Cu', [(12.375, 109.6), (17.25, 109.6), (27.45, 99.4)]),
    ('ARM_LOOP_B', 'F.Cu', [(21.65, 104.0), (21.65, 109.6), (20.75, 110.5), (20.75, 111.05)]),
    ('ARM_LOOP_B', 'In2.Cu', [(21.65, 107.6), (21.65, 110.8)]),
    ('LOOP_SENSE', 'F.Cu', [(22.0, 111.05), (22.0, 110.25), (22.5, 109.75), (27.45, 109.75), (28.8, 108.4)]),
    ('MASTER_CONTACT', 'F.Cu', [(65.095, 111.05), (65.095, 109.8)]),
    ('MASTER_CONTACT', 'In2.Cu', [(64.12, 110.15), (64.47, 109.8), (65.095, 109.8)]),
    ('PWR_GND', 'F.Cu', [(63.845, 111.05), (62.9, 111.05)]),
]
VIAS = [('BAT_MID_IN', (11.125, 109.6)), ('BAT_ID', (12.375, 109.6)), ('ARM_LOOP_B', (21.65, 107.6)),
        ('MASTER_CONTACT', (65.095, 109.8)), ('PWR_GND', (62.9, 111.05))]
MOVE_VIAS = {('PWR_GND', (8.95, 112.95)): (8.95, 111.2), ('PWR_GND', (16.95, 112.95)): (16.95, 111.2)}
TEXT = {('BAT MID', (13.0, 107.6)): ('BATT MID/ID', (13.0, 107.6)), ('E-STOP', (22.0, 107.6)): ('E-STOP', (22.0, 107.6)),
        ('PWR BTN', (64.5, 107.6)): ('POWER BTN', (64.8, 108.85))}   # between the plug and C_VW / TP_MODE14 (the old spot overlapped the test point)


def near(a, b, tol=.01): return abs(a[0] - b[0]) < tol and abs(a[1] - b[1]) < tol
def xy(v): return (mm(v.x), mm(v.y))
def vec(p): return pcb.VECTOR2I(nm(p[0]), nm(p[1]))


def drc(tag):
    report = WORK / f'drc-{tag}.json'
    subprocess.run(['kicad-cli', 'pcb', 'drc', '--format', 'json', '--schematic-parity', '--severity-all',
                    '-o', str(report), str(WORK / 'pdn.kicad_pcb')], check=True, capture_output=True)
    return json.loads(report.read_text())


def summary(rep):
    return (sum(v['severity'] == 'error' for v in rep['violations']), len(rep['unconnected_items']),
            len(rep['schematic_parity']), sum(v['severity'] == 'warning' for v in rep['violations']))


def new_footprint(c, b, ref, xy_, path, nc_names):
    f = c.footprint(c.byref[ref])
    f.SetPosition(vec(xy_)); f.SetOrientationDegrees(0)          # local +y (mating face) points at the south edge
    f.SetPath(pcb.KIID_PATH(path)); f.Reference().SetVisible(False); f.Value().SetVisible(False)
    b.Add(f)
    count, seen = {}, {}
    for p in f.Pads(): count[p.GetNumber()] = count.get(p.GetNumber(), 0) + 1
    for p in f.Pads():
        num = p.GetNumber(); row = c.pins[ref, num]; net = row['net']
        p.SetPinFunction(row['pin_name']); p.SetPinType('passive' if net else 'no_connect')
        if not net:
            seen[num] = seen.get(num, 0) + 1
            net = nc_names[ref, num] + (f'_{seen[num]}' if count[num] > 1 else '')
            if b.FindNet(net) is None: b.Add(pcb.NETINFO_ITEM(b, net, max(b.GetNetsByNetcode().keys()) + 1))
        p.SetNet(b.FindNet(net))
    return f


def build():
    WORK.mkdir(exist_ok=True)
    shutil.copy2(OUT / 'fp-lib-table', WORK / 'fp-lib-table')
    if (WORK / 'lib.pretty').exists(): shutil.rmtree(WORK / 'lib.pretty')
    shutil.copytree(OUT / 'lib.pretty', WORK / 'lib.pretty')
    for n in ('pdn.kicad_pro', 'pdn.kicad_dru'): shutil.copy2(BEFORE / n, WORK / n)   # rules travel with the board
    c = Contract(SRC); draft = copy.copy(c); draft.out = WORK
    root, meta = schematic(draft)          # sheets, schematic.net, nc-map.json and schematic-check.json in WORK
    path = lambda ref: '/' + root + '/' + meta[ref]['sheet'] + '/' + meta[ref]['uuid']

    b = pcb.LoadBoard(str(BEFORE / 'pdn.kicad_pcb'))
    for old in OLD: b.RemoveNative(b.FindFootprintByReference(old))
    for ref, p in PLACE.items(): new_footprint(c, b, ref, p, path(ref), draft.nc_names)
    layer = {b.GetLayerName(l): l for l in range(pcb.PCB_LAYER_ID_COUNT) if pcb.IsCopperLayer(l)}
    gone = []
    for net, ln, s, e in REMOVE:
        hit = [t for t in b.GetTracks() if t.Type() != pcb.PCB_VIA_T and t.GetNetname() == net and t.GetLayer() == layer[ln]
               and {near(xy(t.GetStart()), s) and near(xy(t.GetEnd()), e), near(xy(t.GetStart()), e) and near(xy(t.GetEnd()), s)} & {True}]
        assert len(hit) == 1, (net, ln, s, e, len(hit))
        b.RemoveNative(hit[0]); gone.append(net)
    for net, ln, pts in ADD:
        for s, e in zip(pts, pts[1:]):
            t = pcb.PCB_TRACK(b); t.SetStart(vec(s)); t.SetEnd(vec(e)); t.SetLayer(layer[ln]); t.SetWidth(nm(W.get(net, .2)))
            t.SetNet(b.FindNet(net)); b.Add(t)
    for net, p in VIAS:
        v = pcb.PCB_VIA(b); v.SetPosition(vec(p)); v.SetWidth(nm(.6)); v.SetDrill(nm(.3))
        v.SetLayerPair(pcb.F_Cu, pcb.B_Cu); v.SetNet(b.FindNet(net)); b.Add(v)
    for (net, p), q in MOVE_VIAS.items():
        hit = [t for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T and t.GetNetname() == net and near(xy(t.GetPosition()), p)]
        assert len(hit) == 1, (net, p); hit[0].SetPosition(vec(q))
    for g in list(b.GetDrawings()):
        if isinstance(g, pcb.PCB_TEXT) and g.GetLayer() == pcb.F_SilkS:
            for (s, p), (s2, p2) in TEXT.items():
                if g.GetText() == s and near(xy(g.GetPosition()), p): g.SetText(s2); g.SetPosition(vec(p2))
    print('removed', len(gone), 'tracks; added', sum(len(p) - 1 for *_, p in ADD), 'tracks and', len(VIAS), 'vias; moved', len(MOVE_VIAS), 'vias')
    pcb.ZONE_FILLER(b).Fill(b.Zones())
    pcb.SaveBoard(str(WORK / 'pdn.kicad_pcb'), b)
    rep = drc('final'); print('final: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep), flush=True)
    return rep


def adopt():
    rep = json.loads((WORK / 'drc-final.json').read_text())
    if summary(rep)[:3] != (0, 0, 0): raise SystemExit(f'not adopted: final DRC {summary(rep)}')
    for src in [WORK / 'pdn.kicad_pcb', *WORK.glob('*.kicad_sch'), WORK / 'schematic.net', WORK / 'nc-map.json', WORK / 'schematic-check.json']:
        shutil.copy2(src, OUT / src.name)
    shutil.copy2(WORK / 'drc-final.json', OUT / 'checks-drc.json')
    p = OUT / 'positions.csv'
    with p.open(newline='') as f: old = list(csv.DictReader(f))
    out = []
    for r in old:
        if r['ref'] in OLD:
            k = OLD[r['ref']]; out.append(dict(r, ref=k, x=PLACE[k][0], y=PLACE[k][1], rotation=0.0))
        else: out.append(r)
    with p.open('w', newline='') as f:
        w = csv.DictWriter(f, ['ref', 'x', 'y', 'rotation', 'side'], lineterminator='\n'); w.writeheader(); w.writerows(out)
    c = Contract(SRC)
    m = json.loads(c.manifest.read_text())
    m.update(inputs=c.input_hashes(), parts=len(c.parts), pins=len(c.pins), nets=len(c.nets))
    dump(c.manifest, m)
    print('pdn adopted')


if __name__ == '__main__':
    adopt() if '--adopt' in sys.argv else build()
