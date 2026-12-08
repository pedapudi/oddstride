#!/usr/bin/env python3
"""Commutation-loop inductance of the main switch (Q_HS_1-3) and the brake chopper (Q_CHOP), from the routed copper.

Question: Sim 4 swept the main-switch loop over 5-30 nH and the brake cross-check used 27.1 nH, because neither loop had
been extracted from the board. This script gives each loop two figures from electronics/tools/out/pdn/pdn.kicad_pcb.

1. Upper bound: post.py's loop check, unchanged (tools/post.py loop_check), the method that gave the brake loop
   27.1 nH (layout/pdn/report-4.md). It draws the loop through the pad centres, takes the return as the shortest
   copper path of the ground net, and treats the enclosed area as a circle of round wire of equivalent radius
   0.2235 (w + t) with no image currents in the planes. w = 3 mm, the width at which it gives the brake loop
   27.4 nH, matching report-4's 25.8-27.1 nH.

2. Realistic: the same loop with the return current where it flows at megahertz, under the forward copper wherever a
   ground plane lies beneath it (image current), and along the nearest ground edge where it does not:
   - forward path: the pinned points of the circuit (capacitor terminals, shunt pads, transistor tab and source pins,
     diode tab and leads), joined by straight segments;
   - each segment is sampled every 0.25 mm; a point is over a plane if PWR_GND copper lies beneath it on In1-In4;
   - over-plane stretches add the inductance of a strip over a plane, L' = Z0(air) / c, from the microstrip closed
     form [Pozar eq. 3.197, Wheeler/Hammerstad], with h the depth to the nearest ground layer;
   - stretches with no plane beneath form a hole, closed by the shortest path through ground copper on any inner
     layer (0.25 mm grid, 8-neighbour Dijkstra) from the exit point back to the entry point. The hole's inductance
     is the partial-inductance sum of its segments [Ruehli 1972; Paul 2010 ch. 5]: each segment a flat strip of
     width w carrying uniform current, split into 12 filaments across its width; mutual inductance of parallel
     filaments in closed form [Grover; Paul 2010], of angled ones by the Neumann integral (Gauss-Legendre pieces),
     filament self term from Ruehli's thin-bar formula;
   - the D2PAK freewheel diode's internal path (tab to die to anode leads) is a component: 2.5-7.5 nH, between a
     wire-over-plane estimate for its leads and bond wires (our estimate, below) and the 7.5 nH internal source
     inductance Vishay prints for the D2PAK IRF540S (lead to die, 6 mm from the package) [VISHAY-D2PAK].
   Transistor package inductance (TOLL, 0.1 nH drain, 0.5 nH source) and the capacitors' ESL are already in the
   SPICE models of Sim 4 and the brake cross-check, so they are left out here.
   The three main transistors are three loops in parallel. With positive mutual coupling their parallel inductance
   lies between 1 / sum(1 / L_n) (no coupling) and the smallest L_n (all current in the best path, which no current
   split can exceed), so the result is given as that bracket.

Validation (written to the results): the strip code against Grover's closed form for a square loop of round wire,
and against post.py's circle formula for the same square; the over-plane formula against the parallel-plate limit.

Inputs and assumptions (widths, D2PAK range): inputs/loop-inputs.csv. Results: results/loop-inductance.json,
plots/loop-inductance.png. Run with the electronics tools environment, which has KiCad's pcbnew and shapely:
    ../../tools/.venv/bin/python loop_inductance.py
"""
import csv, json, math, sys
from pathlib import Path
import numpy as np
import scipy.sparse as sp
from scipy.sparse.csgraph import dijkstra
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import unary_union
from shapely.prepared import prep

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1] / 'tools'
sys.path.insert(0, str(TOOLS))
import post                                     # noqa: E402  (the board reader and loop check, unchanged)
from refs import cite                           # noqa: E402

