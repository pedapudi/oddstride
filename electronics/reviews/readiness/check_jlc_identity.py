#!/usr/bin/env python3
"""Part identity and pin names against JLC's own library record for each LCSC number.

JLC assembles the LCSC part named in the BOM and places it by the EasyEDA footprint of that
LCSC number. jlc_rotation.py pairs our pads with JLC's pads by pad number. That chain is only
sound if (a) the LCSC number is the part we intend and (b) JLC's pad numbers mean the same pins
as the datasheet numbers in pins/<MPN>.csv. This script reads JLC's symbol for the LCSC number
(the same cache jlc_rotation.py fills) and reports, per fitted part with a pins table:
  jlc_title   the symbol's title, which in JLC's library is the manufacturer part number
  title_match whether it equals our MPN after normalising case and punctuation
  pins        JLC symbol pin number -> label, beside our datasheet name for that pin
  pin_match   'same' when every numbered JLC pin's label equals ours after normalising,
              'differs' with the pins listed otherwise (a person judges: JLC's labels are
              free text, e.g. 'GND' for an exposed pad, '1OUT' vs 'OUTA')
The JLC data is the JLCEDA/EasyEDA Official Library (https://lceda.cn/, https://easyeda.com).

usage (from electronics/): python3 -I reviews/readiness/check_jlc_identity.py <vendor dir> <cache.json> board...
Writes reviews/readiness/data/jlc-identity.csv.
"""
import csv, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; E = HERE.parents[1]
sys.path.insert(0, sys.argv[1])
from jlcfootprint import easyeda_parse as ep  # noqa: E402

cache = json.loads(Path(sys.argv[2]).read_text())
SRC = {'pdn': E/'pdn', 'pdn2': E/'pdn2', 'logic': E/'logic', 'breakout6': E/'pdn'/'breakout6'}
norm = lambda s: re.sub(r'[^A-Z0-9]', '', (s or '').upper())


def key(p): return re.sub(r'[^A-Za-z0-9._-]', '_', p['mpn'] or p['value'])


rows = []
for board in sys.argv[3:]:
    parts = list(csv.DictReader(open(SRC[board]/'parts.csv')))
    for p in parts:
        if p['populate'] != '1' or not p['lcsc'].startswith('C'): continue
        f = HERE/'pins'/f'{key(p)}.csv'
        if not f.exists(): continue
        ours = {r['pin']: r['datasheet_name'] for r in csv.DictReader(open(f))}
        c = cache.get(p['lcsc'], {}); h = c.get('hit')
        if not h or not c.get('sym'):
            rows.append(dict(board=board, ref=p['ref'], mpn=p['mpn'], lcsc=p['lcsc'], jlc_title='', title_match='no JLC record',
                             jlc_package='', pins='', pin_match='')); continue
        s = ep.parse_symbol_response(c['sym'], h['symbol_uuid'])
        jl = {q.number: q.label for q in s.pins}
        pins = '; '.join(f"{n}:{jl.get(n, '-')}/{ours.get(n, '-')}" for n in sorted(set(jl) | set(ours), key=lambda x: (len(x), x)))
        bad = [n for n in jl if n in ours and norm(jl[n]) != norm(ours[n])]
        extra = sorted(set(jl) ^ set(ours))
        pm = 'same' if not bad and not extra else 'differs: ' + ','.join(bad) + (f' (numbers only on one side: {",".join(extra)})' if extra else '')
        rows.append(dict(board=board, ref=p['ref'], mpn=p['mpn'], lcsc=p['lcsc'], jlc_title=s.title,
                         title_match='same' if norm(s.title) == norm(p['mpn']) else 'differs',
                         jlc_package=h.get('package_name', ''), pins=pins, pin_match=pm))
out = HERE/'data'/'jlc-identity.csv'
with open(out, 'w', newline='') as fh:
    w = csv.DictWriter(fh, list(rows[0]), lineterminator='\n'); w.writeheader(); w.writerows(rows)
print(out, len(rows), 'rows;', sum(r['title_match'] == 'same' for r in rows), 'titles match;',
      sum(r['pin_match'] == 'same' for r in rows), 'pin labels match')
