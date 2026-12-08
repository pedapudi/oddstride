#!/usr/bin/env python3
"""Board 1 motor core: copper cross-section and via counts on the main current paths.
For each path and copper layer, the bottleneck width is the largest 2r for which the filled copper of the
net, eroded by r, still has one connected piece reaching both terminals (within r). Widths are summed as
2 oz outer equivalent (each layer counts its copper_oz from layout.json / 2: 1/1 oz since P53, so every layer 0.5). The layers are only credited in
parallel; this is a lower bound because the cuts on different layers may lie at different places.
Usage: measure.py [board] [--json out]"""
import sys, json, math, argparse
from pathlib import Path
E = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(E / 'tools'))
from common import *  # noqa
from shapely.geometry import Point, box
from shapely.ops import unary_union
CU_OZ = copper_oz(json.loads((E / 'tools/out/pdn/layout.json').read_text()))   # [outer, inner] oz, D6


def ipc_width(amps, oz=2, inner=False, temp=20):
    k = .024 if inner else .048
    area = (amps / (k * temp ** .44)) ** (1 / .725)
    return area / (oz * 1.378) * .0254


def net_copper(b, net, li):
    l = LAYERS[li]; geoms = []
    for z in b.Zones():
        if not z.GetIsRuleArea() and z.GetNetname() == net and z.IsOnLayer(l):
            geoms.append(shape(z.GetFilledPolysList(l)))
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.GetNetname() == net and p.IsOnLayer(l): geoms.append(pad_shape(p, l))
    return unary_union([g for g in geoms if not g.is_empty]).buffer(0.001)


H = 0.25  # raster pitch, mm
BIG = 1 << 20


