#!/usr/bin/env python3
"""Side, top and end schematic of the proposed two-stage cooling duct over the v4 body (chassis mm).

Body outlines are sections of the v4 band and crown skins (body_form/out_C_*.stl); boards, sinks, fans, walls and
vents are drawn as the boxes used in cooling.py. Writes duct_schematic.png.
usage: tinfox/solidcraft/.venv/bin/python tinfox/solidcraft/scratch/cooling/duct_schematic.py
"""
from pathlib import Path
import numpy as np, trimesh, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch

HERE = Path(__file__).resolve().parent
BF = HERE.parent / 'body_form'
SKIN = {s: trimesh.load(BF / f'out_C_{s}.stl') for s in ('Band', 'Crown')}

# (label, (x0, x1), (y0, y1), (z0, z1), colour)
BOARDS = [('core', (-75.5, 54.5), (-58, 58), (1.0, 2.6), '#2a7'), ('logic', (-53, 57), (-56, 56), (23.5, 25.1), '#2a7'),
          ('pdn2', (6.6, 8.2), (-71, 71), (32.2, 108.2), '#2a7'), ('pdn2 parts', (8.2, 33.2), (-71, 71), (33, 106), '#9d9'),
          ('pdn sink', (-52, 11), (-24.5, 35.5), (-24, 1), '#c84'), ('logic sink', (-20, 18.5), (-21, 20.5), (25.1, 30.1), '#c84'),
          ('plate fins', (-9.4, 6.6), (-71, 71), (33, 108), '#c84'), ('brake hat', (-130, 130), (-25, 25), (-27, -5.5), '#bbb')]
NEW = [('deck', (-70.4, 60.4), (-58, 98), (31.0, 32.2)), ('plenum floor', (-70.4, 60.4), (25, 100), (-29.5, -28)),
       ('web', (-71.9, -70.4), (-98, 98), (-28, 31)), ('web', (60.4, 61.9), (-98, 98), (-28, 31)),
       ('front rib', (35, 36.5), (-98, 71), (32.2, 106)), ('exh. rib', (62, 63.5), (71, 98), (32.2, 106))]
FANS = [('fan', (-64, -4), (70, 95), (-28, 32)), ('fan', (-4, 56), (70, 95), (-28, 32))]
VENTS = [('inlet + dust mesh', (-64, 58), (98, 112), (-26, 30), '#17c'), ('exhaust + mesh', (-24, 58), (96, 100), (50, 106), '#d33')]

VIEWS = [('Side (from +Y): X right, Z up', 0, 2, 1), ('Top: X right, Y up', 0, 1, 2), ('End (from front; body section at X = -13, parts projected): Y right, Z up', 1, 2, 0)]


def outline(ax, u, w, n):
    for m in SKIN.values():
        cut = {2: [12.0, 75.0], 1: [0.0], 0: [-13.0]}[n]
        for c in cut:
            o = np.zeros(3); o[n] = c
            s = m.section(plane_origin=o, plane_normal=np.eye(3)[n])
            if s is None: continue
            for e in s.discrete:
                ax.plot(e[:, u], e[:, w], color='#777', lw=0.8)


def box(ax, b, u, w, n, fc, ec='none', alpha=0.6, label=None, hatch=None):
    lo = [b[0][0], b[1][0], b[2][0]]; hi = [b[0][1], b[1][1], b[2][1]]
    ax.add_patch(Rectangle((lo[u], lo[w]), hi[u] - lo[u], hi[w] - lo[w], fc=fc, ec=ec, alpha=alpha, hatch=hatch, lw=0.8))
    if label: ax.text((lo[u] + hi[u]) / 2, (lo[w] + hi[w]) / 2, label, fontsize=6, ha='center', va='center')


def arrow(ax, a, b, c):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle='-|>', mutation_scale=12, color=c, lw=1.8, zorder=6))


fig, axs = plt.subplots(1, 3, figsize=(21, 7.5))
for ax, (title, u, w, n) in zip(axs, VIEWS):
    outline(ax, u, w, n)
    for lab, *b, c in BOARDS: box(ax, b, u, w, n, c, alpha=0.3, label=lab if lab in ('core', 'logic', 'pdn2', 'pdn sink') else None)
    for lab, *b in NEW:
        if n == 0 and lab != 'deck' and lab != 'plenum floor': continue       # end view is a projection: walls along X omitted
        if n == 2: box(ax, b, u, w, n, 'none', ec='#333', alpha=1)            # top view: outlines only
        else: box(ax, b, u, w, n, '#555', alpha=0.85)
    for lab, *b in FANS: box(ax, b, u, w, n, 'none', ec='k', alpha=1, hatch='xx')
    for lab, *b, c in VENTS:
        if n == 1 and lab.startswith('exhaust'): continue
        box(ax, b, u, w, n, c, alpha=0.35, label=lab)
    ax.set_aspect('equal'); ax.grid(alpha=0.25); ax.set_title(title, fontsize=10)
    ax.set_xlim(-140, 140) if u == 0 else ax.set_xlim(-125, 125); ax.set_ylim(-60, 125) if w == 2 else ax.set_ylim(-125, 125)

# flow arrows (blue cool, red warm)
sx, tp, en = axs
arrow(en, (118, 2), (100, 2), '#17c'); arrow(en, (68, 12), (-50, 12), '#17c'); arrow(en, (68, -15), (-40, -15), '#17c')
arrow(en, (-62, 14), (-78, 60), '#a5a'); arrow(en, (-80, 62), (-30, 75), '#d33'); arrow(en, (40, 75), (90, 78), '#d33')
arrow(en, (94, 80), (118, 80), '#d33')
arrow(tp, (0, 118), (0, 100), '#17c'); arrow(tp, (-30, 60), (-30, -50), '#17c'); arrow(tp, (30, 60), (30, -50), '#17c')
arrow(tp, (-20, -75), (-20, -95), '#a5a')
sx.annotate('stage 1: inlet air across logic (both faces)\nand pdn sink, +Y to -Y', (-130, -50), fontsize=7, color='#17c')
sx.annotate('stage 2: pdn2 plate and parts, -Y to +Y,\nout through the crown flank', (-130, 112), fontsize=7, color='#d33')
fig.suptitle('Tinfox bay cooling: one filtered inlet (2 x 60 mm fans blowing in), two-stage transverse serpentine, one exhaust; '
             'all other openings sealed', fontsize=11)
plt.tight_layout(); plt.savefig(HERE / 'duct_schematic.png', dpi=90)
print('wrote', HERE / 'duct_schematic.png')
