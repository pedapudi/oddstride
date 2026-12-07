"""Air paths for chassis E (shoulder extension, 120 x 25 belly inlet, PDN2 upright). Lumped estimate, not CFD:
the bay is one pressure node; each fan's curve meets the resistance of its own path. Writes fans_e.json, the fan
envelopes the CAD agent reads, and the flows each heat source sees.
   ../../../.venv/bin/python fans_e.py"""
import json
from math import sqrt
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
RHO, CP = 1.2, 1005.0
RC = RHO * CP
def q(pa):  # dynamic pressure helper
    return 0.5 * RHO * pa ** 2

# ---- fan curves (Q in m3/s, p in Pa)
MMH2O = 9.807
def curve_pts(pts):
    Q = np.array([a / 3600 for a, _ in pts]); P = np.array([b * MMH2O for _, b in pts])
    o = np.argsort(Q)
    return lambda x, s=1.0: float(np.interp(x / s, Q[o], P[o]) * s * s)     # fan laws at speed fraction s
def curve_lin(qmax_m3h, pmax_mm):
    return curve_pts([(0, pmax_mm), (qmax_m3h, 0)])
FANS = {
    'NF-F12 industrialPPC-3000 PWM': dict(size=120, depth=25, curve=curve_lin(186.7, 7.63), amps=0.30, watts=3.6,
                                          curve_basis='linear between maker max flow and max pressure (E)'),
    'NF-A6x25 PWM': dict(size=60, depth=25, curve=curve_pts([(20.1, 0), (15.9, .12), (11.2, .81), (6.3, 1.48), (0, 1.96)]),
                         amps=0.08, watts=0.96, curve_basis='maker curve points (cooling/REPORT.md section 3)'),
    'NF-A4x20 PWM': dict(size=40, depth=20, curve=curve_lin(9.4, 2.26), amps=0.05, watts=0.46,
                         curve_basis='linear between maker max flow and max pressure (E); current from 0.46 W typical (E)'),
}
def solve(fan, s, system, lo=1e-6, hi=0.08):
    f = FANS[fan]['curve']
    for _ in range(80):
        m = (lo + hi) / 2
        if f(m, s) > system(m): lo = m
        else: hi = m
    return lo, system(lo)

HEAT = dict(logic=16.6, core=20.8, pdn2=19.0, opi=7.0)    # W, cooling2.py basis
T_IN = 35.0                                            # D92 design inlet

# ---- outlets (open area = gross x ribs 0.9 x insect mesh 0.6; Cd 0.65), mm
def opening(gross_mm2, open_frac=0.54, cd=0.65):
    return dict(gross=gross_mm2, open=gross_mm2 * open_frac, cd=cd)
OUT = {
    'left mid window':   dict(opening(84 * 48), box=dict(x=(-44, 40), z=(0, 48), side='+y')),
    'left front window': dict(opening(68 * 23), box=dict(x=(50, 118), z=(31, 54), side='+y')),
    'right front window': dict(opening(68 * 23), box=dict(x=(50, 118), z=(31, 54), side='-y')),
    'lid front windows': dict(opening(2 * 23 * 20), box=dict(x=(161, 174), y='|y| 46..69', z=(50, 72), side='+x')),
}
R_OUT_PDN2 = dict(opening(84 * 60), box=dict(x=(-44, 40), z=(-10, 50), side='-y'))   # fed only by the PDN2 fin channel
def out_flow(p, o):
    return o['cd'] * o['open'] * 1e-6 * sqrt(2 * max(p, 0) / RHO)

# ---- main stream: belly fan -> filter -> floor opening -> core parts layer -> bay -> outlets
A_FAN = 0.120 ** 2
K_FILTER = 5.0                      # woven screen 45 % open on the fan face (Idelchik form), approach velocity
A_FLOOR = 0.116 * 0.090             # floor opening e_open_hx/hy
A_CORE_END = 2 * 0.022 * 0.130 * 0.7  # both core ends: 20.5 parts + 1.5 air, 30 % blocked by parts (E)
K_CORE = 2.0                        # turn under the board, part drag and exit (E)
def p_bay_of(qout):                 # bay pressure that pushes qout through the bay outlets
    a = sum(o['cd'] * o['open'] * 1e-6 for o in OUT.values())
    return RHO / 2 * (qout / a) ** 2
