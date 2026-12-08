#!/usr/bin/env python3
"""Simulation 5: junction temperatures of the motor core's main transistors and brake chopper under the scenario
currents, on the board's own thermal network, after validating that network against a published RthJA.

Two parts.

1. Validation. The solver is the two-half-sheet network of electronics/layout/pdn/pisi_brake_thermal.py
   (`model(board, sink_box)`: copper layers 1-3 and 4-6 lumped into two conducting sheets, FR4 between them,
   10 W/m2K on each face, an optional heatsink). It is run unchanged on a synthetic board built to Infineon's
   RthJA test conditions [1, Table 3 note 5]: 40 x 40 x 1.5 mm FR4, one 70 um copper layer, the TOLL drain pad
   alone ("minimal footprint", 62 K/W) or 6 cm2 of drain copper (40 K/W), PCB vertical in still air, no heatsink.
   Junction = hottest drain-pad cell + RthJC x P, RthJC 0.38 K/W [1, Table 3]. The solver's 10 W/m2K is then
   compared with a closed-form vertical-plate coefficient (Churchill-Chu laminar natural convection [2] plus
   linearised radiation) and the solver is rerun with that coefficient, which splits the error between the
   surface coefficient and the conduction network. The minimal-footprint case misses high (+188 %) because the
   solver has only the drain pad: it leaves out the source and gate leads and whatever copper Infineon's
   "minimal footprint" board runs from them, the package's top-side convection and radiation, and FR4's in-plane
   conductivity (it uses 0.3 W/mK, the through-plane value; 0.8 W/mK in-plane alone brings it to +80 %). Every
   omission makes the solver read hot, so on our board, where heat spreads through six copper layers and a
   heatsink as in the 6 cm2 case (+39 % as used), the error is conservative.

2. Scenarios, on the real board (pdn.kicad_pcb, read-only from the main checkout). The network, heat capacities,
   transistor tabs, sharing rule (busiest transistor 1.3 x I/3), hot-resistance factor and heatsink are those of
   electronics/layout/pdn/overload_transient.py, imported unchanged; here the current is a time series instead of
   a constant. Battery-path copper and shunt heat follow (I/60)^2 onto the heatsink node (that script's --copper
   bound). Air 40 C (D92 bay air); the model is linear in air temperature, so add 11.4 K for the 51.4 C pdn
   ceiling (DECISIONS.md P53).
   a. the scenario with the most hot-swap heat from run_bus.py (results/losses_stress.npz), started from the
      steady state at its own RMS current (the scenario repeated without end);
   b. the hottest jump: the shunt current of the crouch-jump with a 60 ms push-off at PD gain x2, windings 145 C,
      no regeneration, 15 mohm pack, 36 V (jump_sweep.py 'hot15'; 254 A peak, 51 ms above 112 A), over its
      push-off and landing window, repeated every 1.5 s on a 60 A base for 30 s from the 60 A steady state; and
      the same scaled to the 30 V pack (308 A peak, jump_sweep.py). Also the cycle-average steady state.
   c. the brake: Q_CHOP's switching and conduction loss from the hardest braking scenario
      (results/losses_brake.npz) on its own tab, on the board warmed by that scenario's main-path current.
   Each result is compared with the transistor's 175 C maximum junction temperature (HYG015N10NS1TA [3]),
   our 130 C board-copper working limit (ours: the usual UL RTI of FR-4; JLC gives Tg 135-140 C, DECISIONS.md P53)
   and the INA237 die-temperature trip at 107 C (ours, TEMP_LIMIT 0x3580, DECISIONS.md P52), read at the
   INA237's own cell.

usage:
  KiCad venv (pcbnew):  electronics/tools/.venv/bin/python thermal.py compute
                        electronics/tools/.venv/bin/python thermal.py fr4      (FR4 0.8 W/mK sensitivity)
                        electronics/tools/.venv/bin/python thermal.py jump     (jump cases only, merged)
                        electronics/tools/.venv/bin/python thermal.py board ac (scenario and brake cases only)
  plotting venv first:  tinfox/solidcraft/.venv/bin/python thermal.py jumptrace (writes results/jump_trace.npz)
  plotting venv:        tinfox/solidcraft/.venv/bin/python thermal.py plot

References
[1] Infineon, IPT025N15NM6 datasheet, Revision 2.0, 2024-04-16, Table 3 (Thermal characteristics) and note 5.
    https://www.infineon.com (the URL printed on the datasheet; local copy hashed in results/thermal.json).
[2] S. W. Churchill and H. H. S. Chu, "Correlating equations for laminar and turbulent free convection from a
    vertical plate", Int. J. Heat Mass Transfer 18 (1975) 1323-1329, eq. (4); as given in Incropera et al.,
    Fundamentals of Heat and Mass Transfer, 6th ed., eq. 9.27.
[3] HUAYI HYG015N10NS1TA datasheet (LCSC C2979263), Tj max 175 C, RthJC 0.35 K/W, RDS(on) 1.5 mohm max and the
    RDS(on)-temperature figure 7, as used in overload_transient.py and pdn/switch_ratings.csv ("C2979263 datasheet
    pp2 and 4-5"). Obtained through LCSC part C2979263 (lcsc.com); revision and URL not recorded in the repository.
"""
import hashlib, json, sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
MAIN = Path('/home/sunil/git/oddstride/electronics')
BOARD = MAIN / 'tools/out/pdn/pdn.kicad_pcb'
IPT025_PDF = MAIN / 'tools/out/pdn/.work/pisi-round3/ipt025-datasheet.pdf'
RES = HERE / 'results'
FIG = HERE / 'figures'
RTHJC_IPT025 = .38            # K/W [1] Table 3
RTHJA_DS = {'minimal footprint': 62., '6 cm2 drain copper': 40.}   # K/W [1] Table 3
TJ_MAX, CU_LIMIT, INA_LIMIT = 175., 130., 107.
AIR = 40.
SIGMA = 5.670e-8


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