BOARD = TOOLS / 'out' / 'pdn' / 'pdn.kicad_pcb'
MU0 = 4e-7 * math.pi
C0 = 299792458.0
T_CU = 0.035e-3          # m, 1 oz (board stackup)
W_UPPER = 3.0            # mm, post.py loop-check width that reproduces report-4's brake figure
D2PAK = (2.5e-9, 7.5e-9)  # H, diode internal path: wire-over-plane estimate .. Vishay's printed LS
GND = 'PWR_GND'

# Forward path of each loop: (pad or point, width of the copper carrying the current to the NEXT point, mm, kind).
# kind 'cu' = board copper between the points; 'part' = through a transistor, whose package inductance is in the SPICE
# model (counted only as hole geometry); 'diode' = through the D2PAK (a component, counted separately). Each path ends
# where its current enters the ground plane; the loop closes through the capacitor at its start, whose ESL is in the
# SPICE model.
# Widths are our estimates of the current-carrying width (pour width near the pinned points); they enter the hole
# inductance logarithmically and are varied x0.5 and x2 for the range.
W_RETURN = 10.0   # mm, ground plane along the hole's return path


def main_loop(n):
    return [('C_PROT_[1-4].1', 10.0, 'cu'), ('R_SHUNT.1', 5.1, 'cu'), ('R_SHUNT.4', 6.0, 'cu'), (f'Q_HS_{n}.3', 8.0, 'part'),
            (f'Q_HS_{n}.2', 8.0, 'part'), ('D_VBUS_NEG.2tab', 9.4, 'diode'), ('D_VBUS_NEG.1+3', None, None)]


BRAKE = [('C_BRAKE_HF_[12].1', 6.0, 'cu'), ('D_BRAKE_FREEWHEEL.2tab', 9.4, 'diode'), ('D_BRAKE_FREEWHEEL.1+3', 6.0, 'cu'),
         ('Q_CHOP.3', 8.0, 'part'), ('Q_CHOP.2', None, None)]

INPUTS = [
    ('Board', BOARD.name, '', 'Ours: electronics/tools/out/pdn/pdn.kicad_pcb (routed core, this commit)', 'measured',
     'high: geometry read from the file'),
    ('Stackup', 'F.Cu-In1 0.19 mm, In1-In2 0.42, In2-In3 0.15, In3-In4 0.42, In4-B.Cu 0.19; 35 um copper', '',
     'Ours: the board file stackup (the fabricator build is an estimate, D6)', 'our-estimate', 'medium'),
    ('Upper-bound width', W_UPPER, 'mm', 'Ours: the post.py width that reproduces report-4.md\'s 25.8-27.1 nH brake loop',
     'our-estimate', 'medium'),
    ('Forward widths', 'C_PROT pour 10, shunt body 5.1, drain pour 6, TOLL 8, source pins 8, diode leads 4-6', 'mm',
     'Ours: pour and part widths at the pinned points (shunt body 10 x 5.1 mm, board footprint SHUNT_ASR5_KELVIN; '
     'TOLL source pins 8 mm)', 'our-estimate', 'low; varied x0.5 and x2'),
    ('Return width', W_RETURN, 'mm', 'Ours: the ground plane along the hole edge', 'our-estimate', 'low; varied x0.5 and x2'),
    ('D2PAK internal', '2.5-7.5', 'nH', cite('VISHAY_D2PAK', 'p.2, LS 7.5 nH, lead 6 mm from the package to the die') +
     '; low end ours: two anode leads and bond wires, about 9 mm at 1.5-2 mm over In1, wire over a plane '
     '(mu0/2pi) ln(2h/r) each, in parallel', 'datasheet', 'low'),
    ('Strip over a plane', 'L\' = Z0(air)/c, Z0 from the microstrip closed form', '', cite('POZAR', 'eq. 3.197'),
     'physics', 'high'),
    ('Partial inductance', 'Ruehli thin-bar self term; Neumann mutual', '', cite('RUEHLI') + '; ' + cite('PAUL', 'ch. 5'),
     'physics', 'high'),
    ('Square-loop check', 'L = (2 mu0 a / pi)(ln(a/r) - 0.774)', '', cite('GROVER', 'square of round wire'),
     'physics', 'high'),
]


