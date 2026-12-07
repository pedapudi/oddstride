"""Read the live JLCPCB stock and class of every fitted part on every board, and list the thin ones.

Run before any order: python3 electronics/tools/stock_sweep.py [threshold]
Read-only catalog lookups; no account or order. A board whose part has gone out of stock cannot be assembled,
so stock is a design input (supply is part of DFMA). Parts under the threshold (default 1000) need a written
reason or a replacement."""
import csv, glob, os, sys, time
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import jlc
ROOT = os.path.dirname(HERE)
BOARDS = ['pdn', 'pdn_mcu', 'pdn2', 'logic', 'usbpd', 'pdn/breakout6']
def main():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
    use = {}
    for b in BOARDS:
        for r in csv.DictReader(open(os.path.join(ROOT, b, 'parts.csv'))):
            c = (r.get('lcsc') or '').strip()
            if c.startswith('C') and (r.get('populate') or '1').strip() != '0':
                use.setdefault(c, []).append((b, r['ref']))
    def look(c):
        for _ in range(3):
            try: return c, jlc.detail(c)
            except Exception: time.sleep(2)
        return c, None
    with ThreadPoolExecutor(6) as ex: res = dict(ex.map(look, sorted(use)))
    rows = sorted(((res[c] or {}).get('stockCount', -1), c) for c in use)
    ext = sum(1 for c in use if (res[c] or {}).get('componentLibraryType') == 'expand')
    print(f'{len(use)} part numbers, {ext} Extended; under {limit} in stock:')
    for s, c in rows:
        if s < limit:
            d = res[c] or {}
            refs = ', '.join(f'{b}:{r}' for b, r in use[c][:4]) + (' ...' if len(use[c]) > 4 else '')
            print(f'{s:>7}  {c:<11} {d.get("componentModelEn")!s:<28} {d.get("componentLibraryType")!s:<7} {refs}')
main()
