#!/usr/bin/env python3
"""Tinfox electronics-bay cooling from first principles (v4 body, chassis D boards). Light Python, no CAD.

Frame: chassis X forward, Y left, Z up (mm). Board and frame boxes below are the v4 assembly bounding boxes
(body_form/fixed/*.stl and out_C_*.stl, read 2026-12-06); small SMD parts are not in that CAD and get a
stated allowance.

Method
 1. Heat and flow. 56 W in a stream ordered by how directly each board's limit depends on air temperature.
 2. Velocity by confinement. Each cooled surface sits in a channel sized from its own required velocity.
 3. Impedance. Laminar parallel-plate friction 12 mu L v / g^2, sudden contraction/expansion K, obstacle drag
    Cd A_front / A_free, sink bypass split by equal pressure, screens (Idelchik), grilles 1/2 rho (v/Cd)^2.
    The system curve meets the maker's (Noctua) static-pressure curve, piecewise linear through its 5 points.
 4. Vents. Inlet (grille + mesh) and exhaust each take <= 7.5 % of the fan pressure (<= 15 % together).
 5. Board checks with the boards' own models: logic (land_thermal via logic_need.json), pdn (60 A peak =
    air + 10.52 K + 15.6 W x R_sink, 85 C), pdn2 (MOSFET = air + 75.46 K + 17.7 W x (R_plate - 1.9), 125 C).
Writes cooling.json. duct_schematic.py draws the figure.
"""
import json, math
from pathlib import Path

HERE = Path(__file__).resolve().parent

# ------------------------------------------------------------------ air and heat (envelope: D92)
RHO, CP, MU = 1.127, 1007.0, 1.91e-5          # air at 40 C
RC = RHO * CP
T_IN = 35.0                                    # outside air (D92)
P_LOGIC, P_PDN, P_PDN2 = 16.6, 20.8, 19.0      # W (airflow.md)
P_PDN_SINK = 15.6                              # pdn heat through its half-brick sink (60 A, D79)
P_PDN_BOARD = P_PDN - P_PDN_SINK               # pdn copper heat taken by its top face in the logic layer
q = lambda dp: 0.5 * RHO * dp                  # helper: dynamic pressure of v^2


def lam(L, g):
    """Fully developed laminar parallel-plate friction: dp = (12 mu L / g^2) v."""
    return 12 * MU * L / g ** 2


# ------------------------------------------------------------------ elements: dp(Q), Q in m3/s
class Branch:
    """A channel of free area A (m2): dp = a v + K 1/2 rho v^2, v = Q/A."""
    def __init__(self, name, A, a=0.0, K=0.0):
        self.name, self.A, self.a, self.K = name, A, a, K

    def dp(self, Q):
        v = Q / self.A
        return self.a * v + self.K * 0.5 * RHO * v * v

    def Q_at(self, dp):
        a, b = self.K * 0.5 * RHO, self.a          # b v + a v^2 = dp
        v = dp / b if a == 0 else (-b + math.sqrt(b * b + 4 * a * dp)) / (2 * a)
        return v * self.A


def split(branches, Q):
    """Parallel branches carrying Q in total: common dp by bisection."""
    lo, hi = 0.0, 1e4
    for _ in range(100):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if sum(b.Q_at(m) for b in branches) < Q else (lo, m)
    dp = (lo + hi) / 2
    return dp, {b.name: b.Q_at(dp) for b in branches}


def contraction(sigma):  # sudden contraction and expansion loss coefficients on the small-area velocity
    return 0.5 * (1 - sigma), (1 - sigma) ** 2