# ------------------------------------------------------------------ partial inductance (Ruehli / Neumann)
GL_X, GL_W = np.polynomial.legendre.leggauss(16)


def lp_self_filament(l, w):
    """Self partial inductance of a thin flat bar, length l, width w (Ruehli 1972 eq. 9; Paul 2010 eq. 5.25 form)."""
    a = w + T_CU
    return MU0 * l / (2 * math.pi) * (math.log(2 * l / a) + 0.5 + 0.2235 * a / l)


def _F(u, d):
    return u * np.arcsinh(u / d) - np.sqrt(u * u + d * d)


def m_filaments(p1, p2, q1, q2):
    """Mutual partial inductance of two straight filaments, mu0/4pi int int dl.dl'/r (Neumann). Parallel filaments
    use the closed form for any axial offset [Grover; Paul 2010 eq. 5.29 form]; others the Neumann integral with
    8 x 8-point Gauss-Legendre pieces (perpendicular ones are zero)."""
    d1 = p2 - p1; d2 = q2 - q1
    l1, l2 = float(np.linalg.norm(d1)), float(np.linalg.norm(d2))
    c = float(np.dot(d1, d2)) / (l1 * l2)
    if abs(c) < 1e-9:
        return 0.0
    if abs(c) > 1 - 1e-9:
        e = d1 / l1
        s0 = float(np.dot(q1 - p1, e)) if c > 0 else float(np.dot(q2 - p1, e))   # q's start along e
        perp = (q1 - p1) - np.dot(q1 - p1, e) * e
        d = max(float(np.linalg.norm(perp)), 1e-7)
        val = _F(s0 + l2, d) - _F(s0 + l2 - l1, d) - _F(s0, d) + _F(s0 - l1, d)
        return MU0 / (4 * math.pi) * val * np.sign(c)
    x, wq = GL8
    s = np.concatenate([(k + (x + 1) / 2) / 8 for k in range(8)]); w = np.tile(wq / 2, 8) / 8
    a = p1[None, :] + s[:, None] * d1[None, :]
    b = q1[None, :] + s[:, None] * d2[None, :]
    r = np.linalg.norm(a[:, None, :] - b[None, :, :], axis=2)
    return MU0 / (4 * math.pi) * float(np.dot(d1, d2)) * float(np.sum(w[:, None] * w[None, :] / np.maximum(r, 1e-9)))


GL8 = np.polynomial.legendre.leggauss(8)


def strips(poly, widths, nf=12):
    """Each closed-polygon segment as nf parallel filaments (uniform current across the width)."""
    out = []
    for k in range(len(poly)):
        p, q = np.array(poly[k], float) * 1e-3, np.array(poly[(k + 1) % len(poly)], float) * 1e-3
        d = q - p; l = float(np.linalg.norm(d))
        if l < 1e-6:
            continue
        nrm = np.array([-d[1], d[0]]) / l; w = widths[k] * 1e-3
        offs = (np.arange(nf) + 0.5) / nf * w - w / 2
        out.append(dict(l=l, w=w, fil=[(p + o * nrm, q + o * nrm) for o in offs]))
    return out


def loop_l(poly, widths, nf=12):
    """Loop inductance of a closed planar polygon of flat strips: sum over all strip pairs of the partial
    inductances (uniform current in each strip)."""
    S = strips(poly, widths, nf)
    n = len(S); Lp = np.zeros((n, n))
    for i in range(n):
        for j in range(i, n):
            if i == j:
                f = S[i]['fil']; acc = 0.0
                for a in range(nf):
                    for b in range(nf):
                        acc += lp_self_filament(S[i]['l'], S[i]['w'] / nf) if a == b else m_filaments(*f[a], *f[b])
                Lp[i, i] = acc / nf ** 2
            else:
                acc = sum(m_filaments(*fa, *fb) for fa in S[i]['fil'][::3] for fb in S[j]['fil'][::3])
                Lp[i, j] = Lp[j, i] = acc / (len(S[i]['fil'][::3]) * len(S[j]['fil'][::3]))
    return float(Lp.sum())


