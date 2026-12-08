#!/usr/bin/env python3
"""TPS48111 sense-pin slew filter (2026-12-08, decision P58; electronics/sim/circuits/REPORT.md section 12).

The controller's drain-side inputs VS, CS+, CS- and ISCP are rated 60 V/us [SLUSEE5E section 6.1]. They hang on the
shunt's Kelvin pads, and at the main switch's turn-off the shunt node slews 80-360 V/us against the ground plane
(sim/circuits/sim4_turnoff.py pins). Board changes from pdn/superseded/before-pin-slew/:
  R_HS_VS     new 100 ohm: VS is fed from the positive Kelvin line through it, with C_HS_VIN as TI's C_VS
              [SLUSEE5E section 9.5, table 9-3]. VS and C_HS_VIN move to net HS_VS (the old via at the VS stub goes).
  R_HS_KP     new 4.7 ohm + C_HS_KP 100 nF 100 V: RC on the positive Kelvin line feeding R_HS_SET (CS+) and R_HS_ISCP
              (ISCP), net HS_KP. The INA238 tap and VS stay on the unfiltered line.
  R_HS_KN     new 4.7 ohm + C_HS_KN 100 nF 100 V: the matching RC on the negative Kelvin line ahead of CS-, net HS_CSN.
              The INA238 tap stays on the unfiltered line.
  C_HS_TMR, C_HS_TMR_2, R_HS_TMR move west beside C_HS_TMR_4 on the timer trunk (In4) to free the two pockets
              beside the controller; the timer is a slow node and its capacitance is unchanged.

usage (from electronics/): tools/.venv/bin/python layout/pdn/pin_slew.py [--adopt]
"""
import copy, csv, json, shutil, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(E / 'tools'), str(HERE)]
from common import Contract, pcb, dump
from gen import schematic
from finish_pdn import Copper

mm, nm = pcb.ToMM, pcb.FromMM
SRC, OUT = E / 'pdn', E / 'tools/out/pdn'
BEFORE = E / 'pdn/superseded/before-pin-slew'
WORK = OUT / 'pin-slew-work'
# ref: (x, y, side of pad 1: 'N', 'S', 'E' or 'W')
MOVE = {'C_HS_TMR_2': (21.6, 60.95, 'N'), 'C_HS_TMR': (24.95, 60.95, 'N'), 'R_HS_TMR': (23.0, 57.2, 'E')}
NEW = {'R_HS_VS': (44.85, 64.9, 'N'), 'R_HS_KP': (46.45, 64.9, 'N'), 'C_HS_KP': (48.3, 64.9, 'S'),
       'C_HS_KN': (50.4, 64.9, 'N'), 'R_HS_KN': (39.15, 61.05, 'W')}
RENET = {'HS_VS': [('F.Cu', (42.0, 63.9), (41.4, 62.9)), ('F.Cu', (42.6, 62.35), (41.4, 62.9)),
                   ('F.Cu', (43.1, 62.35), (42.6, 62.35))],
         'HS_KP': [('F.Cu', (37.5, 65.9), (38.35, 65.9)), ('F.Cu', (38.35, 65.9), (38.51, 65.92)), ('F.Cu', (37.5, 65.9), (38.51, 65.92)),
                   ('via', (37.5, 65.9))],
         'HS_CSN': [('via', (41.4, 60.85)), ('F.Cu', (43.1, 60.85), (41.4, 60.85))]}
DROP = [('F.Cu', (37.3, 62.325), (37.05, 62.45)), ('via', (37.05, 62.45)),
        ('F.Cu', (46.2, 62.55), (46.85, 63.2)), ('F.Cu', (46.4, 63.65), (46.85, 63.2)), ('F.Cu', (46.4, 65.0), (46.4, 63.65)),
        ('F.Cu', (45.85, 65.55), (46.4, 65.0)), ('F.Cu', (46.85, 63.2), (48.95, 63.2)), ('F.Cu', (48.95, 63.2), (49.7, 63.95)),
        ('F.Cu', (37.3, 59.38), (36.95, 60.95)), ('via', (36.95, 60.95)),
        ('F.Cu', (44.35, 65.2), (43.25, 65.2)), ('F.Cu', (45.05, 64.5), (44.35, 65.2)), ('via', (43.25, 65.2)),
        ('F.Cu', (47.85, 63.95), (48.45, 63.95)), ('via', (48.45, 63.95)), ('In1.Cu', (48.45, 63.95), (48.4, 63.95)),
        ('via', (41.4, 62.9)),
        ('In1.Cu', (43.65, 59.4), (41.4, 60.85)),
        ('F.Cu', (38.38, 64.3), (37.4, 64.3)), ('B.Cu', (37.4, 64.3), (37.4, 65.8)), ('B.Cu', (37.4, 65.8), (37.5, 65.9))]


def vec(p): return pcb.VECTOR2I(nm(p[0]), nm(p[1]))
def P(v): return (round(mm(v.x), 3), round(mm(v.y), 3))


