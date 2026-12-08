#!/usr/bin/env python3
"""1:1 drilling template for PDN2 on the Fischer SK 630 100 AL: SVG and PDF on a page that fits both A4 and US Letter.

usage (from electronics/):  tools/.venv/bin/python layout/pdn2/heatsink/template.py
    -> heatsink/sk630-template.svg, heatsink/sk630-template.pdf, heatsink/sk630-holes.json

Laid on the extrusion's flat base face (the face the board sits on), fins down. Looking down on it, the template
reads in the board's own top-view coordinates (KiCad: x right from the board's left edge, y down from its top edge),
so nothing is mirrored. All positions come from board_features.json (the current board) and sk630.py.

Holes
- Tapped: M3 at H_MOUNT_1..4 (tap drill 2.5), M2 at H_THERM_1..4 (tap drill 1.6). Drill every tap hole 3.9 mm deep,
  the base thickness: where it lands in a fin gap it breaks through; where it lands under a fin it stays blind and the
  fin is untouched.
- Clearance under the through-hole leads: hole edge at least 1.5 mm from each pad (the fillet does not pass the pad),
  sizes on a common 4-20 mm step drill (2 mm steps), centres moved where needed to leave a web at the sink's top
  edge. Overlapping holes are drilled small first, then large: each large hole's centre stays in solid metal.
"""
import json, math
from pathlib import Path

HERE = Path(__file__).resolve().parent
BF = json.loads((HERE / 'board_features.json').read_text())
import sys
sys.path.insert(0, str(HERE))
from sk630 import WIDTH, HEIGHT, BASE, Y_TOP

BOARD_W, BOARD_H = 100.0, 64.0
SINK_L = 100.0
PAGE_W, PAGE_H = 210.0, 279.4        # A4 width, US Letter height: fits both
OX, OY = 50.0, 40.0                  # page position of board (0, 0) in the main view
CUT_OX, CUT_OY = 50.0, 97.0          # page position of board (0, 0) in the pad-cutting view (pieces at board y 32.5..64)

pads = {}
for p in BF['tht_pads']:
    pads.setdefault(p['ref'], []).append(p)
P = lambda ref, n: next(p for p in pads[ref] if p['pad'] == n)

# Clearance holes: (label, x, y, step-drill diameter, which pads it clears)
clear = []
for ref in ('C_RAW_1', 'C_RAW_2', 'C_RAW_3', 'C_BUCK_IN'):
    a, b = P(ref, '1'), P(ref, '2')
    clear.append((ref, (a['x'] + b['x']) / 2, a['y'], 12.0, '2 leads'))
for ref in ('J_PDN_EXT_XT30', 'J_UMBILICAL_PDN'):
    a, b = P(ref, '1'), P(ref, '2')
    clear.append((ref, (a['x'] + b['x']) / 2, a['y'], 12.0, '2 contacts'))
    for k, m in enumerate(p for p in pads[ref] if p['pad'] == 'MP'):
        clear.append((f'{ref} peg {k + 1}', m['x'], m['y'], 6.0, '1 peg'))
a, b = P('J_LINK_PWR', '1'), P('J_LINK_PWR', '2')
clear.append(('J_LINK_PWR', (a['x'] + b['x']) / 2, a['y'] + .5, 12.0, '2 contacts (centre 0.5 below the pads: top-edge web)'))
c3, c4 = P('J_LINK_PWR', '3'), P('J_LINK_PWR', '4')
clear.append(('J_LINK_PWR loop', c3['x'], 9.8, 8.0, 'arm-loop pins 3 and 4 (centre 9.8: top-edge web)'))

taps = [(h, v['x'], v['y'], 'M3' if h.startswith('H_MOUNT') else 'M2') for h, v in sorted(BF['holes'].items())]

