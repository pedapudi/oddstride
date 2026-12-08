#!/usr/bin/env python3
"""Conducted cooling of the logic board's buck zone: bottom land -> gap pad -> aluminium plate.

The heat sources, sheet and ratings come from buck_thermal.evaluate() and airflow.py (16.6 W at the 91 %
budget efficiency, 55 C air, radiation off as margin). One change: inside the land rectangle the bottom
face loses its convection and instead conducts to a plate at temperature theta_p (above air) through a
series conductance per area:

  g_land = 1 / (1/g_vert + R_mask + R_pad)
  g_vert = k_FR4 / t_dielectric + (via barrel conductance in the land) / A_land  (full board thickness)

Everything is linear (no radiation), so each site obeys theta_i = u_i + v_i * theta_p and the plate takes
P = P0 - w * theta_p. Two solves (theta_p = 0 and 10 K) give u, v, P0, w. The rating of each part sets the
hottest allowed plate, theta_p_max = min_i (limit_i - 55 - self_i - u_i) / v_i, and the plate-to-air
resistance the body must provide is R_pa = theta_p_max / P(theta_p_max). A third solve checks it.

usage (from electronics/): tools/.venv/bin/python layout/logic/land_thermal.py
"""
import json, math, re, sys
from pathlib import Path
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import spsolve
sys.path.insert(0, str(Path(__file__).resolve().parent))
import airflow as af                      # sets paths, cwd, ratings
import buck_thermal as bt, thermal_sheet as ts
from shapely.geometry import box
from shapely.ops import unary_union
from finish_layout import pad_shape, F
import pcbnew

LAND = (11.5, 66.0, 53.0, 104.5)          # mm, board coordinates; clear of all through-hole tails (>= 1 mm)
K_FR4_Z = 0.35                            # W/mK through-plane
PLATING = 0.018e-3                        # m, minimum barrel plating used by the copper checks
R_MASK = 25e-6 / 0.25                     # m2K/W, 25 um LPI mask
PAD_T, PAD_K, PAD_CONTACT = 1.0e-3, 3.0, 0.2e-4   # soft 1.0 mm, 3 W/mK pad (absorbs board bow); 0.2 K cm2/W two interfaces
H_AIR = {2.0: 15.0, 3.0: 20.7}            # m/s -> W/m2K, tripped flat plate, L = 0.110 m (airflow.md)
ADD_VIA = dict(drill=0.30, pad=0.60, pitch=1.6)    # stitching via field, where all layers allow it
STATE = dict(h=15.0, g=0.0, theta_p=0.0)


def via_conductance(board, rect, extra=()):
    g = 0.0
    for t in board.b.GetTracks():
        if t.GetClass() != 'PCB_VIA':
            continue
        x, y = pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y)
        if rect[0] <= x <= rect[2] and rect[1] <= y <= rect[3]:
            d = pcbnew.ToMM(t.GetDrill()) * 1e-3
            g += 385 * math.pi * (d + PLATING) * PLATING / (board.st['thickness_mm'] * 1e-3)
    for d in extra:
        g += 385 * math.pi * (d * 1e-3 + PLATING) * PLATING / (board.st['thickness_mm'] * 1e-3)
    return g


def g_land(board, extra=()):
    area = (LAND[2] - LAND[0]) * (LAND[3] - LAND[1]) * 1e-6
    g_vert = K_FR4_Z / (sum(board.st['gap_mm']) * 1e-3) + via_conductance(board, LAND, extra) / area
    return 1 / (1 / g_vert + R_MASK + PAD_T / PAD_K + PAD_CONTACT), g_vert, area


