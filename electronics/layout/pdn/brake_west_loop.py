#!/usr/bin/env python3
"""Board share of the west brake dump loop: C_BRAKE_BULK_1/2 -> BRAKE_POS -> J_BRAKE_DUMP.1, and
J_BRAKE_DUMP.2 -> BRAKE_DRAIN -> Q_CHOP drain tab, returning through the ground plane under each sheet.

Method (plane-pair inductance): a current sheet over a parallel return plane at spacing h has
L = mu0 * h * N, where N is the sheet's resistance in squares between the two terminals. N is the same
Laplace problem as DC sheet resistance, so it is solved on the filled copper of each layer (0.1 mm
raster, Dirichlet at the pads, Neumann at the copper edge). Q_CHOP's tab is on F.Cu only: In3.Cu and
B.Cu reach it through the drain via field under the tab, which is their terminal. Layers of one segment are in parallel; the
two segments are in series. h is the dielectric to the nearest ground plane: F.Cu 0.18 mm (In1),
In3.Cu 0.14 mm (In2), B.Cu 0.18 mm (In4). Pad-to-pad gaps under the dump resistor's own leads are the
same before and after the move and are left out. This compares layouts; it is not an absolute
loop-inductance figure (vias, pad barrels and the 5 uH dump resistor are not in it).
usage: brake_west_loop.py board.kicad_pcb [...]
"""
import sys, math
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
E = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(E / 'tools')); sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *  # noqa
from measure import net_copper, pads_of
from shapely import contains_xy
from shapely.geometry import Point
from shapely.ops import unary_union

MU0 = 4e-7 * math.pi
H = {0: 0.18e-3, 3: 0.14e-3, 5: 0.18e-3}
NAMES = {0: 'F.Cu', 3: 'In3.Cu', 5: 'B.Cu'}
STEP = 0.1
WIN = (0.0, 0.0, 46.0, 38.0)


def squares(cu, ta, tb):
    x0, y0, x1, y1 = WIN
    xs = np.arange(x0 + STEP / 2, x1, STEP); ys = np.arange(y0 + STEP / 2, y1, STEP)
    X, Y = np.meshgrid(xs, ys)
    m = contains_xy(cu, X, Y); a = contains_xy(ta, X, Y) & m; b = contains_xy(tb, X, Y) & m
    if not a.any() or not b.any(): return None
    idx = -np.ones(m.shape, int); idx[m] = np.arange(m.sum()); n = int(m.sum())
    r, c, v = [], [], []
    for dy, dx in ((0, 1), (1, 0)):
        p = m[:m.shape[0] - dy, :m.shape[1] - dx] & m[dy:, dx:]
        i = idx[:m.shape[0] - dy, :m.shape[1] - dx][p]; j = idx[dy:, dx:][p]
        r += [i, j, i, j]; c += [i, j, j, i]; v += [np.ones_like(i), np.ones_like(i), -np.ones_like(i), -np.ones_like(i)]
    K = coo_matrix((np.concatenate(v).astype(float), (np.concatenate(r), np.concatenate(c))), (n, n)).tocsr()
    fixed = np.zeros(n, bool); val = np.zeros(n)
    fixed[idx[a]] = True; val[idx[a]] = 1.0; fixed[idx[b]] = True
    free = ~fixed
    V = val.copy()
    V[free] = spsolve(K[free][:, free].tocsc(), -K[free][:, fixed] @ val[fixed])
    G = float((K @ V)[idx[a]].sum())          # sheet conductance in 1/squares
    return 1.0 / G if G > 0 else None


def segment(b, net, ta, tb, layers):
    out = {}
    for li in layers:
        A = [g for l, g in ta if l == li]; B = [g for l, g in tb if l == li]
        if not A or not B: continue
        n = squares(net_copper(b, net, li), A[0], B[0])
        if n: out[NAMES[li]] = (round(n, 3), MU0 * H[li] * n)
    L = 1.0 / sum(1.0 / v[1] for v in out.values())
    return out, L


def main():
    for f in sys.argv[1:]:
        b = pcb.LoadBoard(f)
        caps = pads_of(b, 'C_BRAKE_BULK_1', ['1']) + pads_of(b, 'C_BRAKE_BULK_2', ['1'])
        from shapely.ops import unary_union
        caps = [(li, unary_union([g for l, g in caps if l == li])) for li in sorted({l for l, _ in caps})]
        pos, Lp = segment(b, 'BRAKE_POS', caps, pads_of(b, 'J_BRAKE_DUMP', ['1']), (0, 3))
        # the SMD tab is on F.Cu only; In3.Cu and B.Cu reach it through the drain via field under the tab
        tab = pads_of(b, 'Q_CHOP', ['3'])
        vf = unary_union([Point(mm(t.GetPosition().x), mm(t.GetPosition().y)).buffer(mm(t.GetWidth(pcb.F_Cu)) / 2)
                          for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T and t.GetNetname() == 'BRAKE_DRAIN'
                          and 32.8 <= mm(t.GetPosition().x) <= 44.3 and 22.8 <= mm(t.GetPosition().y) <= 33.0])
        tab = tab + [(3, vf), (5, vf)]
        drn, Ld = segment(b, 'BRAKE_DRAIN', pads_of(b, 'J_BRAKE_DUMP', ['2']), tab, (0, 3, 5))
        print(f, '\n  caps -> J.1 (BRAKE_POS) squares', {k: v[0] for k, v in pos.items()}, f'L {Lp*1e9:.3f} nH',
              '\n  J.2 -> Q_CHOP tab (BRAKE_DRAIN) squares', {k: v[0] for k, v in drn.items()}, f'L {Ld*1e9:.3f} nH',
              f'\n  board share of the loop {(Lp + Ld)*1e9:.3f} nH', flush=True)


if __name__ == '__main__':
    main()
