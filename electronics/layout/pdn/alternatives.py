#!/usr/bin/env python3
"""Parts alternatives on the core board (electronics/PARTS-ALTERNATIVES.csv, 2026-12-07).

Board changes from pdn/superseded/before-alternatives/:
  Q_LED_M    MMBTA42 (Preferred) -> MMBT5551 (Basic), same SOT-23 land, value only.
  R_VZ       22 k 1206 -> two 10 k 1206 (Basic) in series. R_VZ keeps its place; its west pad, stub, via and the first
             In3 segment become VZ_MID. R_VZ2 stands upright in the ground pour west of Q_VCHOP (the brake drain
             corridor north of R_VZ forbids tracks). In3 now turns at (27.45, 36.05) to a new VZ_MID via above R_VZ2;
             its south pad (VCHOP_Z) joins the existing D_VCHOP via on F.Cu. The In3 link from (27.45, 36.05) to the
             Q_VCHOP base via goes; that via keeps the base and the In3 drop to D_VCHOP.
  D_PCH_OUT  BAT46WS SOD-323 -> BAT46W SOD-123 (Preferred), 0.8 mm further east so its courtyard clears
             C_PCH_TIMER. Cathode reaches the existing PCH_OUT via; the ground via moves east of the anode pad.
Not changed here: Q_OV_14S stays a 2N7002DW (no room for two SOT-23, and Q_OFF_SENSE keeps the same part, so one
swap alone removes no part type); R_CW_T stays 750 k (1 M misses the G7 first-start
window at 14 s); U_SOFT_CMP stays a TLV1702 (LM2903B input current fails the 10 ms D85 cutoff).

usage (from electronics/): tools/.venv/bin/python layout/pdn/alternatives.py [--adopt]
"""
import copy, csv, json, shutil, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(E / 'tools'), str(HERE)]
from common import Contract, pcb, dump
from gen import schematic
from finish_pdn import Copper
from d91_basic import P, vec, segment, via, drc, summary

mm, nm = pcb.ToMM, pcb.FromMM
SRC, OUT = E / 'pdn', E / 'tools/out/pdn'
BEFORE = E / 'pdn/superseded/before-alternatives'
WORK = OUT / 'alt-work'
VALUE_ONLY = ('Q_LED_M', 'R_VZ')
REPLACED = ('D_PCH_OUT',)
NEW = {'R_VZ2': ((22.2, 41.6), 90.0), 'D_PCH_OUT': ((100.9, 43.35), 0.0)}

import d91_basic
d91_basic.WORK = WORK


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
    F, In3 = pcb.F_Cu, pcb.In3_Cu

    gone = []                                   # keep the Python handles: freeing them breaks Tracks() iteration
    for r in REPLACED:
        gone.append(b.FindFootprintByReference(r)); b.RemoveNative(gone[-1])
    # D_PCH_OUT: the pad stubs and the ground via go; the PCH_OUT via stays.
    b.RemoveNative(segment(b, 'PCH_OUT', F, (99.05, 43.2), (98.95, 42.4)))
    b.RemoveNative(segment(b, 'PWR_GND', F, (101.15, 43.2), (101.8, 43.2)))
    b.RemoveNative(via(b, 'PWR_GND', (101.8, 43.2)))
    # R_VZ west pad and its copper down to (27.45, 36.05) become VZ_MID; the In3 link on to the base via goes.
    b.RemoveNative(segment(b, 'VCHOP_Z', In3, (27.45, 36.05), (24.2, 39.3)))
    if not b.FindNet('VZ_MID'): b.Add(pcb.NETINFO_ITEM(b, 'VZ_MID'))
    mid = b.FindNet('VZ_MID')
    for t in (segment(b, 'VCHOP_Z', F, (28.15, 33.9), (27.45, 34.6)), segment(b, 'VCHOP_Z', In3, (27.45, 34.6), (27.45, 36.05)),
              via(b, 'VCHOP_Z', (27.45, 34.6))):
        t.SetNet(mid)

    for ref in VALUE_ONLY:
        f = b.FindFootprintByReference(ref); f.SetValue(c.byref[ref]['value'])
        for p in f.Pads():
            row = c.pins[ref, p.GetNumber()]; p.SetPinFunction(row['pin_name']); p.SetNet(b.FindNet(row['net']))
    for ref, (xy, rot) in NEW.items():
        f = c.footprint(c.byref[ref])
        f.SetPosition(vec(xy)); f.SetOrientationDegrees(rot)
        if ref == 'R_VZ2' and P(next(p for p in f.Pads() if p.GetNumber() == '1').GetPosition())[1] > xy[1]:
            f.SetOrientationDegrees(270)        # VZ_MID (pad 1) to the north, towards R_VZ
        f.SetPath(pcb.KIID_PATH(path(ref))); f.Reference().SetVisible(False); f.Value().SetVisible(False)
        b.Add(f)
        for p in f.Pads():
            row = c.pins[ref, p.GetNumber()]
            p.SetPinFunction(row['pin_name']); p.SetPinType('passive'); p.SetNet(b.FindNet(row['net']))

    cu = Copper(c, b)
    at = cu.at
    v = (22.2, 38.55)
    cu.track('VZ_MID', 3, [(27.45, 36.05), (24.95, 38.55), v]); cu.via('VZ_MID', v)
    cu.track('VZ_MID', 0, [v, at('R_VZ2', 1)])
    s = at('R_VZ2', 2)
    cu.track('VCHOP_Z', 0, [s, (s[0], 45.6), (23.4, 46.8), (24.2, 46.8)])
    cu.track('PCH_OUT', 0, [at('D_PCH_OUT', 1), (98.95, 42.4)])
    a = at('D_PCH_OUT', 2); g = (a[0] + 1.05, a[1])
    cu.track('PWR_GND', 0, [a, g]); cu.via('PWR_GND', g)

    pcb.ZONE_FILLER(b).Fill(b.Zones())
    pcb.SaveBoard(str(WORK / 'pdn.kicad_pcb'), b)
    rep = drc('final'); print('final: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep), flush=True)
    for v_ in rep['violations']:
        if v_['severity'] == 'error': print(v_['type'], v_['description'], [i['description'] for i in v_['items']])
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