# ------------------------------------------------------------------ geometry (v4 assembly boxes)
# Logic board X -53..57, Y -56..56, Z 23.5..25.1. Core (pdn) X -75.5..54.5, Y -58..58, Z 1.0..2.6.
# pdn2 X 6.6..8.2, Y -71..71, Z 32.2..108.2, parts on +X. Rack webs close the core-logic layer at X -70.4 and 60.4
# (Z -3..23.4); the logic guides close it to Z 23.5. So that layer can only pass air along Y: every stage is transverse.
LOGIC_TOP_PARTS = [  # (name, x0, x1, z_top, y_len) on the logic top; Z from 25.1
    ('USBC_DATA_2', -51.9, -44.9, 29.1, 9.0), ('J_LIPO', -32.2, -27.9, 30.1, 6.0), ('F_ORIN', -36.6, -17.4, 44.1, 5.3),
    ('J_EXP_A_4', -48.0, -42.0, 30.1, 4.3), ('J_EXP_B_1', -7.6, -1.6, 30.1, 4.3), ('J_EXP_B_3', 29.2, 33.5, 30.1, 6.0),
    ('J_EXP_B_2', 7.6, 11.9, 30.1, 6.0), ('XT60_UMB', -52.4, -36.4, 38.1, 15.0), ('CAN_2', 51.1, 55.4, 30.1, 6.0),
    ('J_EXP_SUP', 0.4, 4.8, 30.1, 6.0), ('CAN_1', 51.1, 55.4, 30.1, 6.0), ('J_EXP_A_1', -7.0, -1.0, 30.1, 4.3),
    ('XT60_ORIN', -27.6, -11.6, 38.1, 15.0), ('CAN_3', 49.8, 54.0, 30.1, 6.0), ('USBC_DATA_1', -51.9, -44.9, 29.1, 9.0),
    ('J_EXP_B_4', -10.5, -4.5, 30.1, 4.2), ('OLED', 7.0, 13.0, 30.1, 4.3), ('J_EXP_A_3', 14.6, 20.6, 30.1, 4.2),
    ('QWIIC', 24.5, 30.5, 30.1, 4.4), ('J_EXP_A_2', 7.8, 12.1, 30.1, 6.0), ('USBC_UP', -51.9, -44.9, 29.1, 9.0),
    ('CAN_4', 51.5, 55.8, 30.1, 6.0)]
CORE_TOP_PARTS = [  # (name, x0, x1, z_top, y_len) on the core top; Z from 2.6
    ('P_BAT_PLUS', -70.4, -61.0, 16.6, 11.0), ('P_OUT_MINUS', 37.5, 48.5, 16.6, 11.0), ('F_BRAKE', -29.1, -23.9, 21.6, 19.1),
    ('J_BAT_MID', -65.5, -59.5, 13.1, 7.2), ('P_OUT_PLUS', 37.5, 48.5, 16.6, 11.0), ('P_OUT_MINUS_2', 37.5, 48.5, 16.6, 11.0),
    ('F_AUX', 19.3, 24.6, 21.6, 19.2), ('J_ESTOP', -56.5, -50.5, 13.1, 7.2), ('P_BAT_MINUS', -70.4, -61.0, 16.6, 11.0),
    ('J_MASTER_PWR', -14.0, -8.0, 13.1, 7.2), ('J_BRAKE_DUMP', -70.4, -64.0, 13.1, 11.0), ('J_LINK', 40.9, 53.7, 13.6, 34.8)]
PDN2_PARTS = [  # (name, x_depth from the board face 8.2, z_height, y_len) on the pdn2 component face
    ('C_RAW_2', 16, 10, 10.1), ('NOCTUA_FAN_1', 8.5, 3, 10.2), ('C_RAW_1', 16, 10, 10), ('USBC_PD_2', 4, 9, 7),
    ('C_RAW_3', 16, 10, 10), ('TELEM_QWIIC', 5, 4.3, 6), ('C_12V_C', 25, 8.1, 8.2), ('USBC_PD_1', 4, 9, 7),
    ('C_RAW_4', 16, 10, 10), ('NOCTUA_FAN_2', 8.5, 3, 10.2), ('L_BUCK', 12, 13.5, 22), ('C_12V_B', 25, 8.1, 8.2),
    ('Q_BUCK_LS', 1.2, 5.1, 6.2), ('XT60_UMB', 13, 16, 15), ('Q_BUCK_HS', 1.2, 5.1, 6.2), ('J_LINK', 11, 34.9, 12.8)]

