#!/usr/bin/env python3
"""Place the six-outlet breakout (D77) by its outlet cell (geometry.py) and write tools/out/breakout6/layout.json.

Every outlet is one cell: XT30 at the edge, its blade fuse directly above it, the fuse-open LED standing at the
fuse's outlet end, and C_OUT, D and R below the lane. The south cells are the north cells turned 180 degrees about
(c, H/2). positions.csv is written by build_copper.py from the finished board.
"""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from geometry import *

OUT = HERE.parent.parent / 'tools' / 'out' / 'breakout6'


def radial(body, angle, pitch):
    """Radial footprints are anchored at pad 1 (+); pad 2 lies pitch along the footprint +x turned by angle."""
    x, y = body
    dx, dy = {0: (pitch / 2, 0), 90: (0, -pitch / 2), 180: (-pitch / 2, 0), 270: (0, pitch / 2)}[angle]
    return (x - dx, y - dy, angle)


def placement():
    """ref -> (x, y, rotation) for all 59 footprints."""
    P = {}
    for k, o in outlets().items():
        c, south = o['c'], o['edge'] == 'S'
        at = cell(c, south)
        turn = 180 if south else 0
        def put(ref, dx, y, rot):
            x_, y_ = at(dx, y); P[ref] = (round(x_, 4), round(y_, 4), (rot + turn) % 360)
        P[f'J_LIMB_XT30_2P2_{k}'] = o['plug']
        put(f'F_X30_{k}', 0, YF, 0)
        put(f'XF_X30_{k}_1', -CLIP_DX, YF, 180)        # rail clip: the one clip footprint turned so its closed back faces away from the fuse
        put(f'XF_X30_{k}_2', CLIP_DX, YF, 0)           # outlet clip, on the plug's + pin side
        put(f'LED_FUSE_X30_{k}', LED_DX, LED_Y, 270)   # K (pad 1) toward the plug, A inboard
        put(f'D_FUSE_X30_{k}', D_DX, D_Y, 180)         # K (pad 1) east, A west
        put(f'R_FUSE_X30_{k}', R_DX, R_Y, 0)           # pad 1 (VBUS_MOTOR) west, pad 2 (FLED) east
        bx, by, br = radial((COUT_DX, COUT_Y), 270, 2.5)   # + toward the lane, - toward the centre line
        put(f'C_OUT_{k}', bx, by, br)
    for ref, xy in LINK.items(): P[ref] = (*xy, 0)
    P['C_BRK_BULK'] = radial(BULK, 270, 5.0)      # pads in y: its + mark then clears both column 2 resistors
    P['C_BRK_BULK_2'] = radial(BULK2, 0, 2.5)
    for i, (x, y) in enumerate(HOLES, 1): P[f'H_BRK_{i}'] = (round(x, 4), round(y, 4), 0)
    return P


def main():
    P = placement()
    layout = {
        'size_mm': [W, H], 'outline_mm': [(0, EDGE), (W, EDGE), (W, H - EDGE), (0, H - EDGE)], 'corner_radius_mm': CORNER_R, 'zones': [], 'bom_from_footprint': True,
        # 58.8 V between different nets: 0.6 mm on the outer layers (IPC-2221 B2, 51-100 V). Inner layers keep the class values.
        'extra_rules': [
            "(rule \"58.8 V spacing, outer\" (layer outer) (condition \"A.Net != B.Net && A.NetName != 'unconnected-*' && B.NetName != 'unconnected-*'\") (constraint clearance (min 0.6mm)))",
            "(rule \"open pins, outer\" (layer outer) (condition \"A.NetName == 'unconnected-*' && B.NetName != 'unconnected-*'\") (constraint clearance (min 0.6mm)))"],
        'close': []}
    (OUT / 'layout.json').write_text(json.dumps(layout, indent=2) + '\n')
    print(f'{len(P)} placements; board {W} x {H} mm')
    return P


if __name__ == '__main__':
    main()