# ---------------------------------------------------------------- closed-form surface coefficient
def h_vertical_plate(dT, L=.040, Ta=25., eps=.85):
    """Natural convection (Churchill-Chu laminar, [2]) plus linearised radiation for a vertical plate of height L
    at dT above air at Ta. Air properties at the film temperature (linear fits to Incropera table A.4)."""
    Tf = Ta + dT / 2 + 273.15
    nu = 1.589e-5 * (Tf / 300) ** 1.75          # m2/s
    k = .0263 * (Tf / 300) ** .85               # W/mK
    Pr = .707
    alpha = nu / Pr
    Ra = 9.81 / Tf * dT * L ** 3 / (nu * alpha)
    Nu = .68 + .670 * Ra ** .25 / (1 + (.492 / Pr) ** (9 / 16)) ** (4 / 9)
    Ts, Tk = Ta + dT + 273.15, Ta + 273.15
    hr = eps * SIGMA * (Ts ** 2 + Tk ** 2) * (Ts + Tk)
    return Nu * k / L, hr


# ---------------------------------------------------------------- part 1: validation on a synthetic test board
def validation():
    sys.path.insert(0, str(E / 'layout/pdn'))
    import pisi_brake_thermal as m
    from post import Board, pad_shape
    from shapely.geometry import box
    from shapely import affinity
    from scipy.sparse import diags
    from scipy.sparse.linalg import spsolve

    real = Board(BOARD, .25)
    pad = pad_shape(real.pads['Q_HS_1.3'][0])          # the board's TOLL drain pad (Infineon_PG-HSOF-8-1)
    c = pad.centroid
    pad = affinity.translate(pad, 20 - c.x, 20 - c.y)  # centred on the 40 x 40 board
    pad_area = pad.area

    class Fake(Board):
        def __init__(self, copper):
            self.h = .25
            self.outline = box(0, 0, 40, 40)
            self.x0, self.y0 = -self.h, -self.h
            self.nx = self.ny = int(40 / self.h) + 2
            self.holes, self.barrels, self.npth = [], [], []
            self.st = {'thickness_mm': 1.5, 't_mm': np.array([.070, 0, 0, 0, 0, 0])}
            self.items = [[('D', copper, 'drain', 'zone')]] + [[] for _ in range(5)]
    out = {}
    sink_r = m.SINK_R
    m.SINK_R = 1e12      # restored below: the board runs share this module and need the real 1.8 K/W heatsink
    far = (0., 0., .01, .01)   # contact box of 1e-4 mm2 in a corner; the sink node floats (SINK_R 1e12): no heatsink
    for case, area in (('minimal footprint', None), ('6 cm2 drain copper', 600.)):
        if area:
            s = area ** .5
            copper = box(20 - s / 2, 20 - s / 2, 20 + s / 2, 20 + s / 2).union(pad)
        else:
            copper = pad
        fb = Fake(copper)
        G, domain = m.model(fb, far)
        n = int(domain.sum())
        cover = fb.raster([fb.outline], [], h=m.CELL, holes=False)[domain]
        src = fb.raster([], [pad], h=m.CELL, holes=False)[domain]
        tab = np.flatnonzero(src > .5)
        q = np.zeros(G.shape[0]); q[:n] = src / src.sum()          # 1 W into the drain pad
        cell = (m.CELL * 1e-3) ** 2

        def solve(h):
            Gh = G + diags(np.r_[np.tile((h - 10.) * cell * cover, 2), 0.])
            T = spsolve(Gh.tocsc(), q)
            return T, float(T[tab].max() + RTHJC_IPT025)
        T10, r10 = solve(10.)
        # closed-form h: iterate on the area-mean surface rise at the power that gives Tj - Ta = RthJA(datasheet) x 1 W
        # scaled to a 1.5 W test (a typical RthJA measurement heats the junction 60-90 K; the coefficient is only
        # weakly dependent on it, dT^0.25)
        res = {}
        for P in (1., 1.5, 2.):
            h = 10.
            for _ in range(30):
                T, r = solve(h)
                dT = P * float(np.r_[T[:n], T[n:2 * n]].mean())
                hc, hr = h_vertical_plate(max(dT, .1))
                h = hc + hr
            res[f'{P:g} W'] = dict(h_conv=round(hc, 2), h_rad=round(hr, 2), mean_surface_rise_K=round(dT, 1),
                                   rthja_K_W=round(r, 1), error_pct=round(100 * (r / RTHJA_DS[case] - 1), 1))
        out[case] = dict(datasheet_K_W=RTHJA_DS[case], copper_mm2=round(copper.area, 1), drain_pad_mm2=round(pad_area, 1),
                         solver_h10_K_W=round(r10, 1), solver_h10_error_pct=round(100 * (r10 / RTHJA_DS[case] - 1), 1),
                         closed_form_h=res)
        print(case, json.dumps(out[case]), flush=True)
    m.SINK_R = sink_r
    return out