# Gap pad pieces: each window's exposed copper plus 0.5 mm, merged into three rectangles that are easy to cut.
# A covers windows 1 (switches) and 3 (inductor terminals), which sit side by side; B covers window 2 (high-side
# drain) and abuts A; C covers window 4 (disconnect) and stops 0.2 mm short of its copper's right edge, where the
# H_THERM_3 nylon stop washer (OD 5) sits: the washer insulates that strip instead.
_w = [w['exposed_bounds'] for w in BF['windows']]
PIECES = [('A', (min(_w[0][0], _w[2][0]) - .5, min(_w[0][1], _w[2][1]) - .5, max(_w[0][2], _w[2][2]) + .5, max(_w[0][3], _w[2][3]) + .5)),
          ('B', (_w[1][0] - .5, _w[1][1] - .5, _w[1][2] + .5, min(_w[0][1], _w[2][1]) - .5)),
          ('C', (_w[3][0] - .5, _w[3][1] - .5, BF['holes']['H_THERM_3']['x'] - 2.5, _w[3][3] + .5))]
TAP_DRILL = {'M3': 2.5, 'M2': 1.6}


def check():
    """Every pad is cleared by 1.5 mm; every hole keeps a web to the sink's edges; report the margins."""
    out = []
    for lab, x, y, d, _ in clear:
        own = [p for ref, ps in pads.items() for p in ps
               if math.hypot(p['x'] - x, p['y'] - y) < d / 2 + p['size'] / 2 + 3]
        for p in own:
            dist = math.hypot(p['x'] - x, p['y'] - y)
            if dist < d / 2:     # the pad is inside this hole: its edge must be 1.5 inside the hole edge
                assert d / 2 - dist - p['size'] / 2 >= 1.5 - 1e-6, (lab, p)
        out.append(dict(hole=lab, x=x, y=y, d=d, web_top=y - d / 2 - Y_TOP, web_bottom=Y_TOP + WIDTH - y - d / 2))
    for h, x, y, m in taps:
        r = TAP_DRILL[m] / 2
        out.append(dict(hole=h, x=x, y=y, d=TAP_DRILL[m], thread=m, edge_x=min(x, SINK_L - x) - r,
                        edge_y=min(y - Y_TOP, Y_TOP + WIDTH - y) - r))
    for o in out:
        assert min(o.get('web_top', 9), o.get('web_bottom', 9), o.get('edge_x', 9), o.get('edge_y', 9)) > .9, o
    return out


