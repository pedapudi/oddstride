#!/usr/bin/env python3
"""Main-transistor junction temperature during a hot-swap overload, with the board's own heat storage.

Question: the TPS48111 lets any current between its overload level (112-142 A) and its fast short trip
(177-242 A) flow until the overload timer ends (1.55-6.18 s, verify.py). How hot does the busiest of the main
HYG015N10NS1TA (3 + 3 since P51) get, and how long can each current last before it reaches 175 C?

Why a board model: the datasheet's transient thermal impedance (figure 4: 0.35 K/W x normalised curve) is
junction to case with the case held still; it reaches 0.9 of RthJC by 0.1 s, so on the 1-7 s scale of the
timer the package stores nothing useful and the junction sits RthJC x P above the drain tab. What stores the
heat is the tab copper, the board under it and the heatsink. The SOA chart (figure 9) is for a 25 C case and
on the RDS(on) line it is the same RthJC limit. So the board decides, and the 2.1 J/K lumped guess in verify.py
is replaced here by the copper and FR4 that are actually there.

Method: the two-half sheet network of pisi_brake_thermal.py / toll_tab_thermal.py (six copper layers in two
halves, FR4 and every through-barrel between them, 0.5 mm 6 W/mK pad to the heatsink over its outline,
10 W/m2K still air on both faces, 1.8 K/W heatsink to air), with heat capacity added: FR4 2.0 MJ/m3K and copper
3.45 MJ/m3K for the area each cell holds, and the heatsink base 34 J/K (61 x 58 x 4 mm aluminium, no fins,
verify.py J1). The package's own copper is left out (conservative). Implicit Euler, 10 ms steps.

Start: steady state at 60 A continuous (D79): the busiest transistor's heat (60 A / n x 1.3 share, hot) in each, plus 5.2 W
of shunt and copper heat put on the heatsink node so the sink sees the 20.82 W of toll_tab_thermal.py.
Overload: battery current I through both stages; in each stage the busiest transistor carries 1.3 x I/n and
the others share the rest (the project's uneven-share figure; RDS(on)'s positive temperature slope would narrow
it). Each transistor dissipates I^2 x 1.5 mohm (max at 25 C) x the datasheet figure 7 factor at its own
junction temperature (0.85 at 0 C, 1.0 at 25, 1.6 at 125, 2.0 at 175 C). Junction = hottest cell of its drain
tab + 0.35 K/W x P. The 1.3 share is placed on each transistor of a stage in turn; the worst is reported.
The main-path copper and shunt heat (5.2 W at 60 A, about 84 W at 242 A) is spread along the path, not
modelled cell by cell: by default it stays at its 60 A value on the sink node; --copper scales it by (I/60)^2 onto
the sink node, a crude bound for its share that reaches the heatsink within the timer.

usage: overload_transient.py [BOARD] [--ambient 40] [--json OUT]
"""
import argparse, json, sys
from pathlib import Path

import numpy as np
from scipy.sparse import diags
from scipy.sparse.linalg import splu, spsolve

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pisi_brake_thermal as m          # noqa: E402

E = HERE.parents[1]
FETS = (('Q_ID_1', 'Q_ID_2', 'Q_ID_3'), ('Q_HS_1', 'Q_HS_2', 'Q_HS_3'))   # 3 + 3 since P51 (owner: "go with D")
SINK_BOX = (24.5, 23.5, 85.5, 81.5)
RTH_JC = .35                             # K/W max, HYG015N10NS1TA
RDS25 = 1.5e-3                           # ohm max at 25 C, VGS 10 V
TJ_MAX = 175.
SHARE = 1.3
RC_FR4, RC_CU = 2.0e6, 3.45e6            # J/m3K
SINK_C = 34.                             # J/K
P60 = (SHARE * 60 / len(FETS[0])) ** 2 * RDS25 * 1.7   # W in the busiest transistor at 60 A, hot (switch_ratings.csv basis)
SINK_EXTRA = 20.82 - 4 * 3.9             # W, shunt and copper heat at 60 A (toll_tab_thermal.py total less 2+2 transistor heat)
DT = .01


def rfac(t):
    return np.interp(t, (0, 25, 125, 175, 250), (.85, 1.0, 1.6, 2.0, 2.6))


