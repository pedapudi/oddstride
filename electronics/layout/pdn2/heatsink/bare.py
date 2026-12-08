#!/usr/bin/env python3
"""PDN2 without a heatsink: does a robot without the Jetson need one?

usage (from electronics/):  tools/.venv/bin/python layout/pdn2/heatsink/bare.py   -> heatsink/bare.json

Board model: layout/copper_weight.py's mounted_pdn2 (d84_thermal.PlateModel on the current board, post.py's
routed-copper loss map scaled by current squared, the same FET junction terms), with no plate. Heat leaves through
both board faces to the bay air: the component face (top layer cells) and the back face (bottom layer cells).

Face coefficient, per cell, from the physics rather than a fixed 10 W/m2K:
- natural convection, vertical plate (chassis E holds PDN2 upright, 64.3 mm tall): Churchill-Chu laminar form,
  air properties at the film temperature, on the face's area-mean rise;
- forced convection where the bay moves air past the board: laminar flat plate, Nu = 0.664 Re^1/2 Pr^1/3 over the
  run length, combined with natural convection as (h_f^3 + h_n^3)^1/3;
- radiation to surroundings at the bay air temperature, linearised on the cell's own temperature:
  eps sigma (Ts^2 + Ta^2)(Ts + Ta); solder mask 0.9, the bare copper of the four back windows 0.1.
The coefficients depend on the temperatures, so the solve iterates until they settle.

Losses: pdn2/buck_analysis.losses (slow-switching corner, 115 C winding) and ramped_input.input_heat at the
robot's load and battery voltage, both eFuses at 4.5 mOhm with each outlet's own current, C_RAW_2 0.1 W.
"""
import json, math, os, sys
from pathlib import Path

import numpy as np
from scipy import sparse

HERE = Path(__file__).resolve().parent
E = HERE.parents[2]
TOOLS = E / 'tools'
sys.path[:0] = [str(TOOLS), str(E / 'layout'), str(E / 'layout/pdn2'), str(E / 'pdn2'), str(HERE)]

PCB = Path('/home/sunil/git/oddstride/electronics/tools/out/pdn2/pdn2.kicad_pcb')
SCRATCH = Path(os.environ.get('BARE_SCRATCH', '/tmp'))

SIGMA = 5.670e-8
HEIGHT = .0643        # board edge to edge in its upright position (m): the natural-convection run
LENGTH = .1005        # board length (m): the run for air driven along it


def air(t_c):
    """Dry air near 1 atm, 0-120 C: conductivity, kinematic viscosity, Prandtl (linear fits to table values)."""
    k = .0243 + 7.1e-5 * t_c
    nu = 1.33e-5 + 8.9e-8 * t_c + 9e-11 * t_c * t_c
    return k, nu, .71


def h_natural(rise, ambient):
    if rise <= 0:
        return 0.
    film = ambient + rise / 2
    k, nu, pr = air(film)
    ra = 9.81 / (film + 273.15) * rise * HEIGHT**3 / (nu * nu / pr)
    nu_l = .68 + .670 * ra**.25 / (1 + (.492 / pr)**(9 / 16))**(4 / 9)
    return nu_l * k / HEIGHT


def h_forced(v, run, rise, ambient):
    if not v:
        return 0.
    k, nu, pr = air(ambient + rise / 2)
    return .664 * math.sqrt(v * run / nu) * pr**(1 / 3) * k / run


def solve_board():
    os.chdir(TOOLS)
    import post
    captured = {}
    unmounted = post.thermal_check

    def capture(board, spec, copper, part_heat):
        captured.update(board=board, spec=spec, copper=copper)
        return unmounted(board, spec, copper, part_heat)
    post.thermal_check = capture
    sys.argv = ['post.py', 'out/pdn2', '--spec', str(E / 'layout/pdn2/post-spec.json'), '--out',
                str(SCRATCH / 'bare-post.json'), '--no-map', '--pcb', str(PCB)]
    post.main()
    return captured['board'], captured['spec'], captured['copper'], post.hashfile(PCB)


