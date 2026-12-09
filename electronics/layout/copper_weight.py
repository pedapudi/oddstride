#!/usr/bin/env python3
"""Copper-weight check for PDN2 and the logic board: post.py's routed-copper solve plus the mounted thermal model.

usage (from electronics/tools):
  ../layout/copper_weight.py spec pdn2|logic           write layout/<board>/post-spec.json from the design sources
  ../layout/copper_weight.py run pdn2|logic TAG [--pcb FILE]
      solve the board (or a copy) and write layout/<board>/copper/TAG-post.json and TAG-mounted.json
  ../layout/copper_weight.py restack FILE OUTER_OZ INNER_OZ
      rewrite a .kicad_pcb stackup (common.stack: dielectric scaled to keep 1.6 mm)

Loads. PDN2: the buck at its 12.5 A rating, split as pdn2/verify.py does (logic outlet 7.69 A, 12V EXT
55 W / 11.53 V = 4.77 A). D3 margins give the copper-check currents: +20 % on the modelled logic peak,
+10 % on the fixed accessory load (9.228 + 5.247 = 14.475 A raw). Buck branch RMS currents follow the duty
and triangular ripple over 30-58.8 V. Heat sources are pdn2/buck_analysis.losses and ramped_input.input_heat
at 58.8 V. Logic: the loads of logic/power_check.py, +20 % on estimated loads and +10 % on the fixed 3 A
USB-C loads and the fitted fans.

Mounted models. PDN2: d84_thermal.PlateModel with the four contact windows of replace_150w.CONTACTS, the
P38 gap pad and spreader, and 1.9 K/W from plate to bay air; the copper loss map is scaled from the margin
current to the rated current. Logic: land_thermal (L69: 41.5 x 38.5 mm land, 1 mm 3 W/mK pad, 3.67 K/W fin
sink at 3 m/s); XIAO module power is spread over each module body. Both are linear; absolute temperatures
depend on contact pressure, airflow and the loss estimates.
"""
import csv, json, math, os, re, sys
from pathlib import Path

import numpy as np

TOOLS = Path(__file__).resolve().parents[1] / 'tools'
E = TOOLS.parent
sys.path[:0] = [str(TOOLS)]