# ---------------------------------------------------------------- part 2: the board under scenario currents
def board_runs(only=None):
    sys.path.insert(0, str(E / 'layout/pdn'))
    import overload_transient as ot
    m = ot.m
    from post import mm
    from scipy.sparse import diags
    from scipy.sparse.linalg import splu, spsolve

    board = m.Board(BOARD, .25)
    G, domain = m.model(board, ot.SINK_BOX)
    n = int(domain.sum())
    N = G.shape[0]
    tab = {}
    for st in ot.FETS:
        for f in st:
            w = board.raster([], [m.pad_shape(board.pads[f'{f}.3'][0])], h=m.CELL, holes=False)[domain]
            tab[f] = np.flatnonzero(w > 0)
    chop = m.source(board, 'Q_CHOP.3', domain)
    chop_cells = np.flatnonzero(chop > 0)
    Cv = ot.capacities(board, domain)
    node = np.full(domain.shape, -1); node[domain] = np.arange(n)
    fp = board.b.FindFootprintByReference('U_PDN_INA238')
    xi, yi = mm(fp.GetPosition().x), mm(fp.GetPosition().y)
    iy, ix = board.cell_of(xi, yi, h=m.CELL)
    ina = int(node[iy, ix])
    DT = ot.DT
    A = (diags(Cv / DT) + G).tocsc(); lu = splu(A)
    Gs_lu = splu(G.tocsc())
    fets = [f for st in ot.FETS for f in st]

    def shares(I, busy):
        s = {}
        for k, st in enumerate(ot.FETS):
            for j, f in enumerate(st):
                s[f] = (ot.SHARE if j == busy[k] else (3 - ot.SHARE) / 2) * I / 3
        return s

    def heat(I, tj, busy, pchop=0.):
        s = shares(I, busy)
        q = np.zeros(N); p = {}
        for f in fets:
            p[f] = s[f] ** 2 * ot.RDS25 * float(ot.rfac(tj[f]))
            q[tab[f]] += p[f] / len(tab[f])
        q[-1] += ot.SINK_EXTRA * (I / 60) ** 2
        if pchop:
            q[:n] += chop * pchop
        return q, p

    def junctions(T, p):
        return {f: AIR + float(T[tab[f]].max()) + p[f] * ot.RTH_JC for f in fets}

    def steady(I, busy):
        tj = {f: AIR for f in fets}
        for _ in range(8):
            q, p = heat(I, tj, busy)
            T = Gs_lu.solve(q)
            tj = junctions(T, p)
        return T, tj

    def run(I_t, busy, T0, pchop_t=None):
        T = T0.copy()
        q, p = heat(I_t[0], {f: AIR for f in fets}, busy)
        tj = junctions(T, p)
        hot, inaT, board_max, chopj = [], [], [], []
        for k, I in enumerate(I_t):
            pc = float(pchop_t[k]) if pchop_t is not None else 0.
            q, p = heat(I, tj, busy, pc)
            T = lu.solve(Cv / DT * T + q)
            tj = junctions(T, p)
            hot.append(max(tj.values())); inaT.append(AIR + float(T[ina]))
            board_max.append(AIR + float(T[:2 * n].max()))
            chopj.append(AIR + float(T[chop_cells].max()) + pc * ot.RTH_JC)
        return dict(tj=np.array(hot), ina=np.array(inaT), board=np.array(board_max), chop=np.array(chopj))

    def bin_rms(t, x, dt=DT):
        k = np.floor(t / dt).astype(int)
        nb = k.max() + 1
        s = np.bincount(k, x ** 2, nb); c = np.maximum(np.bincount(k, None, nb), 1)
        return np.sqrt(s / c)

    def bin_mean(t, x, dt=DT):
        k = np.floor(t / dt).astype(int)
        nb = k.max() + 1
        return np.bincount(k, x, nb) / np.maximum(np.bincount(k, None, nb), 1)

    import itertools
    combos = list(itertools.product(range(3), range(3)))

    def worst(I_t, T0f, pchop_t=None, label=''):
        # the arrangement of busiest transistors that runs hottest at the trace's RMS current in steady state;
        # only that one is integrated in time (all nine in time cost about 9x for the same ranking)
        Ir = float(np.sqrt(np.mean(np.asarray(I_t) ** 2)))
        rank = sorted(combos, key=lambda b: -max(steady(Ir, b)[1].values()))
        best = None
        for busy in rank[:1]:
            T0 = T0f(busy)
            r = run(I_t, busy, T0, pchop_t)
            if best is None or r['tj'].max() > best['tj'].max():
                best = r; best['busy'] = busy
        return best

    summ = {}
    traces = {}

    def summarise(name, r, t, extra):
        d = dict(tj_peak_C=round(float(r['tj'].max()), 1), board_copper_peak_C=round(float(r['board'].max()), 1),
                 ina237_peak_C=round(float(r['ina'].max()), 1), q_chop_tj_peak_C=round(float(r['chop'].max()), 1),
                 tj_margin_to_175_K=round(TJ_MAX - float(r['tj'].max()), 1),
                 copper_margin_to_130_K=round(CU_LIMIT - float(r['board'].max()), 1),
                 ina_trips_at_107=bool(r['ina'].max() >= INA_LIMIT),
                 ina_trip_s=(round(float(t[np.argmax(r['ina'] >= INA_LIMIT)]), 2) if r['ina'].max() >= INA_LIMIT else None),
                 t175_s=(round(float(t[np.argmax(r['tj'] >= TJ_MAX)]), 2) if r['tj'].max() >= TJ_MAX else None),
                 busiest=[ot.FETS[k][r['busy'][k]] for k in (0, 1)], **extra)
        summ[name] = d
        traces[name] = np.c_[t, r['tj'], r['board'], r['ina'], r['chop']]
        print(name, json.dumps(d), flush=True)

    run_a = only is None or 'a' in only
    run_b = only is None or 'b' in only
    run_c = only is None or 'c' in only
    if run_a:
        # a. stress scenario
        z = np.load(RES / 'losses_stress.npz', allow_pickle=True)
        I_t = bin_rms(z['t'], np.maximum(z['ish'], 0))
        Irms = float(np.sqrt(np.mean(np.maximum(z['ish'], 0) ** 2)))
        t = (np.arange(len(I_t)) + 1) * DT
        r = worst(I_t, lambda b: steady(Irms, b)[0])
        summarise('scenario ' + ' '.join(map(str, z['key'])), r, t,
                  dict(start='steady state at the scenario RMS current', rms_A=round(Irms, 1), peak_A=round(float(z['ish'].max()), 1)))
    if run_b:
        # b. the hottest jump's shunt current (results/jump_trace.npz), push-off and landing window, repeated every
        #    1.5 s on a 60 A base for 30 s, at 36 V and scaled to the 30 V pack (peak 308 A, jump_sweep.py)
        zj = np.load(RES / 'jump_trace.npz')
        tj_, ij_ = zj['t'], np.maximum(zj['ish'], 0)
        act = np.flatnonzero(ij_ > 60)
        t0, t1 = tj_[act[0]] - .02, tj_[act[-1]] + .02            # window: first to last sample above 60 A
        w = (tj_ >= t0) & (tj_ < t1)
        burst = bin_rms(tj_[w] - t0, ij_[w])
        for tag, k in (('36 V', 1.), ('30 V pack (x308/%.0f)' % ij_.max(), 308. / ij_.max())):
            per = int(round(1.5 / DT))
            cyc = np.full(per, 60.); cyc[:len(burst)] = np.maximum(burst * k, 60.)
            I_t = np.tile(cyc, 20)
            t = (np.arange(len(I_t)) + 1) * DT
            r = worst(I_t, lambda b: steady(60., b)[0])
            Iavg = float(np.sqrt(np.mean(cyc ** 2)))
            ss = max((steady(Iavg, b)[1] for b in combos), key=lambda d: max(d.values()))
            summarise(f'jump trace {tag} every 1.5 s on 60 A', r, t,
                      dict(start='60 A steady state', duration_s=30, burst_window_ms=round((t1 - t0) * 1e3, 1),
                           burst_peak_A=round(float(ij_.max() * k), 1),
                           ms_over_112A=round(float(np.sum(ij_ * k > 112) * (tj_[1] - tj_[0]) * 1e3), 1),
                           cycle_rms_A=round(Iavg, 1), cycle_average_steady_tj_C=round(max(ss.values()), 1)))
    if run_c:
        # c. brake
        z = np.load(RES / 'losses_brake.npz', allow_pickle=True)
        I_t = bin_rms(z['t'], np.maximum(z['ish'], 0))
        pc = bin_mean(z['t'], z['pchop'])
        Irms = float(np.sqrt(np.mean(np.maximum(z['ish'], 0) ** 2)))
        t = (np.arange(len(I_t)) + 1) * DT
        r = worst(I_t, lambda b: steady(60., b)[0], pc)
        summarise('brake ' + ' '.join(map(str, z['key'])), r, t,
                  dict(start='60 A steady state (warm board)', q_chop_energy_J=round(float(z['pchop'].sum() * 1e-4), 3),
                       q_chop_peak_W=round(float(z['pchop'].max()), 2),
                       dump_resistor_energy_J=round(float(z['pres'].sum() * 1e-4), 2),
                       dump_resistor_peak_W=round(float(z['pres'].max()), 1)))
    old = {}
    if only is not None and (RES / 'thermal_traces.npz').exists():      # merge with the cases not rerun
        z = np.load(RES / 'thermal_traces.npz', allow_pickle=True)
        old = {n: z[n.replace(' ', '_')] for n in z['names'] if n not in traces and not (n.startswith('jump') and 'b' in only)}
    old.update(traces)
    np.savez_compressed(RES / 'thermal_traces.npz', **{k.replace(' ', '_'): v for k, v in old.items()},
                        names=np.array(list(old)))
    return dict(air_C=AIR, ina237_xy_mm=[round(xi, 2), round(yi, 2)], scenarios=summ)


