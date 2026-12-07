#!/usr/bin/env python3
"""Motor core after the Neon overengineering review (2026-12-07): stock fixes and the input damper.

Value-only changes (same land pattern, no copper change):
    Q_ID_1/2, Q_HS_1/2  IPT015N10N5 (0 at JLC) -> HYG015N10NS1TA (C2979263), TOLL
    D_VBUS_NEG          MBRB30100CT (820)      -> MBRB30150CT (C3874016), the D_BRAKE_FREEWHEEL part, TO-263
    U_CHOP_REF          REF5050IDR (268)       -> ADR02ARZ-REEL7 (C34740), REF02 pinout, SOIC-8

New part:
    C_PROT_DAMP  330 uF 100 V electrolytic, 12.5 x 25 mm, on VBAT_AUX (behind F_AUX) and PWR_GND. It sits in the
    free 13.5 mm circle between the link fuse clips and J_LINK_PWR, centre (110.0, 92.5): pin 1 (+) at x 107.5 in the
    F.Cu, In3 and B.Cu VBAT_AUX pours; pin 2 (-) at x 112.5 meets the PWR_GND planes on In1, In2 and In4 through its
    barrel. No track is added (the area is a no-track rule area); the pours are refilled with the same outlines.

usage (from electronics/): tools/.venv/bin/python layout/pdn/neon_review.py [--adopt]
  The board is rebuilt from pdn/superseded/before-neon-review/ into tools/out/pdn/neon-work/ and checked;
  --adopt copies the checked board, schematic and positions into tools/out/pdn/ when DRC shows 0 errors,
  0 unconnected and 0 parity items.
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
BEFORE = E / 'pdn/superseded/before-neon-review'
WORK = OUT / 'neon-work'
VALUE_ONLY = ('Q_ID_1', 'Q_ID_2', 'Q_HS_1', 'Q_HS_2', 'D_VBUS_NEG', 'U_CHOP_REF')
NEW = {'C_PROT_DAMP': ((107.5, 92.5), 0.0)}      # pin 1 position, rotation
# The vertical 'LINK PWR' label west of the plug lies under the new can; it moves under the plug, horizontal.
TEXT = {('LINK PWR', (115.75, 91.3)): ((121.6, 104.35), 0.0)}


def vec(p): return pcb.VECTOR2I(nm(p[0]), nm(p[1]))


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
        f = b.FindFootprintByReference(ref); f.SetValue(c.byref[ref]['value'])
    for ref, (xy, rot) in NEW.items():
        assert b.FindFootprintByReference(ref) is None
        f = c.footprint(c.byref[ref])
        f.SetPosition(vec(xy)); f.SetOrientationDegrees(rot)
        f.SetPath(pcb.KIID_PATH(path(ref))); f.Reference().SetVisible(False); f.Value().SetVisible(False)
        b.Add(f)
        for p in f.Pads():
            row = c.pins[ref, p.GetNumber()]
            p.SetPinFunction(row['pin_name']); p.SetPinType('passive'); p.SetNet(b.FindNet(row['net']))
    for g in list(b.GetDrawings()):
        if isinstance(g, pcb.PCB_TEXT) and g.GetLayer() == pcb.F_SilkS:
            for (t, p), (q, ang) in TEXT.items():
                if g.GetText() == t and abs(mm(g.GetPosition().x) - p[0]) < .01 and abs(mm(g.GetPosition().y) - p[1]) < .01:
                    g.SetPosition(vec(q)); g.SetTextAngleDegrees(ang)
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
    with p.open(newline='') as f: rows = list(csv.DictReader(f))
    rows = [r for r in rows if r['ref'] not in NEW]
    for ref, (xy, rot) in NEW.items():
        rows.append(dict(ref=ref, x=xy[0], y=xy[1], rotation=rot, side='top'))
    with p.open('w', newline='') as f:
        w = csv.DictWriter(f, ['ref', 'x', 'y', 'rotation', 'side'], lineterminator='\n'); w.writeheader(); w.writerows(rows)
    c = Contract(SRC)
    m = json.loads(c.manifest.read_text())
    m.update(inputs=c.input_hashes(), parts=len(c.parts), pins=len(c.pins), nets=len(c.nets))
    dump(c.manifest, m)
    print('pdn adopted')


if __name__ == '__main__':
    adopt() if '--adopt' in sys.argv else build()
