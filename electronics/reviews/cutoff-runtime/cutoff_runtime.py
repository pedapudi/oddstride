#!/usr/bin/env python3
"""Charge and energy left on the table by a loaded undervoltage cutoff, for Tinfox's M18 FORGE 8.0 packs.

Reads the digitised cell curves in data/ (see the digitize_*.py scripts and README.md) and Tinfox's simulated battery
power (data/robot_power.json from robot_current.py), and writes results.json and results.md.

Conventions
- "Capacity to Vc" is the charge a cell delivers at constant current until its loaded terminal voltage first falls
  below Vc. Percentages are of the same curve's capacity to 2.5 V unless a column says otherwise.
- Ah and Wh for the battery are scaled from percentages: one series pair of FORGE 8.0 packs (10S2P) = 8.0 Ah and
  288 Wh (Milwaukee's 8 Ah x 18 V x 2), taken as the 25 C low-rate discharge to 2.5 V. Four packs (D96) double them.
- The core's cutoff reads the battery at the board, so pack contacts and leads sit between the cells and the
  measurement; ext_shift() gives how much higher the cells' own voltage is at the moment of cutoff.
"""
import csv, json, pathlib
from collections import defaultdict
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
D = HERE / 'data'
CUTOFFS = (3.0, 2.9, 2.8, 2.7, 2.6, 2.5)
PAIR_AH, PAIR_WH = 8.0, 288.0
ELEC_W = (15., 30., 60.)      # computers, lidars, radios, fans, core: unmeasured; sim REPORT runs 15 W and 150 W
R_EXT = (0.010, 0.030)        # ohm, battery loop outside the cells (contacts, adapter leads, fuse): our estimate


# ---------------------------------------------------------------- curves
def load_ratemap():
    c = defaultdict(list)
    for r in csv.DictReader(open(D / 'p45b_ratemap_23C.csv')):
        c[float(r['current_A'])].append((float(r['capacity_mAh']), float(r['voltage_V'])))
    out = {}
    for a, p in c.items():
        p = np.array(sorted(p))
        out[a] = (p[:, 0], p[:, 1])
    return out


def q_at(Q, V, vc, qmin=1500.):
    """First crossing below vc after qmin (skips the first-minute dip of cold or high-rate starts); a curve that
    stops at 2.5 V gives its end point for 2.5 V. None if the curve stops above vc (thermal cut-off)."""
    k = np.nonzero((Q > qmin) & (V < vc))[0]
    if len(k) == 0:
        return float(Q[-1]) if abs(V[-1] - vc) < .01 else None
    i = k[0]
    return float(np.interp(vc, [V[i], V[i - 1]], [Q[i], Q[i - 1]]))


def e_at(Q, V, vc):
    q = q_at(Q, V, vc)
    if q is None:
        return None
    m = Q <= q
    QQ, VV = np.r_[Q[m], q], np.r_[V[m], vc]
    return float(np.trapezoid(VV, QQ)) / 1000.          # Wh per cell (mAh x V / 1000)


def table_23C(rm):
    t = {}
    for a, (Q, V) in sorted(rm.items()):
        t[a] = {vc: (q_at(Q, V, vc), e_at(Q, V, vc)) for vc in CUTOFFS}
    return t


def interp_current(t, I, vc, which=0):
    """Linear in current between the measured curves (0.9-30 A, those that reach 2.5 V)."""
    cur = [a for a in sorted(t) if t[a][2.5][0] is not None]
    y = [t[a][vc][which] / t[a][2.5][which] for a in cur]
    return float(np.interp(I, cur, y))