def main_system(Q, q_pdn2_out=0.0):
    return (K_FILTER * q(Q / A_FAN) + 0.5 * q(Q / A_FLOOR) + K_CORE * q(Q / A_CORE_END)
            + p_bay_of(max(Q - q_pdn2_out, 0)))

# ---- PDN2 booster: bay -> 60 fan -> fin channel -> right window (ambient) and component side -> bay
MU = 1.85e-5
FIN_GAP, FIN_OPEN, L_PDN2 = 2.5e-3, 0.5, 0.098   # fin gap and open share assumed (E); length e_pdn2_l
A_FIN = 0.019 * 0.076 * FIN_OPEN
A_COMP = 0.022 * 0.076 * 0.7
def fin_dp(qf):
    v = qf / A_FIN
    return 12 * MU * L_PDN2 * v / FIN_GAP ** 2 + 1.5 * q(v)
def comp_dp(qc):
    return 2.0 * q(qc / A_COMP)
def pdn2_split(p):                  # flow through fins (to ambient via the right window, + bay pressure) and parts side
    lo, hi = 0.0, 0.01
    def qfin(p_avail):
        a, b = 0.0, 0.01
        for _ in range(60):
            m = (a + b) / 2
            if fin_dp(m) + RHO / 2 * (m / (R_OUT_PDN2['cd'] * R_OUT_PDN2['open'] * 1e-6)) ** 2 < p_avail: a = m
            else: b = m
        return a
    def qcomp(p_avail):
        return A_COMP * sqrt(max(p_avail, 0) / (2.0 * 0.5 * RHO))
    return qfin, qcomp