def spec_pdn2():
    sys.path[:0] = [str(E / 'pdn2')]
    from buck_analysis import losses
    from ramped_input import input_heat

    def path(name, source, sink, amps, **options):
        return dict(name=name, source=source.split(), sink=sink.split(), amps=amps, **options)

    def net(name, *paths):
        return dict(net=name, paths=list(paths))

    def pads(ref, ns):
        return ' '.join(f'{ref}.{n}' for n in ns)

    ef_in = lambda ref: pads(ref, [1, 2, 3, 16, 25])
    ef_out = lambda ref: pads(ref, range(17, 25))
    hs = 'Q_BUCK_HS.5'; shunt = 'R_BUCK_CS.2'
    ls_source = 'Q_BUCK_LS.1 Q_BUCK_LS.2 Q_BUCK_LS.3'
    dis_source = 'Q_OVP_FWD.1 Q_OVP_FWD.2 Q_OVP_FWD.3 Q_OVP_FWD_2.1 Q_OVP_FWD_2.2 Q_OVP_FWD_2.3'   # two in parallel, equal share
    ceramics = lambda n: ' '.join(f'C_BUCK_HF_{i}.{n}' for i in range(1, 8))
    logic = round(7.69 * 1.2, 3); ext = round(55 / 11.53 * 1.1, 3); out = logic + ext
    # Branch RMS currents at the margin load (link at 30 V; switch legs at their worst duty over 30-58.8 V).
    dc = [
        net('VBAT_AUX', path('link-to-buck', 'J_LINK_PWR.1', hs, 6.32)),
        net('VBAT_AUX', path('input-ceramics-to-high-side', ceramics(1), hs, 8.11, source_split='equal')),
        net('BUCK_SW', path('low-side-switch-to-inductor', 'Q_BUCK_LS.5', 'L_BUCK.1', 13.11)),
        net('BUCK_SW', path('high-side-switch-to-inductor', 'Q_BUCK_HS.1 Q_BUCK_HS.2 Q_BUCK_HS.3', 'L_BUCK.1', 9.24)),
        net('BUCK_LS_SOURCE', path('low-side-to-shunt', ls_source, 'R_BUCK_CS.1', 13.11)),
        net('BUCK_RAW', path('inductor-to-disconnect', 'L_BUCK.2', 'Q_OVP_FWD.5 Q_OVP_FWD_2.5', round(out, 3), sink_split='equal')),
        net('+12V_SUP', path('disconnect-to-logic-eFuse', dis_source, ef_in('U_LOGIC_EFUSE'), logic, source_split='equal'),
            path('disconnect-to-ext-eFuse', dis_source, ef_in('U_USBC_EFUSE'), ext, source_split='equal')),
        net('GND', path('buck-to-link', shunt, 'J_LINK_PWR.2', 6.32),
            path('logic-outlet-return', 'J_UMBILICAL_PDN.2', shunt, logic),
            path('ext-outlet-return', 'J_PDN_EXT_XT30.2', shunt, ext)),
        net('GND', path('shunt-to-input-ceramics', shunt, ceramics(2), 8.11, sink_split='equal')),
        net('+12V_LOGIC', path('logic-eFuse-to-outlet', ef_out('U_LOGIC_EFUSE'), 'J_UMBILICAL_PDN.1', logic)),
        net('+12V_EXT', path('ext-eFuse-to-outlet', ef_out('U_USBC_EFUSE'), 'J_PDN_EXT_XT30.1', ext)),
    ]
    heat = losses(out, 58.8, slow_miller=True, winding_c=115) | input_heat(58.8, out)
    heat.update(U_LOGIC_EFUSE=logic**2*.0045, U_USBC_EFUSE=ext**2*.0045, C_RAW_2=.1)
    return dict(temperature_c=130, ambient_c=40, cell_mm=.2, plating_um=18, via_limits_a={'0.4': 2.0}, dc=dc,
                thermal=dict(cell_mm=.8, h_w_m2k=10, k_fr4=.3, max_rise_c=90,
                             sources=[dict(ref=r, w=round(w, 5)) for r, w in heat.items()]))


