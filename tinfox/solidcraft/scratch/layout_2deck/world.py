"""Tinfox two-face interior layout: the world model. Every placement below carries its reason.

Frame: X forward, Y left, Z up (INTERFACES.md). Roll axes at Y +-78, Z 0 (owner decision, body_form/notes.md; the fixed
export still sits at 68). Boards come from boards.json (board files, read only). Everything is an axis-aligned box
(block-out fidelity); the roll motors are cylinders.

Boxes: dict(n=name, a=(x0,y0,z0), b=(x1,y1,z1), kind=..., board=..., ref=...).
"""
import json, math, re
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
B = json.loads((HERE / 'boards.json').read_text())
FREE = np.load(HERE / 'freebay.npz')          # leg sweep: free |Y| by (X, Z), guard 5.25 included
FRONT = np.load(HERE / 'freefront.npz')

# ---------------------------------------------------------------- fixed chassis (INTERFACES.md, fixed export)
RY = 78.0                       # roll axes |Y| (owner)
# Round 4: RS06 is the default hip-roll motor (owner). ASSUMED until the leg agent reports the can: r 44 (lugs), inner
# end X0 92.8, X1 143.4 (RS02 was r 39.2, X0 97.9). Packing against the RS06 can also fits the RS02.
MOTOR_R, MOTOR_X0, MOTOR_X1 = 44.0, 92.8, 143.4
G_STATIC = 3.0                  # air to static parts (motor cans, frames)
FRAME_X = 132.45                # end frame inner face
FOOT_X0 = 112.0   # floor-foot inner face (rear; the front one moves with the front frame by DL). Round 4: back to the
#                   original 112: with RS06 cans both breakouts turn their posts outward, so no XT30 hand column reaches
#                   the foot any more (round 3 had moved it to 118.1 / 118.78 for the rear breakout's outer XT30 pair).

# ---------------------------------------------------------------- body growth (round 4, owner re-pack)
# Length DL is inserted at the pack front (X_INS): the rear frame, rear legs, receiver and packs keep their place; the
# front frame, front roll motors, front legs and front floor foot move +DL. SWELL widens the side skins (not the frames)
# over the inserted section only. layout.py derives both from the packing and calls set_growth() before building.
X_INS = -28.0
DL = 0.0
SWELL = 0.0


def set_growth(dl, swell):
    global DL, SWELL
    DL, SWELL = float(dl), float(swell)


def frame_x(sx): return FRAME_X + (DL if sx > 0 else 0.0)          # end-frame inner face |X| on side sx
def foot_x(sx): return FOOT_X0 + (DL if sx > 0 else 0.0)
def motor_x(sx): return (MOTOR_X0 + DL, MOTOR_X1 + DL) if sx > 0 else (-MOTOR_X1, -MOTOR_X0)


def old_x(x):
    """Map a grown-body X to the X of the original body (leg maps): the front part shifts by DL, the inserted
    section takes the leg-free width at the insertion plane."""
    return x - DL if x > X_INS + DL else (X_INS if x > X_INS else x)


def side_in(x0, x1):
    """Side-skin inner |Y| over X x0..x1: swollen only if the span lies inside the inserted section."""
    return 97.9 + SWELL if (x0 >= X_INS - 1e-6 and x1 <= X_INS + DL + 1e-6) else 97.9
DECK_Z0, DECK_Z1 = 49.25, 52.425  # deck plate on the end-frame tops (INTERFACES.md deck_z, sheet_t)
PAN_IN = -59.8                  # belly inner face: v7 belly flat -62.2 (from the -45 deg roll stop) less the 2.4 wall
PCB_T = 1.6

def box(n, a, b, kind='static', **kw):
    a, b = np.minimum(a, b), np.maximum(a, b)
    return dict(n=n, a=np.array(a, float), b=np.array(b, float), kind=kind, **kw)

def static_world():
    w = []
    for sx in (1, -1):
        w.append(box(f'EndFrame{sx:+d}', (sx * FRAME_X, -97, -46), (sx * 145.45, 97, 49.25)))
        w.append(box(f'FrameFoot{sx:+d}', (sx * FOOT_X0, -24, -46), (sx * FRAME_X, 24, -37)))
    # packs on the deck, slide off rearward (fixed type and direction); receiver rails on the deck
    for sy in (1, -1):
        w.append(box(f'Pack{sy:+d}', (-162.65, sy * 11, DECK_Z1 + .5), (-28.05, sy * 97.4, DECK_Z1 + .5 + 88.9), kind='pack'))
    return w

def motor_gap(a, b):
    """Smallest distance from box (a, b) to the four roll motor cans (cylinders along X)."""
    g = 1e9
    for sx in (1, -1):
        x0, x1 = motor_x(sx)
        dx = max(0, x0 - b[0], a[0] - x1)
        for sy in (1, -1):
            cy = sy * RY
            ny = min(max(cy, a[1]), b[1]); nz = min(max(0, a[2]), b[2])
            dr = max(0, math.hypot(ny - cy, nz) - MOTOR_R)
            g = min(g, math.hypot(dx, dr))
    return g

def leg_margin(a, b):
    """Margin (mm) of box |Y| extent inside the leg-free half-width over the box's X, Z range (>= 0 clears the guard)."""
    X, Z = FREE['X'], FREE['Z']; w = FREE['w78']
    ix = (X >= old_x(a[0]) - 3) & (X <= old_x(b[0]) + 3); iz = (Z >= a[2] - 2) & (Z <= b[2] + 2)
    if not ix.any() or not iz.any(): return 99.0
    ymax = max(abs(a[1]), abs(b[1])) if a[1] * b[1] > 0 else max(abs(a[1]), abs(b[1]))
    return float(w[np.ix_(ix, iz)].min() - ymax)

def overlap(p, q, tol=0.0):
    return bool(np.all(p['a'] < q['b'] - tol) and np.all(q['a'] < p['b'] - tol))

def gap(p, q):
    d = np.maximum(0, np.maximum(p['a'] - q['b'], q['a'] - p['b']))
    return float(np.linalg.norm(d))