def jump_trace():
    """Shunt current of the hottest jump (crouch-jump with a 60 ms push-off, PD gain x2) at jump_sweep.py's
    'hot15' end: windings 145 C at the loss_max end, no regeneration, 15 mohm pack, no actuator capacitance,
    36 V, hot-swap trips and undervoltage cutoff disarmed so the whole demand is seen. Saved for the board run."""
    from dataclasses import replace
    import bus
    import tinfox_scenarios as ts
    from run_bus import joint_power
    import jump_sweep as js
    mend, regen, R, Cm, *_ = js.ENDS['hot15']
    r = ts.run('crouch_jump_ext60', 2.)
    Pm = joint_power(r['tau'], r['w'], mend, regen, js.V)
    p = replace(bus.P(voc=js.V), R_int=R, uv_cut=0., I_sc=1e9, I_oc=1e9, V_tmr_oc=1e9, P_pdn2=150., C_motor=Cm)
    o = bus.simulate(r['t'], Pm, p)
    np.savez_compressed(RES / 'jump_trace.npz', t=o['t'], ish=o['ish'], ib=o['ib'])
    print('jump trace: shunt peak %.1f A, %.1f ms above 112 A' % (o['ish'].max(), np.sum(o['ish'] > 112) * p.dt * 1e3))