# ---------------------------------------------------------------- loaded-voltage model (cross-check)
def ocv_ir_check(rm):
    """Loaded voltage = OCV(Q) - I R, with OCV taken from the 0.9 A curve plus 0.9 A x R, and R either constant at
    the pulse DCR's mid-charge value or the pulse DCR as a function of charge (Molicel slide 6). Compare the
    fraction of the 2.5 V capacity reached at each cutoff with the measured curves."""
    dcr = np.array([[float(r['capacity_mAh']), float(r['dcr_mohm'])] for r in csv.DictReader(open(D / 'p45b_dcr_23C.csv'))])
    dq, dr = dcr[:, 0], dcr[:, 1] / 1000.
    slope = (dr[-1] - dr[-3]) / (dq[-1] - dq[-3])     # beyond the last plotted point, extend the last slope
    def R_of(q):
        return np.where(q <= dq[-1], np.interp(q, dq, dr), dr[-1] + slope * (q - dq[-1]))
    R_mid = float(np.interp(2000., dq, dr))
    Q0, V0 = rm[0.9]
    out = {'R_mid_mohm': round(R_mid * 1e3, 2), 'R_end_mohm': round(float(dr[-1]) * 1e3, 1),
           'R_eff_from_curves_at_2000mAh_mohm': {}, 'cases': {}}
    v0_2000 = float(np.interp(2000., Q0, V0))
    for a in (2.25, 4.5, 10., 20., 30.):
        Q, V = rm[a]
        out['R_eff_from_curves_at_2000mAh_mohm'][a] = round((v0_2000 - float(np.interp(2000., Q, V))) / (a - .9) * 1e3, 2)
        meas = {vc: q_at(Q, V, vc) / Q[-1] for vc in CUTOFFS}
        res = {}
        for name, R in (('const_R', np.full_like(Q0, R_mid)), ('R_of_Q', R_of(Q0))):
            Vm = V0 + .9 * R - a * R                      # OCV - I R
            qe = q_at(Q0, Vm, 2.5) or float(Q0[np.argmin(np.abs(Vm - 2.5))])
            # model capacity to 2.5 V: where the model curve crosses 2.5 V (or the end of the 0.9 A data)
            k = np.nonzero((Q0 > 1500) & (Vm < 2.5))[0]
            qe = float(np.interp(2.5, [Vm[k[0]], Vm[k[0] - 1]], [Q0[k[0]], Q0[k[0] - 1]])) if len(k) else float(Q0[-1])
            res[name] = {vc: round(100 * ((q_at(Q0, Vm, vc) or qe) / qe - meas[vc]), 1) for vc in CUTOFFS}
        out['cases'][a] = {'measured_pct': {vc: round(100 * meas[vc], 1) for vc in CUTOFFS},
                           'model_minus_measured_pct_points': res}
    return out


def model_fraction(rm, I, k=1.0, extra_R=0.0):
    """OCV - I R model with Molicel's pulse DCR(Q) scaled by k (cell ageing) plus extra_R (ohm per cell).
    Returns % of the model's own 2.5 V capacity at each cutoff."""
    dcr = np.array([[float(r['capacity_mAh']), float(r['dcr_mohm'])] for r in csv.DictReader(open(D / 'p45b_dcr_23C.csv'))])
    dq, dr = dcr[:, 0], dcr[:, 1] / 1000.
    slope = (dr[-1] - dr[-3]) / (dq[-1] - dq[-3])
    Q0, V0 = rm[0.9]
    R = np.where(Q0 <= dq[-1], np.interp(Q0, dq, dr), dr[-1] + slope * (Q0 - dq[-1]))
    Vm = V0 + .9 * R - I * (k * R + extra_R)
    q25 = q_at(Q0, Vm, 2.5) or float(Q0[-1])
    return {vc: round(100 * (q_at(Q0, Vm, vc) or q25) / q25, 1) for vc in CUTOFFS}


def below_ocv(rm):
    """Charge left in the cell when its near-rest voltage (0.9 A curve, 0.2 C) is V: the charge a loaded cutoff
    leaves behind if it trips when the rest voltage is V = cutoff + I R."""
    Q, V = rm[0.9]
    return {v: round(100 * (1 - q_at(Q, V, v) / Q[-1]), 1) for v in (3.5, 3.4, 3.3, 3.2, 3.1, 3.0, 2.9, 2.8, 2.7, 2.6)}


# Samsung INR21700-40T3 at 23 C, read by eye from Samsung SDI "Introduction of New 40T" (March 2020) p7 left chart
# (CC 5-40 A to 2.5 V after 6 A CCCV charge), 4x crop with a 0.05 Ah grid from the chart's gridlines (0 Ah at 111 px,
# 231.5 px per Ah; 2.5 V at 633 px, 240 px per V). Only the two curves whose colour is unambiguous among the overlaid
# temperature traces: 5 A (red) and 20 A (yellow-green; its end matches the 4.045 Ah in the table under the chart).
# About +-0.02 Ah.
S40T_23C = {5.: {3.0: 3.83, 2.8: 3.94, 2.5: 3.965}, 20.: {3.0: 3.61, 2.5: 4.04}}


