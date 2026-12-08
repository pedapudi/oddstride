"""HYG015N10NS1TA (Huayi, 100 V, 1.5 mohm max, TOLL) for ngspice, built from its datasheet (V1.0).

No maker model exists. Each parameter comes from named datasheet points (inputs/hyg015-datasheet.csv) in closed form;
validate_hyg015.py checks the model against the other points and against Infineon's IPT015N10N5 model.

Channel and body diode (an ngspice VDMOS whose own capacitances are set to ~0):
  Vto, Kp,    four numbers, four unknowns (channel()): Fig. 5 at Vds 3 V, 298 A at Vgs 5 V and 690 A at 6 V; Fig. 5's
  mtriode,    110 A at (5 V, 0.25 V), the linear region; Rds(on) 1.2 mohm typ at 10 V, 100 A (p.2). Rs is a third of
  Rd + Rs     Rd + Rs (our split; Infineon's IPT015N10N5 model has a similar 0.24 mohm source resistance).
              Fig. 10's 5.0 V plateau at 100 A disagrees with Fig. 5: with the same Kp and Rs it needs a threshold about
              0.8 V higher. VTO holds both; the datasheet's Vgs(th), 2-4 V, spans them.
  Is, N, Rb   Fig. 8 at 25 C: 1 A at 0.645 V and 10 A at 0.71 V give N and Is; 0.82 V at 100 A gives Rb.
  Eg          Fig. 8 at 175 C: 10 A at 0.585 V (Xti 3, the SPICE default for a pn junction).
  Rg          1.3 ohm (p.3 table).
Capacitances, from the datasheet curves themselves (no shape fitted). Each is a continuous piecewise-linear C(V)
through the read points; its exact integral (a smooth piecewise quadratic charge) drives a 1 nF capacitor through a
controlled source, the construction Infineon's own models use, so charge is conserved:
  Cgs         Ciss - Crss of Fig. 9: 11.75 nF at 0 V to 12.13 nF at 30 V; 12.0 nF, constant.
  Cgd(Vdg)    Vdg >= 0: Fig. 9 Crss, 0-30 V; above 30 V, 120 pF x (30/Vdg)^0.5 (abrupt-junction law; no data).
              Vdg < 0 (channel on, Vds below Vgs): above the plateau Fig. 10 rises 5 V in 95 nC, so Cgs + Cgd = 19 nF
              and Cgd = 7.0 nF. Between, a straight line from 2.55 nF at 0 V to 7.0 nF at -x, with x set so that the
              plateau charge from Vdg 75 V to -4.6 V is Fig. 10's 51 nC (x = 3.6 V). The straight line is our assumption.
  Cds(Vds)    Fig. 9 Coss - Crss, 0-30 V; above 30 V, Cds(30) x (30/Vds)^0.5 (no data). CDS_SCALE varies it.
Package (vendor): Lg 2.7 nH, Ls 0.5 nH, Ld 0.1 nH, from Infineon's IPT015N10N5 model, the same TOLL package.
BV 100 V minimum (p.2). Above it the part is in avalanche; scripts flag that, the model does not limit it.
Not modelled: temperature in the channel (Fig. 7 Rds(T) is applied by hand where heat matters; the diode follows
Fig. 8's 175 C curve through Eg and Xti), reverse recovery (Qrr 195 nC; no case here hard-commutates the body
diode), Fig. 5's rise in saturation (likely self-heating in a pulsed curve).
"""
import csv, math
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
VT = 0.025693  # kT/q at 25 C


def sheet(fig, curve=None):
    rows = [r for r in csv.DictReader(open(HERE / 'inputs' / 'hyg015-datasheet.csv'))
            if r['figure'] == fig and (curve is None or r['curve'] == curve)]
    return np.array([float(r['x']) for r in rows]), np.array([float(r['y']) for r in rows])


def ids(vgs, vds, vto, kp, mt, rext):
    """Terminal current of ngspice's VDMOS (Lambda 0) with source resistance rext/3 and drain resistance 2 rext/3:
    Id = Kp mt (Vov Vch - mt Vch^2 / 2) up to Vch = Vov / mt, then Kp/2 Vov^2."""
    from scipy.optimize import brentq
    def f(i):
        vov = vgs - i * rext / 3 - vto
        if vov <= 0:
            return -i
        vch = min(vds - i * rext, vov / mt)
        return kp * mt * (vov * vch - mt * vch ** 2 / 2) - i
    return brentq(f, 0, 2000)


