#!/usr/bin/env python3
"""Main-path TOLL junction temperature through the drain-tab vias, planes, pad and heatsink.

Question: Q_ID_1/2 and Q_HS_1/2 have 80 filled 0.30 mm vias in each drain tab against the
"about 150" planned in pdn/placement_notes.md (2.0 K/W tab to heatsink). Does the junction
margin hold with 80, at the documented worst case?

Method: the two-half sheet network of pisi_brake_thermal.py (six layers in two copper halves,
FR4 plus each through-barrel at 18 um plating between them, 25 um mask + 0.5 mm 6 W/mK pad to
the sink over the heatsink outline, 10 W/m2K on both faces, 1.8 K/W sink to air). Heat enters
through each drain tab (pad 3), where the TOLL junction-to-case path ends.

Worst case (report-4.md, pdn/NOTES.md, D79): 60 A continuous, 45 C air, 3.9 W per FET
(30 A x 1.3 share, 2.55 mOhm hot); the sink held at the 82.5 C heat-soak bound (20.82 W of
60 A drive heat x 1.8 K/W + 45 C). Burst: 100 A for 10 s, 10.8 W per FET, sink +6.4 K
adiabatic (pdn/NOTES.md). The tab-to-sink rise is solved at each power (linear network).
Junction = sink bound + (tab - sink) + RthJC x P, RthJC 0.4 K/W max (IPT015N10N5 datasheet; the HYG015N10NS1TA
fitted since 2026-12-07 gives 0.35 K/W max, so 0.4 stays as the bound).
Tj limit 175 C (datasheet maximum).

Counterfactual "150 vias": the in-tab barrel conductance scaled by 150/80, all else equal.

usage: toll_tab_thermal.py [BOARD] [--json OUT]
"""
import argparse, json, sys
from pathlib import Path

import numpy as np
from scipy.sparse.linalg import spsolve
from shapely.geometry import Point

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pisi_brake_thermal as m          # noqa: E402  (model, Board, pad_shape)

E = HERE.parents[1]
FETS = ('Q_ID_1', 'Q_ID_2', 'Q_ID_3', 'Q_HS_1', 'Q_HS_2', 'Q_HS_3')     # 3 + 3 since P51
SINK_BOX = (24.5, 23.5, 85.5, 81.5)     # heatsink contact outline used by pisi_brake_thermal.py
SINK_BOUND = 45 + 20.82 * 1.8           # 82.5 C, report-4.md heat-soak bound
BURST_SINK = 6.4                        # K, 43.2 W x 10 s / 67 J/K (pdn/NOTES.md)
RTH_JC = .4                             # K/W max, IPT015N10N5 (HYG015N10NS1TA: 0.35)
TJ_MAX = 175
CASES = {'60 A continuous': 3.9, '100 A, 10 s': 10.8}   # W per transistor for 2+2; 3+3 (P51) is 1.7 and 4.8 W, so these bound it


def tab_vias(board, ref):
    tab = m.pad_shape(board.pads[f'{ref}.3'][0])
    return [v for v in board.barrels if v['kind'] == 'via' and v['span'] == (0, 5)
            and tab.contains(Point(v['x'], v['y']))]


def solve(board, watts):
    matrix, domain = m.model(board, SINK_BOX)
    maps = {r: m.source(board, r, domain) for r in (f'{f}.3' for f in FETS)}
    top = sum(maps.values()) * watts
    t = spsolve(matrix, np.r_[top, np.zeros_like(top), 0])
    n = len(top)
    sink = t[-1]
    return {f: float(max(t[:n][maps[f'{f}.3'] > 0]) - sink) for f in FETS}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('board', nargs='?', type=Path, default=E / 'tools/out/pdn/pdn.kicad_pcb')
    ap.add_argument('--json', type=Path)
    a = ap.parse_args()
    # source() treats a 'REF.PAD' name like the chopper tab; point it at each drain tab.
    m.CHOP_TAB = None
    m.source = lambda board, key, domain: (lambda area: area / area.sum())(
        board.raster([], [m.pad_shape(board.pads[key][0])], h=m.CELL, holes=False)[domain])
    board = m.Board(a.board, .25)
    counts = {f: len(tab_vias(board, f)) for f in FETS}
    out = dict(board=str(a.board), in_tab_vias=counts, sink_bound_C=round(SINK_BOUND, 1),
               rth_jc=RTH_JC, tj_max=TJ_MAX, cases={})
    rise80 = solve(board, 1.0)                              # K/W, tab above sink, all four at 1 W
    extra = []
    for f in FETS:                                          # counterfactual: 150 vias' conductance
        vs = tab_vias(board, f)
        extra += [dict(v) for v in (vs * 2)[:150 - len(vs)]]
    board.barrels += extra
    rise150 = solve(board, 1.0)
    for case, p in CASES.items():
        sink = SINK_BOUND + (BURST_SINK if p > 5 else 0)
        rows = {}
        for f in FETS:
            tj80 = sink + p * (rise80[f] + RTH_JC)
            tj150 = sink + p * (rise150[f] + RTH_JC)
            rows[f] = dict(tab_to_sink_K_W_80=round(rise80[f], 2), tab_to_sink_K_W_150=round(rise150[f], 2),
                           tj_C_80=round(tj80, 1), tj_C_150=round(tj150, 1), margin_K_80=round(TJ_MAX - tj80, 1))
        out['cases'][case] = dict(watts_per_fet=p, sink_C=round(sink, 1), fets=rows)
    for case, c in out['cases'].items():
        print(case, f"{c['watts_per_fet']} W/FET, sink {c['sink_C']} C")
        for f, r in c['fets'].items():
            print(f'  {f}: vias {counts[f]}, tab-sink {r["tab_to_sink_K_W_80"]} K/W (150: {r["tab_to_sink_K_W_150"]}),'
                  f' Tj {r["tj_C_80"]} C (150: {r["tj_C_150"]}), margin {r["margin_K_80"]} K')
    if a.json:
        a.json.write_text(json.dumps(out, indent=1) + '\n')


if __name__ == '__main__':
    main()
