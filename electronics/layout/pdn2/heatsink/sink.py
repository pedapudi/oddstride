#!/usr/bin/env python3
"""PDN2 machined straight-fin heatsink with its own 60 x 25 mm fan: sizing from the physics, then a check.

usage (from electronics/):  tools/.venv/bin/python layout/pdn2/heatsink/sink.py   -> heatsink/sink.json

Geometry (mm, PDN2 board frame: x along the 100 mm length, y down from the top edge, the heatsink behind the board).
The fan blows along the fins (board x), from the board's x = 100 end (chassis rear) toward x = 0 (chassis front).

What sets each dimension
- Depth budget: board back to fin tips 19.0 (chassis E: fin face y -66, 1.6 inside the belly flank, PCB back -47).
  Gap pad 0.914 compressed (TGP 10000ULM, 1.016 at 10 %); the raised contact faces stand RAISE above the general
  face, which sits RECESS behind the board back (clears the soldermask, fiducials and solder on vias; THT tails get
  their own pockets). Base thickness and fin height share what is left.
- Fin gap: Bejan's optimum spacing for a fan-driven channel array, s = 2.7 L Be^-1/4, Be = dp L^2/(mu alpha), at the
  pressure the fan actually delivers; then rounded up to what one straight end mill can cut to the fin depth within
  JLCCNC's depth <= 5 x tool diameter. The conductance is flat near the optimum, so the tool rule costs little.
- Fin thickness: the thinnest fin that machines without chatter: height / thickness <= 10 for free-standing 6061
  walls (common practice; JLCCNC's own minimum wall is 0.8 recommended, 0.5 absolute). Efficiency is checked, not set.
- Base thickness: the value that minimises the sink resistance when base and fins share the depth (spreading from
  the contact windows against fin height), evaluated on the same model.
Thermal model: laminar developing flow in each channel (Muzychka-Yovanovich apparent friction; Stephan/Hausen
developing Nusselt), straight-fin efficiency, a 2-D finite-difference base with the air warming channel by channel
along the flow, bypass over the fin tips (1.6 mm gap to the flank), entrance and exit losses, and the fan's maker curve.
The sink resistance is defined as the plate model needs it: heat-weighted mean contact-face temperature minus the
fan inlet air, divided by the heat through the contacts.
"""
import json, math, sys
from pathlib import Path

import numpy as np
from scipy import sparse
from scipy.sparse.linalg import spsolve

HERE = Path(__file__).resolve().parent
# Air at 40 C
RHO, MU, K_AIR, PR, CP = 1.127, 1.91e-5, 0.0272, 0.71, 1007.0
NU_AIR, ALPHA = MU / RHO, K_AIR / (RHO * CP)
K_AL = 167.0                     # 6061-T6, W/mK
MMH2O, M3H = 9.80665, 1 / 3600

# Noctua NF-A6x25 PWM, 3000 rpm: maker curve points (m3/h, mmH2O), Noctua "NF-A6x25 PWM Specification" (28.08.2015)
# section 3.2, as used in tinfox/solidcraft/scratch/cooling/cooling.py. The sheet's 17.1-29.2 m3/h headline figures
# are free-air numbers that disagree with this curve; the curve is the conservative reading.
FAN_CURVE = [(20.10, 0.00), (15.90, 0.12), (11.20, 0.81), (6.30, 1.48), (0.00, 1.96)]
FAN_W = 0.96                     # 0.08 A at 12 V (maker)