def channel():
    """Vto, Kp, mtriode, Rd + Rs from four datasheet numbers, four unknowns: Fig. 5 298 A at (5 V, 3 V), 690 A at
    (6 V, 3 V) and 110 A at (5 V, 0.25 V); Rds(on) 1.2 mohm at (10 V, 100 A). Then the Fig. 10 variant: the threshold
    that puts the plateau at 5.0 V for 100 A with the same Kp, mtriode and Rs, and Rd from Rds(on) again."""
    from scipy.optimize import fsolve
    def eqs(x):
        vto, lkp, lmt, lre = x; kp, mt, re_ = math.exp(lkp), math.exp(lmt), math.exp(lre)
        return [ids(5, 3, vto, kp, mt, re_) / 298 - 1, ids(6, 3, vto, kp, mt, re_) / 690 - 1,
                ids(5, 0.25, vto, kp, mt, re_) / 110 - 1, (0.12 / ids(10, 0.12, vto, kp, mt, re_)) / 1.2e-3 - 1]
    x = fsolve(eqs, [3.0, math.log(170), math.log(2.5), math.log(0.8e-3)], xtol=1e-10)
    vto, kp, mt, rext = x[0], math.exp(x[1]), math.exp(x[2]), math.exp(x[3])
    assert max(map(abs, eqs(x))) < 1e-6, eqs(x)
    rs = rext / 3
    vto10 = 5.0 - 100 * rs - math.sqrt(2 * 100 / kp)
    return {'fig5': vto, 'fig10': vto10}, kp, mt, rext


VTO, KP, MTRIODE, REXT = channel()
DIODE_N = (0.71 - 0.645) / (VT * math.log(10))
DIODE_IS = 1.0 / math.exp(0.645 / (DIODE_N * VT))
DIODE_RB = (0.82 - (0.645 + DIODE_N * VT * math.log(100))) / 100


def _diode_eg(i=10.0, v=0.585, t=448.15, t0=298.15, xti=3.0):
    # SPICE: Is(T) = Is (T/T0)^(Xti/N) exp(Eg/(N Vt(T)) (T/T0 - 1)); solve V(I, T) = v for Eg
    vt = VT * t / t0
    ln_is_needed = math.log(i) - (v - i * DIODE_RB) / (DIODE_N * vt)
    return (ln_is_needed - math.log(DIODE_IS) - xti / DIODE_N * math.log(t / t0)) * DIODE_N * vt / (t / t0 - 1)


DIODE_EG = _diode_eg()


CGS, CGD_ON, RG = 12.0e-9, 19e-9 - 12.0e-9, 1.3
HI = np.array([40, 50, 60, 70, 80, 100, 120.0])


def cgd_curve():
    """(Vdg, C) breakpoints of the gate-drain capacitance, and the ramp width x below 0 V."""
    v, c = sheet('fig9', 'Crss'); c = c * 1e-12
    pos_q = np.trapezoid(c, v) + 2 * c[-1] * math.sqrt(30) * (math.sqrt(75) - math.sqrt(30))
    x = (CGD_ON * 4.6 - (51e-9 - pos_q)) * 2 / (CGD_ON - c[0])
    return np.concatenate([[-x], v, HI]), np.concatenate([[CGD_ON], c, c[-1] * np.sqrt(30 / HI)]), x


def cds_curve():
    v, coss = sheet('fig9', 'Coss'); _, crss = sheet('fig9', 'Crss')
    c = (coss - crss) * 1e-12
    return np.concatenate([v, HI]), np.concatenate([c, c[-1] * np.sqrt(30 / HI)])


def charge_expr(vx, cx, X, c0=1e-9):
    """Q(V)/c0 for the continuous piecewise-linear C through (vx, cx), flat outside it, zero at 0 V:
    C(V) = cx[0] + sum_i ds_i max(V - v_i, 0), so Q(V) = cx[0] V + sum_i ds_i / 2 (max(V - v_i, 0)^2 - max(-v_i, 0)^2)."""
    s = np.diff(cx) / np.diff(vx)
    ds = np.diff(np.concatenate([[0], s, [0]]))
    terms = [f'{cx[0] / c0:.6g}*({X})']
    for vi, d in zip(vx, ds):
        terms.append(f'{d / 2 / c0:.6g}*(max(({X})-({vi:.6g}),0)**2-{max(-vi, 0) ** 2:.6g})')
    return ' + '.join(terms)