def run():
    R = {}
    # belly fan speed for about 12 L/s: bay rise near 5 K with the boards and fans (D92 bay about 40 C)
    q_target = 0.012
    s = 0.3
    while True:
        Q0, p0 = solve('NF-F12 industrialPPC-3000 PWM', s, lambda Q: main_system(Q, 0.0015))
        if Q0 >= q_target or s >= 1.0: break
        s += 0.01
    pb = p_bay_of(Q0 - 0.0015)
    # PDN2 booster at full speed, drawing at bay pressure
    qfin, qcomp = pdn2_split(0)
    f2 = FANS['NF-A6x25 PWM']['curve']
    best = None
    for p_fan in np.linspace(0, 19.2, 400):
        Qf = qfin(p_fan + pb); Qc = qcomp(p_fan)
        if best is None or abs(Qf + Qc - (lambda pp: 0)(0) - 0) >= 0:
            if f2(Qf + Qc) <= p_fan:
                best = (p_fan, Qf, Qc); break
    p2, Qfin, Qcomp = best
    # recompute the main stream with the real PDN2 window outflow
    Q0, p0 = solve('NF-F12 industrialPPC-3000 PWM', s, lambda Q: main_system(Q, Qfin))
    pb = p_bay_of(Q0 - Qfin)
    # logic sink: 40 mm fan blowing up into the fins; the air leaves both open fin ends
    A_SINK_EXIT = 2 * 0.0415 * 0.0155 * 0.5
    sink_sys = lambda Qs: 3.0 * q(Qs / A_SINK_EXIT)
    Qs, ps = solve('NF-A4x20 PWM', 1.0, sink_sys)
    v_sink = Qs / A_SINK_EXIT
    # flows the bay pressure drives through each outlet
    flows = {k: out_flow(pb, o) for k, o in OUT.items()}
    # heat sources and their air
    dT_core = HEAT['core'] / (RC * Q0)
    t_after_core = T_IN + dT_core
    mid = 0.065 * 0.092                         # bay above the core: z -16..49, y -25..67
    rear = Q0 / 2
    fan_w = 3.6 + 0.96 + 0.46
    dT_bay = (sum(HEAT.values()) + fan_w) / (RC * Q0)
    pdn2_air = t_after_core + HEAT['opi'] * 0.3 / (RC * rear)
    R['belly fan'] = dict(model='NF-F12 industrialPPC-3000 PWM', speed_fraction=round(s, 2),
                          flow_L_s=round(Q0 * 1e3, 2), pressure_Pa=round(p0, 1), bay_pressure_Pa=round(pb, 1))
    R['pdn2 booster'] = dict(model='NF-A6x25 PWM', flow_L_s=round((Qfin + Qcomp) * 1e3, 2), pressure_Pa=round(p2, 1),
                             fin_flow_L_s=round(Qfin * 1e3, 2), fin_speed_m_s=round(Qfin / A_FIN, 2),
                             parts_side_L_s=round(Qcomp * 1e3, 2))
    R['logic sink fan'] = dict(model='NF-A4x20 PWM', flow_L_s=round(Qs * 1e3, 2), pressure_Pa=round(ps, 1),
                               fin_exit_speed_m_s=round(v_sink, 2))
    R['outlet flows_L_s'] = {k: round(v * 1e3, 2) for k, v in flows.items()} | {'right PDN2 window': round(Qfin * 1e3, 2)}
    R['air'] = {
        'core parts layer, at the board ends (m/s)': round(Q0 / A_CORE_END, 2),
        'rear and front rise past the breakouts (m/s)': round(rear / (0.032 * 0.134), 2),
        'core sink, bay above the core (m/s)': round(rear / mid, 2),
        'logic underside, front windows (m/s)': round((flows['left front window'] + flows['right front window'])
                                                      / (2 * 0.068 * 0.016), 2),
        'logic top face, to the lid front windows (m/s)': round(flows['lid front windows'] / (0.110 * 0.015), 2),
    }
    R['temperatures_C'] = dict(inlet=T_IN, core_parts=round(t_after_core, 1), pdn2_air=round(pdn2_air, 1),
                               logic_air=round(t_after_core, 1), bay_mixed_out=round(T_IN + dT_bay, 1))
    R['ceilings_C'] = dict(logic=55.5, pdn=51.4, pdn2=50.3,
                           note='D92 ceilings are outside-air limits at the specified cooling; compared here with each '
                                'board\'s own local air, which is the stricter reading')
    R['basis'] = ('lumped estimate: bay one pressure node; outlets open area = gross x 0.9 ribs x 0.6 insect mesh, Cd 0.65; '
                  'inlet woven filter 45 % open K 5; core parts layer 30 % blocked, K 2; PDN2 fins 2.5 mm gap, 50 % open; '
                  'heat logic 16.6, core 20.8, PDN2 19.0, Orange Pi 7.0 W plus the fans at their maker power')
    R['headers'] = {'FAN 1': ['belly 120 (0.30 A)'], 'FAN 2': ['PDN2 booster 60 (0.08 A)', 'logic sink 40 (about 0.05 A, E)'],
                    'hold_A': 1.02, 'spare': 'FAN 1 second position (a future Jetson bay fan)'}
    R['envelopes'] = [
        dict(name='Belly fan', model='NF-F12 industrialPPC-3000 PWM', size=[120, 120, 25], centre=[0, 0, -63.0],
             axis='+z', flow='in: up through the floor opening into the core parts layer',
             grille='pod underside, 120 x 120 behind a woven filter, about 6,500 mm2 open', header='FAN 1'),
        dict(name='PDN2 booster', model='NF-A6x25 PWM', size=[25, 60, 60], centre=[-74.5, -36.5, 19.0],
             axis='+x', flow='booster: draws from the rear rise under the deck, blows along the PDN2 fins (y -67..-47) '
             'and parts side (y -47..-25)', grille='none (internal); held in a pocket moulded into the tub rear-right corner, inserted from above before the deck; shroud lip from y -6.5 to the PDN2 parts face at y -25',
             header='FAN 2'),
        dict(name='Logic sink fan', model='NF-A4x20 PWM', size=[40, 40, 20], centre=[69.5, -23.0, 21.3],
             axis='+z', flow='booster: draws from the front rise, blows up into the logic 5 V sink fins '
             '(x 54.5..93, y -43.5..-2, z 31.3..46.8); screwed to the fin tips so it comes out with the logic board; air leaves both fin ends', grille='none (internal)', header='FAN 2'),
    ]
    R['outlets'] = {k: dict(gross_mm2=o['gross'], open_mm2=round(o['open']), **o['box']) for k, o in OUT.items()}
    R['outlets']['right PDN2 window'] = dict(gross_mm2=R_OUT_PDN2['gross'], open_mm2=round(R_OUT_PDN2['open']),
                                             **R_OUT_PDN2['box'])
    R['outlets']['replaces'] = 'e_vent slots (9 x 4 x 22 per flank)'
    json.dump(R, open(HERE / 'fans_e.json', 'w'), indent=1)
    print(json.dumps({k: v for k, v in R.items() if k not in ('envelopes', 'outlets')}, indent=1))

run()