# Board and envelope
L_SINK = 100.0                   # along the flow = board length
W_SINK = 64.0                    # across the flow = board height
DEPTH = 19.0                     # board back to fin tips (chassis E e_pdn2_d - 20.5 - 1.6)
PAD = 0.914                      # compressed gap pad
RECESS = 1.5                     # general face behind the board back
RAISE = RECESS - PAD             # contact faces proud of the general face
TIP_GAP = 1.6                    # fin tips to the belly flank (bypass)
# Fan adapter: the fan face (60 x 60) stands PLENUM ahead of the fin inlet and overlaps the fin strip only on its
# outboard side, so most of its air turns sideways in the plenum to reach the fins. Loss: one 90-degree turn and an
# abrupt expansion-contraction, K = 1.5 (Idelchik order of magnitude, +-50 %), on the velocity in the lateral passage
# PLENUM x 60 mm, charged on the whole flow (conservative: the air in front of the fins goes straight in).
PLENUM = 7.5                     # chassis E: heatsink rear end x -54.5, fan face x -62 (rear breakout behind the fan)
HS_TOP = 0.325                   # the built heatsink rises 0.325 above the board's top edge to the deck ear
K_PLENUM = 1.5
TOOL_LD = 5.0                    # JLCCNC: cavity depth <= 5 x tool diameter (D = H/5)
FIN_HT = 10.0                    # fin height / thickness for chatter-free machining (practice)

# Contact windows: replace_150w.CONTACTS (on the board), board coordinates (x0, y0, x1, y1). WINDOW_FWD2 is a window
# under the second disconnect MOSFET Q_OVP_FWD_2 (drain land 78.55..83.25 x 31.62..36.62, 16 BUCK_RAW vias in pad,
# no backside copper or window on the board of 2026-12-07, sha256 8fdf59ff...); thermal.py shows it is not needed.
BOARD_CONTACTS = ((10.5, 40.95, 32.6, 57.45), (19.2, 32.95, 32.6, 40.95), (32.3, 41.6, 38.6, 57.4), (59.8, 56.0, 69.0, 63.6))
WINDOW_FWD2 = (77.8, 31.0, 84.0, 37.4)
CONTACTS = BOARD_CONTACTS


def fan_p(Q):
    pts = [(a * M3H, b * MMH2O) for a, b in FAN_CURVE]
    if Q >= pts[0][0]:
        return 0.0
    for (q1, p1), (q2, p2) in zip(pts, pts[1:]):
        if q2 <= Q <= q1:
            return p1 + (p2 - p1) * (q1 - Q) / (q1 - q2)
    return pts[-1][1]


def fRe_rect(a):
    """Fully developed Fanning f Re for a rectangular duct of aspect a <= 1 (Shah & London)."""
    return 24 * (1 - 1.3553 * a + 1.9467 * a**2 - 1.7012 * a**3 + 0.9564 * a**4 - 0.2537 * a**5)


def channel(g, H, L, v):
    """Pressure drop of one channel (friction only, Pa) and its mean h (W/m2K) at mean velocity v (m/s)."""
    dh = 2 * g * H / (g + H)
    re = max(v * dh / NU_AIR, 1e-9)
    xp = L / (dh * re)
    fapp_re = math.hypot(3.44 / math.sqrt(xp), fRe_rect(min(g, H) / max(g, H)))   # Muzychka & Yovanovich
    dp = 4 * (fapp_re / re) * (L / dh) * 0.5 * RHO * v * v
    gz = dh * re * PR / L
    nu = 7.54 + 0.03 * gz / (1 + 0.016 * gz ** (2 / 3))                          # developing, both walls heated
    return dp, nu * K_AIR / dh


