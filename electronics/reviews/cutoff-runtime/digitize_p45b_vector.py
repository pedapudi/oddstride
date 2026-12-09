#!/usr/bin/env python3
"""Read the Molicel INR-21700-P45B 23 C discharge ratemap and pulse resistance out of Molicel's characteristics deck.

Source: "Molicel INR-21700-P45B Characteristics - 0817" (PowerPoint printed to PDF, created 2023-01-03),
slide 7 "Discharge Ratemap"; copy hosted at
https://cdn.taniey.pl/user_jNpm6aGegA/6491143/I0rFREfJWQcgEVu7geXUyAELIAuo3X-metaUmFwb3J0IHogdGVzdMOzdy5wZGY-.pdf

The chart on that slide is vector graphics, so no pixel digitising is needed: every series is a polyline in its own
colour. The script reads the line segments with PyMuPDF and maps page points to mAh and volts with the chart's own
gridlines (x: 0 and 1000 mAh lines; y: 2.4 V axis and 2.8 V gridline). Legend sample lines are excluded by position.

Slide 6 "1A/10A Pulse DCR" (charge CCCV 4.2 A/4.2 V, 50 mA taper; discharge 1 A for 120 s with 10 A, 10 s pulses to
2.5 V; 23 C) is vector too: Cell-1's filled square markers are read the same way (x: 0 and 1000 mAh gridlines at
222.56 and 299.51 pt; y: 10 mOhm axis at 392.62 pt and 12 mOhm gridline at 350.29 pt).

Usage: python digitize_p45b_vector.py <deck.pdf>   -> data/p45b_ratemap_23C.csv, data/p45b_dcr_23C.csv
"""
import sys, csv, pathlib
import pymupdf

HERE = pathlib.Path(__file__).resolve().parent
SERIES = {(0.0, 0.0, 0.0): 0.9, (1.0, 0.0, 0.0): 2.25, (0.0, 0.0, 1.0): 4.5, (1.0, 0.5, 0.0): 10.,
          (0.0, 0.5, 0.0): 20., (0.0, 0.0, 0.5): 30., (0.5, 0.0, 1.0): 45., (1.0, 0.0, 0.5): 50.,
          (0.5, 0.0, 0.0): 54.}          # legend: 0.2C, 0.5C, 1C (C = 4.5 A), then amps
# calibration from the slide's gridlines (page points), read in this script's first run and checked against the
# tick labels: x 229.15 -> 0 mAh, 297.67 -> 1000 mAh; y 399.13 -> 2.4 V, 344.83 -> 2.8 V
X0, X1000 = 229.15, 297.67
Y24, Y28 = 399.13, 344.83
LEGEND = (440., 222.)                     # legend sits right of x 440 and above y 222 (page points)


def main(pdf):
    pg = pymupdf.open(pdf)[6]
    pts = {a: [] for a in SERIES.values()}
    for d in pg.get_drawings():
        col = tuple(round(v, 2) for v in (d.get('color') or ()))
        if d.get('fill') is not None or col not in SERIES:
            continue
        for it in d['items']:
            if it[0] != 'l':
                continue
            for p in (it[1], it[2]):
                if p.x > LEGEND[0] and p.y < LEGEND[1]:
                    continue
                q, v = (p.x - X0) / (X1000 - X0) * 1000., 2.4 + (Y24 - p.y) / (Y24 - Y28) * .4
                if not (2.49 < v < 4.25 and q < 4900):     # axis ticks and frame are drawn in black too
                    continue
                if col == (0.0, 0.0, 0.0) and q < 100.:    # voltage-axis ticks (0-80 mAh); the cutoffs are far from here
                    continue
                pts[SERIES[col]].append((q, v))
    out = HERE / 'data' / 'p45b_ratemap_23C.csv'
    with out.open('w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['current_A', 'capacity_mAh', 'voltage_V'])
        for a, p in pts.items():
            p = sorted(set((round(q, 1), round(v, 4)) for q, v in p))
            for q, v in p:
                w.writerow([a, q, v])
            print(f'{a:5.2f} A: {len(p)} points, {p[0]} .. {p[-1]}')
    print('wrote', out)
    dcr(pdf)


def dcr(pdf):
    pg = pymupdf.open(pdf)[5]
    x0, x1000, y10, y12 = 222.56, 299.51, 392.62, 350.29
    pts = []
    for d in pg.get_drawings():
        if d.get('fill') is None or tuple(round(v, 2) for v in (d.get('fill') or ())) != (0.0, 0.0, 0.0):
            continue
        r = d['rect']
        if r.width > 8 or r.height > 8:
            continue
        cx, cy = (r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2
        q, R = (cx - x0) / (x1000 - x0) * 1000., 10. + (y10 - cy) / (y10 - y12) * 2.
        if 0 < q < 4500 and 10 <= R <= 22.5 and not (380 < cx < 420 and 255 < cy < 275):   # legend marker
            pts.append((round(q, 1), round(R, 3)))
    pts.sort()
    out = HERE / 'data' / 'p45b_dcr_23C.csv'
    with out.open('w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['capacity_mAh', 'dcr_mohm'])
        w.writerows(pts)
    print(f'DCR: {len(pts)} points, {pts[0]} .. {pts[-1]}; wrote', out)


if __name__ == '__main__':
    main(sys.argv[1])