def find(b, kind, a, z=None):
    """The board item: a via at a, or a track on layer kind from a to z (either direction), to 0.02 mm."""
    near = lambda p, q: abs(p[0] - q[0]) < .02 and abs(p[1] - q[1]) < .02
    for t in b.GetTracks():
        if kind == 'via':
            if t.Type() == pcb.PCB_VIA_T and near(P(t.GetPosition()), a): return t
        elif t.Type() != pcb.PCB_VIA_T and b.GetLayerName(t.GetLayer()) == kind:
            s, e = P(t.GetStart()), P(t.GetEnd())
            if (near(s, a) and near(e, z)) or (near(s, z) and near(e, a)): return t
    raise KeyError((kind, a, z))


def orient(f, xy, side):
    f.SetPosition(vec(xy))
    for deg in (0, 90, 180, 270):
        f.SetOrientationDegrees(deg)
        p = P(next(p for p in f.Pads() if p.GetNumber() == '1').GetPosition())
        if {'E': p[0] > xy[0] + .1, 'W': p[0] < xy[0] - .1, 'N': p[1] < xy[1] - .1, 'S': p[1] > xy[1] + .1}[side]:
            return
    raise ValueError(f'{f.GetReference()}: no orientation puts pad 1 {side}')


def place(b, c, path):
    for kind, a, *z in DROP:
        b.RemoveNative(find(b, kind, a, *z))
    for net, items in RENET.items():
        for kind, a, *z in items:
            find(b, kind, a, *z).SetNet(b.FindNet(net) or add_net(b, net))
    for ref, (x, y, side) in MOVE.items():
        orient(b.FindFootprintByReference(ref), (x, y), side)
    for ref, (x, y, side) in NEW.items():
        f = c.footprint(c.byref[ref]); orient(f, (x, y), side)
        f.SetPath(pcb.KIID_PATH(path(ref))); f.Reference().SetVisible(False); f.Value().SetVisible(False)
        b.Add(f)
    for f in b.GetFootprints():
        for p in f.Pads():
            row = c.pins.get((f.GetReference(), p.GetNumber()))
            if row and row['net'] and p.GetNetname() != row['net']:
                p.SetNet(b.FindNet(row['net']) or add_net(b, row['net']))
                if f.GetReference() in NEW: p.SetPinFunction(row['pin_name']); p.SetPinType('passive')


def add_net(b, name):
    n = pcb.NETINFO_ITEM(b, name); b.Add(n); return b.FindNet(name)


def drc(tag):
    report = WORK / f'drc-{tag}.json'
    subprocess.run(['kicad-cli', 'pcb', 'drc', '--format', 'json', '--schematic-parity', '--severity-all',
                    '-o', str(report), str(WORK / 'pdn.kicad_pcb')], check=True, capture_output=True)
    return json.loads(report.read_text())


def summary(rep):
    return (sum(v['severity'] == 'error' for v in rep['violations']), len(rep['unconnected_items']),
            len(rep['schematic_parity']), sum(v['severity'] == 'warning' for v in rep['violations']))


def route(cu):
    """New copper. Layer index: 0 F.Cu, 1 In1 (ground plane; carries the Kelvin pair), 4 In4, 5 B.Cu."""
    at = cu.at
    # Timer: three parts on one F.Cu line, one via down to the In4 trunk at x 29.7.
    cu.track('HS_TMR', 0, [at('C_HS_TMR_2', 1), at('C_HS_TMR', 1)])
    cu.track('HS_TMR', 0, [at('R_HS_TMR', 1), (24.95, 58.2)])
    cu.track('HS_TMR', 0, [at('C_HS_TMR', 1), (24.95, 58.2)])
    cu.via('HS_TMR', (24.95, 58.2))
    cu.track('HS_TMR', 4, [(24.95, 58.2), (29.7, 58.2)])
    # Raw positive Kelvin to R_HS_VS and R_HS_KP: In1 from the existing line at (45.6, 59.8) down to a via above them.
    vr = (45.65, 63.15)
    cu.track('HS_VIN_KELVIN', 1, [(45.6, 59.8), (45.6, 62.6), vr])
    cu.via('HS_VIN_KELVIN', vr)
    cu.track('HS_VIN_KELVIN', 0, [at('R_HS_VS', 1), (44.85, 63.5), (45.3, 63.15), vr])
    cu.track('HS_VIN_KELVIN', 0, [at('R_HS_KP', 1), (46.45, 63.5), (46.1, 63.15), vr])
    # VS: R_HS_VS out to C_HS_VIN.1, whose old stub still runs on to the VS pin.
    cu.track('HS_VS', 0, [at('R_HS_VS', 2), (43.6, 65.725), (43.05, 65.175), (43.05, 64.35), (42.6, 63.9), at('C_HS_VIN', 1)])
    # Positive filter node: R_HS_KP -> C_HS_KP, then In4 west to the via feeding R_HS_ISCP, and R_HS_ISCP.1 -> R_HS_SET.1.
    cu.track('HS_KP', 0, [at('R_HS_KP', 2), (47.3, 65.8), at('C_HS_KP', 1)])
    cu.via('HS_KP', (47.3, 65.8))
    cu.track('HS_KP', 4, [(47.3, 65.8), (46.8, 65.3), (37.9, 65.3), (37.5, 65.7), (37.5, 65.9)])
    cu.track('HS_KP', 0, [at('R_HS_ISCP', 1), (38.4, 65.4), (38.4, 64.8), at('R_HS_SET', 1)])
    # Negative Kelvin: In1 from the shunt line to a via at R_HS_KN.1; R_HS_KN.2 to the CS- via, which carries
    # HS_CSN on In4 to C_HS_KN.
    vk = (37.45, 61.05)
    cu.track('HS_SENSE_KELVIN', 1, [(43.65, 59.4), (42.85, 60.2), (38.3, 60.2), vk])
    cu.via('HS_SENSE_KELVIN', vk)
    cu.track('HS_SENSE_KELVIN', 0, [vk, at('R_HS_KN', 1)])
    cu.track('HS_CSN', 0, [at('R_HS_KN', 2), (40.2, 60.85), (41.4, 60.85)])
    vc = (49.6, 63.85)
    cu.track('HS_CSN', 4, [(41.4, 60.85), (41.95, 60.3), (46.9, 60.3), (46.9, 62.75), (49.15, 62.75), vc])
    cu.via('HS_CSN', vc)
    cu.track('HS_CSN', 0, [vc, at('C_HS_KN', 1)])
    # C_HS_KP's ground pad sits on a pour island once the timer parts leave: its own via to the planes.
    cu.via('PWR_GND', (47.65, 63.6))
    cu.track('PWR_GND', 0, [(47.65, 63.6), at('C_HS_KP', 2)])
    # C_HS_VIN's ground pad lost the via it shared with the old R_HS_TMR: a new one beside it.
    cu.via('PWR_GND', (43.0, 66.05))
    cu.track('PWR_GND', 0, [(43.0, 66.05), at('C_HS_VIN', 2)])


