#!/usr/bin/env python3
"""Bench predictions for the test board's copies of the motor core's rev B sense stages (decision P59).

The test board carries the core's brake relative trigger with its backup level, the precharge-ready stage and the
weak-pack check with the core's parts and values (testbed/TEST-PLAN.md, section S). This script writes the numbers
PROCEDURES.md section S compares the board with, at the bench's own conditions and at the three temperatures the
procedure uses: about -20 C (freeze spray), 25 C and about 85 C (hot air). It writes them before any measurement.

Method. It reuses electronics/sim/circuits/revb/revb.py unchanged: the same closed forms (brake_cf, ready_cf,
upper_trip and the dividers) and the same ngspice netlists with the makers' models (TI LM2903B, onsemi MMBT5401,
MMBT5551, 1N4148WT). Two things differ from revb.py, and both are stated here:

1. Temperatures. revb.py tabulates the transistors' current gain only at -40, 25 and 85 C (BTAB, from the onsemi
   MMBT5401 model at VCE 5 V). The -20 C row takes its temperature shape from the same model: ngspice runs the onsemi
   model at VEC 5 V and reads hFE = IC/IB at the table's currents at -20 and 25 C, and revb.py's 25 C row is scaled
   by their ratio. revb.py does not record its exact bias set-up, and this one reads 1-6 % lower in absolute terms;
   the ratio removes that offset. The method is checked first: from the 25 C row it must reproduce revb.py's rows at
   -40 and 85 C within 2 %.
2. Tolerances per temperature. revb.py takes every part at its worst over -40..85 C. A bench reading is at one
   temperature, so the range given at each temperature uses the datasheet limits there:
   - resistors: 1 % thick film at 1 % plus 100 ppm/K x |T - 25| (UNI-ROYAL 0603WAF; at 25 C, 1 %); 0.1 % thin film
     (R_CB_T1, R_CB_B, R_MID_T, R_MID_B, R_TOP_E, R_TOP_L since P60) at 0.1 % plus 25 ppm/K x |T - 25| (Yageo RT
     V.16 pp.8-9). Each part takes its own basis by its parts.csv value, as revb.py does. Neither basis adds the
     makers' soldering-heat or load-life shifts (revb.py's stability basis): a bench board is new;
   - LM4040A: +-2.5 mV at 25 C (SNOS633N 5.8, LM4040AIM3, IR 100 uA), plus 1.2 mV for the 1 mA operating current and
     100 ppm/K (the datasheet's largest average coefficient) x |T - 25| away from 25 C, capped at its +-19 mV
     over-temperature limit;
   - LM2903B offset: +-2.5 mV at 25 C, +-4 mV away from it (SLCS005AH 5.6); bias current -50 nA.
   Gain, VBE and pair-match bounds are revb.py's, unchanged.

Each stage gets: the value with nominal parts (closed form and ngspice), the range over part tolerances at that
temperature (closed form; ngspice at the closed form's extreme corners), and the shift from 25 C. The shift on one
board is the sharper test of the temperature claims, because the parts' 25 C tolerances cancel in it; its range is
the closed form's, taking each factor with the same sign at both temperatures.

Bench conditions (PROCEDURES.md section S):
  brake: VSUP (the pack) 40 V, bus raised from below; VCHOP 14.3 V nominal (13.1-15.3 V); thresholds in volts above
         VSUP. Backup level: REF_CHOP x (R_CB_T1 + R_CB_T2 + R_CB_B) / R_CB_B.
  ready: VIN_HS (the pack) 48 V, VOUT_HS (the rail) raised from 40 V; threshold in volts below VIN_HS.
  weak:  lower pack: VIN_HS 36 V, the middle input lowered from 16 V; upper pack: middle input 18 V, VIN_HS lowered
         from 36 V; both read at the supply side of the 1 kohm that stands for the adapter's (D45).

Run: /tmp/sim-circuits-venv/bin/python testbed/predict_revb.py [--no-spice]   (from electronics/; 4 processes)
Writes testbed/predictions/revb-bench.json and prints the table PROCEDURES.md quotes.
"""
import csv, itertools, json, math, sys
from pathlib import Path
import numpy as np

E = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(E / 'sim' / 'circuits' / 'revb'))
import revb  # noqa: E402  (reads pdn/parts.csv; also puts ../ on the path for spice)
import spice  # noqa: E402

OUT = E / 'testbed' / 'predictions'
TEMPS = (-20, 25, 85)
VSUP_BENCH, VIN_READY, VIN_LOWER, MID_UPPER = 40.0, 48.0, 36.0, 18.0

# ------------------------------------------------------------------ faithful copy: the test board's values are the core's
STAGE_REFS = ['R_BK_E', 'R_BK_S', 'R_BK_L', 'R_BK_HYS', 'R_BK_C', 'C_BK', 'R_BK_K1', 'R_BK_K2', 'R_BK_FR', 'R_BK_FB',
              'C_BK_FR', 'C_BK_FB', 'Q_BK', 'Q_BKC', 'Q_BK_SINK', 'D_BK_RAW', 'D_BK_BUS', 'R_RAW_BLEED', 'U_CHOP_REF',
              'R_CHOP_REF', 'C_CHOP_REF', 'R_CB_T1', 'R_CB_T2', 'R_CB_B', 'C_CB', 'C_CB_2', 'U_CHOP_COMP',
              'Q_PR', 'R_PR_E', 'R_PR_B', 'R_PR_C', 'R_PR_L', 'C_PR', 'U_CMP_B', 'U_REF', 'R_REF',
              'R_MID_T', 'R_MID_B', 'C_MID', 'U_CMP_MID', 'Q_TOP', 'Q_TOPN', 'R_TOP_E', 'R_TOP_E2', 'R_TOP_L', 'C_TOP',
              'R_TOP_BIAS', 'D_TOP', 'D_TOPB', 'D_TOPC']


def check_copy():
    core = {p['ref']: p for p in csv.DictReader(open(E / 'pdn' / 'parts.csv'))}
    tb = {p['ref']: p for p in csv.DictReader(open(E / 'testbed' / 'parts.csv'))}
    bad = [f"{r}: core {core[r]['lcsc']} {core[r]['value']!r}, test board {tb.get(r, {}).get('lcsc')} {tb.get(r, {}).get('value')!r}"
           for r in STAGE_REFS if r not in tb or (tb[r]['lcsc'], tb[r]['value']) != (core[r]['lcsc'], core[r]['value'])]
    if bad: sys.exit('test board copy differs from the core:\n  ' + '\n  '.join(bad))


# ------------------------------------------------------------------ gain table at -20 C, same method as revb.BTAB
def hfe_row(T):
    """hFE of the onsemi MMBT5401 model (vendor BF) at VEC 5 V and revb.BTAB_I, at temperature T."""
    net = f"""hfe
{revb.model_text()}
VE e 0 5
VC c 0 0
IB b 0 DC 1u
Q1 c b e Qmmbt5401lt1
.temp {T}
.options tnom=27
.dc IB 5e-8 1.5e-4 2e-8
.end"""
    r = spice.run(net, ['vc#branch', 'i-sweep'])
    ic, ib = np.abs(r['vc#branch']), r['i-sweep']
    return tuple(round(float(np.interp(i, ic, ic / ib)), 1) for i in revb.BTAB_I)


def gain_table():
    model = {T: hfe_row(T) for T in (-40, -20, 25, 85)}
    scaled = {T: tuple(round(b * m / m25, 1) for b, m, m25 in zip(revb.BTAB[25], model[T], model[25])) for T in model}
    for T in (-40, 85):
        err = max(abs(a / b - 1) for a, b in zip(scaled[T], revb.BTAB[T]))
        if err > 0.02: sys.exit(f'gain method does not reproduce revb.BTAB at {T} C: {scaled[T]} against {revb.BTAB[T]}')
    revb.BTAB[-20] = scaled[-20]
    return dict(model_rows={T: list(v) for T, v in model.items()}, check_rows={T: list(scaled[T]) for T in (-40, 85)},
                minus20=list(revb.BTAB[-20]))