# ---------------------------------------------------------------- string imbalance
def imbalance(rm, I=4.5):
    """Ten parallel groups in series; n_weak groups hold (1 - d) of the others' charge (same current, same
    resistance). Where the string average reaches the cutoff, how low is a weak group's loaded voltage?"""
    Q, V = rm[I]
    out = {}
    for n_weak, d in ((1, .02), (1, .05), (5, .05), (5, .10)):
        row = {}
        for vc in CUTOFFS:
            qs = np.linspace(2000, Q[-1], 4000)
            vs = np.interp(qs, Q, V)
            vw = np.interp(qs / (1 - d), Q, V, right=np.nan)
            avg = ((10 - n_weak) * vs + n_weak * vw) / 10
            k = np.nonzero(~(avg >= vc))[0]
            if len(k) == 0:
                continue
            i = k[0]
            row[vc] = None if np.isnan(vw[i]) else round(float(vw[i]), 2)
        out[f'{n_weak} group(s) {int(d * 100)} % weaker'] = row
    return out


# ---------------------------------------------------------------- robot currents
def robot_currents():
    rp = json.loads((D / 'robot_power.json').read_text())
    rows = {}
    for case in ('stand', 'trot_place', 'trot_fwd', 'downhill15', 'crouch_jump'):
        r = rp[f'{case}_g1.0']
        key = 'max_1s_W' if case == 'crouch_jump' else 'mean_W'
        rows[case] = {'cool_W': r['regen_max_f1'][key], 'hot_W': r['loss_max_f0'][key],
                      'all_gains_W': [rp[f'{case}_g{g}'][e][key] for g in (0.5, 1.0, 2.0) for e in ('regen_max_f1', 'loss_max_f0')]}
    return rows


def cell_current(P_motor, vc, n_par, elec=ELEC_W[1]):
    return (P_motor + elec) / (10 * vc) / n_par


def ext_shift(I_cell, n_par, R):
    """Cell terminal voltage above the board's reading, per cell: I_bus R / 10."""
    return I_cell * n_par * R / 10


