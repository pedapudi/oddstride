#!/usr/bin/env python3
"""Keep PARTS-ALTERNATIVES.csv in step with a board's parts after a circuit change.

usage (from electronics/): python layout/alternatives_refs.py BOARD
Refs of BOARD that are no longer in BOARD/parts.csv leave their rows; a row left with no refs goes, and the board
column is rebuilt from the refs that remain. Fitted parts of BOARD missing from the file are listed, so their rows
(or their place in an existing row of the same LCSC type) can be written by hand with the day's stock."""
import csv, sys
from pathlib import Path
E = Path(__file__).resolve().parents[1]
board = sys.argv[1]
path = E / 'PARTS-ALTERNATIVES.csv'
rows = list(csv.DictReader(path.open(newline=''))); head = list(rows[0])
live = {p['ref'] for p in csv.DictReader((E / board / 'parts.csv').open(newline=''))}
out, gone = [], []
for r in rows:
    refs = r['refs'].split()
    keep = [x for x in refs if not (x.startswith(board + ':') and x.split(':', 1)[1] not in live)]
    gone += sorted(set(refs) - set(keep))
    if not keep: continue
    if keep != refs:
        boards = []
        for x in keep:
            b = x.split(':', 1)[0]
            if b not in boards: boards.append(b)
        r['refs'] = ' '.join(keep); r['board'] = ';'.join(boards)
    out.append(r)
with path.open('w', newline='') as f:
    w = csv.DictWriter(f, head, lineterminator='\r\n'); w.writeheader(); w.writerows(out)
print('refs removed:', ' '.join(gone)); print('rows', len(rows), '->', len(out))
listed = {x.split(':', 1)[1] for r in out for x in r['refs'].split() if x.startswith(board + ':')}
fitted = {p['ref'] for p in csv.DictReader((E / board / 'parts.csv').open(newline='')) if p['populate'] == '1'}
print('fitted but not listed:', ' '.join(sorted(fitted - listed)) or 'none')
