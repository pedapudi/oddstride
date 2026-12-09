#!/usr/bin/env python3
"""Read Samsung's -20 C, 20 A discharge of the INR21700-40T (40T3) out of Samsung SDI's "Introduction of New 40T".

Source: Samsung SDI Energy Business Division, "Introduction of New 40T", March 2020 (PDF title "Summary of
Tech.forum"), page 11 "Low temperature discharge (20A)": ambient -20 C, charge 6 A 4.2 V 100 mA cut-off, rest 3 h at
-20 C, discharge 20 A to 1.5 V. Copy: https://cdn.shopify.com/s/files/1/0481/9678/0183/files/Samsung_Introduction_of_New_40T_v3.pdf
The chart is a 973 x 596 bitmap (pdfimages -f 11 -l 11 -png deck.pdf s11; the last image).

Method. Calibration from the chart's gridlines: 0 Ah at x = 76 px, 0.5 Ah per 90.9 px (gridlines 166 ... 803 px);
1.5 V at y = 521 px, 0.3 V per 41.13 px (gridlines 479 ... 150 px). The 40T3 curve is the blue one (the red is the
older 40T1). For each target voltage, the crossing is the median x of blue pixels within +-2 px of that row, beyond
1 Ah (the curve also dips to 3.0 V in its first 0.1 Ah while the cold cell warms). Line width is about 4 px
(0.02 Ah), so readings are good to about +-0.02 Ah.

Usage: python digitize_40t_cold.py <s11-009.png>   -> data/40t_m20C_20A.csv
"""
import sys, csv, pathlib
import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
X0, PX_PER_AH = 76., 90.9 / .5
Y15, PX_PER_V = 521., 41.13 / .3


def main(png):
    im = np.asarray(Image.open(png).convert('RGB')).astype(int)
    blue = (im[:, :, 2] > 150) & (im[:, :, 0] < 110) & (im[:, :, 1] < 110)
    rows = []
    for v in (3.2, 3.1, 3.0, 2.9, 2.8, 2.7, 2.6, 2.5, 2.0, 1.6):
        y = int(round(Y15 - (v - 1.5) * PX_PER_V))
        xs = np.nonzero(blue[y - 2:y + 3, :])[1]
        xs = xs[xs > X0 + PX_PER_AH]
        q = (np.median(xs) - X0) / PX_PER_AH
        rows.append((v, round(float(q), 3), len(xs)))
        print(v, rows[-1][1], len(xs))
    out = HERE / 'data' / '40t_m20C_20A.csv'
    with out.open('w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['voltage_V', 'capacity_Ah', 'pixels'])
        w.writerows(rows)
    print('wrote', out)


if __name__ == '__main__':
    main(sys.argv[1])
