#!/usr/bin/env python3
"""Check the JLC CPL against the Gerbers it ships with, the way JLC's placement preview does.

Inputs are only the order files: the CPL (tools/out/<board>/fab/<board>-cpl.csv when fab.py wrote it,
otherwise the rows fab.placements() would write) and the Gerbers (fab.gerbers()). Pads are read from
the F.Cu Gerber, whose flashes carry KiCad's TO.P ref/pad attributes; the paste centres are the F.Paste
flashes that coincide with them. Two tests per placed part:

1. Centroid: the CPL point against the centroid of the part's paste openings (copper pads when it has
   no paste, as for through-hole parts). A frame error shows as the board height or width.
2. JLC overlay: JLC places the LCSC part's own EasyEDA footprint at the CPL point and rotation
   (counter-clockwise, viewed from the top, Y up). For each JLC pad, the nearest Gerber pad of the same
   part must have its centre inside that JLC pad. This tests the origin, the rotation offset and the
   origin shift together. Parts without a usable EasyEDA record are listed as 'no JLC data'.

usage (from electronics/): tools/.venv/bin/python -I reviews/readiness/check_cpl.py <vendor dir> <cache.json> board...
  (vendor dir and cache as for jlc_rotation.py). Writes reviews/readiness/CPL-CHECK-<board>.csv.
"""
import csv, json, math, re, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent; E = HERE.parents[1]
sys.path[:0] = [sys.argv[1], str(E / 'tools')]
from jlcfootprint import easyeda_parse as ep  # noqa: E402
from jlcfootprint.geometry import easyeda_pads_to_mm  # noqa: E402
import fab  # noqa: E402
from common import Contract, pcb  # noqa: E402

cache = json.loads(Path(sys.argv[2]).read_text())
SRC = {'pdn': E/'pdn', 'pdn2': E/'pdn2', 'logic': E/'logic', 'breakout6': E/'pdn'/'breakout6'}


def flashes(path):
    """(x, y, ref, pad) for each flash or region in a KiCad Gerber; ref/pad from TO.P, else None."""
    out = []; x = y = 0; attr = (None, None); region = None
    fmt = 10 ** 6
    for line in Path(path).read_text().splitlines():
        if m := re.match(r'%FSLAX(\d)(\d)Y', line): fmt = 10 ** int(m[2])
        if m := re.match(r'%TO\.P,([^,*]+),([^,*]*)', line): attr = (m[1], m[2])
        elif line.startswith('%TD'): attr = (None, None)
        elif line.startswith('G36'): region = []
        elif line.startswith('G37'):
            if region and attr[0]:
                xs, ys = zip(*region); out.append(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2) + attr)
            region = None
        elif m := re.match(r'(?:X(-?\d+))?(?:Y(-?\d+))?(?:I-?\d+J-?\d+)?D0?([123])\*', line):
            if m[1] is not None: x = int(m[1]) / fmt
            if m[2] is not None: y = int(m[2]) / fmt
            if region is not None: region.append((x, y))
            elif m[3] == '3': out.append((x, y) + attr)
    return out


def jlc_pads(lcsc):
    h = cache.get(lcsc, {}).get('hit')
    if not h or not cache[lcsc].get('fp'): return None
    hit = ep.DeviceHit(**h); fp = ep.parse_puuid_response(cache[lcsc]['fp'], hit.puuid)
    rec = ep.assemble_record(lcsc, hit, fp, None)
    return easyeda_pads_to_mm(rec.pads) or None