def compute():
    out = dict(inputs=dict(board=str(BOARD), board_sha256=sha(BOARD), ipt025_datasheet=str(IPT025_PDF),
                           ipt025_datasheet_sha256=sha(IPT025_PDF)))
    out['validation'] = validation()
    out['board'] = board_runs()
    (RES / 'thermal.json').write_text(json.dumps(out, indent=1) + '\n')


def board_only(only='b'):
    """Rerun only some board cases ('a' scenario, 'b' jump, 'c' brake) and replace them in results/thermal.json."""
    d = json.loads((RES / 'thermal.json').read_text())
    new = board_runs(only=only)
    sc = {k: v for k, v in d['board']['scenarios'].items() if k not in new['scenarios'] and not
          (k.startswith('jump') and 'b' in only)}
    sc.update(new['scenarios'])
    d['board']['scenarios'] = sc
    (RES / 'thermal.json').write_text(json.dumps(d, indent=1) + '\n')


def fr4_sensitivity():
    """Rerun the validation with FR4 at 0.8 W/mK, a typical in-plane value for glass-weave FR4 (the solver uses
    0.3 W/mK, the through-plane value, in both directions). Appended to results/thermal.json."""
    sys.path.insert(0, str(E / 'layout/pdn'))
    import pisi_brake_thermal as m
    m.K_FR4 = .8
    d = json.loads((RES / 'thermal.json').read_text())
    d['validation_fr4_0.8_W_mK'] = validation()
    (RES / 'thermal.json').write_text(json.dumps(d, indent=1) + '\n')


