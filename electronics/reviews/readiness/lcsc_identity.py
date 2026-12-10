#!/usr/bin/env python3
"""Is each LCSC number the part we intend? LCSC's own product record against parts.csv.

JLC buys and places the LCSC number, not the MPN. For every fitted part on the four boards this reads
LCSC's product record (manufacturer, manufacturer part number, package, key attributes and the URL of
LCSC's copy of the maker's datasheet) and writes it beside our MPN, value and footprint. model_match is
'same' when LCSC's part number equals our MPN after dropping case and punctuation; anything else is for a
person to judge (e.g. an hFE bin suffix). Value, rating and package are not parsed: read the columns.

Records are cached as <cache dir>/<LCSC>.json (LCSC's product-detail endpoint, the one its web page uses).
usage (from electronics/): python3 -I reviews/readiness/lcsc_identity.py <cache dir>
Writes reviews/readiness/data/lcsc-identity.csv.
"""
import csv, json, re, sys, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent; E = HERE.parents[1]
SRC = {'pdn': E/'pdn', 'pdn2': E/'pdn2', 'logic': E/'logic', 'breakout6': E/'pdn'/'breakout6'}
cache = Path(sys.argv[1]); cache.mkdir(parents=True, exist_ok=True)
norm = lambda s: re.sub(r'[^A-Z0-9]', '', (s or '').upper())


def record(code):
    f = cache/f'{code}.json'
    if not f.exists():
        req = urllib.request.Request(f'https://wmsc.lcsc.com/ftps/wm/product/detail?productCode={code}', headers={'User-Agent': 'Mozilla/5.0'})
        f.write_bytes(urllib.request.urlopen(req, timeout=30).read()); time.sleep(0.4)
    return json.loads(f.read_text()).get('result') or {}


seen = {}
for board, src in SRC.items():
    for p in csv.DictReader(open(src/'parts.csv')):
        if p['populate'] != '1' or not p['lcsc'].startswith('C'): continue
        k = (p['mpn'], p['lcsc'])
        if k in seen: seen[k]['refs'].append(f"{board}:{p['ref']}"); continue
        seen[k] = dict(p=p, refs=[f"{board}:{p['ref']}"])
rows = []
for (mpn, code), s in sorted(seen.items(), key=lambda kv: kv[0][1]):
    r = record(code); p = s['p']
    rows.append(dict(lcsc=code, mpn=mpn, value=p['value'], footprint=p['footprint'],
                     lcsc_brand=r.get('brandNameEn', ''), lcsc_model=r.get('productModel', ''),
                     model_match='same' if norm(r.get('productModel')) == norm(mpn) else 'differs',
                     lcsc_package=r.get('encapStandard', ''), lcsc_attributes=r.get('productKeyAttributes') or r.get('productNameEn') or '',
                     lcsc_datasheet=(r.get('pdfUrl') or '').split('?')[0], refs=' '.join(s['refs'])))
out = HERE/'data'/'lcsc-identity.csv'
with open(out, 'w', newline='') as f:
    w = csv.DictWriter(f, list(rows[0]), lineterminator='\n'); w.writeheader(); w.writerows(rows)
print(out, len(rows), 'part numbers;', sum(r['model_match'] == 'same' for r in rows), 'match')
for r in rows:
    if r['model_match'] != 'same': print('  differs:', r['lcsc'], r['mpn'], '->', r['lcsc_brand'], r['lcsc_model'])