def spec_logic():
    sys.path[:0] = [str(E / 'logic')]
    import power_check as p
    pins = {f"{r['ref']}.{r['pad']}": r['net'] for r in csv.DictReader(open(E / 'logic/netlist.csv'))}
    parts = {r['ref'] for r in csv.DictReader(open(E / 'logic/parts.csv'))}

    def pads(t):
        r, ps = t.split(':')
        return [f'{r}.{n}' for n in ps.split(',')]

    def path(name, src, sink, amps, **options):
        return dict(name=name, source=pads(src) if isinstance(src, str) else src,
                    sink=pads(sink) if isinstance(sink, str) else sink, amps=round(amps, 7), **options)

    def net(name, *paths):
        for item in paths:
            for t in item['source'] + item['sink']:
                assert pins[t] == name, (t, pins.get(t), name)
        return dict(net=name, paths=list(paths))

    def consumers(name, src, loads):
        return net(name, *(path(k.split(':')[0], src, k, a) for k, a in loads.items()))

    fixed = ('U_USBC_PORT_', 'U_USBC_UP_CC')          # 3 A USB-C ports: +10 %; estimated loads: +20 %
    fan = p.FAN * 1.1
    inlets = (p.IN1 * 1.2, p.IN2 * 1.2)
    banks = [{k: a * (1.1 if k.startswith(fixed) else 1.2) for k, a in loads.items()} for loads in (p.BANK1, p.BANK2)]
    load1, load2 = (sum(b.values()) for b in banks)
    v = 5.223
    ripple = v * (1 - v / 14.04) / (4.7e-6 * .8 * 400e3)
    dc = [consumers('+12V_LOGIC', 'J_UMBILICAL_LOGIC:1', p.VIN(*inlets, fan, fan)),
          consumers('+5V_SYS', 'L_BUCK5_B1:2', banks[0]),
          consumers('+5V_USBC_BANK2', 'L_BUCK5_B2:2', banks[1]),
          net('USB_HOST_VBUS_RAW', path('Orange-Pi-switch-to-USB-C', 'U_USBC_UP_CC:14,15', 'J_USBC_UPSTREAM_DATA:A4,A9,B4,B9', 3.3)),
          net('+5V_AUX', path('ARGB-fuse-to-header', 'F_AUX_5V:2', 'J_ARGB:1', p.ARGB * 1.2))]
    heat = {}
    for k, load in enumerate((load1, load2), 1):
        u = f'U_BUCK_5V_BANK{k}'; l = f'L_BUCK5_B{k}'
        rms = math.hypot(load, ripple / math.sqrt(12))
        dc.append(net(f'BUCK5_B{k}_SW', path('switch-to-inductor', f'{u}:6,7', f'{l}:1', rms)))
        dc.append(net(f'USBC_DATA_15W_{k}_VBUS', path('camera-switch-to-USB-C', f'U_USBC_PORT_{k}:14,15',
                                                    f'J_USBC_DATA_15W_{k}:A4,A9,B4,B9', 3.3)))
        dc.append(net(f'FAN{k}_12V', path('fan-eFuse-to-header', f'U_EFUSE_FAN_{k}:6', f'J_FAN_{k}:2', fan)))
        heat[l] = .007 * (1 + .00393 * (85 - 25)) * rms**2
        heat[u] = v * load * (1 / .91 - 1) - heat[l]
        heat[f'U_USBC_PORT_{k}'] = 3.3**2 * .055
        caps = [f'C_BUCK5_B{k}_IN{i}' for i in range(1, 5)]
        cap_rms = math.sqrt(load**2 * .25 + .5 * ripple**2 / 12)   # duty near 1/2, four bulk ceramics
        dc.append(net('+12V_LOGIC', path(f'bank-{k}-input-ceramics-to-VIN', [f'{c}.1' for c in caps], f'{u}:2,11',
                                         cap_rms, source_split='equal')))
        dc.append(net('LOGIC_GND', path(f'bank-{k}-PGND-to-input-ceramics', f'{u}:{p.PGND}', [f'{c}.2' for c in caps],
                                        cap_rms, sink_split='equal')))
        heat[f'U_EFUSE_FAN_{k}'] = fan**2 * .045
    ldo = next(row for row in p.CASES if row[0] == '3.3 V')
    dc.append(consumers(ldo[1], ldo[2], {k: a * 1.2 for k, a in ldo[3].items()}))
    gnd = []
    for k in (1, 2):
        pgnd = f'U_BUCK_5V_BANK{k}:{p.PGND}'
        gnd.append(path(f'bank-{k}-to-inlet-return', pgnd, 'J_UMBILICAL_LOGIC:2', inlets[k - 1]))
        gnd.append(path(f'fan-{k}-return', f'J_FAN_{k}:1', 'J_UMBILICAL_LOGIC:2', fan))
        port_bank = 1 if pins[f'U_USBC_PORT_{k}.2'] == '+5V_SYS' else 2   # L79: both ports on bank 2
        gnd.append(path(f'camera-{k}-return', f'J_USBC_DATA_15W_{k}:A1,B1,A12,B12', f'U_BUCK_5V_BANK{port_bank}:{p.PGND}', 3.3))
    gnd.append(path('Orange-Pi-USB-C-return', p.UPG, f'U_BUCK_5V_BANK2:{p.PGND}', 3.3))
    for k, a in p.GND_LOADS.items():
        if k.startswith(('U_BUCK_', 'J_USBC_DATA_', 'J_FAN_')):
            continue
        gnd.append(path(k.split(':')[0], k, f'U_BUCK_5V_BANK1:{p.PGND}', a * 1.2))
    dc.append(net('LOGIC_GND', *gnd))
    heat.update(U_USBC_UP_CC=.007 * v + 3.3**2 * .055, R_UP_VBUS_BLEED=v * v / 10000,
                U_LDO_3V3_CLEAN=p.LDO_LOAD * 1.2 * (v - 3.3), U_XIAO_SUP_5=p.SUPMOD * 1.2 * v,
                U_SUP_CANFD_PHY=.07 * 1.2 * v, U_USB_HUB_1=.1 * 1.2 * v, U_USB_HUB_2=.1 * 1.2 * v,
                F_AUX_5V=(p.ARGB * 1.2)**2 * .20)
    for k in range(1, 5):
        heat[f'U_CAN_PHY_{k}'] = 1.2 * (p.CANV * v + p.CANIO * 3.3)
        heat[f'U_XIAO_{k}'] = 1.2 * (.20 * v - .050 * 3.3)
    assert set(heat) <= parts, set(heat) - parts
    old = json.loads((E / 'layout/logic/post-spec.json').read_text())
    return dict(temperature_c=85, ambient_c=40, cell_mm=.2, plating_um=18, via_limits_a={'0.3': 1.0}, dc=dc,
                thermal=dict(cell_mm=.8, h_w_m2k=20.7, k_fr4=.3, max_rise_c=45,
                             sources=[dict(ref=r, w=round(w, 5)) for r, w in heat.items()]),
                pairs=old['pairs'])


