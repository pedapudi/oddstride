#!/usr/bin/env python3
"""Write each board's rotation_offsets.csv (read by tools/fab.py) from data/jlc-rotation.csv.

One row per part number (MPN), because JLC places the LCSC part's own footprint: the same KiCad
footprint can need different turns for different parts (D_PCH_OUT's BAT46W SOD-123 needs 180°, the
other SOD-123 parts 0°). If one MPN's parts disagree (different footprints), each ref gets its own row.
Columns: key, offset_deg (added to KiCad's rotation), dx_mm/dy_mm (JLC's package origin in the KiCad
footprint frame, Y down), verified, evidence.
verified is 1 only for a green overlay. Every other part is written with verified 0 and the reason, so
fab.py refuses the order files until someone records a manual check (datasheet or JLC's placement
preview) in that row's evidence and sets verified to 1. Such manual rows are kept on a rerun.

Run from electronics/: python3 reviews/readiness/write_offsets.py [board ...]
"""
import csv, sys
from pathlib import Path

E = Path(__file__).resolve().parents[2]
SRC = {'pdn': E/'pdn', 'pdn2': E/'pdn2', 'logic': E/'logic', 'breakout6': E/'pdn'/'breakout6'}
HEAD = ['key', 'offset_deg', 'dx_mm', 'dy_mm', 'verified', 'evidence']
table = list(csv.DictReader(open(E/'reviews/readiness/data/jlc-rotation.csv')))


def num(s): return f'{float(s) + 0.0:g}' if s not in ('', None) else ''


for board in sys.argv[1:] or SRC:
    src = SRC[board]; out = src/'rotation_offsets.csv'
    mpn = {r['ref']: r['mpn'] for r in csv.DictReader(open(src/'parts.csv'))}
    manual = {r['key']: r for r in csv.DictReader(open(out))} if out.exists() else {}
    manual = {k: r for k, r in manual.items() if r['verified'] == '1' and not r['evidence'].startswith('jlc-rotation.csv')}
    by = {}
    for r in (r for r in table if r['board'] == board):
        by.setdefault(mpn[r['ref']], []).append(r)
    rows = []
    for m, rs in sorted(by.items()):
        def row(key, r, refs):
            green = r['status'] == 'green'
            what = f"jlc-rotation.csv {board} {','.join(refs) if len(refs) <= 3 else refs[0] + f' and {len(refs) - 1} more'}: {r['status']}"
            what += f", {r['fit']}, {r['conf']}" if r['fit'] else ''
            if not green: what += ('; ' + r['notes'] if r['notes'] else '') + '; needs a manual check in JLC placement preview'
            return [key, num(r['offset']), num(r['origin_dx']), num(r['origin_dy']), '1' if green else '0', what]
        sig = {(r['fpid'], r['status'], r['offset'], r['origin_dx'], r['origin_dy']) for r in rs}
        if len(sig) == 1: rows.append(row(m, rs[0], sorted(r['ref'] for r in rs)))
        else: rows += [row(r['ref'], r, [r['ref']]) for r in sorted(rs, key=lambda r: r['ref'])]
    rows = [manual.get(r[0], dict(zip(HEAD, r))) for r in rows]
    with open(out, 'w', newline='') as f:
        w = csv.DictWriter(f, HEAD, lineterminator='\n'); w.writeheader(); w.writerows(rows)
    print(board, len(rows), 'rows;', sum(r['verified'] == '1' for r in rows), 'verified')