def _init(row):
    revb.BTAB[-20] = tuple(row)


# ------------------------------------------------------------------ per-temperature tolerances
def set_tolerances(T):
    dT = abs(T - 25)
    revb.RTOL = 0.01 + 100e-6 * dT
    revb.RTOL_THIN = 0.001 + 25e-6 * dT
    revb.REFTOL = min(2.5e-3 + 1.2e-3 + 100e-6 * dT * 2.5, 19e-3 + 1.2e-3) / 2.5
    revb.VIO = 2.5e-3 if T == 25 else 4e-3


def bounds(f, factors, T, extra=()):
    """f(T, s, *x) over every sign corner of factors and every x in extra (a list of tuples). Returns the nominal,
    the range, and the shift range from 25 C with the same corner at both temperatures."""
    rows = []
    for x in (extra or [()]):
        for sg in itertools.product((-1, 1), repeat=len(factors)):
            s = dict(zip(factors, sg))
            set_tolerances(T); a = f(T, s, *x)
            set_tolerances(25); b = f(25, s, *x)
            rows.append((a, a - b, sg, x))
    set_tolerances(T)
    return rows


def summarize(rows, nominal_T, nominal_25, idx=None):
    g = (lambda r: r[0]) if idx is None else (lambda r: r[0][idx])
    d = (lambda r: r[1]) if idx is None else (lambda r: r[1][idx])
    lo, hi = min(rows, key=g), max(rows, key=g)
    return dict(nominal=nominal_T, low=g(lo), high=g(hi), shift_nominal=nominal_T - nominal_25,
                shift_low=min(d(r) for r in rows), shift_high=max(d(r) for r in rows),
                corner_low=list(lo[2]) + list(lo[3]), corner_high=list(hi[2]) + list(hi[3]))


# ------------------------------------------------------------------ closed forms at the bench conditions
def brake_cf(T, s, vd, nD):
    on, off = revb.brake_cf(VSUP_BENCH, T, s, vd, nD)
    return np.array([on, off, on - off])


def ready_cf(T, s, early):
    return revb.ready_cf(VIN_READY, T, dict(s, early=early))


def lower_cf(T, s):
    """Lower pack (middle input to ground) at which MID_OK falls, read at the supply side of the 1 kohm."""
    mt, mb = revb.wt('MT', s['MT']), revb.wt('MB', s['MB'])
    v = (2.5 * (1 + s['ref'] * revb.REFTOL) + s['vio'] * revb.VIO) * (mt + mb) / mb
    return v * (1 + revb.RMW / (mt + mb))   # the divider current through the 1 kohm (as revb.weak_cf)


def upper_cf(T, s, early):
    v, ibn = revb.upper_trip(T, s, MID_UPPER, early)
    return v - revb.RMW * (MID_UPPER / (revb.W['MT'] + revb.W['MB']) - ibn)


def backup_cf(T, s):
    t1, t2, bb = revb.tolr('R_CB_T1', s['t1']), revb.tolr('R_CB_T2', s['t2']), revb.tolr('R_CB_B', s['bb'])
    vref = 2.5 * (1 + s['ref'] * revb.REFTOL) + s['vio'] * revb.VIO
    return vref * (t1 + t2 + bb) / bb


