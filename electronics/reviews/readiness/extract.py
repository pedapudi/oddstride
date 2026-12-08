#!/usr/bin/env python3
"""Dump each board's placed footprints, pads and CPL rows for the readiness review.

Reads tools/out/<board>/<board>.kicad_pcb and the board's source parts.csv / netlist.csv.
Writes reviews/readiness/data/<board>-parts.csv (one row per footprint, with the CPL
row fab.py would write) and <board>-pads.csv (one row per pad, PCB net against the
netlist.csv net). Read-only on the boards.
Run: tools/.venv/bin/python reviews/readiness/extract.py
"""
import csv, sys
from pathlib import Path
import pcbnew

E = Path(__file__).resolve().parents[2]
BOARDS = {'pdn': E/'pdn', 'pdn2': E/'pdn2', 'logic': E/'logic', 'breakout6': E/'pdn'/'breakout6'}
OUT = Path(__file__).resolve().parent/'data'
OUT.mkdir(exist_ok=True)
mm = pcbnew.ToMM

for name, src in BOARDS.items():
    parts = {r['ref']: r for r in csv.DictReader(open(src/'parts.csv'))}
    nl = {(r['ref'], r['pad']): r for r in csv.DictReader(open(src/'netlist.csv'))}
    b = pcbnew.LoadBoard(str(E/'tools'/'out'/name/f'{name}.kicad_pcb'))
    box = b.GetBoardEdgesBoundingBox()
    x0, y1 = mm(box.GetX()), mm(box.GetY() + box.GetHeight())
    prow, padrow, problems = [], [], []
    seen = set()
    for fp in b.GetFootprints():
        ref = fp.GetReference(); seen.add(ref)
        p = parts.get(ref, {})
        flipped = fp.IsFlipped()
        rot = fp.GetOrientationDegrees()
        cpl_rot = ((180 - rot) if flipped else rot) % 360
        pos = fp.GetPosition()
        pads = list(fp.Pads())
        prow.append(dict(ref=ref, fpid=str(fp.GetFPID().GetUniStringLibId()),
                         csv_footprint=p.get('footprint', ''), populate=p.get('populate', ''),
                         mpn=p.get('mpn', ''), lcsc=p.get('lcsc', ''), cls=p.get('class', ''),
                         value=p.get('value', ''), side='Bottom' if flipped else 'Top',
                         kicad_rot=f'{rot:.1f}', cpl_rot=f'{cpl_rot:.1f}',
                         x_kicad=f'{mm(pos.x):.3f}', y_kicad=f'{mm(pos.y):.3f}',
                         cpl_x=f'{mm(pos.x) - x0:.3f}', cpl_y=f'{y1 - mm(pos.y):.3f}',
                         npads=len(pads), nnamed=len({q.GetNumber() for q in pads if q.GetNumber()})))
        if not p: problems.append(f'{ref}: on PCB, not in parts.csv')
        elif p['footprint'] != str(fp.GetFPID().GetUniStringLibId()):
            problems.append(f"{ref}: PCB footprint {fp.GetFPID().GetUniStringLibId()} != parts.csv {p['footprint']}")
        for q in pads:
            n = q.GetNumber(); c = q.GetPosition()
            net = q.GetNetname()
            exp = nl.get((ref, n))
            padrow.append(dict(ref=ref, pad=n, pcb_net=net, csv_net=exp['net'] if exp else '',
                               pin_name=exp['pin_name'] if exp else '',
                               x=f'{mm(c.x):.3f}', y=f'{mm(c.y):.3f}',
                               attr=q.GetAttribute(), shape=q.GetShape(),
                               sx=f'{mm(q.GetSize().x):.3f}', sy=f'{mm(q.GetSize().y):.3f}'))
    for (ref, pad), r in nl.items():
        if ref not in seen: problems.append(f'{ref}: in netlist.csv, not on PCB'); continue
    for ref in parts:
        if ref not in seen: problems.append(f'{ref}: in parts.csv, not on PCB')
    with open(OUT/f'{name}-parts.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, list(prow[0])); w.writeheader(); w.writerows(sorted(prow, key=lambda r: r['ref']))
    with open(OUT/f'{name}-pads.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, list(padrow[0])); w.writeheader(); w.writerows(sorted(padrow, key=lambda r: (r['ref'], r['pad'])))
    # pad nets: netlist pad missing on footprint, or net differs (PCB singleton no-connect nets ignored)
    padset = {(r['ref'], r['pad']) for r in padrow}
    for (ref, pad), r in nl.items():
        if ref in seen and (ref, pad) not in padset: problems.append(f'{ref}.{pad}: netlist pad not on footprint')
    for r in padrow:
        exp = nl.get((r['ref'], r['pad']))
        if exp and exp['net'] and r['pcb_net'] != exp['net']:
            problems.append(f"{r['ref']}.{r['pad']}: PCB net {r['pcb_net']} != netlist {exp['net']}")
    print(f'{name}: {len(prow)} footprints, {len(padrow)} pads, origin ({x0:.2f},{y1:.2f}); problems {len(problems)}')
    for x in problems[:40]: print('  ', x)
