#!/usr/bin/env python3
"""D91 power button on Basic parts (owner, 2026-12-07: "8.46s is fine compared to 8s.").

Board changes from pdn/superseded/before-d91-basic/:
  Q_OFF_HOLD   LBSS84 -> MMBT5401 PNP in the same SOT-23 land (base where the gate was). Its base now has its own net,
               OFF_HOLD_BASE: R_OFF_GATE (47 k) returns it to the emitter and the new R_OFF_BASE (100 k, north of the
               transistor) takes it to OFF_HOLD_GATE. The In4 link from the old gate node to the diode is removed.
  D_OFF_OR     BAW56 -> D_OFF_EDGE and D_OFF_HELD, two 1N4148WS (SOD-323) side by side in its place; anodes meet
               R_OFF_BASE on F.Cu, cathodes reuse the BUTTON_EDGE and BUTTON_HOLD_N vias.
  U_BTN_RESET  TS5A3167 and its bypass C_OFF_PC_BYP removed. The spare half of Q_OFF_SENSE (gate already on
               BUTTON_SENSE) discharges the timer: its drain D2 leaves ground for BUTTON_DIS, R_BTN_DIS now runs
               BUTTON_RC to BUTTON_DIS and reuses the analog switch's copper to the BUTTON_RC via.
  C_BTN_TIME   1812 acrylic film -> 1206 X5R, pad 1 on the old pad 1; pad 2 gets a new stub to the same ground via.
  R_OFF_MOTOR  2 M -> 1 M, value only.
Q_OV_14S stays a 2N7002DW: two SOT-23 do not fit between U_CMP_C, R_DONE, Q_V5_OK and U_CHOP_COMP.

usage (from electronics/): tools/.venv/bin/python layout/pdn/d91_basic.py [--adopt]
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
BEFORE = E / 'pdn/superseded/before-d91-basic'
WORK = OUT / 'd91-work'
VALUE_ONLY = ('Q_OFF_HOLD', 'R_OFF_GATE', 'R_OFF_MOTOR')
REMOVED = ('U_BTN_RESET', 'C_OFF_PC_BYP', 'D_OFF_OR')
NEW = {'R_OFF_BASE': ((113.6, 73.6), 0.0), 'D_OFF_EDGE': ((115.825, 77.45), None),
       'D_OFF_HELD': ((117.775, 77.45), None), 'C_BTN_TIME': ((95.275, 76.85), 180.0)}
TOL = .02


def vec(p): return pcb.VECTOR2I(nm(p[0]), nm(p[1]))
def P(v): return (round(mm(v.x), 3), round(mm(v.y), 3))
def same(a, b): return abs(a[0] - b[0]) < TOL and abs(a[1] - b[1]) < TOL


def items_at(b, net, p):
    tr = [t for t in b.GetTracks() if t.GetNetname() == net and t.Type() != pcb.PCB_VIA_T
          and (same(P(t.GetStart()), p) or same(P(t.GetEnd()), p))]
    vi = [t for t in b.GetTracks() if t.GetNetname() == net and t.Type() == pcb.PCB_VIA_T and same(P(t.GetPosition()), p)]
    pads = [q for f in b.GetFootprints() for q in f.Pads() if q.GetNetname() == net and same(P(q.GetPosition()), p)]
    return tr, vi, pads


def trim(b, net, p, layer=pcb.F_Cu):
    """Remove the dangling chain of `net` that starts at the (removed) pad position p, up to a via or junction."""
    n = 0
    while True:
        tr, vi, pads = items_at(b, net, p)
        tr = [t for t in tr if t.GetLayer() == layer]
        if len(tr) != 1 or vi or pads:
            return n
        t = tr[0]; a, c = P(t.GetStart()), P(t.GetEnd()); b.RemoveNative(t); n += 1
        p = c if same(a, p) else a
        tr, vi, pads = items_at(b, net, p)
        if vi or pads or len(tr) != 1:
            return n


def segment(b, net, layer, a, c):
    for t in b.GetTracks():
        if (t.Type() != pcb.PCB_VIA_T and t.GetNetname() == net and t.GetLayer() == layer and
                {P(t.GetStart()), P(t.GetEnd())} in ({a, c},)):
            return t
    for t in b.GetTracks():
        if t.Type() != pcb.PCB_VIA_T and t.GetNetname() == net and t.GetLayer() == layer:
            s, e = P(t.GetStart()), P(t.GetEnd())
            if (same(s, a) and same(e, c)) or (same(s, c) and same(e, a)):
                return t
    raise KeyError(f'{net} {a}-{c}')


def via(b, net, p):
    v = [t for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T and t.GetNetname() == net and same(P(t.GetPosition()), p)]
    if len(v) != 1: raise KeyError(f'via {net} {p}')
    return v[0]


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
    F, In4 = pcb.F_Cu, pcb.In4_Cu

    # Remove the replaced parts and the copper that served only them.
    old = {r: {q.GetNumber(): (q.GetNetname(), P(q.GetPosition())) for q in b.FindFootprintByReference(r).Pads()}
           for r in REMOVED + ('C_BTN_TIME',)}
    gone = []                                   # keep the Python handles: freeing them breaks Tracks() iteration
    for r in REMOVED + ('C_BTN_TIME',):
        gone.append(b.FindFootprintByReference(r)); b.RemoveNative(gone[-1])
    for r, pads in old.items():
        for num, (net, p) in pads.items():
            if (r, num) in (('D_OFF_OR', '3'), ('U_BTN_RESET', '1'), ('U_BTN_RESET', '2'), ('C_BTN_TIME', '1')):
                continue
            trim(b, net, p)
    # +5V_PRI vias that fed only the analog switch and its bypass: the via and its inner spur go.
    for p in ((90.84, 64.38), (86.6, 59.9)):
        b.RemoveNative(via(b, '+5V_PRI', p))
        for layer in (pcb.F_Cu, pcb.In1_Cu, pcb.In2_Cu, pcb.In3_Cu, pcb.In4_Cu, pcb.B_Cu):
            trim(b, '+5V_PRI', p, layer)
    # OFF_HOLD_GATE: the diode node now meets R_OFF_BASE on F.Cu; the via and the In4 link to the old gate go.
    for a, d in (((116.8, 76.562), (116.8, 75.8)),):
        b.RemoveNative(segment(b, 'OFF_HOLD_GATE', F, a, d))
    for a, d in (((115.9, 74.9), (116.8, 75.8)), ((111.5, 74.9), (115.9, 74.9)), ((110.5, 75.9), (111.5, 74.9))):
        b.RemoveNative(segment(b, 'OFF_HOLD_GATE', In4, a, d))
    b.RemoveNative(via(b, 'OFF_HOLD_GATE', (116.8, 75.8)))
    base = b.FindNet('OFF_HOLD_BASE') or pcb.NETINFO_ITEM(b, 'OFF_HOLD_BASE')
    if not b.FindNet('OFF_HOLD_BASE'): b.Add(base)
    base = b.FindNet('OFF_HOLD_BASE')
    for t in [segment(b, 'OFF_HOLD_GATE', F, (111.6, 78.438), (111.6, 79.15)),
              segment(b, 'OFF_HOLD_GATE', In4, (111.6, 77.0), (111.6, 79.15)),
              segment(b, 'OFF_HOLD_GATE', In4, (110.5, 75.9), (111.6, 77.0)),
              segment(b, 'OFF_HOLD_GATE', In4, (109.65, 75.9), (110.5, 75.9)),
              segment(b, 'OFF_HOLD_GATE', F, (109.65, 76.675), (109.65, 75.9)),
              via(b, 'OFF_HOLD_GATE', (111.6, 79.15)), via(b, 'OFF_HOLD_GATE', (109.65, 75.9))]:
        t.SetNet(base)
    # Ground leaves Q_OFF_SENSE D2 and R_BTN_DIS pad 2.
    b.RemoveNative(segment(b, 'PWR_GND', F, (90.15, 68.188), (90.15, 66.412)))
    b.RemoveNative(segment(b, 'PWR_GND', F, (91.625, 65.55), (90.55, 65.65)))
    # The analog switch's NC copper now carries BUTTON_RC to R_BTN_DIS pad 1.
    rc = b.FindNet('BUTTON_RC')
    for a, d in (((92.948, 63.65), (93.138, 65.412)), ((93.138, 65.412), (93.275, 65.55))):
        segment(b, 'BUTTON_DIS', F, a, d).SetNet(rc)

    # Pads take their new nets.
    for ref in VALUE_ONLY + ('Q_OFF_SENSE', 'R_BTN_DIS'):
        f = b.FindFootprintByReference(ref); f.SetValue(c.byref[ref]['value'])
        for p in f.Pads():
            row = c.pins[ref, p.GetNumber()]; p.SetPinFunction(row['pin_name']); p.SetNet(b.FindNet(row['net']))
    for ref, (xy, rot) in NEW.items():
        f = c.footprint(c.byref[ref])
        f.SetPosition(vec(xy)); f.SetOrientationDegrees(rot if rot is not None else 90)
        if rot is None and P(next(p for p in f.Pads() if p.GetNumber() == '1').GetPosition())[1] < xy[1]:
            f.SetOrientationDegrees(270)        # cathode (pad 1) to the south, towards the existing vias
        f.SetPath(pcb.KIID_PATH(path(ref))); f.Reference().SetVisible(False); f.Value().SetVisible(False)
        b.Add(f)
        for p in f.Pads():
            row = c.pins[ref, p.GetNumber()]
            p.SetPinFunction(row['pin_name']); p.SetPinType('passive'); p.SetNet(b.FindNet(row['net']))

    cu = Copper(c, b)
    at = cu.at
    cu.track('BUTTON_RC', 0, [(92.948, 62.7), (92.948, 63.65)])
    cu.track('BUTTON_DIS', 0, [at('R_BTN_DIS', 2), (91.625, 67.6), (91.04, 68.188), at('Q_OFF_SENSE', 3)])
    cu.track('PWR_GND', 0, [at('C_BTN_TIME', 2), (93.8, 77.55), (93.05, 78.3)])
    cu.track('OFF_HOLD_BASE', 0, [at('R_OFF_BASE', 1), (110.9, 73.6), (109.65, 74.85), (109.65, 75.9)])
    j = (116.8, 75.3)
    cu.track('OFF_HOLD_GATE', 0, [at('R_OFF_BASE', 2), (115.1, 73.6), j])
    cu.track('OFF_HOLD_GATE', 0, [at('D_OFF_EDGE', 2), (115.825, 75.9), (116.2, 75.3), j])
    cu.track('OFF_HOLD_GATE', 0, [at('D_OFF_HELD', 2), (117.775, 75.9), (117.4, 75.3), j])
    cu.track('BUTTON_EDGE', 0, [at('D_OFF_EDGE', 1), (115.85, 79.1)])
    cu.track('BUTTON_HOLD_N', 0, [at('D_OFF_HELD', 1), (117.75, 79.1)])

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
    b = pcb.LoadBoard(str(OUT / 'pdn.kicad_pcb'))
    p = OUT / 'positions.csv'
    with p.open(newline='') as f: rows = list(csv.DictReader(f))
    rows = [r for r in rows if r['ref'] not in REMOVED and r['ref'] not in NEW]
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