def svg():
    s = []
    A = s.append
    A(f'<svg xmlns="http://www.w3.org/2000/svg" width="{PAGE_W}mm" height="{PAGE_H}mm" viewBox="0 0 {PAGE_W} {PAGE_H}" '
      'font-family="Helvetica, Arial, sans-serif">')
    A(f'<rect x="0" y="0" width="{PAGE_W}" height="{PAGE_H}" fill="white"/>')

    def text(x, y, t, size=2.4, anchor='start', weight='normal', fill='black'):
        A(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{fill}">{t}</text>')

    def rect(x0, y0, x1, y1, stroke='black', w=.3, dash=None, fill='none'):
        d = f' stroke-dasharray="{dash}"' if dash else ''
        A(f'<rect x="{x0:.3f}" y="{y0:.3f}" width="{x1 - x0:.3f}" height="{y1 - y0:.3f}" fill="{fill}" stroke="{stroke}" stroke-width="{w}"{d}/>')

    def circle(x, y, d, stroke='black', w=.25):
        A(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{d / 2:.3f}" fill="none" stroke="{stroke}" stroke-width="{w}"/>')

    def cross(x, y, r=1.6):
        A(f'<path d="M{x - r:.3f} {y:.3f}H{x + r:.3f}M{x:.3f} {y - r:.3f}V{y + r:.3f}" stroke="black" stroke-width=".15"/>')

    text(10, 12, 'PDN2 on Fischer SK 630 100 AL: drilling template, 1:1', 4.2, weight='bold')
    text(10, 17.5, 'Print at 100 % (actual size, no fit-to-page) on A4 or US Letter. Check the 50 mm bar before cutting.', 2.6)
    text(10, 21.5, 'Lay on the flat base face (the face the board sits on), fins down. Align the sink outline\'s left end and', 2.6)
    text(10, 25, 'lower edge with the extrusion; the lower edge of the sink stands 0.5 mm past the board\'s lower edge.', 2.6)

    # scale bar
    A(f'<path d="M10 33H60M10 31.5V34.5M60 31.5V34.5M35 32.2V33.8" stroke="black" stroke-width=".3"/>')
    text(35, 30.6, '50 mm', 2.4, 'middle')

    # main view
    X = lambda x: OX + x
    Y = lambda y: OY + y
    rect(X(0), Y(Y_TOP), X(SINK_L), Y(Y_TOP + WIDTH), w=.5)                                   # sink outline
    rect(X(0), Y(0), X(BOARD_W), Y(BOARD_H), stroke='#555', w=.25, dash='1.5 1')             # board outline
    for n, (a, b, c, d) in PIECES:                                                            # pad pieces
        rect(X(a), Y(b), X(c), Y(d), stroke='#1f6fb2', w=.3, dash='.6 .6')
        text(X((a + c) / 2), Y((b + d) / 2) + .8, n, 2.4, 'middle', fill='#1f6fb2')
    for lab, x, y, d, _ in clear:
        circle(X(x), Y(y), d); cross(X(x), Y(y))
    for h, x, y, m in taps:
        circle(X(x), Y(y), TAP_DRILL[m], w=.3); cross(X(x), Y(y), 2.2)
        text(X(x) + 1.6, Y(y) - 1.3, f'{m}', 2.2, weight='bold')
    # labels for the clearance holes
    for lab, x, y, d, _ in clear:
        if 'peg' in lab or 'loop' in lab:
            continue
        text(X(x), Y(y) + 3.4, f'Ø{d:g}', 2.0, 'middle')
        text(X(x), Y(y) - 2.2, lab.replace('J_PDN_EXT_XT30', 'EXT XT30').replace('J_UMBILICAL_PDN', 'UMB XT30'), 1.5, 'middle')
    for lab, x, y, d, _ in clear:
        if 'peg' in lab:
            text(X(x), Y(y) - d / 2 - .8, 'Ø6', 2.0, 'middle')
        if 'loop' in lab:
            text(X(x) - d / 2 - .6, Y(y) + .8, 'Ø8', 2.0, 'end')
    # edge names
    text(X(50), Y(-3.5), 'TOP EDGE of the board (plugs)  -  the sink\'s top edge is 4.81 mm below it', 2.4, 'middle')
    text(X(50), Y(WIDTH + Y_TOP) + 4.2, 'LOWER EDGE: sink 0.5 mm past the board', 2.4, 'middle', 'bold')
    A(f'<text transform="translate({X(-3):.2f},{Y(34):.2f}) rotate(-90)" font-size="2.4" text-anchor="middle" font-weight="bold">'
      'x = 0 END: FAN END</text>')
    A(f'<text transform="translate({X(103.5):.2f},{Y(34):.2f}) rotate(90)" font-size="2.4" text-anchor="middle">'
      'x = 100 end: air out</text>')

    # legend
    ly = Y(BOARD_H) + 12
    rect(10, ly - 2.2, 16, ly - .2, w=.5); text(18, ly - .4, 'SK 630 base, 100 x 59.69', 2.4)
    rect(70, ly - 2.2, 76, ly - .2, stroke='#555', w=.25, dash='1.5 1'); text(78, ly - .4, 'PDN2 board, 100 x 64', 2.4)
    rect(130, ly - 2.2, 136, ly - .2, stroke='#1f6fb2', w=.3, dash='.6 .6'); text(138, ly - .4, 'gap-pad pieces', 2.4)

    # pad cutting view
    CX = lambda x: CUT_OX + x
    CY = lambda y: CUT_OY + y
    text(10, CY(24), 'Gap pad pieces, 1:1 (TGP 10000ULM, 1.016 mm): cut on these lines, then place each on the base', 2.6, weight='bold')
    text(10, CY(27.8), 'face inside its dashed outline above. They cover the copper windows plus 0.5 mm.', 2.6)
    for n, (a, b, c, d) in PIECES:
        rect(CX(a), CY(b), CX(c), CY(d), stroke='#1f6fb2', w=.35)
        text(CX((a + c) / 2), CY((b + d) / 2) + .8, f'{n}: {c - a:.1f} x {d - b:.1f}', 1.8, 'middle')
    A(f'<path d="M{CX(0):.2f} {CY(64.5):.2f}H{CX(100):.2f}" stroke="#999" stroke-width=".2" stroke-dasharray="1 1"/>')
    text(CX(100), CY(64.5) + 3, 'sink lower edge', 2.0, 'end', fill='#777')

    # end view of the fan end: two M2 taps for the shroud
    ex, ey = 10.0, CY(76)
    text(ex, ey, 'Fan end (x = 0), end view, 1:1: two M2 taps 6 deep for the fan shroud, centred in the base', 2.6, weight='bold')
    text(ex, ey + 3.6, 'thickness (1.95 from the flat face), each under the fin root nearest the mark (outer fins excluded).', 2.6)
    bx, by = 60.0, ey + 9
    rect(bx, by, bx + WIDTH, by + BASE, w=.4)
    rect(bx, by + BASE, bx + WIDTH, by + HEIGHT, stroke='#999', w=.2, dash='1 1')
    text(bx + WIDTH + 2, by + 3, 'base 3.9 (flat face up, toward the board)', 2.2)
    text(bx + WIDTH + 2, by + 10, 'fins: count and pitch not published; measure', 2.2)
    for yy in (15.0, WIDTH - 15.0):
        cross(bx + yy, by + BASE / 2, 1.4); circle(bx + yy, by + BASE / 2, 1.6)
    text(bx + 15, by - 1, 'M2', 2.0, 'middle'); text(bx + WIDTH - 15, by - 1, 'M2', 2.0, 'middle')

    # hole table
    ty = ey + 28
    rows = [('Hole', 'Count', 'Drill', 'Then'),
            ('H_MOUNT_1..4', '4', 'Ø2.5, 3.9 deep', 'tap M3 x 0.5'),
            ('H_THERM_1..4', '4', 'Ø1.6, 3.9 deep', 'tap M2 x 0.4'),
            ('C_RAW_1/2/3, C_BUCK_IN, J_LINK_PWR, 2 XT30 contacts', '7', 'Ø12 through (step drill)', '-'),
            ('XT30 pegs (J_PDN_EXT_XT30, J_UMBILICAL_PDN)', '4', 'Ø6 through, BEFORE the Ø12', '-'),
            ('J_LINK_PWR arm-loop pins 3 and 4', '1', 'Ø8 through, BEFORE the Ø12', '-'),
            ('Fan end, shroud (end view)', '2', 'Ø1.6, 6 deep', 'tap M2 x 0.4')]
    cols = (10, 105, 122, 168)
    for k, r in enumerate(rows):
        for cx, t in zip(cols, r):
            text(cx, ty + k * 4.2, t, 2.4, weight='bold' if k == 0 else 'normal')
    text(10, ty + len(rows) * 4.2 + 2, 'Tap holes that land in a fin gap break through; under a fin they stay blind (use a plug or bottoming tap). '
         'Deburr both faces.', 2.2)
    text(10, ty + len(rows) * 4.2 + 5.6, 'Generated by electronics/layout/pdn2/heatsink/template.py from board_features.json; '
         'see README.md section 6.', 2.0, fill='#555')
    A('</svg>')
    return '\n'.join(s)


def main():
    holes = check()
    (HERE / 'sk630-holes.json').write_text(json.dumps(dict(sink_top_y=Y_TOP, holes=holes, pad_pieces=dict(PIECES)), indent=1) + '\n')
    out = svg()
    (HERE / 'sk630-template.svg').write_text(out)
    import cairosvg
    cairosvg.svg2pdf(bytestring=out.encode(), write_to=str(HERE / 'sk630-template.pdf'))
    cairosvg.svg2png(bytestring=out.encode(), write_to='/tmp/claude-1000/-home-sunil-git-oddstride/ea76f761-6ea2-407b-967b-0ad9f9799a4a/scratchpad/pdn2-stock-sink/work/template.png', dpi=150)
    for h in holes:
        print(h)


if __name__ == '__main__':
    main()
