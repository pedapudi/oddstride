#!/usr/bin/env python3
"""Write tools/out/breakout/positions.csv and layout.json for the six-outlet breakout (D77) (placement by rule, not by the auto placer)."""
import csv, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from geometry import *

OUT = HERE.parent.parent / 'tools' / 'out' / 'breakout6'


def group(k, o):
    """Blown-fuse parts for outlet k: R, LED, D as (ref, x, y, rot)."""
    c = o['c']; j = o['col']
    if j == 0:
        # Column 0: vertical stacks in the 3.9 mm gap between the column 0 and column 1 clip courtyards.
        x = GAP_X
        # Pads top to bottom, N: FLED, X30, X30, FLED, FLED, VBUS; S: VBUS, FLED, FLED, X30, X30, FLED (pours reach each end).
        if o['edge'] == 'N':
            return [(f'LED_FUSE_X30_{k}', x, 23.13, 90), (f'D_FUSE_X30_{k}', x, 27.47, 90), (f'R_FUSE_X30_{k}', x + 0.15, 32.10, 90)]
        return [(f'R_FUSE_X30_{k}', x + 0.15, 36.70, 270),
                (f'D_FUSE_X30_{k}', x, 41.37, 270), (f'LED_FUSE_X30_{k}', x - 2.95, 45.42, 270)]
    # Standard column, N band: three upright parts side by side between the hole and the outlet copper.
    parts = [(f'R_FUSE_X30_{k}', c - 3.6, 20.0, 90), (f'LED_FUSE_X30_{k}', c - 1.4, 20.0, 90), (f'D_FUSE_X30_{k}', c + 0.75, 20.0, 270)]
    if o['edge'] == 'S':   # point mirror about (c, H/2)
        parts = [(r, 2 * c - x, H - y, (rot + 180) % 360) for r, x, y, rot in parts]
    dx = INDICATOR_SHIFT_X.get(k, 0)
    return [(r, x + dx, y, rotation) for r, x, y, rotation in parts]


def main():
    rows = []
    for k, o in outlets().items():
        x, y, r = o['plug']; rows.append((f'J_LIMB_XT30_2P2_{k}', x, y, r))
        fx, fy, fr = o['fuse']; rows.append((f'F_X30_{k}', fx, fy, fr))
        for side, n in ((-1, 1), (1, 2)):
            cx, cy = clip_xy(o['fuse'], side); rows.append((f'XF_X30_{k}_{n}', cx, cy, fr))
        rows += group(k, o)
    for ref, (x, y) in LINK.items(): rows.append((ref, x, y, 0))
    rows.append(('C_BRK_BULK', CAP[0] - 2.5, CAP[1], 0))
    for i, (x, y) in enumerate(HOLES, 1): rows.append((f'H_BRK_{i}', x, y, 0))
    with (OUT / 'positions.csv').open('w', newline='') as f:
        w = csv.writer(f); w.writerow(['ref', 'x', 'y', 'rotation', 'side'])
        for ref, x, y, r in rows: w.writerow([ref, f'{x:.3f}', f'{y:.3f}', f'{r:g}', 'top'])
    layout = {
        'size_mm': [W, H], 'outline_mm': [(0, EDGE), (W, EDGE), (W, H - EDGE), (0, H - EDGE)], 'zones': [], 'bom_from_footprint': True,
        # 58.8 V between different nets: 0.6 mm on the outer layers (IPC-2221 B2, 51-100 V). Inner layers keep the class
        # values (0.2 mm, 0.5 mm for outlets; B1 asks 0.1 mm): wider plane antipads raised the 100 A copper loss by 5 %.
        'extra_rules': [
            "(rule \"58.8 V spacing, outer\" (layer outer) (condition \"A.Net != B.Net && A.NetName != 'unconnected-*' && B.NetName != 'unconnected-*'\") (constraint clearance (min 0.6mm)))",
            # Open plug pins 3 and 4 (D74): the same spacing from every pour, though not from each other (2.0 mm pitch pads).
            "(rule \"open pins, outer\" (layer outer) (condition \"A.NetName == 'unconnected-*' && B.NetName != 'unconnected-*'\") (constraint clearance (min 0.6mm)))"],
        'close': [{'ref': 'C_BRK_BULK', 'target': 'P_IN_PLUS', 'pad': '1', 'max_mm': 30},
                  {'ref': 'C_BRK_BULK', 'target': 'P_IN_MINUS', 'pad': '1', 'max_mm': 30}]}
    (OUT / 'layout.json').write_text(json.dumps(layout, indent=2) + '\n')
    print(f'{len(rows)} positions written')


if __name__ == '__main__':
    main()
