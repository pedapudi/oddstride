#!/usr/bin/env python3
"""PDN2 on a stock Fischer Elektronik SK 630 100 AL extrusion with the NF-A6x25 blowing along its fins.

usage (from electronics/):  tools/.venv/bin/python layout/pdn2/heatsink/sk630.py   -> heatsink/sk630.json

Same method as sink.py (fan curve, closed duct, laminar developing channels, fin efficiency, 2-D base with the air
warming along the flow) and as thermal.py / bare.py (the board's plate model), on the extrusion's geometry:
- Profile 59.69 x 15 mm, base 3.9 mm (TME's listing, as given in the brief; Fischer's own card could not be read).
  Fin count and thickness are NOT published anywhere we could reach. A first guess from common extrusion proportions,
  13 fins of 1.2 mm (gap 3.67), fails the check against the maker's own 5.6 K/W in still air: natural_check() gives
  8.5 K/W for it, because a 3.7 mm gap chokes natural convection over 100 mm. Profiles of 7 to 9 fins (gaps 5.7 to
  7.6 mm) give 5.7 to 5.8 K/W. The carried assumption is therefore 8 fins of 1.8 mm (gap 6.47), an edge fin at each
  side, evenly spaced. It is also the conservative one under forced air (fewer fins, less area). The 13-fin case
  stays as the optimistic bound. Measure on arrival and rerun.
- Board contact: the gap pad sits straight on the flat base (no raised faces), 0.8 mm compressed between 0.8 mm
  stop washers (pad 1.016 mm, 21 % strain). The sink overhangs the board's lower edge by 0.5 mm (board y 4.81..64.5), so window 4 keeps 1.5 mm of base beyond its copper.
- Duct: a printed shroud closes the fin tips (0.5 mm print clearance as the bypass) and turns the fan's 60 x 60
  face into the 59.69 x 11.1 fin inlet; loss K = 1.5 on the velocity in that inlet (the machined design's plenum
  allowance, +-50 %).
- The fan is at the board's x = 0 end, so the coolest air meets the buck windows first (x 10..39).
"""
import json, math, os, sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
E = HERE.parents[2]
sys.path[:0] = [str(E / 'tools'), str(E / 'layout'), str(E / 'layout/pdn2'), str(E / 'pdn2'), str(HERE)]
import sink as S

WIDTH, HEIGHT, BASE = 59.69, 15.0, 3.9
FINS, FIN_T = 8, 1.8                  # ASSUMED (not published where we could read it); see the docstring
PAD_C = 0.8                           # compressed pad = stop washer thickness (ISO 7093 M3, 0.8 mm)
Y_TOP = 64.5 - WIDTH                  # board y of the sink's top edge: 0.5 past the board's lower edge (window 4 margin)


class SK630:
    def __init__(self, fins=FINS, t=FIN_T, base=BASE):
        self.g, self.t, self.tb = None, t, base
        self.H = HEIGHT - base
        self.height = WIDTH
        self.field = (0.0, WIDTH)
        self.n = fins
        self.pitch = (WIDTH - t) / (fins - 1)
        self.gap = self.pitch - t
        self.A_ch = (fins - 1) * self.gap * self.H * 1e-6
        self.sigma = self.gap / self.pitch
        self.g = self.gap

    dp = S.Sink.dp
    h = S.Sink.h


def fin_centres(s=None):
    s = s or SK630()
    return [Y_TOP + s.t / 2 + k * s.pitch for k in range(s.n)]


def resistance(s, op, weights=None):
    """sink.resistance with the flow entering at board x = 0 (heat map mirrored in x) and the sink's rows starting at
    board y = Y_TOP; flat base: the 1-D term is the base only."""
    heat, mask = S.contact_map(weights=weights, height=s.height, top=-Y_TOP)
    heat = heat[:, ::-1]                 # base_fd's inlet is its last column: mirror so the inlet is board x = 0
    h = s.h(op['Q_fins'])
    T, eta, hp = S.base_fd(s, op['Q_fins'], h, heat)
    area = mask.sum() * 1e-6
    r1d = s.tb * 1e-3 / (S.K_AL * area)
    r = float((T * heat).sum() / heat.sum()) + r1d
    return dict(R_sink=r, h=h, eta=eta, v_fins=op['Q_fins'] / s.A_ch, air_rise_per_W=1 / (S.RHO * S.CP * op['Q_fins']),
                R_1d=r1d)


