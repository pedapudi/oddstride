#!/usr/bin/env python3
"""Core-sim board changes (2026-12-08; electronics/sim/circuits/REPORT.md, pdn/CHANGES.md).

Board changes from pdn/superseded/before-core-sim/:
  R_HS_G1-3   22 ohm -> 120 ohm (C22787, Basic), value only, same 0603 land. Slows the main switch's turn-off so the
              drain peak at the 177-242 A short trip stays 20 % under the TPS48111's 100 V CS-/VS-to-SRC rating at the
              commutation-loop inductance extracted from this copper (sim/circuits/loop_inductance.py; decision P56).
  C_UV_FILT   new 4.7 uF 25 V X5R 0805 (C1779, Basic) from HS_UVLO_NODE to PWR_GND: with the divider's 7.52 kohm (10S)
              it filters the undervoltage comparator's view of the battery (about 35 ms). It sits downstream of the
              E-stop and link contacts: when the loop opens, LOOP_SENSE and DONE fall through R_LOOP_WET and R_DONE as
              before, and the capacitor never holds charge from an open loop into the next arm (a capacitor on
              ESTOP_LOOP_A charged to the 15 V clamp while the loop was open and let a 25 V pack arm for 0.4 s).
              Site: west of D_LOOP in the F.Cu ground pour, pad 2 (east) to the pour; pad 1 west to a via and on B.Cu to
              the HS_UVLO_NODE via at (27.8, 103.45) beside R_UV_SER.

usage (from electronics/): tools/.venv/bin/python layout/pdn/core_sim.py [--adopt]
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
BEFORE = E / 'pdn/superseded/before-core-sim'
WORK = OUT / 'core-sim-work'
VALUE_ONLY = ('R_HS_G1', 'R_HS_G2', 'R_HS_G3')
NEW = {'C_UV_FILT': (19.5, 103.6)}       # pad 1 (HS_UVLO_NODE) to the west, pad 2 east in the ground pour


def vec(p): return pcb.VECTOR2I(nm(p[0]), nm(p[1]))
def P(v): return (round(mm(v.x), 3), round(mm(v.y), 3))


def drc(tag):
    report = WORK / f'drc-{tag}.json'
    subprocess.run(['kicad-cli', 'pcb', 'drc', '--format', 'json', '--schematic-parity', '--severity-all',
                    '-o', str(report), str(WORK / 'pdn.kicad_pcb')], check=True, capture_output=True)
    return json.loads(report.read_text())


def summary(rep):
    return (sum(v['severity'] == 'error' for v in rep['violations']), len(rep['unconnected_items']),
            len(rep['schematic_parity']), sum(v['severity'] == 'warning' for v in rep['violations']))


def build():
    WORK.mkdir(exist_ok=True)
    shutil.copy2(OUT / 'fp-lib-table', WORK / 'fp-lib-table')
    if (WORK / 'lib.pretty').exists(): shutil.rmtree(WORK / 'lib.pretty')
    shutil.copytree(OUT / 'lib.pretty', WORK / 'lib.pretty')
    for n in ('pdn.kicad_pro', 'pdn.kicad_dru'): shutil.copy2(BEFORE / n, WORK / n)
    c = Contract(SRC); draft = copy.copy(c); draft.out = WORK
    root, meta = schematic(draft)
    path = lambda ref: '/' + root + '/' + meta[ref]['sheet'] + '/' + meta[ref]['uuid']
    b = pcb.LoadBoard(str(BEFORE / 'pdn.kicad_pcb'))

    for ref in VALUE_ONLY:
        b.FindFootprintByReference(ref).SetValue(c.byref[ref]['value'])
    for ref, xy in NEW.items():
        f = c.footprint(c.byref[ref])
        f.SetPosition(vec(xy)); f.SetOrientationDegrees(0)
        pad1 = next(p for p in f.Pads() if p.GetNumber() == '1')
        if P(pad1.GetPosition())[0] > xy[0]:
            f.SetOrientationDegrees(180)
        f.SetPath(pcb.KIID_PATH(path(ref))); f.Reference().SetVisible(False); f.Value().SetVisible(False)
        b.Add(f)
        for p in f.Pads():
            row = c.pins[ref, p.GetNumber()]
            p.SetPinFunction(row['pin_name']); p.SetPinType('passive'); p.SetNet(b.FindNet(row['net']))

    cu = Copper(c, b)
    at = cu.at
    cu.track('HS_UVLO_NODE', 0, [at('C_UV_FILT', 1), (17.35, 103.6)])
    cu.via('HS_UVLO_NODE', (17.35, 103.6))
    cu.track('HS_UVLO_NODE', 5, [(17.35, 103.6), (17.5, 103.45), (27.8, 103.45)])

    pcb.ZONE_FILLER(b).Fill(b.Zones())
    pcb.SaveBoard(str(WORK / 'pdn.kicad_pcb'), b)
    rep = drc('final'); print('final: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep), flush=True)
    before = json.loads((OUT / 'checks-drc.json').read_text())
    print('before: errors %d, unconnected %d, parity %d, warnings %d' % summary(before))
    for v in rep['violations']:
        if v['severity'] == 'error':
            print(' ', v['type'], v['description'], [i['description'] for i in v['items']])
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
    rows = [r for r in rows if r['ref'] not in NEW]
    for ref in NEW:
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