# ---------------------------------------------------------------- main
def main():
    rm = load_ratemap()
    t = table_23C(rm)
    Qf, Ef = t[0.9][2.5]
    res = {'p45b_23C': {}, 'notes': {}}
    for a in sorted(t):
        res['p45b_23C'][a] = {vc: None if t[a][vc][0] is None else
                              {'mAh': round(t[a][vc][0]), 'pct_of_own_2p5': round(100 * t[a][vc][0] / t[a][2.5][0], 1),
                               'pct_of_full': round(100 * t[a][vc][0] / Qf, 1),
                               'Wh_cell': round(t[a][vc][1], 3), 'pct_E_of_full': round(100 * t[a][vc][1] / Ef, 1)}
                              if t[a][2.5][0] else {'mAh': round(t[a][vc][0])} for vc in CUTOFFS}
    # cold: P45B 4.5 A temperature map and Samsung 40T 20 A at -20 C
    tm = defaultdict(dict)
    for r in csv.DictReader(open(D / 'p45b_tempmap_4p5A.csv')):
        tm[int(r['ambient_C'])][float(r['voltage_V'])] = float(r['capacity_mAh'])
    full_tm = tm[23][2.5]
    res['p45b_4p5A_temp'] = {T: {vc: {'mAh': tm[T][vc], 'pct_of_own_2p5': round(100 * tm[T][vc] / tm[T][2.5], 1),
                                      'pct_of_23C_2p5': round(100 * tm[T][vc] / full_tm, 1)} for vc in CUTOFFS}
                             for T in sorted(tm, reverse=True)}
    c40 = {float(r['voltage_V']): float(r['capacity_Ah']) for r in csv.DictReader(open(D / '40t_m20C_20A.csv'))}
    res['40t_m20C_20A'] = {vc: {'Ah': c40[vc], 'pct_of_own_2p5': round(100 * c40[vc] / c40[2.5], 1)} for vc in CUTOFFS}
    res['40t_m20C_20A_below_2p5'] = {'2.0V_Ah': c40[2.0], '1.6V_Ah': c40[1.6]}
    res['ocv_ir_check'] = ocv_ir_check(rm)
    res['imbalance_4p5A'] = imbalance(rm, 4.5)
    res['imbalance_10A'] = imbalance(rm, 10.)
    res['charge_below_rest_voltage_pct'] = below_ocv(rm)
    res['s40t_23C_by_eye'] = {a: {vc: round(100 * q / r[2.5], 1) for vc, q in r.items()} for a, r in S40T_23C.items()}
    res['ageing_model'] = {I: {f'R x{k}': model_fraction(rm, I, k, .004) for k in (1.0, 1.5, 2.0)} for I in (3., 8., 20.)}

    # robot
    rc = robot_currents()
    res['robot_power_W'] = rc
    robot = {}
    for case, r in rc.items():
        for end in ('cool', 'hot'):
            for n_par in (2, 4):
                I = cell_current(r[f'{end}_W'], 2.8, n_par)
                robot[f'{case}|{end}|{n_par}P'] = {'P_bus_W': round(r[f'{end}_W'] + ELEC_W[1]), 'I_cell_A_at_28V': round(I, 2),
                                                   'ext_shift_mV': [round(1e3 * ext_shift(I, n_par, R)) for R in R_EXT]}
    res['robot_cells'] = robot

    # headline table at 23 C: per-cell currents spanning the robot's range
    head = {}
    for I in (1.5, 3., 5., 8., 12., 20.):
        row = {}
        for vc in CUTOFFS:
            fq = interp_current(t, I, vc, 0)                      # of the same-current 2.5 V capacity
            fe = interp_current(t, I, vc, 1)
            # same-current 2.5 V capacity and energy relative to the 0.9 A reference
            cur = [a for a in sorted(t) if t[a][2.5][0] is not None]
            q25 = float(np.interp(I, cur, [t[a][2.5][0] / Qf for a in cur]))
            e25 = float(np.interp(I, cur, [t[a][2.5][1] / Ef for a in cur]))
            row[vc] = {'pct_Q': round(100 * fq, 1), 'pct_E': round(100 * fe, 1),
                       'Ah_pair': round(PAIR_AH * fq * q25, 2), 'Wh_pair': round(PAIR_WH * fe * e25)}
        head[I] = row
    res['headline_23C'] = head
    # runtime gain over the 3.0 V cutoff: charge gain, and energy gain (exact at 23 C from the vector curves;
    # elsewhere the added charge is valued at the mean of the two cutoffs and the 3.0 V energy at 3.5 V (0 C) or
    # 3.35 V (-20 C, 4.5 A) or 3.2 V (-20 C, 20 A) average cell voltage read off the charts: rough, +-5 % of the gain)
    gain = {}
    for I in (3., 8., 20.):
        h = res['headline_23C'][I]
        gain[f'23 C, {I:g} A per cell (P45B)'] = {vc: {'charge_pct': round(100 * (h[vc]['pct_Q'] / h[3.0]['pct_Q'] - 1), 1),
                                                      'energy_pct': round(100 * (h[vc]['pct_E'] / h[3.0]['pct_E'] - 1), 1),
                                                      'Wh_pair': h[vc]['Wh_pair'] - h[3.0]['Wh_pair']} for vc in CUTOFFS[1:]}
    def approx(qs, vavg, q_full_ref, wh_ref):
        out = {}
        e3 = qs[3.0] * vavg
        for vc in CUTOFFS[1:]:
            de = (qs[vc] - qs[3.0]) * (3.0 + vc) / 2
            out[vc] = {'charge_pct': round(100 * (qs[vc] / qs[3.0] - 1), 1), 'energy_pct': round(100 * de / e3, 1),
                       'Wh_pair': round(wh_ref * de / (q_full_ref * 3.6))}
        return out
    gain['0 C, 4.5 A per cell (P45B)'] = approx(tm[0], 3.5, full_tm, PAIR_WH)
    gain['-20 C, 4.5 A per cell (P45B)'] = approx(tm[-20], 3.35, full_tm, PAIR_WH)
    gain['-20 C, 20 A per cell (Samsung 40T)'] = approx({k: v * 1000 for k, v in c40.items()}, 3.2, 4045., PAIR_WH)
    res['runtime_gain_over_3V'] = gain
    # cold charge for one pair, scaled to 8.0 Ah = the same cell type's 23 C discharge to 2.5 V at that current
    res['cold_Ah_pair'] = {'0 C, 4.5 A (P45B)': {vc: round(PAIR_AH * tm[0][vc] / full_tm, 2) for vc in CUTOFFS},
                           '-20 C, 4.5 A (P45B)': {vc: round(PAIR_AH * tm[-20][vc] / full_tm, 2) for vc in CUTOFFS},
                           '-20 C, 20 A (40T, against its 23 C 20 A 4.045 Ah)': {vc: round(PAIR_AH * c40[vc] / 4.045, 2) for vc in CUTOFFS}}
    (HERE / 'results.json').write_text(json.dumps(res, indent=1) + '\n')
    write_md(res)
    plot(rm, tm, c40)