class Sink:
    """One straight-fin array: fins along the flow, edge fins at both sides.
    rails=(top, bottom): the built part has solid rails at both edges (deck and adapter taps) and `interior` fins
    between them; the rails' rows carry heat in the base but are given no convection (conservative)."""
    def __init__(self, g, t, tb, rails=None, interior=None):
        self.g, self.t, self.tb = g, t, tb
        self.H = DEPTH - RECESS - tb                         # fin height
        self.height = W_SINK + (HS_TOP if rails else 0.0)    # base height (rows of the FD model)
        if rails:
            field = self.height - rails[0] - rails[1]
            self.field = (rails[0], self.height - rails[1])
            self.n = interior + 2                            # the rails act as the edge walls
            self.gap = (field - interior * t) / (interior + 1)
            self.pitch = self.gap + t
        else:
            self.field = (0.0, W_SINK)
            self.n = int((W_SINK + g + 1e-9) // (t + g))     # fins
            self.pitch = (W_SINK - self.n * t) / (self.n - 1) + t if self.n > 1 else W_SINK
            self.gap = self.pitch - t                        # actual gap after spreading the fins over the width
        self.A_ch = (self.n - 1) * self.gap * self.H * 1e-6
        self.sigma = self.gap / self.pitch

    def dp(self, Q):
        """Fin array pressure drop at flow Q through the channels (m3/s): friction + contraction + expansion."""
        v = Q / self.A_ch
        f, _ = channel(self.gap * 1e-3, self.H * 1e-3, L_SINK * 1e-3, v)
        kc, ke = 0.5 * (1 - self.sigma), (1 - self.sigma) ** 2
        return f + (kc + ke) * 0.5 * RHO * v * v

    def h(self, Q):
        return channel(self.gap * 1e-3, self.H * 1e-3, L_SINK * 1e-3, Q / self.A_ch)[1]


def bypass_dp(Qb, width=W_SINK):
    """Fin tips to flank: a 1.6 mm parallel-plate gap over the array width, same length, entrance and exit."""
    A = width * TIP_GAP * 1e-6
    v = Qb / A
    return 12 * MU * L_SINK * 1e-3 * v / (TIP_GAP * 1e-3) ** 2 + 1.5 * 0.5 * RHO * v * v


def solve_q(f, target):
    lo, hi = 0.0, 0.05
    for _ in range(80):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if f(m) < target else (lo, m)
    return (lo + hi) / 2


def operating_point(s, duct_k=K_PLENUM, duct_area=PLENUM * 60e-6):
    """Fan flow through a closed duct (fan -> adapter -> fins and tip bypass in parallel -> exit to the bay).
    duct_k: loss coefficient of the adapter on the fan-face velocity (duct_area m2)."""
    width = s.field[1] - s.field[0]

    def split(dp):
        return solve_q(s.dp, dp), solve_q(lambda q: bypass_dp(q, width), dp)

    lo, hi = 0.0, fan_p(0.0)
    for _ in range(80):              # pressure at the array inlet that balances the fan curve
        m = (lo + hi) / 2
        qf, qb = split(m)
        Q = qf + qb
        need = m + (duct_k * 0.5 * RHO * (Q / duct_area) ** 2 if duct_area else 0.0)
        lo, hi = (m, hi) if fan_p(Q) > need else (lo, m)
    qf, qb = split(lo)
    return dict(Q=qf + qb, Q_fins=qf, Q_bypass=qb, dp_array=lo, p_fan=fan_p(qf + qb))


def bejan_gap(dp, L):
    be = dp * L * L / (MU * ALPHA)
    return 2.7 * L * be ** -0.25


def base_fd(s, Qf, h, heat, cell=1.0):
    """2-D base: in-plane conduction k tb, heat in at the contact cells (W per cell map), out through the fins and
    the channel floors to air that warms channel by channel along the flow (flow toward board x = 0).
    Returns (temperature rise map over inlet air, mask of contact cells)."""
    nx, ny = int(L_SINK / cell), int(round(s.height / cell))
    m = 2 * h / (K_AL * s.t * 1e-3)
    mH = math.sqrt(m) * (s.H + s.t / 2) * 1e-3
    eta = math.tanh(mH) / mH
    # conductance per unit base area to the local channel air (fins + floor)
    hp = h * (eta * 2 * s.H / s.pitch + s.gap / s.pitch)
    ga = hp * (cell * 1e-3) ** 2                            # W/K per cell
    gx = K_AL * (s.tb * 1e-3)                               # in-plane sheet conductance (W/K per square)
    rows_field = [(j + .5) * cell >= s.field[0] and (j + .5) * cell <= s.field[1] for j in range(ny)]
    mcp = RHO * CP * Qf / sum(rows_field)                    # each air row (cell-wide strip of channels)
    N = nx * ny
    idx = lambda i, j: j * nx + i                           # i along x (board), j along y
    rows, cols, vals = [], [], []
    def add(r, c_, v):
        rows.append(r); cols.append(c_); vals.append(v)
    b = np.zeros(2 * N)
    for j in range(ny):
        for i in range(nx):
            p = idx(i, j)
            for di, dj in ((1, 0), (0, 1)):
                ii, jj = i + di, j + dj
                if ii < nx and jj < ny:
                    q = idx(ii, jj)
                    add(p, p, gx); add(q, q, gx); add(p, q, -gx); add(q, p, -gx)
            # base cell <-> its air cell (rail rows: no air)
            a = N + p
            g_ = ga if rows_field[j] else 0.0
            add(p, p, g_); add(p, a, -g_)
            # air: upwind from x + 1 (inlet at board x = 100) ... energy: mcp (Ta - Ta_up) = ga (Tb - Ta)
            add(a, a, mcp + g_ if rows_field[j] else 1.0); add(a, p, -g_)
            if i + 1 < nx and rows_field[j]:
                add(a, idx(i + 1, j) + N, -mcp)
            b[p] = heat[j, i]
    A = sparse.csr_matrix((vals, (rows, cols)), shape=(2 * N, 2 * N))
    T = spsolve(A.tocsc(), b)
    return T[:N].reshape(ny, nx), eta, hp


def contact_map(cell=1.0, weights=None, height=W_SINK, top=0.0):
    """Heat map (W per cell) uniform over each contact rectangle; weights: watts per rectangle (default by area).
    Rows run from the heatsink's top face, `top` above the board's top edge."""
    nx, ny = int(L_SINK / cell), int(round(height / cell))
    xs, ys = (np.arange(nx) + .5) * cell, (np.arange(ny) + .5) * cell - top
    X, Y = np.meshgrid(xs, ys)
    masks = [(X >= x0) & (X < x1) & (Y >= y0) & (Y < y1) for x0, y0, x1, y1 in CONTACTS]
    # overlapping rectangles share cells: give each cell to the first rectangle that holds it
    taken = np.zeros_like(X, bool); own = []
    for mk in masks:
        own.append(mk & ~taken); taken |= mk
    areas = [o.sum() for o in own]
    w = weights or [a / sum(areas) for a in areas]
    heat = np.zeros_like(X)
    for o, wi in zip(own, w):
        heat[o] += wi / o.sum()
    return heat, taken


def resistance(s, op, weights=None):
    """Sink resistance (K/W): heat-weighted contact-face rise over inlet air per watt, with 1 W in."""
    heat, mask = contact_map(weights=weights, height=s.height, top=s.height - W_SINK)
    h = s.h(op['Q_fins'])
    T, eta, hp = base_fd(s, op['Q_fins'], h, heat)
    # through the raised face and base under the contacts (1-D), on the contact area
    area = mask.sum() * 1e-6
    r1d = (s.tb + RAISE) * 1e-3 / (K_AL * area)
    r = float((T * heat).sum() / heat.sum()) + r1d
    return dict(R_sink=r, R_1d_base=r1d, h=h, eta=eta, h_per_base_area=hp, T_map=T,
                v_fins=op['Q_fins'] / s.A_ch, air_rise_per_W=1 / (RHO * CP * op['Q_fins']),
                peak_rise_per_W=float(T.max()) + r1d)


def design():
    out = {}
    # 1. pressure the fan gives a fin array of about this depth: a first pass at a 3 mm gap, 1.5 fins, 5 base
    s0 = Sink(3.0, 1.5, 5.0)
    op0 = operating_point(s0)
    g_bejan = bejan_gap(op0['dp_array'], L_SINK * 1e-3) * 1e3
    out['first_pass'] = dict(dp_array_Pa=op0['dp_array'], Q_L_s=op0['Q'] * 1e3, bejan_gap_mm=g_bejan)
    # 2. base thickness: minimise R over tb with the tool-limited gap and the thinnest machinable fin
    rows = []
    for tb in np.arange(2.0, 9.01, 0.5):
        H = DEPTH - RECESS - tb
        tool = max(g_bejan, H / TOOL_LD)                    # gap >= tool diameter >= fin depth / 5
        g = math.ceil(tool * 2) / 2                          # half-millimetre tool sizes
        t = max(0.8, math.ceil(H / FIN_HT * 2) / 2)
        s = Sink(g, t, tb)
        op = operating_point(s)
        r = resistance(s, op)
        rows.append(dict(tb=float(tb), H=H, gap_tool=g, t=t, n=s.n, gap=s.gap, Q_fins_L_s=op['Q_fins'] * 1e3,
                         Q_bypass_L_s=op['Q_bypass'] * 1e3, dp_Pa=op['dp_array'], R_sink=r['R_sink']))
    out['base_scan'] = rows
    best = min(rows, key=lambda r: r['R_sink'])
    out['scan_minimum'] = best
    return out, best


CHOSEN = (3.0, 1.5, 4.0)          # tool (gap) mm, fin thickness mm, base mm
BUILT = dict(rails=(6.0, 5.0), interior=10)   # the part as built: tinfox/solidcraft/parts/superseded/pdn2_heatsink.json


def report(g, t, tb, label, weights=None, **built):
    s = Sink(g, t, tb, **built)
    op = operating_point(s)
    r = resistance(s, op, weights)
    # flow sensitivity: the fan 20 % weaker in flow (dust, a softer curve, ducting we did not model)
    # (operating_point and resistance read the module's fan_p)
    global fan_p
    fp = fan_p
    fan_p = lambda Q: fp(Q / 0.8)
    op_w = operating_point(s)
    fan_p = fp
    r_w = resistance(s, op_w, weights)
    return dict(label=label, gap_tool_mm=g, fin_thickness_mm=t, base_mm=tb, fin_height_mm=s.H, fins=s.n,
                gap_mm=round(s.gap, 3), pitch_mm=round(s.pitch, 3), channel_area_mm2=s.A_ch * 1e6,
                fan_flow_L_s=op['Q'] * 1e3, fin_flow_L_s=op['Q_fins'] * 1e3, bypass_L_s=op['Q_bypass'] * 1e3,
                array_dp_Pa=op['dp_array'], fin_velocity_m_s=r['v_fins'], h_W_m2K=r['h'], fin_efficiency=r['eta'],
                air_rise_K_per_W=r['air_rise_per_W'], R_1d_base_K_W=r['R_1d_base'], R_sink_K_W=r['R_sink'],
                peak_base_rise_K_per_W=r['peak_rise_per_W'], fan_20pct_weak=dict(fin_flow_L_s=op_w['Q_fins'] * 1e3,
                R_sink_K_W=r_w['R_sink']), tool_L_over_D=s.H / g)


if __name__ == '__main__':
    out, best = design()
    weights = None
    if len(sys.argv) > 1:
        weights = json.loads(sys.argv[1])
    # Chosen: the scan is flat (within about 4 % from base 3 to 6 mm) because the air's own heat capacity is the
    # largest term. Take the Ø3 mm cutter (stocked in 15 mm reach everywhere) at L/D 4.5 rather than the scan's
    # Ø2.5 at L/D 5.0, which sits on JLCCNC's limit: base 4.0, fins 13.5 tall, 1.5 thick (H/t 9).
    chosen = report(*CHOSEN, 'chosen', weights)
    out['chosen'] = chosen
    built = report(*CHOSEN, 'built: rails 6 and 5 mm, 10 interior fins', weights, **BUILT)
    out['built'] = built
    # The open arrangement of the earlier booster (fan face over fins and parts side, no adapter wall) for comparison
    out['notes'] = ('R_sink: heat-weighted contact-face rise over fan inlet air; the plate model uses it in place of '
                    'the 1.9 K/W budget.')
    (HERE / 'sink.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps(out['first_pass'], indent=1))
    for r in out['base_scan']:
        print({k: round(v, 3) if isinstance(v, float) else v for k, v in r.items()})
    print(json.dumps(chosen, indent=1))
    print(json.dumps(built, indent=1))