def sink_result(weights=None, weak=False, s=None):
    s = s or SK630()
    S.TIP_GAP = 0.5
    S.K_AL = 200.0                      # 6063-T5/T6 extrusion alloy (Fischer's profiles are AlMgSi0.5), about 200 W/mK
    fp = S.fan_p
    if weak:
        S.fan_p = lambda Q: fp(Q / 0.8)
    op = S.operating_point(s, duct_k=1.5, duct_area=WIDTH * s.H * 1e-6)
    S.fan_p = fp
    r = resistance(s, op, weights)
    return dict(fins=s.n, fin_t_mm=s.t, gap_mm=s.gap, pitch_mm=s.pitch, fin_height_mm=s.H, base_mm=s.tb,
                fan_flow_L_s=op['Q'] * 1e3, fin_flow_L_s=op['Q_fins'] * 1e3, bypass_L_s=op['Q_bypass'] * 1e3,
                array_dp_Pa=op['dp_array'], fin_velocity_m_s=r['v_fins'], h_W_m2K=r['h'], fin_efficiency=r['eta'],
                air_rise_K_per_W=r['air_rise_per_W'], R_1d_K_W=r['R_1d'], R_sink_K_W=r['R_sink'])


def natural_check(s=None):
    """Rough check against the maker's 5.6 K/W in still air (fins vertical, 100 mm tall, 25 C room, about 50 K rise):
    Bar-Cohen & Rohsenow optimum-spacing correlation for isothermal vertical channels, plus radiation from the
    envelope (anodised black is usual for the maker's figure; plain aluminium radiates little)."""
    s = s or SK630()
    L, b = .1, s.gap * 1e-3
    k, nu, pr = .0275, 1.75e-5, .71
    dT, Ta = 50., 298.
    ra = 9.81 / (Ta + dT / 2) * dT * b**4 / (nu * nu / pr) / L
    nu_b = (576 / ra**2 + 2.873 / math.sqrt(ra))**-.5
    h = nu_b * k / b
    area = 2 * s.H * 1e-3 * L * (s.n - 1) + (s.n - 1) * b * L
    m = math.sqrt(2 * h / (S.K_AL * s.t * 1e-3)); eta = math.tanh(m * s.H * 1e-3) / (m * s.H * 1e-3)
    g_conv = h * area * eta
    g_rad = .85 * 5.67e-8 * 4 * (Ta + dT / 2)**3 * (WIDTH * 1e-3 + 2 * HEIGHT * 1e-3) * L
    return dict(h=h, R_conv_K_W=1 / g_conv, R_with_black_radiation_K_W=1 / (g_conv + g_rad), maker_K_W=5.6)


_SOLVED = None