def plot():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    d = json.loads((RES / 'thermal.json').read_text())
    v = d['validation']
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    cases = list(v)
    x = np.arange(len(cases)); w = .26
    ax.bar(x - w, [v[c]['datasheet_K_W'] for c in cases], w, label='Infineon datasheet [IPT025N15NM6 Rev 2.0, Table 3]', color='#444')
    ax.bar(x, [v[c]['solver_h10_K_W'] for c in cases], w, label='solver as used (10 W/m²K per face)', color='#3a7bd5')
    ax.bar(x + w, [v[c]['closed_form_h']['1.5 W']['rthja_K_W'] for c in cases], w,
           label='solver, Churchill-Chu + radiation h at 1.5 W', color='#9bc1f0')
    for i, c in enumerate(cases):
        ax.text(i, v[c]['solver_h10_K_W'] + 1, f"{v[c]['solver_h10_error_pct']:+.0f} %", ha='center', fontsize=8)
        cf = v[c]['closed_form_h']['1.5 W']
        ax.text(i + w, cf['rthja_K_W'] + 1, f"{cf['error_pct']:+.0f} %", ha='center', fontsize=8)
    ax.set_xticks(x, cases); ax.set_ylabel('RthJA, K/W')
    ax.set_title('Board thermal solver against Infineon TOLL RthJA test board', fontsize=10)
    ax.legend(fontsize=7, loc='upper right', frameon=False)
    ax.spines[['top', 'right']].set_visible(False)
    fig.tight_layout(); fig.savefig(FIG / 'thermal_validation.png', dpi=150)

    tr = np.load(RES / 'thermal_traces.npz', allow_pickle=True)
    names = list(tr['names'])
    fig, axs = plt.subplots(1, len(names), figsize=(4 * len(names), 3.4), sharey=True)
    for ax, nm in zip(axs, names):
        a = tr[nm.replace(' ', '_')]
        ax.plot(a[:, 0], a[:, 1], label='hottest main transistor Tj', color='#c0392b')
        ax.plot(a[:, 0], a[:, 2], label='hottest board copper', color='#e67e22')
        ax.plot(a[:, 0], a[:, 3], label='INA237 cell', color='#2c7bb6')
        if nm.startswith('brake'):
            ax.plot(a[:, 0], a[:, 4], label='Q_CHOP Tj', color='#7b3294')
        for y, l in ((TJ_MAX, '175 C Tj max (datasheet)'), (CU_LIMIT, '130 C copper (ours)'), (INA_LIMIT, '107 C INA237 trip (ours)')):
            ax.axhline(y, ls='--', lw=.7, color='#888'); ax.text(a[-1, 0], y + 1, l, ha='right', fontsize=6, color='#555')
        ax.set_title(nm, fontsize=8); ax.set_xlabel('s')
        ax.spines[['top', 'right']].set_visible(False)
    axs[0].set_ylabel('°C (40 °C air)'); axs[0].legend(fontsize=6, frameon=False, loc='lower right')
    fig.tight_layout(); fig.savefig(FIG / 'thermal_scenarios.png', dpi=150)


if __name__ == '__main__':
    {'compute': compute, 'fr4': fr4_sensitivity, 'jumptrace': jump_trace, 'jump': board_only, 'board': lambda: board_only(sys.argv[2]), 'plot': plot}[sys.argv[1]]()