def build(save_only=False):
    WORK.mkdir(exist_ok=True)
    shutil.copy2(OUT / 'fp-lib-table', WORK / 'fp-lib-table')
    if (WORK / 'lib.pretty').exists(): shutil.rmtree(WORK / 'lib.pretty')
    shutil.copytree(OUT / 'lib.pretty', WORK / 'lib.pretty')
    for n in ('pdn.kicad_pro', 'pdn.kicad_dru'): shutil.copy2(BEFORE / n, WORK / n)
    c = Contract(SRC); draft = copy.copy(c); draft.out = WORK
    root, meta = schematic(draft)
    path = lambda ref: '/' + root + '/' + meta[ref]['sheet'] + '/' + meta[ref]['uuid']
    b = pcb.LoadBoard(str(BEFORE / 'pdn.kicad_pcb'))
    place(b, c, path)
    cu = Copper(c, b)
    route(cu)
    pcb.ZONE_FILLER(b).Fill(b.Zones())
    pcb.SaveBoard(str(WORK / 'pdn.kicad_pcb'), b)
    if save_only: return b, c
    rep = drc('final'); print('final: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep), flush=True)
    before = json.loads((BEFORE / 'checks-drc.json').read_text())
    print('before: errors %d, unconnected %d, parity %d, warnings %d' % summary(before))
    for v in rep['violations']:
        if v['severity'] == 'error':
            print(' ', v['type'], v['description'], [i['description'] for i in v['items']])
    for u in rep['unconnected_items'][:40]:
        print('  open', [i['description'] for i in u['items']])
    return rep


def adopt():
    rep = json.loads((WORK / 'drc-final.json').read_text())
    if summary(rep)[:3] != (0, 0, 0): raise SystemExit(f'not adopted: final DRC {summary(rep)}')
    for src in [WORK / 'pdn.kicad_pcb', *WORK.glob('*.kicad_sch'), WORK / 'schematic.net', WORK / 'nc-map.json',
                WORK / 'schematic-check.json']:
        shutil.copy2(src, OUT / src.name)
    shutil.copy2(WORK / 'drc-final.json', OUT / 'checks-drc.json')
    b = pcb.LoadBoard(str(OUT / 'pdn.kicad_pcb'))
    p = OUT / 'positions.csv'
    with p.open(newline='') as f: rows = list(csv.DictReader(f))
    moved = set(NEW) | set(MOVE)
    rows = [r for r in rows if r['ref'] not in moved]
    for ref in sorted(moved):
        f = b.FindFootprintByReference(ref)
        rows.append(dict(ref=ref, x=round(mm(f.GetPosition().x), 3), y=round(mm(f.GetPosition().y), 3),
                         rotation=f.GetOrientationDegrees(), side='top'))
    with p.open('w', newline='') as f:
        w = csv.DictWriter(f, ['ref', 'x', 'y', 'rotation', 'side'], lineterminator='\n'); w.writeheader(); w.writerows(rows)
    c = Contract(SRC)
    m = json.loads(c.manifest.read_text())
    m.update(inputs=c.input_hashes(), parts=len(c.parts), pins=len(c.pins), nets=len(c.nets))
    dump(c.manifest, m)
    print('pdn adopted')


if __name__ == '__main__':
    adopt() if '--adopt' in sys.argv else build()
