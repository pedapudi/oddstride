"""Cooling of the round-4 layout (owner re-pack: two faces, no hat), one run at 35 C outside (D92), cooling.py method
(laminar channels, fin sinks, NF-A6x25 curve). No vent sizing loop: the gross vent areas are the round-3 values from the
7.5 % rule for the same two fans (superseded/hat_round3/cooling2_fix.json), and every opening is fully open.

Flow is transverse, -Y, from the +Y skin inlet (dust mesh, spanning the top band, box and bottom band) to the -Y plenum
(between the -Y web and the skin; the upper plate stops at the web, so the top band reaches the plenum too) and out
through two pulling NF-A6x25 on the -Y skin. Parallel branches:
  T   top band over the logic and Orange Pi (baffled at the logic's rear edge; pdn2's face is in still air)
  U   logic back channel (6 mm standoffs, board back to upper plate)
  box slices behind the +Y web, which is perforated only in front of each sink (fin frontal area):
      XL logic land sink, XC core half-brick sink, H pdn2 back-plate fins, XO Orange Pi cooler (own fan)
  Lb  core back channel (6 mm), Bo bottom band (core and breakout component faces to the pan)
Heat: logic 16.6, core 20.8 (15.6 through its sink), pdn2 19.0, Orange Pi 7.0, breakouts 0 (cooling.py constants);
L2 heat (10 W) stays in the head. Pass = the binding rated part's allowed air is above the local air at 35 C.
"""
import json, os, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'cooling'))
import cooling as C
from cooling import Branch, split, lam, fin_sink, sink_branch, h_board, fan_p, logic_room, RC, RHO
import pdn2_face as PF

V = os.environ.get('VARIANT', ''); SUF = f'_{V}' if V else ''
L = json.loads((HERE / f'layout{SUF}.json').read_text())   # variants: belly, belly_top
BX = {b['n']: b for b in L['boxes']}
T_IN = 35.0
P_LOGIC, P_PDN, P_PDN_SINK, P_PDN2, P_OPI = C.P_LOGIC, C.P_PDN, C.P_PDN_SINK, C.P_PDN2, 7.0
FAN, NF = 'NF-A6x25 PWM', 2
FAN_AREA = NF * 0.060 * 0.060 * 0.75
A_IN, A_OUT = 13744.6e-6, 9400.5e-6          # round-3 gross vent areas (7.5 % rule, same fans)
# The bottom band and the core back channel carry only the core's 5.2 W copper heat. Their inlet opening keeps the
# round-3 fraction (0.209), which was set there by the accepted duct's 3.9 K first-stage rise (cooling/REPORT.md); left
# fully open they take half the fan flow and starve the sinks and the top band.
F_BOTTOM = 0.209
# The core sink's web opening likewise keeps its round-3 fraction (0.302): fully open, the core sink takes air the logic
# needs (the core then has 20 K of margin while the logic is short).
F_CORE = 0.302


def throttle(f): return (1 / (0.6 * f)) ** 2 - 1 if f < 1 else 0.0
H = L['heights']
LEN_Y = (93.5 + 70.0) * 1e-3                 # +Y web to -Y web
Z_LOGIC = L['placements']['logic']['z']
TOP_GAP = (H.get('top_ceiling', 49.25) - Z_LOGIC) * 1e-3
# bottom band: core face to the pan; the belly variants add the dropped trough (|Y| <= 50) as extra band area
TROUGH_A = (2 * H['trough_y'] * 1e-3) * ((-59.8) - H['pan_in']) * 1e-3 if H.get('trough_y') else 0.0
BOT_GAP = (H['core_face'] - (-59.8)) * 1e-3 + TROUGH_A / 0.298


def span(n, i): b = BX[n]; return (b['b'][i] - b['a'][i]) * 1e-3


def frontal_parts(board, z0, z1, up):
    """Blockage of the component faces in a band: (x-width, height, y-length) per part."""
    out = []
    for b in L['boxes']:
        if b.get('board') != board or b['kind'] != 'part' or b.get('ref') in ('sink', 'cooler', 'fins'): continue
        lo, hi = max(b['a'][2], z0), min(b['b'][2], z1)
        if hi > lo: out.append(((b['b'][0] - b['a'][0]) * 1e-3, (hi - lo) * 1e-3, (b['b'][1] - b['a'][1]) * 1e-3))
    return out