def over_screen_vias(board, spec, dc, temperature_at):
    """Vias over the spec's per-via current screen, judged by temperature: the board temperature at the via
    (mounted model) plus the barrel's own rise. A barrel of length L between plane landings, carrying I with
    uniform heating, peaks at its middle by I^2 rho L^2 / (8 k A^2), A = pi d t (plating); L is taken as the
    full board thickness, an upper bound."""
    rho = 1.72e-8 * (1 + .0039 * (spec['temperature_c'] - 20))
    t = spec['plating_um'] * 1e-6; L = board.st['thickness_mm'] * 1e-3
    rows = []
    for n in dc:
        for v in n['vias']['over_limit']:
            m = re.fullmatch(r'via@([-\d.]+),([-\d.]+)', v['label'])
            if not m:
                continue
            x, y = float(m[1]), float(m[2])
            d = min(b['d_mm'] for b in board.barrels if abs(b['x'] - x) < .01 and abs(b['y'] - y) < .01) * 1e-3
            a = math.pi * d * t
            rows.append(dict(net=n['net'], x_mm=x, y_mm=y, amps=v['amps'], screen_a=v['limit_a'],
                             barrel_rise_k=round(v['amps']**2 * rho * L * L / (8 * 385 * a * a), 3),
                             board_c=round(temperature_at(x, y), 1)))
    return rows