SMD = 1.0e-3       # mean SMD height on each populated face (not in the CAD): volume allowance, m
CABLES = 300e-6    # frontal + volume allowance for the post cables crossing the core-logic layer, m2
CD_PART = 1.0      # bluff-body drag coefficient per part, on the free-area velocity


def channel(name, width, gap, length, parts, z0, zc, Kin=0.5, Kout=1.0, extra_front=0.0, faces=1):
    """Transverse channel `width` (normal to flow, m) x `gap` (m), `length` along Y (m). Parts (x0, x1, z_top,
    y_len in mm) occupy their footprint up to min(z_top, zc) above z0. Free area = gross - mean blockage."""
    vol, front = 0.0, extra_front
    for _, x0, x1, zt, yl in parts:
        h = max(0.0, min(zt, zc) - z0) * 1e-3
        vol += (x1 - x0) * 1e-3 * h * yl * 1e-3
        front += CD_PART * (x1 - x0) * 1e-3 * h
    A = width * gap - vol / length - faces * SMD * width - extra_front
    g = A / width                                       # effective plate gap
    return dict(A=A, g=g, front=front, b=Branch(name, A, lam(length, g), Kin + Kout + front / A))


# ------------------------------------------------------------------ fan data (noctua.at specification PDFs, 5 points)
M3H = 1 / 3600.0
MMH2O = 9.80665
NOCTUA = {  # name: (frame mm, rpm, dB(A) at that rpm, [(m3/h, mmH2O)], source)
    'NF-A6x25 PWM': ('60x60x25', 3000, 19.3, [(20.10, 0.00), (15.90, 0.12), (11.20, 0.81), (6.30, 1.48), (0.00, 1.96)],
                     'cdn.noctua.at "Noctua NF-A6x25 PWM Specification.pdf" (28.08.2015) 3.2'),
    'NF-A8 PWM': ('80x80x25', 2200, 17.7, [(55.50, 0.00), (35.40, 0.85), (21.60, 1.17), (11.20, 1.83), (0.00, 2.37)],
                  'cdn.noctua.at "Noctua NF-A8 PWM Specification.pdf" (02.07.2018) 3.2'),
    'NF-A9x14 PWM': ('92x92x14', 2200, 19.9, [(50.50, 0.00), (38.10, 0.59), (25.20, 0.91), (11.80, 1.38), (0.00, 1.64)],
                     'cdn.noctua.at "Noctua NF-A9x14 PWM Specification.pdf" (24.10.2012) 3.2'),
    'NF-A9 PWM': ('92x92x25', 2000, 22.8, [(78.90, 0.00), (55.40, 0.80), (34.00, 1.02), (14.60, 1.77), (0.00, 2.28)],
                  'cdn.noctua.at "Noctua NF-A9 PWM Specification.pdf" (07.02.2018) 3.2'),
    'NF-A12x15 PWM': ('120x120x15', 1850, 23.9, [(94.20, 0.00), (69.20, 0.51), (42.70, 0.95), (18.90, 1.29), (0.00, 1.53)],
                      'cdn.noctua.at "Noctua NF-A12x15 PWM Specification.pdf" (25.07.2016) 3.2'),
}


def fan_p(name, Q, n=1, speed=1.0):
    """Static pressure (Pa) of n identical fans in parallel at total flow Q (m3/s), fan laws for speed."""
    pts = [(a * M3H * speed, b * MMH2O * speed ** 2) for a, b in NOCTUA[name][3]]  # Q descending
    Qi = Q / n
    if Qi >= pts[0][0]: return 0.0
    for (q1, p1), (q2, p2) in zip(pts, pts[1:]):
        if q2 <= Qi <= q1:
            return p1 + (p2 - p1) * (q1 - Qi) / (q1 - q2)
    return pts[-1][1]