def main():
    import d84_thermal
    from replace_150w import CONTACTS
    from buck_analysis import losses
    from ramped_input import input_heat
    board, spec, copper, sha = solve_board()
    grabbed = []
    real = d84_thermal.splu
    d84_thermal.splu = lambda a, **kw: (grabbed.append(a), real(a, **kw))[1]
    pad = .41*.0254**2 - .001016*.90/5 + .001016*.90/10
    m = d84_thermal.PlateModel(board, spec, mask_impedance=[(r, pad) for r in CONTACTS])
    d84_thermal.splu = real
    m.fet_jc = {'Q_BUCK_HS': 1.5, 'Q_BUCK_LS': .7, 'Q_OVP_FWD': .7, 'Q_OVP_FWD_2': .7}
    n = m.n
    lap = grabbed[0] - sparse.diags(m.air_g + m.plate_g)       # conduction only
    cell_area = m.frac[m.domain] * m.area
    eps_back = np.where(m.contact[m.domain] > 0, .1, .9)
    eps_top = np.full(n, .9)
    margin_amps = next(p['amps'] for x in spec['dc'] if x['net'] == 'BUCK_RAW' for p in x['paths'])

    def loads(vin, logic, ext):
        amps = logic + ext
        h = losses(amps, vin, slow_miller=True, winding_c=115) | input_heat(vin, amps)
        h.update(U_LOGIC_EFUSE=logic**2 * .0045, U_USBC_EFUSE=ext**2 * .0045, C_RAW_2=.1)
        return h, copper * (amps / margin_amps)**2

    def run(ambient, parts, q, flow):
        """flow: (velocity m/s, run length m) of the air moving past both faces; (velocity, run, cells) for a jet over
        the given component-face cells only, the rest in still air; or None for still air."""
        heat = m.source(parts, q)
        rise = np.zeros(6 * n)
        ta = ambient + 273.15
        for _ in range(40):
            top, back = rise[:n], rise[-n:]
            g = np.zeros(6 * n)
            hs = []
            for k, (face, eps) in enumerate(((top, eps_top), (back, eps_back))):
                mean = float((face * cell_area).sum() / cell_area.sum())
                hn = h_natural(mean, ambient)
                hf = h_forced(*flow[:2], mean, ambient) if flow else 0.
                if flow and len(flow) == 3:     # the jet reaches only its footprint on the component face
                    hf = hf * flow[2] if k == 0 else 0.
                hc = (hn**3 + hf**3)**(1 / 3)
                ts = ta + face
                hr = eps * SIGMA * (ts * ts + ta * ta) * (ts + ta)
                (g[:n] if k == 0 else g[-n:])[:] = (hc + hr) * cell_area
                hs.append(dict(convection_w_m2k=float(np.max(hc)), natural_w_m2k=hn, forced_w_m2k=float(np.max(hf)),
                               radiation_mean_w_m2k=float((hr * cell_area).sum() / cell_area.sum()),
                               mean_rise_k=mean))
            new = sparse.linalg.spsolve((lap + sparse.diags(g)).tocsc(), heat)
            done = np.abs(new - rise).max() < .01
            rise = new
            if done:
                break
        t = ambient + rise

        def land(ref):
            cover, _ = m.part_cells(ref)
            return float(max(t[:n][cover > 0]))
        conv = float((g[:n] * rise[:n]).sum() + (g[-n:] * rise[-n:]).sum())
        return dict(ambient_c=ambient, heat_w=float(heat.sum()), faces=dict(component=hs[0], back=hs[1]),
                    convected_w=conv, board_peak_c=float(t.max()),
                    fet_junctions_c=m.junctions(t, parts), winding_c=land('L_BUCK') + 18 * parts['L_BUCK'],
                    tmp1075_land_c=land('U_BUCK_TEMP'), reservoir_land_c=land('C_BUCK_IN'),
                    raw_cap_land_c=max(land(f'C_RAW_{i}') for i in (1, 2, 3)))

    # Each robot's worst 12 V load (A at the outlets). Logic board 6.02 A with both 15 W camera ports, the Orange Pi
    # port, ARGB and every module at its peak, at 11.4 V (logic/CHANGES.md 12 V budget). Fans: Tinfox's fitted three
    # at maker power (NF-F12 iPPC-3000 3.6 W, NF-A6x25 0.96 W, NF-A4x20 0.6 W) at 11.4 V; the outlet bound is four
    # 5 W fans (the logic board's two headers). One lidar at a time: the L2 at 10 W on 12V EXT (11.53 V) is the
    # worse of the two (the C1 runs from the logic board's 5 V). The Jetson is capped at 45 W on 12V EXT (D93).
    l2 = 10 / 11.53
    robots = {
        'Tinfox (Orange Pi, L2, its three fans)': (6.02 + 5.16 / 11.4, l2),
        'Agile robots, logic outlet bound (four 5 W fans) + L2': (6.02 + 20 / 11.4, l2),
        'Heavy robots: logic bound + Jetson 45 W + L2': (6.02 + 20 / 11.4, (45 + 10) / 11.53),
    }
    # A 25 x 25 x 10 mm 12 V fan held at the board's x = 0 edge, axis along +x, its lower edge at the component face,
    # blowing across the controller, the two buck MOSFETs and the shunt into the inductor's side (x 0..32, the fan's
    # 25 mm width centred on the MOSFETs, y 32.5..57.5). The jet reaches the board between the parts; under a package
    # the board is covered, and the package's plastic top passes little (below), so those cells get no jet.
    # Fan: Orion OD2510-12MB02A, 2.2 CFM (1.04 L/s) free air, 0.17 inH2O (42 Pa) shut-off, 10,000 rpm (distributor
    # figures). Across an open board its only resistance is the exit, so it runs near free air, about 0.9 L/s; through
    # the 320 mm2 annulus (23 mm blades, 11 mm hub) that is about 2.8 m/s at the exit. Taken over the footprint: 2.0 m/s
    # mean (the jet spreads and the hub's wake is slow), laminar flat-plate average over the 32 mm run (the swirling,
    # turbulent jet would do better; no credit taken).
    from shapely.geometry import box as _box, Point
    blocked = [_box(24.6, 37.71, 32.05, 43.44), _box(24.6, 45.41, 32.05, 51.14), _box(12.93, 41.88, 17.12, 47.07),
               _box(24.25, 53.0, 32.0, 56.95), _box(32.18, 35.18, 59.77, 63.77)]   # HS, LS, controller, shunt, inductor
    ys, xs = np.nonzero(m.domain)
    jet = np.zeros(n)
    for k, (iy, ix) in enumerate(zip(ys, xs)):
        x, y = board.xy_of(iy, ix, m.h)
        jet[k] = 0 <= x <= 32 and 32.5 <= y <= 57.5 and not any(b.contains(Point(x, y)) for b in blocked)
    res_jet_mm2 = float(jet.sum() * m.area * 1e6)
    flows = {'still air': None, '25 mm fan on the buck, else still air': (2.0, .032, jet), 'belly-fan bay flow 0.5 m/s': (.5, HEIGHT), 'booster 60 along the faces 1.3 m/s': (1.3, LENGTH)}
    res = dict(board=str(PCB), board_sha256=sha, margin_amps=margin_amps, jet_footprint_mm2=res_jet_mm2, robots={})
    for name, (logic, ext) in robots.items():
        r = res['robots'][name] = dict(logic_a=logic, ext_a=ext, amps=logic + ext, watts_12v=12 * (logic + ext), cases={})
        for vin in (30., 42., 58.8):
            parts, q = loads(vin, logic, ext)
            r[f'part_heat_{vin:g}V_w'] = float(sum(parts.values()) + q.sum())
            for fname, flow in flows.items():
                for amb in (40., 50.3):
                    r['cases'][f'{vin:g} V, {fname}, {amb:g} C'] = run(amb, parts, q, flow)
    # the full 150 W rating at 58.8 V, as the heavy-robot reference (outlets split as at the rating)
    k = 12.5 / (7.69 + 55 / 11.53)
    parts, q = loads(58.8, 7.69 * k, 55 / 11.53 * k)
    full = res['robots']['150 W rating, 12.5 A at 58.8 V'] = {'amps': 12.5, 'watts_12v': 150., 'cases': {},
                                                              'part_heat_58.8V_w': float(sum(parts.values()) + q.sum())}
    for fname, flow in flows.items():
        for amb in (40., 50.3):
            full['cases'][f'58.8 V, {fname}, {amb:g} C'] = run(amb, parts, q, flow)
    (HERE / 'bare.json').write_text(json.dumps(res, indent=1, default=float) + '\n')
    for name, r in res['robots'].items():
        print(f"== {name}: {r['amps']:.2f} A, {r['watts_12v']:.0f} W, " +
              ', '.join(f'{k} {v:.2f}' for k, v in r.items() if k.startswith('part_heat')))
        for c, x in r['cases'].items():
            j = x['fet_junctions_c']
            f = x['faces']
            print(f"  {c:48s} HS {j['Q_BUCK_HS']:6.1f} LS {j['Q_BUCK_LS']:6.1f} OVP {j['Q_OVP_FWD']:5.1f}/{j['Q_OVP_FWD_2']:5.1f} "
                  f"surf {x['board_peak_c']:6.1f} wind {x['winding_c']:6.1f} tmp {x['tmp1075_land_c']:5.1f} "
                  f"heat {x['heat_w']:5.2f} hc {f['component']['convection_w_m2k']:.1f}/{f['back']['convection_w_m2k']:.1f} "
                  f"hr {f['component']['radiation_mean_w_m2k']:.1f}/{f['back']['radiation_mean_w_m2k']:.1f}")


if __name__ == '__main__':
    main()
