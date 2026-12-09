#!/usr/bin/env python3
"""Read the Molicel INR-21700-P45B discharge temperature map (4.5 A, 60 C to -40 C) out of Molicel's deck.

Source: "Molicel INR-21700-P45B Characteristics - 0817", slide 15 "P45B 8a Disch. Temperature Map"
(charge CCCV 4.5 A/4.2 V at 50 mA taper; discharge 4.5 A constant current; ambient 60, 45, 23, 0, -10, -20, -30, -40 C);
same PDF as digitize_p45b_ratemap.py. Unlike slide 7 this chart is a 1718 x 1200 JPEG, so it is digitised by colour.

Method. Axis calibration from the chart's own gridlines, found as the pixel rows and columns with the most light-grey
pixels: 0 mAh at x = 307.5 px, 216.8 px per 1000 mAh (gridlines at 524.5 ... 1391.5); 1.6 V at y = 970 px,
118.75 px per 0.4 V (gridlines 258 ... 970). Each pixel is given to the nearest of the eight legend colours when it is
within a colour distance of 90 (JPEG smears the thin marker outlines); black (23 C) and navy (-20 C) are separated by
the blue channel's excess over red and green instead, because JPEG blurs those two together. For each curve and each target voltage, the
crossing is the median x of that curve's pixels within +-3 px (+-0.01 V) of the target row. The markers are hollow
squares about 12 px (55 mAh) wide, so a crossing is uncertain by roughly +-30 mAh; where two curves overlap the
colour assignment is less sure, and the script reports how many pixels each reading rests on.

Usage: python digitize_p45b_tempmap.py <tmap.jpg> [overlay.png]   -> data/p45b_tempmap_4p5A.csv
(tmap.jpg is the slide's chart image: pdfimages -f 15 -l 15 -j deck.pdf tmap, second image.)
"""
import sys, csv, pathlib
import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
X0, PX_PER_MAH = 307.5, 216.8 / 1000.
Y16, PX_PER_V = 970., 118.75 / .4
COLOURS = {23: (0, 0, 0), 45: (255, 0, 0), 60: (0, 0, 255), 0: (255, 128, 0), -10: (0, 128, 0),
           -20: (0, 0, 128), -30: (128, 0, 255), -40: (255, 0, 128)}
TARGETS = (3.0, 2.9, 2.8, 2.7, 2.6, 2.5)
# The colour rule cannot separate the 23 C (black) and -20 C (navy) curves from each other and from the darker
# pixels of the 60 C (blue) curve, so those two are read by eye from 5x crops of the chart with a 25 mAh by
# 0.05 V grid drawn from the same calibration (marker centres; about +-15 mAh). The colour readings of the other
# curves were checked the same way and agree within about 10 mAh.
HAND = {23: {3.0: 4052, 2.9: 4147, 2.8: 4214, 2.7: 4246, 2.6: 4274, 2.5: 4292},
        -20: {3.0: 3660, 2.9: 3745, 2.8: 3790, 2.7: 3815, 2.6: 3830, 2.5: 3840},
        0: {2.8: 3969, 2.5: 4008},      # the colour rule misses these: 2.8 V sits on a dark gridline, 2.5 V is the
        -10: {2.5: 3923}}               # last marker, which the colour rule sees with too few pixels
USE_COLOUR = (0, -10, -30, -40)


def v_row(v):
    return Y16 - (v - 1.6) * PX_PER_V


def main(jpg, overlay=None):
    im = np.asarray(Image.open(jpg).convert('RGB')).astype(float)
    ref = np.array(list(COLOURS.values()), float)
    d = np.sqrt(((im[:, :, None, :] - ref[None, None]) ** 2).sum(-1))
    k = d.argmin(-1)
    ok = d.min(-1) < 90.
    # black and navy are only 128 apart and JPEG blurs them together: decide those two by the blue excess instead
    blue_x = im[:, :, 2] - im[:, :, :2].max(-1)
    dark = im.max(-1) < 150
    j23, j20 = list(COLOURS).index(23), list(COLOURS).index(-20)
    k = np.where(dark & (blue_x > 35), j20, np.where(dark & (blue_x < 15) & (im.max(-1) < 90), j23,
                 np.where((k == j23) | (k == j20), -1, k)))
    ok[:, :int(X0 + 2)] = False          # axis
    ok[:, 1470:] = False                 # right frame
    ok[:400, 1150:] = False              # legend box (upper right)
    rows = [(t, v, q, 'by eye') for t, tab in HAND.items() for v, q in tab.items()]
    for j, t in enumerate(COLOURS):
        if t not in USE_COLOUR:
            continue
        m = ok & (k == j)
        for v in TARGETS:
            if v in HAND.get(t, {}):
                continue
            y = v_row(v)
            ys, xs = np.nonzero(m[int(y) - 3:int(y) + 4, :])
            xs = xs[xs > X0 + 3000 * PX_PER_MAH * .5]    # crossings of interest lie beyond 1500 mAh
            if len(xs) < 4:
                continue
            # keep the cluster at the right-most crossing (the knee), not markers of the flat part at higher v
            xs = np.sort(xs)
            gaps = np.nonzero(np.diff(xs) > 25)[0]
            xs = xs[gaps[-1] + 1:] if len(gaps) else xs
            q = (np.median(xs) - X0) / PX_PER_MAH
            rows.append((t, v, round(float(q)), f'colour, {len(xs)} px'))
    out = HERE / 'data' / 'p45b_tempmap_4p5A.csv'
    with out.open('w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['ambient_C', 'voltage_V', 'capacity_mAh', 'method'])
        w.writerows(rows)
    for r in rows:
        print(*r)
    print('wrote', out)
    if overlay:
        o = (im * .5 + 127).astype(np.uint8)
        for t, v, q, _ in rows:
            x, y = int(X0 + q * PX_PER_MAH), int(v_row(v))
            o[y - 1:y + 2, x - 8:x + 9] = COLOURS[t]
            o[y - 8:y + 9, x - 1:x + 2] = COLOURS[t]
        Image.fromarray(o).save(overlay)


if __name__ == '__main__':
    main(*sys.argv[1:])