def board(R, R_machined, R_13, vin=58.8):
    """Board model at 150 W and `vin`: pad straight on the flat base (no raised face), R from the sink."""
    import bare
    import d84_thermal
    from replace_150w import CONTACTS
    from buck_analysis import losses
    from ramped_input import input_heat
    global _SOLVED
    bare.SCRATCH = Path(os.environ.get('BARE_SCRATCH', '/tmp'))
    _SOLVED = _SOLVED or bare.solve_board()      # the copper solve does not depend on the case
    b, spec, copper, sha = _SOLVED
    tgp = lambda t: .41*.0254**2 - .001016*.90/5 + t*1e-3/10     # TGP 10000ULM at thickness t mm, its contact term
    margin_amps = next(p['amps'] for x in spec['dc'] if x['net'] == 'BUCK_RAW' for p in x['paths'])
    k = 12.5 / (7.69 + 55 / 11.53)
    logic, ext = 7.69 * k, 55 / 11.53 * k
    parts = losses(12.5, vin, slow_miller=True, winding_c=115) | input_heat(vin, 12.5)
    parts.update(U_LOGIC_EFUSE=logic**2 * .0045, U_USBC_EFUSE=ext**2 * .0045, C_RAW_2=.1)
    q = copper * (12.5 / margin_amps)**2
    out = dict(board_sha256=sha)
    for name, imp, r in (('SK 630, pad 0.8 mm on the flat base', tgp(PAD_C), R),
                         ('SK 630 if it has 13 fins of 1.2 mm', tgp(PAD_C), R_13),
                         ('machined, pad 0.914 mm on raised faces (same code and losses)', tgp(.914) + S.RAISE * 1e-3 / 167, R_machined)):
        m = d84_thermal.PlateModel(b, spec, mask_impedance=[(rc, imp) for rc in CONTACTS])
        m.fet_jc = {'Q_BUCK_HS': 1.5, 'Q_BUCK_LS': .7, 'Q_OVP_FWD': .7, 'Q_OVP_FWD_2': .7}
        res = {}
        for amb in (40., 50.3):
            heat = m.source(parts, q)
            cold = m.solver.solve(heat)
            g = m.plate_g @ (1 - m.plate_fraction)
            plate_rise = r * (m.plate_g @ cold) / (1 + r * g)
            t = amb + cold + m.plate_fraction * plate_rise

            def land(ref):
                cover, _ = m.part_cells(ref)
                return float(max(t[:m.n][cover > 0]))
            res[amb] = dict(R_K_W=r, heat_w=float(heat.sum()), contact_face_c=amb + float(plate_rise),
                            fet_junctions_c=m.junctions(t, parts), board_peak_c=float(t.max()),
                            winding_c=land('L_BUCK') + 18 * parts['L_BUCK'], tmp1075_land_c=land('U_BUCK_TEMP'))
        out[name] = res
    return out


def main():
    res = dict(assumed=dict(fins=FINS, fin_t_mm=FIN_T, note='fin count and thickness not published where we could read; measure on arrival'),
               sink=sink_result(), sink_fan_20pct_weak=sink_result(weak=True), natural_check=natural_check(),
               sensitivity={f'{n} fins x {t} mm': dict(R_sink_K_W=sink_result(s=SK630(n, t))['R_sink_K_W'],
                                                       natural_K_W=natural_check(SK630(n, t))['R_with_black_radiation_K_W'])
                            for n, t in ((7, 2.0), (8, 1.8), (9, 1.6), (10, 1.5), (11, 1.4), (13, 1.2))},
               fin_centres_board_y=fin_centres())
    machined = json.loads((HERE / 'thermal.json').read_text())['sink']['R_K_W']
    for vin in (58.8, 42.):
        res[f'board_150W_{vin:g}V'] = board(res['sink']['R_sink_K_W'], machined,
                                            res['sensitivity']['13 fins x 1.2 mm']['R_sink_K_W'], vin)
    (HERE / 'sk630.json').write_text(json.dumps(res, indent=1, default=float) + '\n')
    print(json.dumps({k: v for k, v in res.items() if not k.startswith('board_150W')}, indent=1, default=float))
    for n, c in ((f'{v} {n}', c) for v in ('board_150W_58.8V', 'board_150W_42V') for n, c in res[v].items()):
        if isinstance(c, dict):
            for a, x in c.items():
                j = x['fet_junctions_c']
                print(n, a, f"R {x['R_K_W']:.2f} HS {j['Q_BUCK_HS']:.1f} LS {j['Q_BUCK_LS']:.1f} surf {x['board_peak_c']:.1f} "
                      f"wind {x['winding_c']:.1f} tmp {x['tmp1075_land_c']:.1f} face {x['contact_face_c']:.1f}")


if __name__ == '__main__':
    main()