def plot(rm, tm, c40):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.8))
    for a in (0.9, 4.5, 10., 20., 30.):
        Q, V = rm[a]
        ax[0].plot(Q / Q[-1] * 100, V, label=f'{a:g} A')
    for vc in CUTOFFS:
        ax[0].axhline(vc, color='0.8', lw=.6, zorder=0)
    ax[0].set(xlim=(80, 100.5), ylim=(2.45, 3.6), xlabel='% of the same curve\'s charge to 2.5 V', ylabel='cell voltage under load, V',
              title='Molicel P45B, 23 C (Molicel deck slide 7, vector data)')
    ax[0].legend(loc='lower left', fontsize=8)
    for T in (23, 0, -20):
        r = tm[T]
        ax[1].plot([100 * r[v] / r[2.5] for v in CUTOFFS], CUTOFFS, 'o-', label=f'P45B 4.5 A, {T} C')
    ax[1].plot([100 * c40[v] / c40[2.5] for v in CUTOFFS], CUTOFFS, 's-', label='40T 20 A, -20 C')
    ax[1].set(xlim=(70, 100.5), ylim=(2.45, 3.05), xlabel='% of the same curve\'s charge to 2.5 V',
              title='Cold: P45B 4.5 A (slide 15) and Samsung 40T 20 A')
    ax[1].legend(loc='lower left', fontsize=8)
    for a in ax:
        a.grid(alpha=.3)
    fig.tight_layout()
    (HERE / 'figures').mkdir(exist_ok=True)
    fig.savefig(HERE / 'figures' / 'knee.png', dpi=110)