def solve_land(board, sources, emissivity, convection, *, copper_w=None):
    """Solve with a conducting land and optional copper loss in watts per 0.5 mm cell."""
    assert emissivity == 0
    h = .5
    domain = board.raster([board.outline], [], h=h, holes=False)
    inside = domain > .01
    sheet = np.full(domain.shape, .3 * (board.st['thickness_mm'] - sum(board.st['t_mm'])) * .001)
    for layer, thickness in enumerate(board.st['t_mm']):
        fill = board.raster(board.net_geoms(layer, None, ('zone',)), board.net_geoms(layer, None, ('pad', 'track', 'via')), h=h)
        sheet += ts.K_CU * thickness * .001 * fill
    heat = np.zeros_like(sheet)
    if copper_w is not None:
        heat += copper_w
    for src in sources:
        if 'ref' in src:
            fp = board.b.FindFootprintByReference(src['ref'])
            geom = unary_union([pad_shape(p, F) for p in fp.Pads()])
        else:
            geom = box(*src['rect_mm'])
        area = board.raster([], [geom], h=h, holes=False) * inside
        heat += src['w'] * area / area.sum()
    land = (board.raster([], [box(*LAND)], h=h, holes=False) * inside)[inside]
    idx = np.full(inside.shape, -1, dtype=int); idx[inside] = np.arange(inside.sum())
    row = []; col = []; values = []
    for left, right in [((slice(None), slice(None, -1)), (slice(None), slice(1, None))),
                        ((slice(None, -1), slice(None)), (slice(1, None), slice(None)))]:
        edge = inside[left] & inside[right]
        a = sheet[left][edge]; b = sheet[right][edge]
        row.extend([idx[left][edge], idx[right][edge]]); col.extend([idx[right][edge], idx[left][edge]])
        c = -2 * a * b / (a + b); values.extend([c, c])
    n = inside.sum()
    lateral = sparse.coo_matrix((np.concatenate(values), (np.concatenate(row), np.concatenate(col))), shape=(n, n)).tocsc()
    lateral += sparse.diags(-np.asarray(lateral.sum(axis=1)).ravel())
    cell = (h * .001) ** 2 * domain[inside]
    conv = cell * convection * (2 - land)               # bottom face under the pad does not see air
    to_plate = cell * land * STATE['g']
    q = heat[inside] + to_plate * STATE['theta_p']
    theta = spsolve((lateral + sparse.diags(conv + to_plate)).tocsc(), q)
    STATE['plate_W'] = float(to_plate @ (theta - STATE['theta_p']))
    STATE['air_W'] = float(conv @ theta)
    if abs(STATE['plate_W'] + STATE['air_W'] - heat.sum()) > 1e-6:
        raise ArithmeticError('heat balance')
    out = np.full(inside.shape, np.nan); out[inside] = theta
    return dict(total_heat_w=float(heat.sum()), surface_heat_w=STATE['air_W'], iterations=1), out