def microstrip_lprime(w, h):
    """H/m of a strip of width w at height h over a plane, air (Pozar eq. 3.197 with eps_e = 1): L' = Z0 / c."""
    u = w / h
    z0 = 60 * math.log(8 / u + u / 4) if u <= 1 else 120 * math.pi / (u + 1.393 + 0.667 * math.log(u + 1.444))
    return z0 / C0


def circle_l(area_mm2, w_mm):
    """post.py's formula: circle of equal area, round wire of radius 0.2235 (w + t)."""
    a = 0.2235 * (w_mm * 1e-3 + T_CU); R = math.sqrt(area_mm2 / math.pi) * 1e-3
    return MU0 * R * (math.log(8 * R / a) - 2)


def validate():
    out = {}
    a, w = 20.0, 1.0
    sq = [(0, 0), (a, 0), (a, a), (0, a)]
    num = loop_l(sq, [w] * 4)
    r = 0.2235 * (w + T_CU * 1e3)
    grover = 2 * MU0 * a * 1e-3 / math.pi * (math.log(a / r) - 0.774)
    out['square_20mm_w1mm'] = dict(strip_code_nH=num * 1e9, grover_nH=grover * 1e9, error_pct=100 * (num / grover - 1),
                                   post_circle_nH=circle_l(a * a, w) * 1e9)
    w2 = 8.0
    num2 = loop_l(sq, [w2] * 4); r2 = 0.2235 * (w2 + T_CU * 1e3)
    out['square_20mm_w8mm'] = dict(strip_code_nH=num2 * 1e9,
                                   grover_nH=2 * MU0 * a * 1e-3 / math.pi * (math.log(a / r2) - 0.774) * 1e9,
                                   post_circle_nH=circle_l(a * a, w2) * 1e9,
                                   note='Grover assumes a thin wire (a >> r); with 8 mm strips on a 20 mm square it is '
                                        'only indicative')
    lp = microstrip_lprime(10e-3, 0.19e-3); plate = MU0 * 0.19e-3 / 10e-3
    out['strip_over_plane_w10_h0.19'] = dict(pozar_nH_per_mm=lp * 1e6, parallel_plate_nH_per_mm=plate * 1e6,
                                             ratio=lp / plate)
    return out