def write_md(res):
    L = []
    L.append('# Results (generated by cutoff_runtime.py)\n')
    L.append('## P45B at 23 C, interpolated to the robot\'s per-cell currents\n')
    L.append('Charge (and energy) to each loaded cutoff, % of the same current\'s discharge to 2.5 V; Ah and Wh for one pair of FORGE 8.0 packs (10S2P).\n')
    L.append('| Per-cell current | ' + ' | '.join(f'{vc} V' for vc in CUTOFFS) + ' |')
    L.append('|---|' + '---|' * len(CUTOFFS))
    for I, row in res['headline_23C'].items():
        L.append(f'| {I} A | ' + ' | '.join(f"{row[vc]['pct_Q']} % ({row[vc]['pct_E']} % E); {row[vc]['Ah_pair']} Ah, {row[vc]['Wh_pair']} Wh" for vc in CUTOFFS) + ' |')
    L.append('\n## Runtime gain over a 3.0 V cutoff (one pair of FORGE 8.0 packs; double the Wh for four packs)\n')
    L.append('Charge gain / energy (runtime) gain, % of what the 3.0 V cutoff delivers; and added Wh.\n')
    L.append('| Case | ' + ' | '.join(f'{vc} V' for vc in CUTOFFS[1:]) + ' |')
    L.append('|---|' + '---|' * (len(CUTOFFS) - 1))
    for case, row in res['runtime_gain_over_3V'].items():
        L.append(f'| {case} | ' + ' | '.join(f"+{row[vc]['charge_pct']} % / +{row[vc]['energy_pct']} %, +{row[vc]['Wh_pair']} Wh" for vc in CUTOFFS[1:]) + ' |')
    L.append('\n## P45B at 23 C, each measured curve\n')
    L.append('| Current | ' + ' | '.join(f'{vc} V' for vc in CUTOFFS) + ' |')
    L.append('|---|' + '---|' * len(CUTOFFS))
    for a, row in res['p45b_23C'].items():
        L.append(f'| {a} A | ' + ' | '.join('stops above (heat cut)' if row[vc] is None else
                 (f"{row[vc]['mAh']} mAh, {row[vc].get('pct_of_own_2p5', '-')} %" ) for vc in CUTOFFS) + ' |')
    L.append('\n## Cold, 4.5 A (P45B temperature map)\n')
    L.append('| Ambient | ' + ' | '.join(f'{vc} V' for vc in CUTOFFS) + ' |')
    L.append('|---|' + '---|' * len(CUTOFFS))
    for T, row in res['p45b_4p5A_temp'].items():
        L.append(f'| {T} C | ' + ' | '.join(f"{row[vc]['mAh']:.0f} mAh, {row[vc]['pct_of_own_2p5']} % ({row[vc]['pct_of_23C_2p5']} % of 23 C)" for vc in CUTOFFS) + ' |')
    L.append('\n## Cold, Ah for one pair of packs\n')
    for case, row in res['cold_Ah_pair'].items():
        L.append(f'- {case}: ' + ', '.join(f'{vc} V {x} Ah' for vc, x in row.items()))
    L.append('\n## Cold, 20 A, -20 C (Samsung 40T3)\n')
    L.append('| ' + ' | '.join(f'{vc} V' for vc in CUTOFFS) + ' |')
    L.append('|' + '---|' * len(CUTOFFS))
    r = res['40t_m20C_20A']
    L.append('| ' + ' | '.join(f"{r[vc]['Ah']} Ah, {r[vc]['pct_of_own_2p5']} %" for vc in CUTOFFS) + ' |')
    L.append('\n## Loaded-voltage model against the measured curves (P45B, 23 C)\n')
    o = res['ocv_ir_check']
    L.append(f"Pulse DCR mid-charge {o['R_mid_mohm']} mOhm, last plotted {o['R_end_mohm']} mOhm. Effective R from the curves at 2000 mAh: " +
             ', '.join(f'{a} A {v} mOhm' for a, v in o['R_eff_from_curves_at_2000mAh_mohm'].items()) + '.\n')
    L.append('| Current | measured % at ' + ' / '.join(str(v) for v in CUTOFFS) + ' | const-R model minus measured | R(Q) model minus measured |')
    L.append('|---|---|---|---|')
    for a, c in o['cases'].items():
        m = c['model_minus_measured_pct_points']
        L.append(f"| {a} A | " + ' / '.join(str(c['measured_pct'][v]) for v in CUTOFFS) + ' | ' +
                 ' / '.join(f'{m["const_R"][v]:+}' for v in CUTOFFS) + ' | ' + ' / '.join(f'{m["R_of_Q"][v]:+}' for v in CUTOFFS) + ' |')
    L.append('\n## Charge left below a given near-rest voltage (P45B 0.9 A curve)\n')
    L.append('| Rest voltage | ' + ' | '.join(f'{v} V' for v in res['charge_below_rest_voltage_pct']) + ' |')
    L.append('|---|' + '---|' * len(res['charge_below_rest_voltage_pct']))
    L.append('| Charge left | ' + ' | '.join(f'{x} %' for x in res['charge_below_rest_voltage_pct'].values()) + ' |')
    L.append('\n## Second cell at 23 C: Samsung 40T3, by eye (% of the same curve to 2.5 V)\n')
    for a, r in res['s40t_23C_by_eye'].items():
        L.append(f'- {a} A: ' + ', '.join(f'{vc} V {x} %' for vc, x in r.items()))
    L.append('\n## Ageing, by the loaded-voltage model (pulse DCR(Q) x k plus 4 mOhm per cell of leads), % of own 2.5 V capacity\n')
    L.append('| Current | R | ' + ' | '.join(f'{vc} V' for vc in CUTOFFS) + ' |')
    L.append('|---|---|' + '---|' * len(CUTOFFS))
    for I, rr in res['ageing_model'].items():
        for k, row in rr.items():
            L.append(f'| {I} A | {k} | ' + ' | '.join(f'{row[vc]}' for vc in CUTOFFS) + ' |')
    L.append('\n## Weak groups in the 10S string: weak group\'s loaded voltage when the string average reaches the cutoff (P45B, 23 C)\n')
    for key in ('imbalance_4p5A', 'imbalance_10A'):
        L.append(f'**{key[10:]}**\n')
        L.append('| Case | ' + ' | '.join(f'{vc} V' for vc in CUTOFFS) + ' |')
        L.append('|---|' + '---|' * len(CUTOFFS))
        for case, row in res[key].items():
            L.append(f'| {case} | ' + ' | '.join('below 2.5 (empty)' if row.get(vc) is None else f'{row[vc]} V' for vc in CUTOFFS) + ' |')
        L.append('')
    L.append('## Robot: battery power (1x gain, plus 30 W electronics) and per-cell current at a 28 V bus\n')
    L.append('| Case | End | Pack set | Battery W | A per cell | Cell above board reading, mV (10 / 30 mOhm loop) |')
    L.append('|---|---|---|---|---|---|')
    for k, v in res['robot_cells'].items():
        c, e, n = k.split('|')
        L.append(f"| {c} | {e} | {n} | {v['P_bus_W']} | {v['I_cell_A_at_28V']} | {v['ext_shift_mV'][0]} / {v['ext_shift_mV'][1]} |")
    (HERE / 'results.md').write_text('\n'.join(L) + '\n')
    print('\n'.join(L))


if __name__ == '__main__':
    main()