def mounted_pdn2(board, spec, copper, dc):
    sys.path[:0] = [str(E / 'layout/pdn2'), str(E / 'pdn2')]
    from d84_thermal import PlateModel
    from replace_150w import CONTACTS
    from buck_analysis import losses
    from ramped_input import input_heat
    # P38 interface: compressed TGP 10000ULM, interface allowance from the TGP 5000 data,
    # and the aluminium spreader with its bondline.
    impedance = .41*.0254**2 - .001016*.90/5 + .001016*.90/10 + .0001/2 + .0022/167
    model = PlateModel(board, spec, mask_impedance=[(r, impedance) for r in CONTACTS])
    model.fet_jc = {'Q_BUCK_HS': 1.5, 'Q_BUCK_LS': .7, 'Q_OVP_FWD': .7, 'Q_OVP_FWD_2': .7}
    resistance = 1.9   # K/W, plate to bay air (the old floor-to-inlet budget)

    def coupled(heat):
        cold = model.solver.solve(heat)
        g = model.plate_g @ (1 - model.plate_fraction)
        plate_rise = resistance * (model.plate_g @ cold) / (1 + resistance * g)
        rise = cold + model.plate_fraction * plate_rise
        assert abs((model.air_g @ rise) + plate_rise / resistance - heat.sum()) < 1e-6
        return rise, float(plate_rise)

    def summarize(ambient, loads, q):
        heat = model.source(loads, q)
        rise, plate_rise = coupled(heat)
        t = ambient + rise

        def land(ref):
            cover, _ = model.part_cells(ref)
            return float(max(t[:model.n][cover > 0]))
        k = int(np.argmax(t)) % model.n
        iy, ix = np.argwhere(model.domain)[k]
        return dict(ambient_c=ambient, heat_w=float(heat.sum()), contact_area_mm2=float(model.contact.sum()*model.area*1e6),
                    peak_c=float(t.max()), peak_at_mm=[round(float(x), 2) for x in board.xy_of(iy, ix, model.h)],
                    peak_rise_k=float(rise.max()), plate_c=ambient + plate_rise,
                    fet_junctions_c=model.junctions(t, loads), winding_c=land('L_BUCK') + 18 * loads['L_BUCK'],
                    reservoir_land_c=land('C_BUCK_IN'), raw_cap_land_c=max(land(f'C_RAW_{i}') for i in (1, 2, 3)),
                    tmp1075_land_c=land('U_BUCK_TEMP'))

    margin = {r['ref']: r['w'] for r in spec['thermal']['sources']}
    logic, ext = 7.69, 55 / 11.53
    rated = losses(12.5, 58.8, slow_miller=True, winding_c=115) | input_heat(58.8, 12.5)
    rated.update(U_LOGIC_EFUSE=logic**2*.0045, U_USBC_EFUSE=ext**2*.0045, C_RAW_2=.1)
    margin_amps = next(p['amps'] for n in spec['dc'] if n['net'] == 'BUCK_RAW' for p in n['paths'])
    rated_copper = copper * (12.5 / margin_amps)**2
    copper_rise, _ = coupled(model.source({}, copper))
    margin_rise, _ = coupled(model.source(margin, copper))

    def at(x, y):
        i = model.idx[model.cell_at(x, y)]
        return 40 + float(margin_rise[i::model.n].max())
    return dict(copper_only_peak_rise_k=float(copper_rise.max()),
                over_screen_vias_margin_40c=over_screen_vias(board, spec, dc, at),
                margin_load=summarize(40, margin, copper),
                rated_load=summarize(40, rated, rated_copper),
                rated_at_bay_ceiling=summarize(50.3, rated, rated_copper))