# ------------------------------------------------------------------ correlations used by the boards
def h_board(v):    # airflow.md: tripped flat plate over the 110 mm board, 70 C film
    return 0.037 * (v * 0.110 / 1.995e-5) ** 0.8 * 0.70 ** (1 / 3) * 0.0293 / 0.110


def fin_sink(Q_fins, L, W, H, t, g, k_al=167.0):
    """land_thermal.fin_sink, written in terms of the flow through the fins (Stephan developing-laminar Nu,
    straight-fin efficiency, half the outlet rise). Air 40 C properties."""
    k, nu, pr = 0.0272, MU / RHO, 0.71
    n = int((W + g) // (t + g)); A = (n - 1) * g * H
    v = Q_fins / A
    dh = 2 * g * H / (g + H); re = v * dh / nu; xs = dh / L * re * pr
    h = (7.54 + 0.03 * xs / (1 + 0.016 * xs ** (2 / 3))) * k / dh
    m = math.sqrt(2 * h / (k_al * t)); eta = math.tanh(m * H) / (m * H)
    area = eta * n * 2 * L * H + (n - 1) * g * L
    return dict(n=n, v=v, h=h, hA=h * area, R=1 / (h * area) + 1 / (2 * RC * Q_fins))


def sink_branch(name, L, W, H, t, g, sigma_in, sigma_out):
    n = int((W + g) // (t + g)); A = (n - 1) * g * H
    kc, _ = contraction(sigma_in); _, ke = contraction(sigma_out)
    return Branch(name, A, lam(L, g), kc + ke)


# ------------------------------------------------------------------ logic need (board team's model, logic_need.json)
LN = json.loads((HERE / 'logic_need.json').read_text())['cases']


def logic_room(h, R):
    """Highest local air (C) at which every logic part stays at its rating, for face coefficient h (both faces)
    and land-sink resistance R. Rises a/h + b per site (airflow.md form): interpolate in 1/h between solves."""
    cs = sorted(LN, key=lambda c: c['h'])
    if h <= cs[0]['h']: c0 = c1 = cs[0]
    elif h >= cs[-1]['h']: c0 = c1 = cs[-1]
    else: c0, c1 = next((a, b) for a, b in zip(cs, cs[1:]) if a['h'] <= h <= b['h'])
    f = 0.0 if c0 is c1 else (1 / h - 1 / c0['h']) / (1 / c1['h'] - 1 / c0['h'])
    mix = lambda a, b: a + (b - a) * f
    PA, w = mix(c0['plate_W_at_air'], c1['plate_W_at_air']), mix(c0['dW_per_K'], c1['dW_per_K'])
    tp = R * PA / (1 + R * w)
    best = (1e9, None)
    for r, s0 in c0['sites'].items():
        s1 = c1['sites'][r]
        r0, r10 = mix(s0['rise0'], s1['rise0']), mix(s0['rise10'], s1['rise10'])
        best = min(best, (s0['cap'] - (r0 + (r10 - r0) / 10 * tp), r))
    return best[0], best[1], tp, PA - w * tp


# ------------------------------------------------------------------ the duct
# ------------------------------------------------------------------ the duct (named design parameters)
DECK_Z = 31.0        # tray deck underside: 1.2 mm printed deck, top 32.2 = pdn2 bottom edge; 0.9 over the GH tops
LOGIC_SINK = dict(L=38.5e-3, W=41.5e-3, H=12.5e-3, t=1.0e-3, g=3.0e-3)      # L69 sink, fins along Y
PDN_SINK = dict(L=58e-3, W=61e-3, H=21e-3, t=1.0e-3, g=3.0e-3)              # half-brick, fins along Y
PLATE = dict(L=142e-3, W=75e-3, H=16e-3, t=2.0e-3, g=4.0e-3)                 # pdn2 back plate, 13 fins along Y
R_SPREAD = 0.30      # pdn2 contact patches to the whole plate (chassis-study value)
FAN, N_FANS = 'NF-A6x25 PWM', 2   # side by side in the intake box: 60 mm is the tallest frame the box height allows
TURN_A = 0.040 * 0.096            # side-B rise: Y -58..-98 by X -61..35
INLET_WIN = (0.122, 0.056)        # intake window on the band flank, X -64..58 by Z -26..30 (projected)
EXHAUST_WIN = (0.082, 0.056)      # crown +Y flank, X -24..58 by Z 50..106 (exhaust plenum runs forward to X 62)
MESH_BETA = 0.45                  # open-area ratio of the cheap dust filter (check against the part bought)
EXH_BETA = 0.60                   # exhaust insect/debris mesh
FRAME_PHI = 0.90                  # open fraction of the window frames' stiffening ribs
VENT_FRAC = 0.075                 # each vent's share of the fan pressure (both together 15 %)


def screen_K(beta):               # Idelchik woven screen, on the approach (gross) velocity
    return 1.3 * (1 - beta) + (1 / beta - 1) ** 2


def perf_K(phi):                  # Idelchik thin perforated plate / rib frame, on the approach velocity
    return (0.707 * math.sqrt(1 - phi) + 1 - phi) ** 2 / phi ** 2


def slot_K(phi, cd=0.6):          # brief's grille model 1/2 rho (v_free/Cd)^2, on the approach velocity
    return 1 / (phi * cd) ** 2


K_IN = screen_K(MESH_BETA) + perf_K(FRAME_PHI)
K_OUT = screen_K(EXH_BETA) + perf_K(FRAME_PHI)


def duct(A_throttle):
    top = channel('logic top', 0.110, (DECK_Z - 25.1) * 1e-3, 0.112, LOGIC_TOP_PARTS, 25.1, DECK_Z)
    strip = Branch('deck side strips', 0.022 * (DECK_Z - 23.5) * 1e-3, lam(0.112, (DECK_Z - 23.5) * 1e-3), 1.5)
    sink_front = LOGIC_SINK['W'] * (LOGIC_SINK['H'] + 3e-3)
    A_fins = (int((LOGIC_SINK['W'] + 3e-3) // 4e-3) - 1) * 3e-3 * LOGIC_SINK['H']
    B = channel('core-logic layer', 0.1308, 20.9e-3, 0.116, CORE_TOP_PARTS, 2.6, 23.5,
                extra_front=CABLES + (sink_front - A_fins) * 38.5 / 116, faces=2)
    pdn = sink_branch('pdn sink fins', PDN_SINK['L'], PDN_SINK['W'], PDN_SINK['H'], PDN_SINK['t'], PDN_SINK['g'], 0.3, 0.1)
    pdn.K += (pdn.A / A_throttle / 0.6) ** 2      # sized opening in the intake box face under the core (Cd 0.6)
    fins = sink_branch('pdn2 plate fins', PLATE['L'], PLATE['W'], PLATE['H'], PLATE['t'], PLATE['g'], 0.4, 0.4)
    tip_g = (26.5 - PLATE['H'] * 1e3) * 1e-3     # fin tips to the crown rear face at X -26
    tip = Branch('plate tip gap', 0.075 * tip_g, lam(0.142, tip_g), 1.5)
    tunnel = Branch('dock tunnel', 0.035 * 0.012, lam(0.142, 0.012), 1.5)   # under the crown dock slab
    comp = channel('pdn2 component side', 0.076, 26.8e-3, 0.142, [(n, 0, d, h, yl) for n, d, h, yl in PDN2_PARTS], 0, 1e9)
    return dict(top=top, strip=strip, B=B, sink_front=sink_front, A_fins=A_fins, pdn=pdn, fins=fins, tip=tip,
                tunnel=tunnel, comp=comp, turn=Branch('turn', TURN_A, 0.0, 1.5))


def solve_system(Q, d, A_in, A_out):
    dp1, q1 = split([d['top']['b'], d['strip'], d['B']['b'], d['pdn']], Q)
    QB, A_B = q1['core-logic layer'], d['B']['A']
    A_by = A_B - d['sink_front']
    kcf, kef = contraction(d['A_fins'] / A_B); kcb, keb = contraction(A_by / A_B)
    _, qs = split([Branch('logic sink fins', d['A_fins'], lam(LOGIC_SINK['L'], 3e-3), kcf + kef),
                   Branch('logic sink bypass', A_by, 0.0, kcb + keb)], QB)
    dp2, q2 = split([d['fins'], d['tip'], d['tunnel'], d['comp']['b']], Q)
    parts = dict(inlet=K_IN * q((Q / A_in) ** 2), stage1=dp1, turn=d['turn'].dp(Q), stage2=dp2,
                 exhaust=K_OUT * q((Q / A_out) ** 2))
    return sum(parts.values()), parts, dict(stage1=q1, logic_sink=qs, stage2=q2)


def operating_point(d, A_in, A_out, fan=FAN, n=N_FANS, speed=1.0):
    lo, hi = 1e-5, 0.05
    for _ in range(80):
        Q = (lo + hi) / 2
        lo, hi = (Q, hi) if fan_p(fan, Q, n, speed) > solve_system(Q, d, A_in, A_out)[0] else (lo, Q)
    return (lo + hi) / 2


def thermal(Q, flows, d):
    q1, qs, q2 = flows['stage1'], flows['logic_sink'], flows['stage2']
    out = {}
    QL = q1['logic top'] + q1['deck side strips'] + q1['core-logic layer']
    vt, vB = q1['logic top'] / d['top']['A'], q1['core-logic layer'] / d['B']['A']
    h = (h_board(vt) + h_board(vB)) / 2          # faces in parallel through the board (g_vert 1213 >> h)
    sk = fin_sink(qs['logic sink fins'], **LOGIC_SINK)
    air = T_IN + (P_LOGIC + P_PDN_BOARD) / (2 * RC * QL)
    room, binding, tp, pw = logic_room(h, sk['R'])
    out['logic'] = dict(Q_L_s=QL * 1e3, v_top=vt, v_layer=vB, h_faces=h, sink_Q_L_s=qs['logic sink fins'] * 1e3,
                        sink_v=sk['v'], sink_R=sk['R'], local_air_C=air, allowed_air_C=room, binding=binding,
                        margin_K=room - air, ceiling_C=T_IN + room - air, plate_C=air + tp, sink_W=pw)
    sp = fin_sink(q1['pdn sink fins'], **PDN_SINK)
    peak = T_IN + 10.52 + P_PDN_SINK * sp['R']
    out['pdn'] = dict(Q_fins_L_s=q1['pdn sink fins'] * 1e3, v_fins=sp['v'], R=sp['R'], peak_C=peak, margin_K=85 - peak,
                      ceiling_C=T_IN + 85 - peak, allowed_air_C=85 - 10.52 - P_PDN_SINK * sp['R'],
                      margin_with_R_x1p25_K=85 - (T_IN + 10.52 + P_PDN_SINK * 1.25 * sp['R']))
    T2 = T_IN + (P_LOGIC + P_PDN) / (RC * Q)
    pf = fin_sink(q2['pdn2 plate fins'], **PLATE)
    R = R_SPREAD + pf['R']
    mos = T2 + 75.46 + 17.7 * (R - 1.9)
    out['pdn2'] = dict(inlet_C=T2, Q_fins_L_s=q2['pdn2 plate fins'] * 1e3, v_fins=pf['v'], R_plate=R,
                       R_allowed=1.9 + (125 - 75.46 - T2) / 17.7, mosfet_C=mos, margin_K=125 - mos,
                       ceiling_C=T_IN + 125 - mos, allowed_air_C=125 - 75.46 - 17.7 * (R - 1.9))
    out['outlet_C'] = T_IN + (P_LOGIC + P_PDN + P_PDN2) / (RC * Q)
    return out


def design():
    """Vents to the 7.5 % rule each, then the pdn-sink opening that gives the logic and pdn the same ceiling."""
    A_in, A_out, A_thr = INLET_WIN[0] * INLET_WIN[1], EXHAUST_WIN[0] * EXHAUST_WIN[1], 2e-3
    for _ in range(30):
        lo, hi = 1e-5, 5e-3                                  # balance: logic ceiling = pdn ceiling
        for _ in range(40):
            A_thr = (lo + hi) / 2
            d = duct(A_thr); Q = operating_point(d, A_in, A_out)
            th = thermal(Q, solve_system(Q, d, A_in, A_out)[2], d)
            lo, hi = (lo, A_thr) if th['logic']['ceiling_C'] < th['pdn']['ceiling_C'] else (A_thr, hi)
        p = fan_p(FAN, Q, N_FANS)
        A_in_req = Q * math.sqrt(K_IN * 0.5 * RHO / (VENT_FRAC * p))
        A_out_req = Q * math.sqrt(K_OUT * 0.5 * RHO / (VENT_FRAC * p))
        A_in = min(A_in_req, INLET_WIN[0] * INLET_WIN[1])
        A_out = min(A_out_req, EXHAUST_WIN[0] * EXHAUST_WIN[1])
    return d, Q, A_in, A_out, A_in_req, A_out_req, A_thr


def r3(x):
    if isinstance(x, float): return round(x, 3)
    if isinstance(x, dict): return {k: r3(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)): return [r3(v) for v in x]
    return x


def main():
    global FAN, N_FANS
    d, Q, A_in, A_out, A_in_req, A_out_req, A_thr = design()
    tot, parts, flows = solve_system(Q, d, A_in, A_out)
    th = thermal(Q, flows, d)
    p = fan_p(FAN, Q, N_FANS)
    res = dict(basis=dict(inlet_C=T_IN, P_W=dict(logic=P_LOGIC, pdn=P_PDN, pdn2=P_PDN2), rho=RHO, cp=CP,
                          heat_flow_for_10K_L_s=(P_LOGIC + P_PDN + P_PDN2) / (RC * 10) * 1e3))
    res['fan'] = dict(model=f'{N_FANS} x {FAN}', frame=NOCTUA[FAN][0], rpm=NOCTUA[FAN][1],
                      noise_each_dBA=NOCTUA[FAN][2], noise_pair_dBA=NOCTUA[FAN][2] + 10 * math.log10(N_FANS),
                      curve_m3h_mmH2O=NOCTUA[FAN][3], source=NOCTUA[FAN][4],
                      Q_L_s=Q * 1e3, per_fan_m3h=Q / N_FANS / M3H, p_Pa=p, p_mmH2O=p / MMH2O,
                      shutoff_Pa=NOCTUA[FAN][3][-1][1] * MMH2O)
    res['pressure_Pa'] = parts
    res['flows_L_s'] = {k: {n: v * 1e3 for n, v in x.items()} for k, x in flows.items()}
    res['channels'] = {k: dict(A_mm2=d[k]['A'] * 1e6, eff_gap_mm=d[k]['g'] * 1e3, gross_mm2=g)
                       for k, g in (('top', 110 * (DECK_Z - 25.1)), ('B', 130.8 * 20.9), ('comp', 76 * 26.8))}
    res['channels']['pdn_sink_fins_mm2'] = d['pdn'].A * 1e6
    res['channels']['plate_fins_mm2'] = d['fins'].A * 1e6
    res['pdn_sink_opening_mm2'] = A_thr * 1e6
    res['vents'] = dict(
        inlet=dict(construction=f'open window, dust mesh beta {MESH_BETA}, rib frame {FRAME_PHI}', K=K_IN,
                   gross_req_mm2=A_in_req * 1e6, gross_used_mm2=A_in * 1e6, window_mm2=INLET_WIN[0] * INLET_WIN[1] * 1e6,
                   share=parts['inlet'] / p,
                   slotted_alt_gross_mm2=Q * math.sqrt((slot_K(0.6) + screen_K(MESH_BETA)) * 0.5 * RHO / (VENT_FRAC * p)) * 1e6),
        exhaust=dict(construction=f'open window, mesh beta {EXH_BETA}, rib frame {FRAME_PHI}', K=K_OUT,
                     gross_req_mm2=A_out_req * 1e6, gross_used_mm2=A_out * 1e6,
                     window_mm2=EXHAUST_WIN[0] * EXHAUST_WIN[1] * 1e6, share=parts['exhaust'] / p,
                     slotted_alt_gross_mm2=Q * math.sqrt(slot_K(0.6) * 0.5 * RHO / (VENT_FRAC * p)) * 1e6))
    res['thermal'] = th
    # what the boards each need at the 35 C envelope, alone (for the order and the inflated-requirement note)
    res['order'] = {k: th[k]['allowed_air_C'] for k in ('logic', 'pdn', 'pdn2')}
    # L69's 3 m/s in the logic layer: flow and internal pressure it would take (vents excluded)
    Q3 = 3.0 * (d['B']['A'] + d['top']['A']) / (Q and (flows['stage1']['core-logic layer'] + flows['stage1']['logic top'])
                                                 / Q)
    res['three_m_s'] = dict(Q_L_s=Q3 * 1e3, internal_Pa=solve_system(Q3, d, 1.0, 1.0)[0],
                            pair_shutoff_Pa=NOCTUA[FAN][3][-1][1] * MMH2O)
    # the other Noctua sizes against the same system (none fits the 60 mm box; for the record)
    res['other_fans'] = {f: dict(Q_L_s=operating_point(d, A_in, A_out, f, 1) * 1e3, frame=NOCTUA[f][0], dBA=NOCTUA[f][2])
                         for f in NOCTUA}
    res['other_fans']['1 x NF-A6x25 PWM'] = dict(Q_L_s=operating_point(d, A_in, A_out, FAN, 1) * 1e3)
    # logic need at the envelope: the equivalent face speed at which the binding part reaches its rating
    lg = th['logic']; lo, hi = 0.3, 3.0
    for _ in range(50):
        v = (lo + hi) / 2
        lo, hi = (v, hi) if logic_room(h_board(v), lg['sink_R'])[0] < lg['local_air_C'] else (lo, v)
    lg['v_equiv'] = (lg['h_faces'] / h_board(1.0)) ** 1.25
    lg['v_equiv_needed'] = hi
    # order check: the same flows with pdn2's 19 W ahead of the logic (pure series, top to bottom)
    res['order_alt_logic_margin_K'] = lg['margin_K'] - P_PDN2 / (RC * Q)
    # quieter single fan if the box steps up over it (80 mm frame), same duct, balanced again
    FAN, N_FANS = 'NF-A8 PWM', 1
    d8, Q8, *_ = design(); th8 = thermal(Q8, solve_system(Q8, d8, A_in, A_out)[2], d8)
    res['alt_NF_A8'] = dict(Q_L_s=Q8 * 1e3, p_Pa=fan_p('NF-A8 PWM', Q8), ceiling_C=min(th8[k]['ceiling_C'] for k in th8 if k != 'outlet_C'))
    FAN, N_FANS = 'NF-A6x25 PWM', 2
    # v4 for comparison (body_form/duct.py, notes.md "Cooling", gen_body_c.py grille)
    v4_free, v4_gross = 8 * 4.5 * 170, 8 * 8 * 170
    res['v4'] = dict(fan='60x25 high-speed, 18 L/s free air, 135 Pa (linear model); 46.5 dB(A) distributor listing for AFB0612EH',
                     Q_L_s=15.0, logic_v=3.21, openings_free_mm2_per_side=v4_free, openings_gross_mm2_per_side=v4_gross,
                     grille_loss_Pa_per_side=0.5 * 1.13 * (15e-3 / v4_free / 1e-6 / 0.6) ** 2,
                     fan_Pa=22.8)
    (HERE / 'cooling.json').write_text(json.dumps(r3(res), indent=1) + '\n')
    print(json.dumps(r3(res), indent=1))


if __name__ == '__main__':
    main()
