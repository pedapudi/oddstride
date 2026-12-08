#!/usr/bin/env python3
"""U_BUCK (LM5146-Q1, VQFN-20 RGY) onto TI's RGY0020E land pattern, with the local copper it needs.

The old footprint put nine pads on each long side and pins 10/11 at x = +-0.375, so every side
lead fell between two pads (readiness review, REPORT.md must-fix 1). TI SNVSB32B p.56: pins 2-9 and
12-19 at x = -/+1.65 on a 0.5 mm pitch from y = -1.75 to +1.75; pins 1/20 and 10/11 on the short
sides at x = -/+0.75, y = -/+2.15; EP 1.7 x 2.7.

Least copper moves: the footprint is placed 0.25 mm south (y 44.45 -> 44.70). The 16 long-side
pads then sit exactly where the old pads 2-9 and 12-19 sat, so the SW, HO, LO, BST, PGND, VCC, FB,
COMP, RT and SS copper, and the power-stage loop, are untouched. The EP moves 0.25 mm with the
package; its four GND vias stay where they are (still inside the EP by 0.15 mm or more; moving them
would hit the B.Cu BUCK_RAW track). Only four pads change place:
- pin 1 EN: joins the existing EN via at (14.20, 41.95) and the west EN track, which now ends there;
- pin 20 VIN: its track to the VIN bias leaves north from the new pad, then keeps its old diagonal;
- pin 11 ILIM: its track to R_BUCK_ILIM starts from the new pad;
- pin 10 PGOOD: not connected.
The pin-1 marks are redrawn by pin1_buck.py on the new pad 1.

usage (from electronics/): tools/.venv/bin/python layout/pdn2/rgy_land.py [--adopt]
  Builds tools/out/pdn2/rgy-work/pdn2.kicad_pcb, refills zones and runs DRC with parity.
  --adopt copies the work board and footprint into tools/out/pdn2/ when DRC is 0/0/0 and updates
  positions.csv and the manifest.
"""
import csv, json, shutil, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(E / 'tools')]
from common import Contract, pcb, dump

mm, nm = pcb.ToMM, pcb.FromMM
OUT = E / 'tools/out/pdn2'; WORK = OUT / 'rgy-work'
FP = 'VQFN-20_RGY0020G'
OLD = (15.0, 44.45); NEW = (15.0, 44.70)
# F.Cu track edits in board mm (old-origin offsets + OLD).
def at(dx, dy): return (round(OLD[0] + dx, 4), round(OLD[1] + dy, 4))
REMOVE = {
    'BUCK_EN': [(at(-2.375, -2.725), at(-1.65, -2.0)), (at(-1.2, -2.1), at(-1.35, -2.1)), (at(-0.8, -2.5), at(-1.2, -2.1))],
    'BUCK_VIN_BIAS': [(at(1.35, -2.1), at(-0.5, -3.95))],
    'BUCK_ILIM': [(at(0.45, 2.45), at(1.65, 3.65))],
}
ADD = {   # (net, width, points)
    'BUCK_EN': [(0.2, [at(-2.375, -2.725), at(-1.025, -2.725), at(-0.8, -2.5)]),   # west track to the EN via
                (0.2, [at(-0.75, -1.9), at(-0.8, -2.5)])],                       # pad 1 to the EN via
    'BUCK_VIN_BIAS': [(0.2, [at(0.75, -1.9), at(0.75, -2.7), at(-0.5, -3.95)])],
    'BUCK_ILIM': [(0.2, [at(0.75, 2.4), at(0.75, 2.75), at(1.65, 3.65)])],
}
# Old pin-1 marks (pin1_buck.py on the old pad 1): silk dot centre and fab chamfer start.
OLD_MARKS = [(12.75, 42.0), (13.25, 42.7)]


def same(p, q, tol=.002): return abs(p[0] - q[0]) < tol and abs(p[1] - q[1]) < tol
def pt(v): return (mm(v.x), mm(v.y))
def v(p): return pcb.VECTOR2I(nm(p[0]), nm(p[1]))


def drc(board):
    rep = board.parent / 'drc.json'
    subprocess.run(['kicad-cli', 'pcb', 'drc', '--format', 'json', '--schematic-parity', '--all-track-errors',
                    '--severity-all', '-o', str(rep), str(board)], check=True, capture_output=True)
    d = json.loads(rep.read_text())
    return (sum(x['severity'] == 'error' for x in d['violations']), len(d['unconnected_items']),
            len(d['schematic_parity']), sum(x['severity'] == 'warning' for x in d['violations'])), d