def mounted_logic(board, spec, copper, dc):
    sys.path[:0] = [str(E / 'layout/logic')]
    import post
    import land_thermal as land
    h = spec['thermal']['h_w_m2k']; ambient = spec['ambient_c']
    parts = {r['ref']: r['mpn'] for r in csv.DictReader((E / 'logic/parts.csv').open())}
    g, _, area = land.g_land(board)
    resistance = 3.67   # K/W, L69 fin sink at 3 m/s
    ny, nx = (int(np.ceil(n * board.h / .5)) for n in copper.shape)
    q = np.zeros((ny, nx))
    i, j = np.indices(copper.shape)
    np.add.at(q, (((i + .5) * board.h / .5).astype(int), ((j + .5) * board.h / .5).astype(int)), copper)

    def coupled(sources, copper_w):
        land.STATE.update(g=g, theta_p=0.)
        land.solve_land(board, sources, 0., h, copper_w=copper_w)
        p0 = land.STATE['plate_W']
        land.STATE['theta_p'] = 10.
        land.solve_land(board, sources, 0., h, copper_w=copper_w)
        conductance = (p0 - land.STATE['plate_W']) / 10
        plate_rise = resistance * p0 / (1 + resistance * conductance)
        land.STATE['theta_p'] = plate_rise
        balance, rise = land.solve_land(board, sources, 0., h, copper_w=copper_w)
        assert abs(land.STATE['plate_W'] * resistance - plate_rise) < 1e-6
        return rise, plate_rise, balance['total_heat_w']

    # The socketed XIAO modules reject heat over their bodies: spread their watts over the board area
    # below each body rather than into the signal pads.
    projected = []
    for s in spec['thermal']['sources']:
        if s['ref'].startswith('U_XIAO_'):
            fp = board.b.FindFootprintByReference(s['ref'])
            body = next(it.GetBoundingBox() for it in fp.GraphicalItems() if it.GetLayer() == post.pcb.F_Fab)
            projected.append(dict(rect_mm=[post.mm(x) for x in (body.GetLeft(), body.GetTop(), body.GetRight(), body.GetBottom())],
                                  w=s['w']))
        else:
            projected.append(s)
    rise, plate_rise, total = coupled(projected, q)
    copper_rise, _, _ = coupled([], q)
    sites = land.site_temps(rise, land.masks(board))
    power = {s['ref']: s['w'] for s in spec['thermal']['sources']}
    ratings = land.limits(parts)
    for ref in sites:
        for pattern, _, psi, tj, basis in land.af.JUNCTION:
            if re.search(pattern, ref) and ref in power:
                ratings[ref] = (tj, psi * power[ref], basis)
        if ref.startswith('U_BUCK_5V_BANK'):
            # Richtek DS6243A/B-01 gives 2.7 K/W junction-to-case; 8.6 K/W is the prior design's
            # junction-to-board screen, kept as an estimate for this pin-compatible package.
            ratings[ref] = (125, 8.6 * power[ref], 'RT6243B, estimated junction-to-board')
    rows = sorted((dict(ref=r, temperature_c=ambient + sites[r] + add, limit_c=lim)
                   for r, (lim, add, _) in ratings.items() if r in sites),
                  key=lambda x: x['limit_c'] - x['temperature_c'])
    x0, y0 = board.xy_of(0, 0, .5)

    def at(x, y):
        return ambient + float(rise[math.floor((y - y0) / .5 + .5), math.floor((x - x0) / .5 + .5)])
    return dict(ambient_c=ambient, heat_w=total, land_area_mm2=area * 1e6,
                over_screen_vias=over_screen_vias(board, spec, dc, at),
                copper_only_peak_rise_k=float(np.nanmax(copper_rise)), peak_rise_k=float(np.nanmax(rise)),
                peak_c=ambient + float(np.nanmax(rise)), plate_c=ambient + plate_rise, rated_sites=rows)


def run(board_name, tag, pcb_file=None):
    os.chdir(TOOLS)
    import post
    folder = E / 'layout' / board_name / 'copper'
    folder.mkdir(exist_ok=True)
    out = folder / f'{tag}-post.json'
    captured = {}
    unmounted = post.thermal_check

    def capture(board, spec, copper, part_heat):
        captured.update(board=board, spec=spec, copper=copper)
        return unmounted(board, spec, copper, part_heat)
    post.thermal_check = capture
    sys.argv = ['post.py', f'out/{board_name}', '--spec', str(E / 'layout' / board_name / 'post-spec.json'),
                '--out', str(out), '--no-map'] + (['--pcb', str(pcb_file)] if pcb_file else [])
    status = post.main()
    board = captured['board']
    try:
        dc = json.loads(out.read_text())['dc']
        mounted = (mounted_pdn2 if board_name == 'pdn2' else mounted_logic)(board, captured['spec'], captured['copper'], dc)
    finally:
        os.chdir(TOOLS)
    mounted.update(board_sha256=post.hashfile(board.path), copper_um=(board.st['t_mm'] * 1e3).round(2).tolist(),
                   dielectric_mm=board.st['gap_mm'].round(4).tolist(), copper_loss_w=float(captured['copper'].sum()))
    (folder / f'{tag}-mounted.json').write_text(json.dumps(mounted, indent=2) + '\n')
    return status


def main():
    cmd, *args = sys.argv[1:]
    if cmd == 'spec':
        spec = spec_pdn2() if args[0] == 'pdn2' else spec_logic()
        (E / 'layout' / args[0] / 'post-spec.json').write_text(json.dumps(spec, indent=1) + '\n')
    elif cmd == 'run':
        pcb_file = Path(args[args.index('--pcb') + 1]).resolve() if '--pcb' in args else None
        return run(args[0], args[1], pcb_file)
    elif cmd == 'restack':
        from common import restack
        restack(args[0], float(args[1]), float(args[2]))
    else:
        raise SystemExit(__doc__)
    return 0


if __name__ == '__main__':
    sys.exit(main())