def capacities(board, domain):
    th = board.st['thickness_mm'] * 1e-3
    cu = board.st['t_mm'] * 1e-3
    area = (m.CELL * 1e-3) ** 2
    cover = board.raster([board.outline], [], h=m.CELL, holes=False)[domain]
    half = []
    for j in (0, 1):
        c = RC_FR4 * (th - cu.sum()) / 2 * area * cover
        for i, t in enumerate(cu):
            if i // 3 == j:
                fill = board.raster(board.net_geoms(i, None, ('zone',)), board.net_geoms(i, None, ('pad', 'track', 'via')),
                                    h=m.CELL)[domain]
                c = c + RC_CU * t * area * fill
        half.append(c)
    return np.r_[half[0], half[1], SINK_C]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('board', nargs='?', type=Path, default=E / 'tools/out/pdn/pdn.kicad_pcb')
    ap.add_argument('--ambient', type=float, default=40.)
    ap.add_argument('--currents', default='145,177,200,220,242')
    ap.add_argument('--seconds', type=float, default=7.)
    ap.add_argument('--copper', action='store_true', help='scale the 5.2 W shunt and copper heat by (I/60)^2 onto the sink')
    ap.add_argument('--package', type=float, default=0., help='J/K of package copper lumped on each drain tab')
    ap.add_argument('--share', type=float, default=SHARE)
    ap.add_argument('--ptc', action='store_true', help='pair shares by hot RDS(on): the 1.3 share is a static resistance mismatch')
    ap.add_argument('--json', type=Path)
    a = ap.parse_args()
    m.CHOP_TAB = None
    board = m.Board(a.board, .25)
    G, domain = m.model(board, SINK_BOX)
    n = int(domain.sum())
    tab = {}
    for st in FETS:
        for f in st:
            w = board.raster([], [m.pad_shape(board.pads[f'{f}.3'][0])], h=m.CELL, holes=False)[domain]
            tab[f] = np.flatnonzero(w > 0)
    Cv = capacities(board, domain)
    for f in tab:
        Cv[tab[f]] += a.package / len(tab[f])
    N = G.shape[0]

    def load(p):                                  # heat vector, p: {fet: W} into its top-half tab cells
        q = np.zeros(N)
        for f, w in p.items():
            q[tab[f]] += w / len(tab[f])
        return q
    q0 = load({f: P60 for st in FETS for f in st}); q0[-1] += SINK_EXTRA
    T0 = spsolve(G, q0)                           # rise over ambient
    A = (diags(Cv / DT) + G).tocsc(); lu = splu(A)
    out = dict(board=str(a.board), ambient_C=a.ambient, rth_jc=RTH_JC, rds25_ohm=RDS25, share=a.share, package_J_K=a.package, copper_on_sink=a.copper, ptc_sharing=a.ptc,
               start={f: round(a.ambient + float(T0[tab[f]].max()) + P60 * RTH_JC, 1) for st in FETS for f in st},
               sink_start_C=round(a.ambient + float(T0[-1]), 1), heat_capacity_J_K=dict(
                   board=round(float(Cv[:-1].sum()), 1), sink=SINK_C), cases={})
    print(f"start (60 A steady, {a.ambient} C air): sink {out['sink_start_C']} C, junctions {out['start']}")
    for I in (float(x) for x in a.currents.split(',')):
        worst = None
        for busy in __import__('itertools').product(range(len(FETS[0])), range(len(FETS[1]))):
            share = {}
            for k, st in enumerate(FETS):
                for j, f in enumerate(st):
                    n_ = len(st)                  # busiest at SHARE x I/n, the rest share what is left evenly
                    share[f] = (a.share if j == busy[k] else (n_ - a.share) / (n_ - 1)) * I / n_
            T = T0.copy(); tj = {f: a.ambient + T[tab[f]].max() + P60 * RTH_JC for f in share}
            trace, t175 = [], None
            r0 = {f: 1 / share[f] for f in share}    # static mismatch: conductances in the 1.3 share's ratio at equal temperature
            for step in range(1, int(round(a.seconds / DT)) + 1):
                if a.ptc:                                 # parallel pair shares by hot resistance
                    for st in FETS:
                        r = {f: r0[f] * float(rfac(tj[f])) for f in st}
                        gsum = sum(1 / v for v in r.values())
                        for f in st: share[f] = I * (1 / r[f]) / gsum
                p = {f: share[f] ** 2 * RDS25 * float(rfac(tj[f])) for f in share}
                q = load(p); q[-1] += SINK_EXTRA * ((I / 60) ** 2 if a.copper else 1)
                T = lu.solve(Cv / DT * T + q)
                tj = {f: a.ambient + T[tab[f]].max() + p[f] * RTH_JC for f in share}
                hot = max(tj.values())
                if t175 is None and hot >= TJ_MAX: t175 = step * DT
                if step % 10 == 0: trace.append((round(step * DT, 2), round(hot, 1), round(max(p.values()), 1)))
            peak = dict(t175_s=t175, trace=trace, busiest=[FETS[k][busy[k]] for k in (0, 1)])
            if worst is None or (t175 or 99) < (worst['t175_s'] or 99) or (t175 == worst['t175_s'] and trace[-1][1] > worst['trace'][-1][1]):
                worst = peak
        tj_at = {s: next(h for t_, h, _ in worst['trace'] if t_ >= s) for s in (1.0, 1.55, 2.0, 3.1, 4.0, 6.18) if s <= a.seconds}
        worst.update(tj_at_s=tj_at)
        out['cases'][f'{I:.0f} A'] = worst
        print(f"{I:5.0f} A: busiest {worst['busiest']}, reaches 175 C at {worst['t175_s']} s; Tj at "
              + ', '.join(f'{s} s {v} C' for s, v in tj_at.items()))
    if a.json:
        a.json.write_text(json.dumps(out, indent=1) + '\n')


if __name__ == '__main__':
    main()