def c_of(vx, cx, v):
    return np.interp(v, vx, cx)


def _ids_rs_rd(vgs, vds, vto, rs, rd):
    from scipy.optimize import brentq
    def f(i):
        vov = vgs - i * rs - vto
        vch = min(vds - i * (rs + rd), vov / MTRIODE)
        return KP * MTRIODE * (vov * vch - MTRIODE * vch ** 2 / 2) - i
    return brentq(f, 0, 2000)


def core_model(vto):
    """Rs stays REXT/3 (a property of the die and package); Rd takes up what Rds(on) 1.2 mohm at 10 V leaves."""
    mt = MTRIODE
    rs = REXT / 3
    from scipy.optimize import brentq
    rd = brentq(lambda rd: 0.12 / _ids_rs_rd(10, 0.12, vto, rs, rd) - 1.2e-3, 1e-7, 1.2e-3)
    return (f"VDMOS(nchan Vto={vto:.4g} Kp={KP:.5g} mtriode={mt:.4g} Rd={rd:.4g} Rs={rs:.4g} "
            f"Lambda=0 Cgs={CGS:.4g} Cgdmax=1p Cgdmin=1p Cjo=1p Is={DIODE_IS:.4g} N={DIODE_N:.4g} "
            f"Rb={DIODE_RB:.4g} Eg={DIODE_EG:.4g} Xti=3)")


def subckt(name='HYG015', variant='fig5', vto=None, lg=2.7e-9, ls=0.5e-9, ld=0.1e-9, cds_scale=1.0):
    """Three-terminal subcircuit (d g s). vto overrides the threshold (spread studies; Rds(on) at 10 V stays
    1.2 mohm); cds_scale multiplies the drain-source capacitance (sensitivity above 30 V, where the sheet has no data)."""
    vto = VTO[variant] if vto is None else vto
    gv, gc, _ = cgd_curve(); dv, dc = cds_curve()
    return f""".subckt {name} d g s
LD d d1 {ld}
LG g g0 {lg}
RG g0 g1 {RG}
LS s1 s {ls}
M1 d1 g1 s1 s1 {name}_M
.model {name}_M {core_model(vto)}
EGD d1 qgd VALUE={{V(d1,g1) - ({charge_expr(gv, gc, 'V(d1,g1)')})}}
CGD qgd g1 1n
EDS d1 qds VALUE={{V(d1,s1) - ({charge_expr(dv, dc * cds_scale, 'V(d1,s1)')})}}
CDS qds s1 1n
.ends {name}"""


RTHJC = 0.35  # K/W, HYG015N10NS1TA V1.0 p.2 thermal table
TJMAX = 175.0  # C, same sheet p.1 absolute maximum ratings


def zth(t):
    """Junction-to-case single-pulse thermal impedance (K/W) at pulse length t (s): Fig. 4 read points x RthJC,
    interpolated on log-log axes; below 10 us it follows sqrt(t) (one-dimensional heating of the die)."""
    x, y = sheet('fig4')
    t = np.atleast_1d(np.asarray(t, float))
    z = np.where(t < x[0], y[0] * np.sqrt(t / x[0]), np.exp(np.interp(np.log(t), np.log(x), np.log(y))))
    return RTHJC * z if z.size > 1 else RTHJC * float(z[0])


def repeated_rise(p, tp, period):
    """Peak junction rise above the case (K) for rectangular pulses of power p (W) and length tp (s) every period (s):
    the superposition estimate D*Rth + (1-D)*Zth(T+tp) - Zth(T) + Zth(tp) for a pulse train (the method of onsemi
    application note AN569/D, "Transient Thermal Resistance - General Data and Its Use")."""
    d = tp / period
    return p * (d * RTHJC + (1 - d) * zth(period + tp) - zth(period) + zth(tp))


if __name__ == '__main__':
    print(f'Vto fig5 {VTO["fig5"]:.3f} V, fig10 {VTO["fig10"]:.3f} V, Kp {KP:.1f} A/V^2, mtriode {MTRIODE:.3f}, Rd+Rs {REXT*1e3:.3f} mohm; diode N {DIODE_N:.3f} '
          f'Is {DIODE_IS:.3g} Rb {DIODE_RB * 1e3:.3f} mohm Eg {DIODE_EG:.3f}; Cgd ramp {cgd_curve()[2]:.2f} V')
    for k, v in VTO.items():
        print(k, core_model(v))