# ------------------------------------------------------------------ board geometry
class Geo:
    def __init__(self):
        self.B = post.Board(BOARD, 0.25)
        zm = self.B.st['zmid']
        self.zF = zm[0]
        self.gnd = {li: prep(unary_union(self.B.net_geoms(li, GND))) for li in (1, 2, 3, 4)}
        self.gnd_raw = unary_union([g for li in (1, 2, 3, 4) for g in self.B.net_geoms(li, GND)])
        self.depth = {li: abs(zm[li] - zm[0]) * 1e-3 for li in (1, 2, 3, 4)}   # m below F.Cu

    def pt(self, spec):
        """'REF.N' pad centre; wildcards average; 'REF.2tab' the large tab pad; 'REF.1+3' the two leads' midpoint."""
        if spec.endswith('tab'):
            ps = self.B.pad_list([spec[:-3]])
            p = max((p for _, p in ps), key=lambda p: p.GetSize().x * p.GetSize().y)
            return (post.mm(p.GetPosition().x), post.mm(p.GetPosition().y))
        if '+' in spec:
            ref, _, nums = spec.rpartition('.')
            xs = [self.pt(f'{ref}.{n}') for n in nums.split('+')]
            return tuple(np.mean(xs, axis=0))
        ps = self.B.pad_list([spec])
        xy = np.mean([(post.mm(p.GetPosition().x), post.mm(p.GetPosition().y)) for _, p in ps], axis=0)
        return (float(xy[0]), float(xy[1]))

    def plane_depth(self, x, y):
        for li in (1, 2, 3, 4):
            if self.gnd[li].contains(Point(x, y)):
                return self.depth[li]
        return None

    def ground_path(self, a, b, pad=8.0, h=0.25):
        """Shortest path through ground copper (any inner layer) from a to b, on an h grid."""
        x0, x1 = min(a[0], b[0]) - pad - 25, max(a[0], b[0]) + pad + 25
        y0, y1 = min(a[1], b[1]) - pad - 25, max(a[1], b[1]) + pad + 25
        xs = np.arange(x0, x1, h); ys = np.arange(y0, y1, h)
        win = Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
        g = prep(self.gnd_raw.intersection(win))
        ok = np.array([[g.contains(Point(x, y)) for x in xs] for y in ys])
        ny, nx = ok.shape; idx = -np.ones_like(ok, int); idx[ok] = np.arange(ok.sum())
        rows, cols, wts = [], [], []
        for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
            ca, cb = slice(max(0, -dx), nx - max(0, dx)), slice(max(0, dx), nx + min(0, dx))
            A, Bm = ok[0:ny - dy, ca], ok[dy:ny, cb]
            m = A & Bm
            ia = idx[0:ny - dy, ca][m]; ib = idx[dy:ny, cb][m]
            rows += list(ia); cols += list(ib); wts += [h * math.hypot(dx, dy)] * len(ia)
        G = sp.coo_matrix((wts, (rows, cols)), shape=(ok.sum(),) * 2).tocsr()

        def node(p):
            j = int(round((p[0] - x0) / h)); i = int(round((p[1] - y0) / h))
            cand = [(abs(ii - i) + abs(jj - j), ii, jj) for ii in range(i - 40, i + 41) for jj in range(j - 40, j + 41)
                    if 0 <= ii < ny and 0 <= jj < nx and ok[ii, jj]]
            _, ii, jj = min(cand); return idx[ii, jj], (xs[jj], ys[ii])
        (na, pa), (nb, pb) = node(a), node(b)
        dist, pred = dijkstra(G, directed=False, indices=na, return_predecessors=True)
        inv = np.argwhere(ok); path = []; t = nb
        while t != na and t >= 0:
            i, j = inv[t]; path.append((float(xs[j]), float(ys[i]))); t = pred[t]
        path.append(pa); path = path[::-1]
        simp = list(LineString(path).simplify(0.4).coords)
        return simp, float(dist[nb])


def analyse(G, fwd, name, scale=1.0):
    """One loop: over-plane strips, holes closed through ground, and the components. Returns L parts in H."""
    pts = [G.pt(s) for s, _, _ in fwd]
    parts = dict(over_plane=0.0, holes=[], diode=0.0)
    run = None                  # current no-plane run: list of (x, y, width)
    for k in range(len(fwd) - 1):
        (_, w, kind), p, q = fwd[k], np.array(pts[k]), np.array(pts[k + 1])
        if kind == 'diode':
            if run is not None:
                parts['holes'].append(run); run = None
            continue
        L = float(np.linalg.norm(q - p)); n = max(2, int(L / 0.25))
        for i in range(n):
            x, y = p + (q - p) * (i + 0.5) / n
            d = G.plane_depth(x, y)
            if d is None:
                if run is None:
                    run = [(float(x), float(y), w * scale)]
                else:
                    run.append((float(x), float(y), w * scale))
            else:
                if run is not None:
                    parts['holes'].append(run); run = None
                if kind == 'cu':
                    parts['over_plane'] += microstrip_lprime(w * scale * 1e-3, d) * L / n * 1e-3
    if run is not None:
        parts['holes'].append(run)
    holes = []
    for run in parts['holes']:
        a, b = run[0][:2], run[-1][:2]
        if len(run) < 3 or math.dist(a, b) < 0.5:
            continue
        line = LineString([r[:2] for r in run]).simplify(0.3)
        fpts = list(line.coords)
        wid = []
        for u, v in zip(fpts, fpts[1:]):   # width of the forward segment the run came from
            mid = Point((u[0] + v[0]) / 2, (u[1] + v[1]) / 2)
            wid.append(min(run, key=lambda r: mid.distance(Point(r[0], r[1])))[2])
        ret, ret_len = G.ground_path(b, a)
        poly = fpts + ret[1:-1]
        if len(poly) < 3:
            continue
        widths = wid + [W_RETURN * scale] * (len(poly) - len(wid))
        Lh = loop_l(poly, widths)
        area = Polygon(poly).buffer(0).area
        holes.append(dict(forward_mm=[[round(x, 2), round(y, 2)] for x, y in fpts], return_mm=[[round(x, 2), round(y, 2)]
                     for x, y in ret], area_mm2=round(area, 1), L_nH=Lh * 1e9,
                     post_circle_nH=circle_l(area, float(np.mean(widths))) * 1e9, return_length_mm=round(ret_len, 1)))
    return dict(name=name, points={s: [round(v, 2) for v in p] for (s, _, _), p in zip(fwd, pts)},
                over_plane_nH=parts['over_plane'] * 1e9, holes=holes,
                copper_nH=parts['over_plane'] * 1e9 + sum(h['L_nH'] for h in holes))