def check(board):
    c = Contract(SRC[board]); parts = {p['ref']: p for p in c.parts}
    order = c.out / 'fab' / f'{board}-cpl.csv'
    if order.exists():
        cpl = [[r['Designator'], r['Mid X'], r['Mid Y'], r['Layer'], r['Rotation']] for r in csv.DictReader(open(order))]
        source = str(order.relative_to(E))
    else:
        cpl = fab.placements(c, pcb.LoadBoard(str(c.pcb)))[0]; source = 'fab.placements() (no order CPL written)'
    with tempfile.TemporaryDirectory() as t:
        g = fab.gerbers(c, Path(t))
        cu = {s: flashes(g / f'{board}-{s}_Cu.gbr') for s in ('F', 'B')}
        paste = {s: {(round(x, 4), round(y, 4)) for x, y, *_ in flashes(g / f'{board}-{s}_Paste.gbr')} for s in ('F', 'B')}
    rows = []
    for ref, X, Y, layer, rot in cpl:
        X, Y, rot = float(X[:-2]), float(Y[:-2]), float(rot); s = 'F' if layer == 'Top' else 'B'
        pads = [(x, y, n) for x, y, r, n in cu[s] if r == ref]
        own = bool(pads)
        if not own: pads = [(x, y, r + '.' + n) for x, y, r, n in cu[s] if r]   # assembly-only footprint: another part owns the holes
        pasted = [(x, y) for x, y, n in pads if (round(x, 4), round(y, 4)) in paste[s]]
        pts = pasted or [(x, y) for x, y, n in pads]
        cx, cy = (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)) if pts else (math.nan, math.nan)
        dev = math.hypot(X - cx, Y - cy)
        hit = []
        jp = jlc_pads(parts[ref]['lcsc']) if s == 'F' else None   # bottom side: no parts on these boards
        if jp is None: overlay, worst = 'no JLC data', ''
        else:
            a = math.radians(rot); worst = 0; ok = True; hit = []
            for p in jp:
                u, v = p.x, -p.y                                       # EasyEDA Y-down -> Y-up
                px, py = X + u * math.cos(a) - v * math.sin(a), Y + u * math.sin(a) + v * math.cos(a)
                if not pads: worst = math.inf; ok = False; continue
                x, y, n = min(pads, key=lambda q: math.hypot(px - q[0], py - q[1]))
                # The Gerber pad centre must lie inside the JLC pad, in the JLC pad's own axes.
                du = (x - px) * math.cos(a) + (y - py) * math.sin(a); dv = -(x - px) * math.sin(a) + (y - py) * math.cos(a)
                w, h = (p.height, p.width) if 45 <= p.rotation % 180 < 135 else (p.width, p.height)
                worst = max(worst, math.hypot(du, dv)); ok &= abs(du) <= w / 2 and abs(dv) <= h / 2
                hit.append((x, y))
            overlay, worst = ('lands' if ok else 'MISSES'), f'{worst:.3f}'
            if not own and hit:
                cx, cy = sum(p[0] for p in hit) / len(hit), sum(p[1] for p in hit) / len(hit); dev = math.hypot(X - cx, Y - cy)
        rows.append(dict(ref=ref, layer=layer, cpl_x=f'{X:.4f}', cpl_y=f'{Y:.4f}', rotation=f'{rot:g}',
                         pads=len(pads) if own else f'0 (matched {len(hit)} pads of another part)', pasted=len(pasted) if own else '', gerber_cx=f'{cx:.4f}', gerber_cy=f'{cy:.4f}',
                         centroid_dev_mm=f'{dev:.3f}', jlc_overlay=overlay, jlc_worst_pad_mm=worst))
    with open(HERE / f'CPL-CHECK-{board}.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator='\n'); w.writeheader(); w.writerows(rows)
    devs = sorted(rows, key=lambda r: -float(r['centroid_dev_mm']))
    print(f"{board}: {len(rows)} parts from {source}; centroid deviation max {devs[0]['centroid_dev_mm']} mm ({devs[0]['ref']}), "
          f"{sum(float(r['centroid_dev_mm']) > .05 for r in rows)} over 0.05 mm; JLC overlay: "
          + ', '.join(f"{k} {sum(r['jlc_overlay'] == k for r in rows)}" for k in ('lands', 'MISSES', 'no JLC data')))
    for r in rows:
        if r['jlc_overlay'] == 'MISSES': print('  MISSES', r['ref'], r['rotation'], r['jlc_worst_pad_mm'])


for b in sys.argv[3:]: check(b)