def closed_forms():
    out = {}
    z = lambda fs: {f: 0 for f in fs}
    nom25 = {}
    for T in (25,) + tuple(t for t in TEMPS if t != 25):
        set_tolerances(T); res = {}
        # brake: trigger, release, hysteresis
        nb = brake_cf(T, z(revb.FACTORS), 14.3, 2.0)
        rows = bounds(brake_cf, revb.FACTORS, T, list(itertools.product(revb.VCHOP, (1.8, 2.5))))
        if T == 25: nom25['brake'] = nb
        res['brake'] = {k: summarize(rows, float(nb[i]), float(nom25['brake'][i]), i) for i, k in enumerate(('trigger', 'release', 'hysteresis'))}
        # backup
        bf = ('t1', 't2', 'bb', 'ref', 'vio'); nbk = backup_cf(T, z(bf))
        if T == 25: nom25['backup'] = nbk
        res['backup'] = summarize(bounds(backup_cf, bf, T), nbk, nom25['backup'])
        # ready
        nr = ready_cf(T, z(revb.RFACT), 0)
        if T == 25: nom25['ready'] = nr
        res['ready'] = summarize(bounds(ready_cf, revb.RFACT, T, [(0,), (1,)]), nr, nom25['ready'])
        # weak, lower and upper
        lf = ('MT', 'MB', 'ref', 'vio'); nl = lower_cf(T, z(lf))
        if T == 25: nom25['lower'] = nl
        res['weak_lower'] = summarize(bounds(lower_cf, lf, T), nl, nom25['lower'])
        nu = upper_cf(T, z(revb.WFACT), 0)
        if T == 25: nom25['upper'] = nu
        res['weak_upper'] = summarize(bounds(upper_cf, revb.WFACT, T, [(0,), (1,)]), nu, nom25['upper'])
        out[T] = res
    set_tolerances(25)
    return out


# ------------------------------------------------------------------ ngspice at the bench conditions
def _brake_job(a):
    T, sg, vaf, vd, tag = a; set_tolerances(T); s = dict(zip(revb.FACTORS, sg))
    try:
        on, off, edges = revb.brake_threshold(VSUP_BENCH, T, s, vaf, vd)
    except RuntimeError as e:
        return dict(T=T, vaf=vaf, vdrv=vd, corner=tag, error=str(e)[:200])
    return dict(T=T, vaf=vaf, vdrv=vd, corner=tag, trigger=on, release=off, hysteresis=on - off, edges=edges)


def _ready_job(a):
    T, sg, tag = a; set_tolerances(T)
    r = revb._ready_job((VIN_READY, T, sg)); r['corner'] = tag
    return r


def _weak_job(a):
    kind, T, sg, tag = a; set_tolerances(T)
    mdl = revb.model_text(bf5401=revb.SPICE_BF[sg[8]]); lo, hi = 10.0, 17.0

    def ok_at(v):
        top, bot = (v, MID_UPPER) if kind == 'upper' else (VIN_LOWER - v, v)
        r = revb.sim_tran(revb.weak_body(top, bot, T, sg), T, '0.5m', 0.1, ['v(ok)'], mdl)
        return r['v(ok)'][-1] > 2.5
    for _ in range(12):
        m = (lo + hi) / 2
        lo, hi = (lo, m) if ok_at(m) else (m, hi)
    return dict(kind=kind, T=T, corner=tag, trip=(lo + hi) / 2)