def build():
    WORK.mkdir(exist_ok=True)
    for f in ['pdn2.kicad_pcb', 'pdn2.kicad_pro', 'pdn2.kicad_dru', 'fp-lib-table', *[p.name for p in OUT.glob('*.kicad_sch')]]:
        shutil.copy2(OUT / f, WORK / f)
    shutil.copytree(OUT / 'lib.pretty', WORK / 'lib.pretty', dirs_exist_ok=True)
    shutil.copy2(E / 'pdn2/lib.pretty' / f'{FP}.kicad_mod', WORK / 'lib.pretty' / f'{FP}.kicad_mod')
    b = pcb.LoadBoard(str(WORK / 'pdn2.kicad_pcb'))
    tracks = [t for t in b.GetTracks() if t.Type() == pcb.PCB_TRACE_T and t.GetLayer() == pcb.F_Cu]
    old = b.FindFootprintByReference('U_BUCK')
    assert same(pt(old.GetPosition()), OLD) and old.GetOrientationDegrees() == 0, 'U_BUCK not at its old place'
    new = pcb.FootprintLoad(str(E / 'pdn2/lib.pretty'), FP)
    new.SetFPID(pcb.LIB_ID('board', FP)); new.SetReference(old.GetReference()); new.SetValue(old.GetValue())
    new.SetPath(old.GetPath()); new.SetAttributes(old.GetAttributes())
    new.Reference().SetVisible(False); new.Value().SetVisible(False)
    for m in old.Models(): new.Models().append(m)
    b.Add(new); new.SetPosition(v(NEW))
    pads = {p.GetNumber(): p for p in old.Pads()}
    for p in new.Pads():
        o = pads[p.GetNumber()]
        p.SetNet(o.GetNet()); p.SetPinFunction(o.GetPinFunction()); p.SetPinType(o.GetPinType())
    b.Remove(old)
    for net, segs in REMOVE.items():
        for a, c in segs:
            hit = [t for t in tracks if t.GetNetname() == net
                   and (same(pt(t.GetStart()), a) and same(pt(t.GetEnd()), c) or same(pt(t.GetStart()), c) and same(pt(t.GetEnd()), a))]
            if len(hit) != 1: raise SystemExit(f'{net} {a}-{c}: found {len(hit)} tracks')
            b.Remove(hit[0])
    for net, paths in ADD.items():
        for w, pts in paths:
            for a, c in zip(pts, pts[1:]):
                t = pcb.PCB_TRACK(b); t.SetStart(v(a)); t.SetEnd(v(c)); t.SetWidth(nm(w)); t.SetLayer(pcb.F_Cu)
                t.SetNet(b.FindNet(net)); b.Add(t)
    marks = [d for d in b.GetDrawings() if d.GetClass() == 'PCB_SHAPE' and any(same(pt(d.GetStart()), m, .01) for m in OLD_MARKS)]
    if len(marks) != 2: raise SystemExit(f'old pin-1 marks: found {len(marks)}')
    for d in marks: b.Remove(d)
    pcb.ZONE_FILLER(b).Fill(b.Zones())
    if not pcb.SaveBoard(str(WORK / 'pdn2.kicad_pcb'), b): raise OSError('save failed')
    subprocess.run([sys.executable, str(HERE / 'pin1_buck.py'), str(WORK / 'pdn2.kicad_pcb')], check=True)
    s, _ = drc(WORK / 'pdn2.kicad_pcb')
    print('work board: errors %d, unconnected %d, parity %d, warnings %d' % s)


def adopt():
    s, _ = drc(WORK / 'pdn2.kicad_pcb')
    if s[:3] != (0, 0, 0): raise SystemExit(f'not adopted: DRC {s}')
    shutil.copy2(WORK / 'pdn2.kicad_pcb', OUT / 'pdn2.kicad_pcb')
    shutil.copy2(E / 'pdn2/lib.pretty' / f'{FP}.kicad_mod', OUT / 'lib.pretty' / f'{FP}.kicad_mod')
    for p in (OUT / 'positions.csv', HERE / 'positions.csv'):
        with p.open(newline='') as f: rows = list(csv.DictReader(f))
        for r in rows:
            if r['ref'] == 'U_BUCK': r['x'], r['y'] = NEW
        with p.open('w', newline='') as f:
            w = csv.DictWriter(f, list(rows[0]), lineterminator='\n'); w.writeheader(); w.writerows(rows)
    c = Contract(E / 'pdn2')
    m = json.loads(c.manifest.read_text()); m.update(inputs=c.input_hashes()); dump(c.manifest, m)
    print('adopted; DRC errors %d, unconnected %d, parity %d, warnings %d' % s)


if __name__ == '__main__':
    adopt() if '--adopt' in sys.argv else build()
