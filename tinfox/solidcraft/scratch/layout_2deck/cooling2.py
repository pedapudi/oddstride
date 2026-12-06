"""Cooling of the two-face layout with the cooling.py method (laminar channels, fin sinks, Noctua curve, 7.5 % vents).

Flow path (all transverse, -Y, so every board face and fin row is parallel to the flow):
  +Y inlet window (dust mesh) -> +Y web -> parallel channels:
     T  top band over the top boards (Z 28.0..49.25), baffled to the logic span
     U  logic back channel (6 mm, board back to upper plate)
     XL box: logic land sink slice (fins + slice bypass)      XO box: Orange Pi cooler slice (own fan, treated as duct)
     XC box: core half-brick sink slice (fins + slice bypass)
     L  core back channel (6 mm, board back to lower plate)
     Bo bottom band under the core and breakout (Z -59.8..-36.95)
  -> -Y plenum -> two NF-A6x25 (pulling) -> -Y exhaust window.
  and, in parallel, the peripheral bay: +Y fence vents beside pdn2 -> pdn2 plate fins (shrouded by the hat) and pdn2
     component side (22 mm to the deck) along Y -> down through the deck opening's -Y strip beside pdn2 (75 x 24) into
     the plenum. Only the fence walls beside pdn2 are vented, so the bay air does not bypass it over the breakout.
The box +Y web is perforated only in front of the three sink slices (the rest of the web is solid), so the box air
goes through the sinks rather than bypassing in the 47 mm box. Basis: 35 C outside (D92), board heats from airflow.md
(cooling.py constants), Orange Pi 7 W into its cooler slice, breakouts 0 W (no basis in airflow.md; fuse I2R at
walking currents is under 0.1 W per outlet), pdn2 19 W on the bay hat (fresh inlet air: its branch is in parallel).
"""
import json, math, os, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'cooling'))
import cooling as C
from cooling import Branch, split, lam, contraction, fin_sink, sink_branch, h_board, fan_p, logic_room, RC, RHO

L = json.loads((HERE / 'layout.json').read_text())
BX = L['boxes']
T_IN = 35.0
P_LOGIC, P_PDN, P_PDN_SINK, P_OPI = C.P_LOGIC, C.P_PDN, C.P_PDN_SINK, 7.0
P_PDN_BOARD = P_PDN - P_PDN_SINK
P_PDN2, PLATE, R_SPREAD = C.P_PDN2, C.PLATE, C.R_SPREAD
BAY_GAP = 22.0e-3        # pdn2 component face to the deck top (20.5 caps + 1.5)
BAY_OUT = 0.075 * 0.024  # deck opening strip beside pdn2's -Y end into the plenum, X -26..49 by Y -96..-72
FAN, NF = 'NF-A6x25 PWM', 2
FAN_AREA = NF * 0.060 * 0.060 * 0.75                 # free annulus of two 60 mm frames
BOX_Z = (L['heights']['lower_plate'][1], L['heights']['upper_plate'][0])
LEN_Y = 165e-3                                       # +Y web (95) to -Y web (-70)


def band_parts(board, z0, z1, up):
    """(name, x0, x1, z_top_in_band, y_len) for parts of `board` inside the Z band, measured from the band floor."""
    out = []
    for b in BX:
        if b['board'] != board or b['kind'] != 'part': continue
        a, c = b['a'], b['b']
        lo, hi = max(a[2], z0), min(c[2], z1)
        if hi <= lo: continue
        h = (hi - z0) if up else (z1 - lo)
        out.append((b['n'], a[0], c[0], h, c[1] - a[1]))
    return out


def channel(name, width, gap, length, parts, Kin=0.5, Kout=1.0, faces=1):
    vol = sum((x1 - x0) * 1e-3 * h * 1e-3 * yl * 1e-3 for _, x0, x1, h, yl in parts)
    front = sum(C.CD_PART * (x1 - x0) * 1e-3 * h * 1e-3 for _, x0, x1, h, yl in parts) / max(1, len(parts)) * 3
    A = width * gap - vol / length - faces * C.SMD * width
    return dict(A=A, g=A / width, b=Branch(name, A, lam(length, A / width), Kin + Kout + front / A))