def upper_bound():
    spec = {'loops': [dict(name=f'main Q_HS_{n}', pads=['C_PROT_1.1', 'R_SHUNT.1', 'R_SHUNT.4', f'Q_HS_{n}.3', f'Q_HS_{n}.2',
                                                         'D_VBUS_NEG.2', 'D_VBUS_NEG.1', 'C_PROT_1.2'], width_mm=W_UPPER)
                      for n in (1, 2, 3)]
                     + [dict(name=f'brake HF{k}', pads=[f'C_BRAKE_HF_{k}.1', 'D_BRAKE_FREEWHEEL.2', f'D_BRAKE_FREEWHEEL.{2 * k - 1}',
                                                         'Q_CHOP.3', 'Q_CHOP.2', f'C_BRAKE_HF_{k}.2'], width_mm=W_UPPER)
                        for k in (1, 2)]}
    return spec


def main():
    with open(HERE / 'inputs' / 'loop-inputs.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['name', 'value', 'unit', 'source', 'kind', 'confidence']); w.writerows(INPUTS)
    res = dict(validation=validate())
    print('validation', json.dumps(res['validation'], indent=1))
    G = Geo()
    res['board_sha256'] = post.hashfile(BOARD)
    up = post.loop_check(G.B, upper_bound(), 0.018)
    res['upper_bound'] = [dict(name=r['name'], area_mm2=r['area_mm2'], perimeter_mm=r['perimeter_mm'], L_nH=r['inductance_nh'],
                               segments=r['segments']) for r in up]
    for r in up:
        print(f"upper bound {r['name']}: {r['area_mm2']} mm2, {r['inductance_nh']} nH")
    real = {}
    for scale in (0.5, 1.0, 2.0):
        loops = {n: analyse(G, main_loop(n), f'main Q_HS_{n}', scale) for n in (1, 2, 3)}
        Ln = [loops[n]['copper_nH'] for n in (1, 2, 3)]
        # Three loops in parallel with positive mutual coupling: the parallel inductance lies between the value
        # with no coupling, 1 / sum(1/L_n), and the smallest single loop (energy minimum over current splits).
        par = [1 / sum(1 / x for x in Ln), min(Ln)]
        brake = analyse(G, BRAKE, 'brake', scale)
        real[scale] = dict(main=loops, main_parallel_copper_nH=par,
                           main_total_nH=[par[0] + D2PAK[0] * 1e9, par[1] + D2PAK[1] * 1e9],
                           brake=brake, brake_total_nH=[brake['copper_nH'] + D2PAK[0] * 1e9, brake['copper_nH'] + D2PAK[1] * 1e9])
        print(f"width x{scale}: main copper per transistor {[round(loops[n]['copper_nH'], 1) for n in (1, 2, 3)]} nH, "
              f"three in parallel {par[0]:.1f}-{par[1]:.1f} nH, with the D2PAK {par[0] + 2.5:.1f}-{par[1] + 7.5:.1f} nH; brake copper "
              f"{brake['copper_nH']:.1f} nH, with the D2PAK {brake['copper_nH'] + 2.5:.1f}-{brake['copper_nH'] + 7.5:.1f} nH")
    res['realistic'] = {str(k): v for k, v in real.items()}
    lo = min(real[s]['main_total_nH'][0] for s in real); hi = max(real[s]['main_total_nH'][1] for s in real)
    blo = min(real[s]['brake_total_nH'][0] for s in real); bhi = max(real[s]['brake_total_nH'][1] for s in real)
    res['summary'] = dict(main_realistic_nH=[lo, real[1.0]['main_total_nH'], hi],
                          main_upper_nH=[r['inductance_nh'] for r in up[:3]],
                          main_upper_parallel_nH=min(r['inductance_nh'] for r in up[:3]),
                          brake_realistic_nH=[blo, real[1.0]['brake_total_nH'], bhi],
                          brake_upper_nH=[r['inductance_nh'] for r in up[3:]],
                          brake_upper_parallel_nH=min(r['inductance_nh'] for r in up[3:]))
    print('summary', json.dumps(res['summary']))
    (HERE / 'results' / 'loop-inductance.json').write_text(json.dumps(res, indent=1, default=float) + '\n')
    plot(G, real[1.0], up)


def plot(G, r, up):
    from PIL import Image, ImageDraw
    x0, y0, x1, y1, S = 15.0, 0.0, 100.0, 75.0, 9
    im = Image.new('RGB', (int((x1 - x0) * S), int((y1 - y0) * S) + 30), 'white'); d = ImageDraw.Draw(im)
    P = lambda x, y: ((x - x0) * S, (y - y0) * S + 30)
    col = {'VBAT_PROT': (250, 205, 205), 'HS_DRAIN_NODE': (255, 225, 180), 'VBUS_MOTOR': (205, 215, 250),
           GND: (228, 228, 228), 'BRAKE_POS': (205, 240, 205), 'BRAKE_DRAIN': (250, 215, 240)}
    for net, c in col.items():
        for g in G.B.net_geoms(1, net, ('zone',)):
            for poly in getattr(g, 'geoms', [g]):
                d.polygon([P(*xy) for xy in poly.exterior.coords], fill=c)
                for ring in poly.interiors:
                    d.polygon([P(*xy) for xy in ring.coords], fill='white')
    for loop, c in ((r['main'][1], (200, 0, 0)), (r['main'][2], (230, 120, 0)), (r['main'][3], (120, 0, 160)), (r['brake'], (0, 130, 0))):
        pts = list(loop['points'].values())
        d.line([P(*p) for p in pts], fill=c, width=3)
        for h in loop['holes']:
            d.line([P(*p) for p in h['return_mm']], fill=c, width=2)
            poly = h['forward_mm'] + h['return_mm'][1:-1]
            d.polygon([P(*p) for p in poly], outline=c)
    for gx in range(20, 101, 10):
        d.line([P(gx, y0), P(gx, y1)], fill=(190, 190, 255)); d.text(P(gx + .3, y0 + .3), str(gx), fill=(0, 0, 200))
    for gy in range(0, 76, 10):
        d.line([P(x0, gy), P(x1, gy)], fill=(190, 190, 255)); d.text(P(x0 + .3, gy + .3), str(gy), fill=(0, 0, 200))
    d.text((5, 5), 'In1.Cu nets (pale) with the forward paths (thick) and hole returns (thin): red Q_HS_1, orange '
                   'Q_HS_2, purple Q_HS_3, green brake. Coordinates in mm.', fill=(0, 0, 0))
    im.save(HERE / 'plots' / 'loop-inductance.png')


if __name__ == '__main__':
    main()