def band(name, width, gap, parts):
    vol = sum(w * h * yl for w, h, yl in parts)
    A = width * gap - vol / LEN_Y - C.SMD * width
    front = sum(C.CD_PART * w * h for w, h, _ in parts) / max(1, len(parts)) * 3
    return dict(A=A, b=Branch(name, A, lam(LEN_Y, A / width), 0.5 + 1.0 + front / A + (throttle(F_BOTTOM) if name.startswith('Bo') else 0.0)))


def slice_(nm, S):
    """Web opening = the sink's own frontal area, so the slice air goes through the fins."""
    n = int((S['W'] + S['g']) // (S['t'] + S['g'])); A_f = (n - 1) * S['g'] * S['H']; sig = A_f / (S['W'] * S['H'])
    return sink_branch(nm, S['L'], S['W'], S['H'], S['t'], S['g'], sig, sig)


def system():
    zt = Z_LOGIC
    # The top band is baffled to the logic span (as in round 3): a +Y skin inlet over the logic and Orange Pi only, and a
    # thin rib (part of the top cover) along the logic's rear edge. Over pdn2 the band is closed at the +Y skin, so its
    # component face sits in still air (pdn2_face.h_still); open, the pdn2 face took most of the top-band air it does
    # not need (12 K margin) and left the logic short.
    zc = H.get('top_ceiling', 49.25)
    T = band('T top band', 0.112, TOP_GAP, frontal_parts('logic', zt, zc, True) + frontal_parts('opi', zt, zc, True))
    U = Branch('U logic back', 0.112 * 6e-3, lam(0.110, 6e-3), 1.5)
    Lb = Branch('Lb core back', 0.116 * 6e-3, lam(0.130, 6e-3), 1.5 + throttle(F_BOTTOM))
    Bo = band('Bo bottom band', 0.116 + 2 * 0.091, BOT_GAP, frontal_parts('pdn', -59.8, H['core_face'], False)
              + frontal_parts('breakout6', -59.8, H['core_face'], False) + frontal_parts('breakout6_front', -59.8, H['core_face'], False))
    XL, XC, XH = slice_('XL logic sink', C.LOGIC_SINK), slice_('XC core sink', C.PDN_SINK), slice_('XH pdn2 plate fins', C.PLATE)
    XC = Branch(XC.name, XC.A, XC.a, XC.K + throttle(F_CORE))
    XO = Branch('XO opi cooler', 0.030 * 0.015, lam(0.032, 0.015), 2.5)
    return dict(T=T, U=U, Lb=Lb, Bo=Bo, XL=XL, XC=XC, XH=XH, XO=XO)


def branches(s): return [s['T']['b'], s['U'], s['Lb'], s['Bo']['b'], s['XL'], s['XC'], s['XH'], s['XO']]


def solve(Q, s):
    dp, q = split(branches(s), Q)
    parts = dict(inlet=C.K_IN * 0.5 * RHO * (Q / A_IN) ** 2, channels=dp,
                 plenum_turn=1.5 * 0.5 * RHO * (Q / FAN_AREA) ** 2, exhaust=C.K_OUT * 0.5 * RHO * (Q / A_OUT) ** 2)
    return sum(parts.values()), parts, q


def op_point(s):
    lo, hi = 1e-5, 0.05
    for _ in range(40):
        Q = (lo + hi) / 2
        lo, hi = (Q, hi) if fan_p(FAN, Q, NF) > solve(Q, s)[0] else (lo, Q)
    return (lo + hi) / 2


def thermal(Q, q, s):
    out = {}
    qT, qU = q['T top band'], q['U logic back']
    vT, vU = qT / s['T']['A'], qU / s['U'].A
    # Orange Pi: upstream (+Y) of the logic sink in the box; own fan, maker rating not in COMPUTE.md
    qo = q['XO opi cooler']
    out['opi'] = dict(local_air_C=T_IN, cooler_L_s=qo * 1e3, cooler_rise_K=P_OPI / (RC * qo),
                      pass_basis='inlet air 35 C into its own fan cooler; no maker ambient limit on file')
    # logic: faces in T and U (both faces averaged, cooling.py form); its sink slice partly in the Orange Pi wake
    lx = BX['logic:sink']; ox = BX['opi:cooler']
    wake = max(0.0, min(lx['b'][0], ox['b'][0]) - max(lx['a'][0], ox['a'][0])) / (lx['b'][0] - lx['a'][0])
    qL = q['XL logic sink']; sk = fin_sink(qL, **C.LOGIC_SINK)
    h = (h_board(vT) + h_board(vU)) / 2
    pre = wake * P_OPI / (RC * (qo + qL))
    air = T_IN + P_LOGIC / (2 * RC * (qT + qU)) + pre
    room, binding, tp, pw = logic_room(h, sk['R'])
    out['logic'] = dict(v_top=vT, v_back=vU, h=h, sink_L_s=qL * 1e3, sink_R=sk['R'], opi_wake_share=wake, opi_preheat_K=pre,
                        local_air_C=air, allowed_air_C=room, binding=binding, margin_K=room - air, ceiling_C=T_IN + room - air)
    # core: sink peak = air + 10.52 + 15.6 R (cooling.py); 5.2 W board heat into Lb + Bo
    qC = q['XC core sink']; sp = fin_sink(qC, **C.PDN_SINK)
    peak = T_IN + 10.52 + P_PDN_SINK * sp['R']
    out['pdn'] = dict(sink_L_s=qC * 1e3, R=sp['R'], peak_C=peak, limit_C=85.0, margin_K=85 - peak, ceiling_C=T_IN + 85 - peak,
                      face_air_rise_K=(P_PDN - P_PDN_SINK) / (RC * (q['Lb core back'] + q['Bo bottom band'])))
    # pdn2: plate fins in their own slice; component face in the top band (forced, floored at the still-air value)
    qH = q['XH pdn2 plate fins']; pf = fin_sink(qH, **C.PLATE); R = C.R_SPREAD + pf['R']
    hf = PF.h_still()
    face_pre = 0.0                                  # still air over its own face; referred to inlet air (pdn2_face.py)
    part, case, allowed = PF.ceiling(R, hf)
    out['pdn2'] = dict(fins_L_s=qH * 1e3, R_plate=R, face_h=hf, binding=part, binding_case=case, allowed_air_C=allowed,
                       local_air_C=T_IN + face_pre, margin_K=allowed - T_IN - face_pre, ceiling_C=allowed - face_pre)
    out['outlet_C'] = T_IN + (P_LOGIC + P_PDN + P_OPI + P_PDN2) / (RC * Q)
    for k in ('logic', 'pdn', 'pdn2'): out[k]['pass'] = bool(out[k]['margin_K'] > 0)
    out['opi']['pass'] = True
    return out


def main():
    s = system(); Q = op_point(s)
    tot, parts, q = solve(Q, s); th = thermal(Q, q, s)
    res = dict(basis='35 C outside (D92); round-3 gross vent areas; bottom band and core back at the round-3 0.209 opening, core sink web at 0.302', Q_L_s=Q * 1e3, fan_Pa=fan_p(FAN, Q, NF),
               pressure_Pa=parts, flows_L_s={k: v * 1e3 for k, v in q.items()}, inlet_gross_mm2=A_IN * 1e6, exhaust_gross_mm2=A_OUT * 1e6,
               thermal=th, verdict={k: ('pass' if th[k]['pass'] else 'FAIL') for k in ('logic', 'pdn', 'pdn2', 'opi')},
               ceilings_C={k: th[k]['ceiling_C'] for k in ('logic', 'pdn', 'pdn2')},
               heat_W=dict(logic=P_LOGIC, pdn=P_PDN, opi=P_OPI, pdn2=P_PDN2, breakout=0.0), not_in_duct=dict(l2='head, 10 W'))
    (HERE / f'cooling2{SUF}.json').write_text(json.dumps(C.r3(res), indent=1))
    print(json.dumps(C.r3(dict(Q=res['Q_L_s'], fan_Pa=res['fan_Pa'], flows=res['flows_L_s'], verdict=res['verdict'], ceilings=res['ceilings_C'],
                                logic=th['logic'], pdn=th['pdn'], pdn2=th['pdn2'], outlet=th['outlet_C'])), indent=1))


if __name__ == '__main__':
    main()