LOGIC_SINK = C.LOGIC_SINK; PDN_SINK = C.PDN_SINK


def system():
    zt = L['heights']['top_face']; zb = L['heights']['core_face']
    T = channel('T top band', 0.110, (49.25 - zt) * 1e-3, 0.112, band_parts('logic', zt, 49.25, True) + band_parts('opi', zt, 49.25, True))
    U = Branch('U logic back', 0.110 * 6e-3, lam(0.112, 6e-3), 1.5)
    Lb = Branch('L core back', 0.116 * 6e-3, lam(0.130, 6e-3), 1.5)
    Bo = channel('Bo bottom band', 0.207, (zb - (-59.8)) * 1e-3, 0.130,
                 band_parts('pdn', -59.8, zb, False) + band_parts('breakout6', -59.8, zb, False), faces=1)
    hbox = (BOX_Z[1] - BOX_Z[0]) * 1e-3
    # sink slices: slice = sink width + 5 mm each side; web opening = slice width x box height
    def slice_(nm, S, sw):
        # the box web opening in front of each sink is the sink's own frontal area (W x H): air enters the fins only
        n = int((S['W'] + S['g']) // (S['t'] + S['g'])); A_f = (n - 1) * S['g'] * S['H']
        A_s = sw * hbox
        fins = sink_branch(nm + ' fins', S['L'], S['W'], S['H'], S['t'], S['g'], A_f / (S['W'] * S['H']), A_f / (S['W'] * S['H']))
        by = Branch(nm + ' bypass', A_s - S['W'] * (S['H'] + 3e-3), lam(S['L'], hbox - S['H']), 1.5)
        return fins, by, A_s
    lf, lb, Al = slice_('XL logic sink', LOGIC_SINK, LOGIC_SINK['W'] + 10e-3)
    cf, cb, Ac = slice_('XC core sink', PDN_SINK, PDN_SINK['W'] + 10e-3)
    XO = Branch('XO opi slice', 0.030 * 0.015, lam(0.032, 0.015), 1.5 + 1.0)   # opening = cooler frontal 30 x 15
    if NOOPI: XO = Branch('XO opi slice', 1e-8, lam(0.032, 1e-3), 1e6)
    # bay: pdn2 fins | pdn2 component side, then the turn down through the outlet strip (K 1.5 turn + 1.0 exit)
    hf = sink_branch('H pdn2 plate fins', PLATE['L'], PLATE['W'], PLATE['H'], PLATE['t'], PLATE['g'], 0.4, 0.4)
    hc = C.channel('H pdn2 component side', 0.076, BAY_GAP, 0.142,
                   [(n, 0, min(d, BAY_GAP * 1e3), h, yl) for n, d, h, yl in C.PDN2_PARTS], 0, 1e9)['b']
    if FIX: hc = Branch('H pdn2 component side (closed)', 1e-8, lam(0.142, 1e-3), 1e6)
    H = Slice('H bay (pdn2)' + (' fins only' if FIX else ''), hf, hc, BAY_OUT, K_thr=2.5)
    return dict(T=T, U=U, Lb=Lb, Bo=Bo, lf=lf, lb=lb, cf=cf, cb=cb, XO=XO, Al=Al, Ac=Ac, hf=hf, hc=hc, H=H)


def slice_pair(fins, by, Q):
    """A slice carries Q through fins and bypass in parallel: return dp and the fin flow."""
    dp, q = split([fins, by], Q); return dp, q[fins.name]


class Slice:
    """A sink slice as one equivalent branch for the top-level split: web orifice (K_thr on the slice velocity) in
    series with the fins and slice bypass in parallel."""
    _cache = {}
    def __init__(self, name, fins, by, A, K_thr=0.0):
        self.name, self.fins, self.by, self.A, self.K_thr = name, fins, by, A, K_thr
        if name not in Slice._cache:      # inner (fins | bypass) curve tabulated once; monotone in Q
            Qs = np.linspace(0, 0.02, 400); Slice._cache[name] = (Qs, np.array([slice_pair(fins, by, q)[0] for q in Qs]))
        self.Qs, self.inner = Slice._cache[name]
        self.tot = self.inner + K_thr * 0.5 * RHO * (self.Qs / A) ** 2
    def dp(self, Q): return float(np.interp(Q, self.Qs, self.tot))
    def Q_at(self, dp): return float(np.interp(dp, self.tot, self.Qs))


def throttle(f):
    """Orifice of open fraction f (Cd 0.6) in the web or band inlet, as K on the channel velocity."""
    return (1 / (0.6 * f)) ** 2 - 1 if f < 1 else 0.0


RISE_BOTTOM = 3.9   # K, first-stage rise of the accepted duct (cooling/REPORT.md)
F = dict(f=1.0, h=1.0, c=1.0)   # open fractions: f bottom band and core back; h bay vents (pdn2); c core sink web opening
# FIX variant (round 2b): (1) the bay vents face the pdn2 fin channels only (no bypass through the component side, as
# the box webs face the sinks only); (2) the core sink's web opening is sized, like the pdn-sink opening in cooling.py's
# design(), so the core reaches its limit at the same outside air as the logic: air the core does not need goes to the
# logic. Both are vent sizes, set by equal ceilings, not by a target.
FIX = os.environ.get('VARIANT', '').startswith('fix')
NOOPI = os.environ.get('VARIANT') == 'fix_noopi'     # Orange Pi moved to the head: no cooler slice, no 7 W in the duct
if NOOPI: P_OPI = 0.0
# pdn2 component face: with fins-only vents its face sits in still air over the deck opening, so its face heat goes down
# into the top band above the logic. Share of board heat leaving by the face: pdn2 board model (h 10 W/m2K face,
# electronics/tools/out/pdn2/ext-work/thermal/thermal.json): 1 - plate/board = 0.205 at rated, 0.206 at the trip case.
PDN2_FACE = 0.205 if FIX else 0.0
# pdn2 parts (round 3): every rated part, not one constant. The old "MOSFET = air + 75.46" term was the board's hottest
# land (R_BUCK_DAMP_1) held to the FET limit; its own limit is the 2512 derating line (122.4 C at 1.43 W), and the polymer
# reservoir (105 C) is next. pdn2_face.py shifts the board model's lands to the hat mount: plate R from the fins, face h
# 10 W/m2K where air crosses the component side, still-air h (conduction + net radiation, 6.7 W/m2K) when it does not.
import pdn2_face as PF
H_FACE = PF.h_still() if FIX else PF.H_MODEL


def solve(Q, s, A_in, A_out):
    k = throttle(F['f'])
    Bo = Branch(s['Bo']['b'].name, s['Bo']['A'], s['Bo']['b'].a, s['Bo']['b'].K + k)
    Lb = Branch(s['Lb'].name, s['Lb'].A, s['Lb'].a, s['Lb'].K + k)
    XO = Branch(s['XO'].name, s['XO'].A, s['XO'].a, s['XO'].K + k)
    H = s['H']; H.tot = H.inner + (H.K_thr + throttle(F['h'])) * 0.5 * RHO * (H.Qs / H.A) ** 2
    cf = Branch(s['cf'].name, s['cf'].A, s['cf'].a, s['cf'].K + throttle(F['c']))
    br = [s['T']['b'], s['U'], Lb, Bo, s['lf'], cf, s['XO'], H]
    dp, q = split(br, Q)
    parts = dict(inlet=C.K_IN * 0.5 * RHO * (Q / A_in) ** 2, channels=dp,
                 plenum_turn=1.5 * 0.5 * RHO * (Q / FAN_AREA) ** 2, exhaust=C.K_OUT * 0.5 * RHO * (Q / A_out) ** 2)
    return sum(parts.values()), parts, q


def op_point(s, A_in, A_out, fan=FAN, n=NF):
    lo, hi = 1e-5, 0.05
    for _ in range(40):
        Q = (lo + hi) / 2
        lo, hi = (Q, hi) if fan_p(fan, Q, n) > solve(Q, s, A_in, A_out)[0] else (lo, Q)
    return (lo + hi) / 2


def thermal(Q, q, s):
    out = {}
    # Orange Pi: most upstream (+Y), its cooler slice sees inlet air
    out['opi'] = dict(local_air_C=T_IN, slice_L_s=q['XO opi slice'] * 1e3,
                      slice_rise_K=P_OPI / (RC * max(q['XO opi slice'], 1e-9)), note='own fan; maker ambient rating not in COMPUTE.md')
    # Logic: OPi wake over 65 of the logic's 110 mm width adds its heat to the box slice air ahead of the land sink;
    # faces: top band and the back channel (same averaged-h form as cooling.py)
    vT, vU = q['T top band'] / s['T']['A'], q['U logic back'] / s['U'].A
    h = (h_board(vT) + h_board(vU)) / 2
    qlf = q[s['lf'].name]
    sk = fin_sink(qlf, **LOGIC_SINK)
    QL = q['T top band'] + q['U logic back']; qlf_ = q[s['lf'].name]
    # mean of its own air rise over both faces, plus the Orange Pi cooler exhaust mixed into the half of the logic sink
    # slice that lies downstream of it (Orange Pi X -13..52 against the sink X 32..74)
    opi_pre = 0.5 * P_OPI / (RC * (q['XO opi slice'] + qlf_))
    face_pre = 0.5 * PDN2_FACE * P_PDN2 / (RC * q['T top band'])     # top face only: half weight in the two-face mean
    air = T_IN + P_LOGIC / (2 * RC * QL) + opi_pre + face_pre
    room, binding, tp, pw = logic_room(h, sk['R'])
    out['logic'] = dict(opi_preheat_K=opi_pre, pdn2_face_preheat_K=face_pre, Q_faces_L_s=QL * 1e3, v_top=vT, v_back=vU, h=h, sink_Q_L_s=qlf * 1e3, sink_R=sk['R'],
                        local_air_C=air, allowed_air_C=room, binding=binding, margin_K=room - air, ceiling_C=T_IN + room - air)
    # Core: sink peak = air + 10.52 + 15.6 R (cooling.py form); its 5.2 W board heat into its two face channels
    qcf = q[s['cf'].name]
    sp = fin_sink(qcf, **PDN_SINK)
    peak = T_IN + 10.52 + P_PDN_SINK * sp['R']
    out['pdn'] = dict(sink_Q_L_s=qcf * 1e3, v_fins=sp['v'], R=sp['R'], peak_C=peak, margin_K=85 - peak, ceiling_C=T_IN + 85 - peak,
                      face_air_rise_K=P_PDN_BOARD / (RC * (q['L core back'] + q['Bo bottom band'])))
    # pdn2 on the hat: fresh air at the +Y fence vents; the first rated part to reach its limit (pdn2_face.py)
    qH = q[s['H'].name]; _, qhf = slice_pair(s['hf'], s['hc'], qH)
    pf = fin_sink(qhf, **PLATE); R = R_SPREAD + pf['R']
    part, case, allowed = PF.ceiling(R, H_FACE)
    out['pdn2'] = dict(bay_Q_L_s=qH * 1e3, Q_fins_L_s=qhf * 1e3, v_fins=pf['v'], R_plate=R, face_h=H_FACE, binding=part,
                       binding_case=case, margin_K=allowed - T_IN, ceiling_C=allowed, allowed_air_C=allowed,
                       bay_outlet_C=T_IN + P_PDN2 / (RC * qH))
    out['outlet_C'] = T_IN + (P_LOGIC + P_PDN + P_OPI + P_PDN2) / (RC * Q)
    return out


def main():
    s = system()
    A_in, A_out = 0.180 * 0.050, 0.120 * 0.060      # start: window spans, then the 7.5 % rule sets the gross areas
    def inner(A_in, A_out):
        lo, hi = 0.01, 1.0
        for _ in range(14):
            F['f'] = (lo + hi) / 2
            Q = op_point(s, A_in, A_out); th = thermal(Q, solve(Q, s, A_in, A_out)[2], s)
            lo, hi = (F['f'], hi) if th['pdn']['face_air_rise_K'] > RISE_BOTTOM else (lo, F['f'])
        return Q, th
    def bis(key, cond, n=11):
        lo, hi = 0.02, 1.0
        for _ in range(n):
            F[key] = (lo + hi) / 2; Q, th = inner(A_in, A_out)
            lo, hi = (lo, F[key]) if cond(th) else (F[key], hi)
        return Q, th
    for _ in (range(3) if FIX else range(0)):
        for _ in range(2):    # alternate the two equal-ceiling openings (each monotone in its own fraction)
            Q, th = bis('c', lambda t: t['pdn']['ceiling_C'] > t['logic']['ceiling_C'])
            Q, th = bis('h', lambda t: t['pdn2']['ceiling_C'] > t['logic']['ceiling_C'])
        p = fan_p(FAN, Q, NF)
        A_in = Q * math.sqrt(C.K_IN * 0.5 * RHO / (C.VENT_FRAC * p)); A_out = Q * math.sqrt(C.K_OUT * 0.5 * RHO / (C.VENT_FRAC * p))
    for _ in (range(0) if FIX else range(4)):
        # Bay vents: pdn2 has the most heat-tolerant limit, so its vent is sized for the same ceiling (outside air at
        # which the part reaches its limit) as the logic, the binding board; more bay air would only lower the logic's.
        lo, hi = 0.02, 1.0
        for _ in range(12):
            F['h'] = (lo + hi) / 2
            Q, th = inner(A_in, A_out)
            lo, hi = (lo, F['h']) if th['pdn2']['ceiling_C'] > th['logic']['ceiling_C'] else (F['h'], hi)
        p = fan_p(FAN, Q, NF)
        A_in = Q * math.sqrt(C.K_IN * 0.5 * RHO / (C.VENT_FRAC * p)); A_out = Q * math.sqrt(C.K_OUT * 0.5 * RHO / (C.VENT_FRAC * p))
    for _ in range(0):
        # The sinks need no throttle once the web openings match their fronts. The bottom band and core back channel
        # carry only the core's 5.2 W copper heat; their openings are sized so that air rises no more than in the
        # accepted duct's first stage (3.9 K, cooling REPORT), and everything else goes to the logic and the sinks.
        lo, hi = 0.01, 1.0
        for _ in range(22):
            F['f'] = (lo + hi) / 2
            Q = op_point(s, A_in, A_out); th = thermal(Q, solve(Q, s, A_in, A_out)[2], s)
            lo, hi = (F['f'], hi) if th['pdn']['face_air_rise_K'] > RISE_BOTTOM else (lo, F['f'])
        p = fan_p(FAN, Q, NF)
        A_in = Q * math.sqrt(C.K_IN * 0.5 * RHO / (C.VENT_FRAC * p)); A_out = Q * math.sqrt(C.K_OUT * 0.5 * RHO / (C.VENT_FRAC * p))
    tot, parts, q = solve(Q, s, A_in, A_out)
    th = thermal(Q, q, s)
    res = dict(throttle_open_fraction=F['f'], bay_vent_open_fraction=F['h'], Q_L_s=Q * 1e3, fan_Pa=fan_p(FAN, Q, NF), pressure_Pa=parts, flows_L_s={k: v * 1e3 for k, v in q.items()},
               areas_mm2={k: (v['A'] if isinstance(v, dict) else getattr(v, 'A', 0)) * 1e6 for k, v in s.items() if k in ('T', 'U', 'Lb', 'Bo', 'XO')},
               inlet_gross_mm2=A_in * 1e6, exhaust_gross_mm2=A_out * 1e6, thermal=th,
               bay_vent_share_mm2=dict(inlet=A_in * q[s['H'].name] / Q * 1e6, exhaust_strip=BAY_OUT * 1e6), core_sink_open_fraction=F['c'], variant=os.environ.get('VARIANT', 'base'),
               ceilings={k: th[k]['ceiling_C'] for k in ('logic', 'pdn', 'pdn2')},
               heat_W=dict(logic=P_LOGIC, pdn=P_PDN, opi=P_OPI, pdn2=P_PDN2, breakout=0.0, total=P_LOGIC + P_PDN + P_OPI + P_PDN2),
               not_in_duct=dict(jetson='no place in this envelope (45 W)', l2='head, 10 W'))
    (HERE / ('cooling2_%s.json' % os.environ['VARIANT'] if FIX else 'cooling2.json')).write_text(json.dumps(C.r3(res), indent=1))
    print(json.dumps(C.r3(res), indent=1))


if __name__ == '__main__':
    main()
