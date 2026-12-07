#!/usr/bin/env python3
"""Write each logic part's documented alternative (electronics/PARTS-ALTERNATIVES.csv, alt1 and alt2) into the
notes of logic/parts.csv, so an order can switch when stock runs out (supply is part of DFMA). Idempotent: a note
that already names the alternative's LCSC code is left alone.

Adopted swaps (SWAP), checked 2026-12-07 against the makers' sheets:
  U_SYNC_STAR_BUF SN74LVC1G17 -> SN74LV1T34DCKR (C78541), the type U_RGB_BUF already uses, so one Extended type
  fewer. Same SC-70-5 pins (NC, A, GND, Y, VCC). At 3.0 V and -40..125 C it gives VOH >= 2.49 V at -5.5 mA and
  VOL <= 0.252 V at 5.5 mA (TI SCLS743, recommended +-7 mA at 3.3 V); the heaviest DC load is the sync LED at about
  4.5 mA. VIH 1.39 V and VIL 0.65 V at 3.3 V suit the Orange Pi's 3.3 V push-pull output. It has no hysteresis and
  wants edges faster than 20 ns/V; the sync input has no RC on it (pull-down only) and the header flanks it with
  ground, so the Orange Pi's nanosecond edges arrive intact. Not adopted, with reasons in logic/CHANGES.md: the
  AMS1117 (stable only with a 22 uF tantalum per its sheet), the 0805 LEDs (green Vf up to 3.1 V fails on 3.3 V).

usage (from electronics/): tools/.venv/bin/python layout/logic/alternatives_notes.py [board]
"""
import csv, sys
from pathlib import Path
E = Path(__file__).resolve().parents[2]
SWAP = {'U_SYNC_STAR_BUF': ('SN74LV1T34', 'SN74LV1T34DCKR', 'C78541', 'Extended')}


def main():
    alt = {}
    for r in csv.DictReader(open(E / 'PARTS-ALTERNATIVES.csv')):
        refs = [x.split(':', 1)[1] for x in r['refs'].split() if x.startswith('logic:')]
        opts = [(r[f'alt{k}_mpn'], r[f'alt{k}_lcsc'], r[f'alt{k}_class']) for k in (1, 2) if r.get(f'alt{k}_lcsc', '').strip()]
        for ref in refs: alt[ref] = opts
    p = E / 'logic/parts.csv'
    rows = list(csv.reader(open(p))); head = rows[0]; ni = head.index('notes'); n = 0
    for r in rows[1:]:
        if r[0] in SWAP:   # the part it replaces becomes its documented alternative
            old = f'{r[2]} {r[3]} ({r[7]})'; r[1], r[2], r[3], r[7] = SWAP[r[0]]
            r[ni] = r[ni].split('Alternative:')[0].rstrip('. ') or ''
            r[ni] = (r[ni] + '. ' if r[ni] else '') + 'Alternative: ' + old; n += 1; continue
        add = [f'{m} {c} ({k})' for m, c, k in alt.get(r[0], []) if c not in r[ni]]
        if add:
            r[ni] = (r[ni].rstrip('. ') + '. ' if r[ni].strip() else '') + 'Alternative: ' + '; '.join(add); n += 1
    with open(p, 'w', newline='') as f: csv.writer(f, lineterminator='\n').writerows(rows)
    print('alternatives noted on', n, 'parts')
    if len(sys.argv) > 1:   # the board footprint carries the value too
        import pcbnew
        b = pcbnew.LoadBoard(sys.argv[1])
        for ref, (v, *_ ) in SWAP.items(): b.FindFootprintByReference(ref).SetValue(v)
        pcbnew.SaveBoard(sys.argv[1], b)


if __name__ == '__main__':
    main()