def mincut(b, net, cu, t1, t2, W, Hh, vias_xy):
    """Narrowest copper cross-section between two terminals over all six layers: max-flow / min-cut on a
    0.25 mm raster. Cell edges carry 2 (outer 70 um) or 1 (inner 35 um) units of H x 35 um; vias and THT
    pads of the net join the layers without limit (the via check is separate). Returns the cut per layer in
    mm of 2 oz equivalent width and the cut cells for plotting."""
    import numpy as np, shapely
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import maximum_flow, breadth_first_order
    nx, ny = int(W / H), int(Hh / H)
    xs = (np.arange(nx) + .5) * H; ys = (np.arange(ny) + .5) * H
    X, Y = np.meshgrid(xs, ys)
    masks = [shapely.contains_xy(cu[li], X, Y) if not cu[li].is_empty else np.zeros_like(X, bool) for li in range(6)]
    idx = -np.ones((6, ny, nx), np.int64); n = 0; offs = []
    for li in range(6):
        offs.append(n); k = masks[li].sum(); idx[li][masks[li]] = np.arange(n, n + k); n += k
    S, T = n, n + 1
    rows, cols, caps = [], [], []
    def link(a, c, cap):
        rows.append(a); cols.append(c); caps.append(cap); rows.append(c); cols.append(a); caps.append(cap)
    for li in range(6):
        w = CU_OZ[0] if li in (0, 5) else CU_OZ[1]; I = idx[li]
        m = (I[:, :-1] >= 0) & (I[:, 1:] >= 0); link(I[:, :-1][m], I[:, 1:][m], np.full(m.sum(), w))
        m = (I[:-1, :] >= 0) & (I[1:, :] >= 0); link(I[:-1, :][m], I[1:, :][m], np.full(m.sum(), w))
    # vertical joins: vias and plated holes of this net
    vmask = np.zeros((ny, nx), bool)
    if vias_xy:
        vmask |= shapely.contains_xy(unary_union([Point(x, y).buffer(r) for x, y, r in vias_xy]), X, Y)
    for li in range(5):
        a, c = idx[li], idx[li + 1]
        m = vmask & (a >= 0) & (c >= 0); link(a[m], c[m], np.full(m.sum(), BIG))
    # layers can also join through any lower layer when the adjacent one is cut away
    for la in range(6):
        for lc in range(la + 2, 6):
            a, c = idx[la], idx[lc]
            m = vmask & (a >= 0) & (c >= 0)
            for lm in range(la + 1, lc): m &= idx[lm] < 0
            link(a[m], c[m], np.full(m.sum(), BIG))
    def term(tg):
        ids = []
        for li, g in tg:
            if g.is_empty: continue
            m = shapely.contains_xy(g, X, Y) & (idx[li] >= 0); ids.append(idx[li][m])
        return np.concatenate(ids) if ids else np.array([], np.int64)
    s_ids, t_ids = term(t1), term(t2)
    if not len(s_ids) or not len(t_ids): return None
    rows += [np.full(len(s_ids), S), t_ids]; cols += [s_ids, np.full(len(t_ids), T)]; caps += [np.full(len(s_ids), BIG), np.full(len(t_ids), BIG)]
    r = np.concatenate([np.atleast_1d(x) for x in rows]); c_ = np.concatenate([np.atleast_1d(x) for x in cols])
    cap = np.concatenate([np.atleast_1d(x) for x in caps]).astype(np.int32)
    G = coo_matrix((cap, (r, c_)), shape=(n + 2, n + 2)).tocsr(); G.sum_duplicates()
    res = maximum_flow(G, S, T, method='dinic')
    R = (G - res.flow).tocsr(); R.data[R.data < 0] = 0; R.eliminate_zeros()
    reach = np.zeros(n + 2, bool); reach[breadth_first_order(R, S, directed=True, return_predecessors=False)] = True
    per_layer = {}; cut_pts = []
    Gc = G.tocoo()
    m = reach[Gc.row] & ~reach[Gc.col] & (Gc.row < n) & (Gc.col < n)
    lay_of = np.searchsorted(np.array(offs[1:]), Gc.row[m], side='right')
    for li in range(6):
        per_layer[LAYER_NAMES[li]] = round(float(Gc.data[m][lay_of == li].sum()) * H / 2, 2)
    cut_cells = np.unique(Gc.row[m])
    inv = np.empty(n, np.int64)
    for li in range(6):
        sel = idx[li] >= 0; inv[idx[li][sel]] = np.flatnonzero(sel.ravel()) + li * nx * ny
    cc = inv[cut_cells]; L = cc // (nx * ny); rem = cc % (nx * ny)
    cut_pts = [(int(l), float((q % nx + .5) * H), float((q // nx + .5) * H)) for l, q in zip(L, rem)]
    return res.flow_value * H / 2, per_layer, cut_pts


def bottleneck(poly, t1, t2, rmax=40.0):
    if poly.is_empty or not poly.intersects(t1.buffer(.01)) or not poly.intersects(t2.buffer(.01)): return 0.0
    def connected(r):
        er = poly.buffer(-r, join_style=2)
        if er.is_empty: return False
        parts = [er] if er.geom_type == 'Polygon' else list(er.geoms)
        a = t1.buffer(r + .02); d = t2.buffer(r + .02)
        return any(p.intersects(a) and p.intersects(d) for p in parts)
    lo, hi = 0.0, rmax
    if not connected(0.005): return 0.0
    for _ in range(14):
        mid = (lo + hi) / 2
        if connected(mid): lo = mid
        else: hi = mid
    return 2 * lo


def pads_of(b, ref, nums=None):
    """Terminal: [(layer, pad copper)] for the pads of a footprint on every layer they occupy."""
    fp = [f for f in b.GetFootprints() if f.GetReference() == ref][0]
    out = []
    for li, l in enumerate(LAYERS):
        g = [pad_shape(p, l) for p in fp.Pads() if (nums is None or p.GetNumber() in nums) and p.IsOnLayer(l)]
        if g: out.append((li, unary_union(g)))
    return out


def grow(t, d):
    return [(li, g.buffer(d)) for li, g in t]


# Brake path current: 27.3 A into the 2.2 ohm resistor at 60 V, plus the D3 margin of 10 % (a fixed, well-known load)
# = 30 A, the brake fuse rating (was 27.3 A here before 2026-12-07).
BRAKE_A = 30.0


def paths(b):
    q = lambda refs, nums: sum((pads_of(b, r, nums) for r in refs), [])
    QID = ['Q_ID_1', 'Q_ID_2', 'Q_ID_3']; QHS = ['Q_HS_1', 'Q_HS_2', 'Q_HS_3']
    brake_feed = [
        ('VBUS_MOTOR', BRAKE_A, 'Q_HS sources -> XF_BRAKE_1 (brake feed)', q(QHS, ['2']), pads_of(b, 'XF_BRAKE_1')),
    ]
    if b.FindFootprintByReference('L_BRAKE_FEED'):
        brake_feed = [
            ('VBUS_MOTOR', BRAKE_A, 'Q_HS sources -> brake choke pad 1', q(QHS, ['2']),
             pads_of(b, 'L_BRAKE_FEED', ['1'])),
            ('BRAKE_FEED', BRAKE_A, 'Brake choke pad 2 -> XF_BRAKE_1',
             pads_of(b, 'L_BRAKE_FEED', ['2']), pads_of(b, 'XF_BRAKE_1')),
        ]
    return [
        ('VBAT_RAW', 60, 'P_BAT_PLUS -> Q_ID sources', pads_of(b, 'P_BAT_PLUS'), q(QID, ['2'])),
        ('VBAT_PROT', 60, 'Q_ID tabs -> R_SHUNT pad 1', q(QID, ['3']), pads_of(b, 'R_SHUNT', ['1'])),
        ('HS_DRAIN_NODE', 60, 'R_SHUNT pad 4 -> Q_HS tabs', pads_of(b, 'R_SHUNT', ['4']), q(QHS, ['3'])),
        ('VBUS_MOTOR', 60, 'Q_HS sources -> P_OUT_PLUS', q(QHS, ['2']), pads_of(b, 'P_OUT_PLUS')),
        ('PWR_GND', 60, 'P_OUT_MINUS + _2 -> P_BAT_MINUS', pads_of(b, 'P_OUT_MINUS') + pads_of(b, 'P_OUT_MINUS_2'), pads_of(b, 'P_BAT_MINUS')),
        *brake_feed,
        ('BRAKE_POS', BRAKE_A, 'XF_BRAKE_2 -> J_BRAKE_DUMP.1', pads_of(b, 'XF_BRAKE_2'), pads_of(b, 'J_BRAKE_DUMP', ['1'])),
        ('BRAKE_DRAIN', BRAKE_A, 'J_BRAKE_DUMP.2 -> Q_CHOP tab', pads_of(b, 'J_BRAKE_DUMP', ['2']), pads_of(b, 'Q_CHOP', ['3'])),
        ('BRAKE_POS', BRAKE_A, 'D_BRAKE_FREEWHEEL tab -> J_BRAKE_DUMP.1', pads_of(b, 'D_BRAKE_FREEWHEEL', ['2']), pads_of(b, 'J_BRAKE_DUMP', ['1'])),
        ('BRAKE_DRAIN', BRAKE_A, 'J_BRAKE_DUMP.2 -> D_BRAKE_FREEWHEEL anodes', pads_of(b, 'J_BRAKE_DUMP', ['2']), pads_of(b, 'D_BRAKE_FREEWHEEL', ['1', '3'])),
        ('PWR_GND', BRAKE_A, 'Q_CHOP source -> P_OUT_MINUS (brake return)', pads_of(b, 'Q_CHOP', ['2']), pads_of(b, 'P_OUT_MINUS') + pads_of(b, 'P_OUT_MINUS_2')),
        ('VBAT_PROT', 30, 'R_SHUNT pad 1 -> XF_AUX_1 (link feed)', pads_of(b, 'R_SHUNT', ['1']), pads_of(b, 'XF_AUX_1')),
        ('VBAT_AUX', 30, 'XF_AUX_2 -> J_LINK_PWR VBAT_AUX pin', pads_of(b, 'XF_AUX_2'), pads_of(b, 'J_LINK_PWR', ['1'])),
        *precharge_paths(b),
    ]


def precharge_paths(b):
    refs = {fp.GetReference() for fp in b.GetFootprints()}
    if 'R_PCH_CS' in refs:
        sys.path.insert(0, str(E / 'pdn'))
        from soft_power import failed_fet_pulse
        peak, _, _, _, need = failed_fet_pulse(1, 39, 1000)
        return [
            ('PCH_DRAIN', peak, 'Q_PCH tab -> pulse shunt', pads_of(b, 'Q_PCH', ['4', '8']),
             pads_of(b, 'R_PCH_CS', ['2']), need),
            ('VBAT_PROT', peak, 'R_SHUNT pad 1 -> pulse shunt', pads_of(b, 'R_SHUNT', ['1']),
             pads_of(b, 'R_PCH_CS', ['1']), need),
        ]
    resistors = [f'R_PCH_{i}' for i in range(1, 5)]
    return [
        ('PCH_DRAIN', 24.8, 'Q_PCH tab -> R_PCH pin 2', pads_of(b, 'Q_PCH', ['4', '8']),
         sum((pads_of(b, ref, ['2']) for ref in resistors), [])),
        ('VBAT_PROT', 24.8, 'R_SHUNT pad 1 -> R_PCH pin 1', pads_of(b, 'R_SHUNT', ['1']),
         sum((pads_of(b, ref, ['1']) for ref in resistors), [])),
    ]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('board', nargs='?'); ap.add_argument('--json'); ap.add_argument('--fill', action='store_true')
    ap.add_argument('--only'); ap.add_argument('--plot')
    a = ap.parse_args()
    c = Contract(E / 'pdn'); b = pcb.LoadBoard(str(a.board or c.pcb))
    if a.fill: fill(b)
    W, Hh = c.config['size_mm']
    cache = {}; out = []; cuts = []
    vias = {}
    for t in b.GetTracks():
        if t.Type() == pcb.PCB_VIA_T: vias.setdefault(t.GetNetname(), []).append((mm(t.GetPosition().x), mm(t.GetPosition().y), mm(t.GetWidth(pcb.F_Cu)) / 2))
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.GetDrillSize().x and p.GetAttribute() == pcb.PAD_ATTRIB_PTH:
                vias.setdefault(p.GetNetname(), []).append((mm(p.GetPosition().x), mm(p.GetPosition().y), mm(p.GetDrillSize().x) / 2 + 0.1))
    for net, amps, label, t1, t2, *pulse_width in paths(b):
        if a.only and a.only not in (net, label): continue
        if net not in cache: cache[net] = [net_copper(b, net, li) for li in range(6)]
        r = mincut(b, net, cache[net], t1, t2, W, Hh, vias.get(net, []))
        need = pulse_width[0] if pulse_width else ipc_width(amps)
        if r is None:
            print(f'FAIL {net:14s} {amps:5.1f} A {label:45s} terminal has no copper'); continue
        eq, per, pts = r
        row = dict(net=net, current_a=amps, path=label, cut_2oz_equiv_mm_by_layer=per, equivalent_2oz_mm=round(eq, 1),
                   cross_section_mm2=round(eq * 0.07, 2), required_2oz_mm=round(need, 1), ok=bool(eq >= need))
        out.append(row); cuts.append((label, pts))
        print(f"{'PASS' if row['ok'] else 'FAIL'} {net:14s} {amps:5.1f} A {label:45s} eq {eq:6.1f} / {need:5.1f} mm  {eq*0.07:.2f} mm2  " +
              ' '.join(f"{k[:3]}={v}" for k, v in per.items()), flush=True)
    cnt = {k: sum(1 for v in vs if v[2] < 0.5) for k, vs in vias.items()}
    print('vias by net:', {k: v for k, v in sorted(cnt.items(), key=lambda kv: -kv[1])[:12]})
    if a.json: Path(a.json).write_text(json.dumps(dict(paths=out, vias_by_net=cnt), indent=1))
    if a.plot:
        Path(a.plot).write_text(json.dumps(cuts))


if __name__ == '__main__':
    main()