def fin_sink(v_air, base=(41.5e-3, 38.5e-3), fin_h=12.5e-3, t=1.0e-3, gap=3.0e-3, k_al=167.0):
    """Plate-fin 6061 sink, fins along the flow (base[0]), air at 55 C, channel velocity = approach velocity.
    Parallel-plate channel, simultaneously developing laminar flow:
      Nu_Dh = 7.54 + 0.03 x* / (1 + 0.016 x*^(2/3)),  x* = (Dh/L) Re Pr   (Stephan, as in Incropera 8.4)
    Straight-fin efficiency tanh(mH)/(mH). Air heating: half the outlet rise, 1/(2 rho c Q)."""
    k, nu, pr, rho, cp = 0.0287, 1.9e-5, 0.70, 1.07, 1007
    L, W = base
    n = int((W + gap) // (t + gap))
    dh = 2 * gap * fin_h / (gap + fin_h)
    re = v_air * dh / nu
    xs = dh / L * re * pr
    nu_dh = 7.54 + 0.03 * xs / (1 + 0.016 * xs ** (2 / 3))
    h = nu_dh * k / dh
    m = math.sqrt(2 * h / (k_al * t)); eta = math.tanh(m * fin_h) / (m * fin_h)
    area = eta * n * 2 * L * fin_h + (n - 1) * gap * L
    flow = v_air * (n - 1) * gap * fin_h
    r = 1 / (h * area) + 1 / (2 * rho * cp * flow)
    return dict(fins=n, h_channel=round(h, 1), fin_efficiency=round(eta, 3), flow_L_s=round(flow * 1e3, 2), R_K_W=round(r, 2))


def masks(board):
    out = {}
    for f in board.b.GetFootprints():
        pads = list(f.Pads())
        if not pads:
            continue
        geom = unary_union([g for g in (pad_shape(p, F) for p in pads) if not g.is_empty] or [pad_shape(pads[0], pads[0].GetLayer())])
        m = board.raster([], [geom], h=.5, holes=False) > 0
        if m.any():
            out[f.GetReference()] = m
    return out


def run(h, g, theta_p):
    STATE.update(h=h, g=g, theta_p=theta_p)
    bt.solve_sheet = solve_land
    cap = {}
    def wrap(*a, **k):
        cap['r'] = solve_land(*a, **k); return cap['r']
    bt.solve_sheet = wrap
    r = bt.evaluate(af.BOARD, af.POWER, efficiency=.91, radiation=False, convection=h)
    return r, cap['r'][1], STATE['plate_W']


def limits(parts):
    from power_check import LDO_LOAD
    rows = {}
    for ref, mpn in parts.items():
        lim = None
        for pat, w, psi, tj, s in af.JUNCTION:
            if re.search(pat, ref):
                w = LDO_LOAD * (5.223 - 3.3) if w is None else w
                lim = (tj, psi * w, s)
        if lim is None:
            for pat, l, kind, s in af.RATINGS:
                if re.search(pat, mpn):
                    lim = (l, 0.0, s); break
        if lim:
            rows[ref] = lim
    return rows


def site_temps(T, M):
    return {ref: float(np.nanmax(T[m[:T.shape[0], :T.shape[1]]])) for ref, m in M.items()}


def design(h, g, M, lim):
    (rA, TA, PA), (rB, TB, PB) = run(h, g, 0.0), run(h, g, 10.0)
    sA, sB = site_temps(TA, M), site_temps(TB, M)
    for k in (0, 1):
        sA[f'U_BUCK_5V_BANK{k+1}'] = rA['banks'][k]['board_rise_K']; sB[f'U_BUCK_5V_BANK{k+1}'] = rB['banks'][k]['board_rise_K']
    best = []
    for ref, (l, add, src) in lim.items():
        if ref not in sA:
            continue
        v = (sB[ref] - sA[ref]) / 10
        best.append(((l - af.AIR - add - sA[ref]) / v, ref, l, round(sA[ref] + af.AIR + add, 1)))
    best.sort()
    tp = best[0][0]
    w = (PA - PB) / 10
    P = PA - w * tp
    sink = fin_sink({15.0: 2.0, 20.7: 3.0}[h])
    tp_sink = sink['R_K_W'] * PA / (1 + sink['R_K_W'] * w)          # plate on the fin sink: theta = R * P(theta)
    rC, TC, PC = run(h, g, tp_sink)
    sC = site_temps(TC, M)
    for k in (0, 1):
        sC[f'U_BUCK_5V_BANK{k+1}'] = rC['banks'][k]['board_rise_K']
    check = sorted(((lim[r][0] - af.AIR - lim[r][1] - sC[r], r) for r in lim if r in sC))[:5]
    sink.update(plate_C=round(af.AIR + tp_sink, 1), plate_W=round(PC, 2),
                tightest=[dict(ref=r, margin_K=round(m, 1)) for m, r in check],
                J_LIPO_C=round(af.AIR + sC['J_LIPO_UPS_BACKUP'], 1),
                J_EXP_B_4_C=round(af.AIR + sC['J_EXP_B_4'], 1))
    return dict(fin_sink=sink, h=h, g_land=round(g, 1), plate_W_at_air=round(PA, 2), theta_p_max_K=round(tp, 2), plate_W=round(P, 2),
                R_plate_to_air_K_W=round(tp / P, 3) if tp > 0 else None,
                binding=[dict(ref=r, limit=l, at_plate_equal_air_C=t, theta_p_allowed=round(x, 2)) for x, r, l, t in best[:6]])


def main():
    import csv
    b = bt.geometry(af.BOARD)
    parts = {r['ref']: (r.get('mpn') or '') + ' ' + (r.get('value') or '') for r in csv.DictReader(open(af.E / 'logic/parts.csv'))}
    lim = limits(parts)
    lim['U_BUCK_5V_BANK1'] = (125, 8.6 * 2.43, 'TPS56C215 psi_JB'); lim['U_BUCK_5V_BANK2'] = (125, 8.6 * 2.81, 'TPS56C215 psi_JB')
    M = masks(b)
    g0, gv0, area = g_land(b)
    out = dict(land_mm=LAND, land_area_mm2=round(area * 1e6), g_vert_existing=round(gv0), g_land_existing=round(g0),
               pad=f'{PAD_T*1e3:.1f} mm, {PAD_K} W/mK, {PAD_CONTACT*1e4} K cm2/W contact', cases=[])
    n_add = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    gA, gvA, _ = g_land(b, [ADD_VIA['drill']] * n_add)
    out.update(added_vias=n_add, g_vert_with_added=round(gvA), g_land_with_added=round(gA))
    for v, h in H_AIR.items():
        for label, g in (('existing vias', g0), (f'+{n_add} vias', gA)):
            if label.startswith('+0'):
                continue
            d = design(h, g, M, lim); d.update(air_m_s=v, land=label)
            out['cases'].append(d)
            print(json.dumps(d))
    Path('land-thermal.json').write_text(json.dumps(out, indent=1) + '\n')


if __name__ == '__main__':
    main()