def spice_runs(cf):
    import multiprocessing as mp
    jobs_b, jobs_r, jobs_w = [], [], []
    for T in TEMPS:
        b = cf[T]['brake']
        corners = {'nominal': tuple(0 for _ in revb.FACTORS), 'trigger_low': tuple(b['trigger']['corner_low'][:10]),
                   'trigger_high': tuple(b['trigger']['corner_high'][:10]), 'release_low': tuple(b['release']['corner_low'][:10])}
        for tag, sg in corners.items():
            for vaf in (10, 100):
                jobs_b.append((T, sg, vaf, 14.3 if tag != 'release_low' else b['release']['corner_low'][10], tag))
        r = cf[T]['ready']
        for tag, sg in (('nominal', (0,) * 6), ('low', tuple(r['corner_low'][:6])), ('high', tuple(r['corner_high'][:6]))):
            jobs_r.append((T, sg, tag))
        for kind in ('upper', 'lower'):
            k = 'weak_upper' if kind == 'upper' else 'weak_lower'
            jobs_w.append((kind, T, (0,) * 9, 'nominal'))
            if kind == 'upper':
                jobs_w += [(kind, T, tuple(cf[T][k]['corner_low'][:9]), 'low'), (kind, T, tuple(cf[T][k]['corner_high'][:9]), 'high')]
    with mp.get_context('spawn').Pool(4, initializer=_init, initargs=(revb.BTAB[-20],)) as pool:
        rb = pool.map(_brake_job, jobs_b); rr = pool.map(_ready_job, jobs_r); rw = pool.map(_weak_job, jobs_w)
    return dict(brake=rb, ready=[{k: v for k, v in x.items() if k != 'signs'} for x in rr], weak=rw)


def table(cf, sp):
    lines = ['| Stage | Quantity | Temp. C | Nominal, closed form | Nominal, ngspice | Range over tolerances | Shift from 25 C, nominal (range) |',
             '|---|---|---|---|---|---|---|']
    def spn(stage, T, key):
        if not sp: return ''
        if stage == 'brake':
            v = [r[key] for r in sp['brake'] if r['T'] == T and r['corner'] == 'nominal' and key in r]
        elif stage == 'ready':
            v = [r['dv'] for r in sp['ready'] if r['T'] == T and r['corner'] == 'nominal']
        else:
            v = [r['trip'] for r in sp['weak'] if r['T'] == T and r['corner'] == 'nominal' and r['kind'] == stage]
        return '' if not v else (f'{min(v):.3f}' if len(v) == 1 or max(v) - min(v) < 5e-4 else f'{min(v):.3f}-{max(v):.3f}')
    rows = [('Brake, V above VSUP', 'trigger', 'brake', 'trigger'), ('Brake, V above VSUP', 'release', 'brake', 'release'),
            ('Brake, V above VSUP', 'hysteresis', 'brake', 'hysteresis'), ('Brake backup, bus V', 'trip', 'backup', None),
            ('Ready, V below VIN_HS', 'ready', 'ready', None), ('Weak, lower pack V', 'trip', 'weak_lower', 'lower'),
            ('Weak, upper pack V', 'trip', 'weak_upper', 'upper')]
    for name, q, key, sub in rows:
        for T in TEMPS:
            d = cf[T][key][sub] if key == 'brake' else cf[T][key]
            s = spn('brake', T, sub) if key == 'brake' else spn('ready', T, None) if key == 'ready' else spn(sub, T, None) if sub else ''
            lines.append(f"| {name} | {q} | {T} | {d['nominal']:.3f} | {s} | {d['low']:.3f}-{d['high']:.3f} | "
                         f"{d['shift_nominal']:+.3f} ({d['shift_low']:+.3f} to {d['shift_high']:+.3f}) |")
    return '\n'.join(lines)


if __name__ == '__main__':
    check_copy(); OUT.mkdir(exist_ok=True)
    gains = gain_table()
    cf = closed_forms()
    sp = None if '--no-spice' in sys.argv else spice_runs(cf)
    result = dict(bench=dict(vsup_brake=VSUP_BENCH, vin_ready=VIN_READY, vin_lower=VIN_LOWER, mid_upper=MID_UPPER),
                  gain_table_minus20C=gains, closed_form={str(k): v for k, v in cf.items()}, spice=sp)
    if sp is None and (OUT / 'revb-bench.json').exists():
        result['spice'] = json.loads((OUT / 'revb-bench.json').read_text()).get('spice'); sp = result['spice']
    json.dump(result, open(OUT / 'revb-bench.json', 'w'), indent=1, default=float)
    print(json.dumps(gains))
    print(table(cf, sp))
