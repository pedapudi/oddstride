"""Read the live JLCPCB stock and class of every fitted part on every board, and list the thin ones.

Run before any order: python3 electronics/tools/stock_sweep.py [threshold] [--write selection.csv]
Read-only catalog lookups; no account or order. A board whose part has gone out of stock cannot be assembled,
so stock is a design input (supply is part of DFMA). Parts under the threshold (default 1000) need a written
reason or a replacement. Each thin part is followed by its recorded alternates (PARTS-ALTERNATIVES.csv) with live
stock and class; --write saves the best-stocked drop-in for each as an order selection for fab.py --alternates."""
import argparse, csv, glob, os, sys, time
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import jlc
ROOT = os.path.dirname(HERE)
BOARDS = ['pdn', 'pdn_mcu', 'pdn2', 'logic', 'usbpd', 'pdn/breakout6']
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('threshold', type=int, nargs='?', default=1000); ap.add_argument('--write')
    a = ap.parse_args(); limit = a.threshold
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
    alts = jlc.alternates()
    def alt(c): return {x['lcsc']: x for b, _ in use[c] for x in alts.get((os.path.basename(b), c), [])}
    stock = lambda c: (res.get(c) or {}).get('stockCount', -1)
    thin = [c for c in use if stock(c) < limit]
    with ThreadPoolExecutor(6) as ex: res.update(ex.map(look, sorted({x for c in thin for x in alt(c)} - set(res))))
    rows = sorted((stock(c), c) for c in use)
    ext = sum(1 for c in use if (res[c] or {}).get('componentLibraryType') == 'expand')
    print(f'{len(use)} part numbers, {ext} Extended; under {limit} in stock:')
    for s, c in rows:
        if s < limit:
            d = res[c] or {}
            refs = ', '.join(f'{b}:{r}' for b, r in use[c][:4]) + (' ...' if len(use[c]) > 4 else '')
            print(f'{s:>7}  {c:<11} {d.get("componentModelEn")!s:<28} {d.get("componentLibraryType")!s:<7} {refs}')
            for x in alt(c).values():
                e = res.get(x['lcsc']) or {}
                print(f'         alt {x["lcsc"]:<11} {x["mpn"][:24]:<24} {e.get("componentLibraryType")!s:<7} {stock(x["lcsc"]):>8}  drop-in {x["drop_in"]}'
                      + ('' if x['drop_in'] == 'yes' else f'; {x["check"][:90]}'))
            if not alt(c): print('         no recorded alternate')
    sel = sorted((b, c, max(d, key=stock)) for c in thin for b in {os.path.basename(b) for b, _ in use[c]}
                 if (d := [x['lcsc'] for x in alts.get((b, c), []) if x['drop_in'] == 'yes' and stock(x['lcsc']) > max(stock(c), 0)]))
    if a.write:
        with open(a.write, 'w', newline='') as f: csv.writer(f).writerows([('board', 'lcsc', 'alternate', 'check_done')] + [s + ('',) for s in sel])
        print(f'{a.write}: {len(sel)} drop-in swaps suggested; review, then pass it to fab.py --alternates')
    known = {k[0] for k in alts}
    gaps = sorted({(os.path.basename(b), c) for c in use for b, _ in use[c] if os.path.basename(b) in known and not alts.get((os.path.basename(b), c))})
    print(f'No recorded alternate ({len(gaps)}; boards {", ".join(sorted(known))}): ' + ' '.join(f'{b}:{c}' for b, c in gaps))
main()
