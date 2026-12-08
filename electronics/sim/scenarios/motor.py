#!/usr/bin/env python3
"""Actuator electrical model: joint torque and speed -> battery-side (DC bus) power, for RobStride RS06, RS03, RS04.

Physics, from the maker's constants only (inputs/motors.csv):
  * back-EMF E = Ke * rotor speed (Ke line-line rms per rotor krpm), phase peak = Ke*sqrt(2/3)
  * phase current from the maker's torque-current pairs (no-load, rated, peak), straight lines between them
  * voltage limit: |Vq + j Vd| <= V_lim_factor * Vbus / sqrt(3) (phase peak, space-vector PWM),
    Vq = E + R_ph I, Vd = omega_e L_ph I, with R_ph = R_line/2 and L_ph = L_line/2, Id = 0 (no field weakening)
  * bus power = mechanical power through the gear (divided by gear efficiency when motoring, multiplied when
    braking) + copper loss 1.5 I^2 R_ph + driver loss + no-load drag. Two ends bound every unpublished loss:
      regen_max : cold copper -10 %, current -10 %, gear 1.00, no driver or drag loss (most energy returned)
      loss_max  : copper at 145 C +10 %, current +10 %, gear 0.90, driver 3 % + 1 W, drag from the no-load current
Validation (run this file): the maker's 48 V torque-speed tables (S p20, p24, p32) are NOT used to build the
model. The model predicts the top speed at each printed torque from Ke, R, L and the current map, and the error
is reported. An independent bound is also checked: battery current <= 0.87 x phase Apk (power through a
Vbus/sqrt(3) phase voltage), ACTUATORS.md section 10.

Sources (full entries in inputs/sources.csv; every constant's page is in inputs/motors.csv):
  [S]   RobStride RS series spec sheet, 2026-10-09: R_line, L_line, poles, gear, no-load current, rated and
        peak points, output inertia (RS06 p31-32, RS03 p19-20, RS04 p23-24); T-N tables p20, p24, p32.
  [M03] [M04] [M06] RobStride CAN user manuals, 2026-10-23: back-EMF (p7-8), rated and peak phase currents.
  Repository: https://github.com/RobStride/Product_Information at commit 9dcbce6d.
  Ours, claims to check: electronics/ACTUATORS.md:72-145 (how the constants were read; the rotor-side
  line-line reading of Ke at :96) and :243-338 (the 0.87 x Apk bus-current bound).
"""
import csv, json, math, pathlib
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
ALPHA = 0.00393
ENDS = {
    'regen_max': dict(T=25., r_tol=.9, i_tol=.9, gear=1.0, drv_k=0., drv_w=0., drag=0.),
    'loss_max': dict(T=145., r_tol=1.1, i_tol=1.1, gear=.90, drv_k=.03, drv_w=1., drag=1.),
}


def load_inputs(path=HERE / 'inputs' / 'motors.csv'):
    rows = {r['name']: r for r in csv.DictReader(open(path))}
    motors = {}
    for name, r in rows.items():
        m, key = name.split('.', 1)
        if m == 'all':
            continue
        v = r['value']
        try:
            v = float(v)
        except ValueError:
            v = [tuple(float(x) for x in p.split('@')) for p in v.split(',')] if '@' in v else v
        motors.setdefault(m, {})[key] = v
    return motors, rows


MOTORS, ROWS = load_inputs()


class Motor:
    def __init__(self, name):
        p = MOTORS[name]
        self.name = name
        self.ke_ph = p['Ke'] * math.sqrt(2 / 3) / (1000 * 2 * math.pi / 60)   # V phase peak per rotor rad/s
        self.R_ph = p['R_line'] / 2
        self.L_ph = p['L_line'] / 2
        self.N = p['gear']
        self.pp = p['pole_pairs']
        self.tau_pts = (0., p['tau_rated'], p['tau_peak'])
        self.I_pts = (p['I_noload'] * math.sqrt(2), p['I_rated'], p['I_peak'])
        self.tau_peak = p['tau_peak']
        self.I_peak = p['I_peak']
        self.kt_out = 1.5 * self.ke_ph * self.N            # N m per phase Apk at the output, no saturation, no gear loss
        self.drag_tau = p['I_noload'] * math.sqrt(2) * self.kt_out   # output torque the no-load current overcomes

    def current(self, tau, i_tol=1.0):
        """Phase current, Apk, for output torque tau (maker pairs, straight lines; extrapolated past the peak)."""
        t = abs(tau)
        I = np.interp(t, self.tau_pts, self.I_pts)
        over = t > self.tau_peak
        slope = (self.I_pts[2] - self.I_pts[1]) / (self.tau_pts[2] - self.tau_pts[1])
        I = np.where(over, self.I_peak + (t - self.tau_peak) * slope, I)
        return I * i_tol

    def torque_from_current(self, I):
        return np.interp(I, self.I_pts, self.tau_pts)

    def phase_voltage(self, tau, omega, T=25.):
        """Phase-peak voltage magnitude needed at output torque tau and output speed omega (signed)."""
        wr = omega * self.N
        E = self.ke_ph * wr
        I = np.sign(tau) * self.current(tau)
        R = self.R_ph * (1 + ALPHA * (T - 25))
        return np.hypot(E + R * I, wr * self.pp * self.L_ph * I)

    def max_speed(self, tau, vbus, factor=1.0, T=25.):
        """Highest output speed (rad/s, motoring) at which the drive can still produce tau."""
        vlim = factor * vbus / math.sqrt(3)
        lo, hi = 0., 400.
        if self.phase_voltage(tau, 0., T) > vlim:
            return 0.
        for _ in range(60):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if self.phase_voltage(tau, mid, T) <= vlim else (lo, mid)
        return lo

    def torque_limit(self, omega, sign, vbus, factor=1.0, T=25.):
        """Largest |torque| available in direction `sign` at output speed omega (voltage and current limits)."""
        vlim = factor * vbus / math.sqrt(3)
        lo, hi = 0., self.tau_peak
        if self.phase_voltage(sign * hi, omega, T) <= vlim:
            return hi
        for _ in range(40):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if self.phase_voltage(sign * mid, omega, T) <= vlim else (lo, mid)
        return lo

    def bus_power(self, tau, omega, end='loss_max', T=None, vbus=None):
        """Battery-side power drawn by one actuator (W, negative = returned to the bus), arrays allowed.
        With vbus given, drawn power is capped at what the phase-voltage limit lets through,
        1.5 x Vbus/sqrt(3) x I + driver loss (the 0.87 x Apk ceiling, ACTUATORS.md s10)."""
        e = ENDS[end]
        T = e['T'] if T is None else T
        tau, omega = np.asarray(tau, float), np.asarray(omega, float)
        pm = tau * omega
        shaft = np.where(pm >= 0, pm / e['gear'], pm * e['gear'])
        I = self.current(tau, e['i_tol'])
        cu = 1.5 * I ** 2 * self.R_ph * e['r_tol'] * (1 + ALPHA * (T - 25))
        drag = e['drag'] * self.drag_tau * np.abs(omega)
        drv = e['drv_k'] * (np.abs(pm) + cu) + e['drv_w']
        P = shaft + cu + drag + drv
        if vbus is not None:
            P = np.minimum(P, 1.5 * np.asarray(vbus) / math.sqrt(3) * I + drv)
        return P


def validate():
    out, fig_data = {}, {}
    for name in ('RS06', 'RS03', 'RS04'):
        m = Motor(name)
        p = MOTORS[name]
        rows = []
        for tau, rpm in p['TN48']:
            w = m.max_speed(tau, 48.0) * 60 / (2 * math.pi)
            rows.append(dict(torque_Nm=tau, maker_rpm=rpm, model_rpm=round(w, 1),
                             error_pct=round(100 * (w - rpm) / rpm, 1)))
        nl = 48 / math.sqrt(3) / m.ke_ph / m.N * 60 / (2 * math.pi)
        # independent bound: battery current at the voltage-limited corner <= 0.87 x Apk
        bound = []
        for tau, rpm in p['TN48']:
            w = rpm * 2 * math.pi / 60
            P = float(m.bus_power(tau, w, 'loss_max'))   # uncapped, so the check is independent
            Ib = P / 48
            bound.append(dict(torque_Nm=tau, bus_A=round(Ib, 2), ceiling_A=round(.87 * float(m.current(tau, 1.1)), 2)))
        kt_print = {'RS06': 1.09, 'RS03': 2.36, 'RS04': 2.1}[name]
        out[name] = dict(
            tn48=rows,
            max_abs_error_pct_at_rated_and_peak=max(abs(r['error_pct']) for r in rows
                                                    if r['torque_Nm'] in (p['tau_rated'], p['tau_peak'])
                                                    or r['torque_Nm'] == max(x[0] for x in p['TN48'])),
            noload_rpm_model=round(nl, 1), noload_rpm_maker={'RS06': 480, 'RS03': 195, 'RS04': 200}[name],
            kt_out_from_Ke_per_Arms=round(m.kt_out * math.sqrt(2), 3), kt_printed_per_Arms=kt_print,
            kt_at_peak_per_Arms=round(p['tau_peak'] / (p['I_peak'] / math.sqrt(2)), 3),
            bus_current_vs_087_bound=bound,
            bound_ok=all(b['bus_A'] <= b['ceiling_A'] for b in bound))
        fig_data[name] = (p['TN48'], m)
        if name == 'RS06':
            out[name]['tn48_canfd_compare'] = [dict(torque_Nm=t, maker_rpm=r, model_rpm=round(
                m.max_speed(t, 48.0) * 60 / (2 * math.pi), 1)) for t, r in p['TN48_canfd']]
            out[name]['tn36_model'] = [dict(torque_Nm=t, model_rpm=round(m.max_speed(t, 36.0) * 60 / (2 * math.pi), 1))
                                       for t in (5, 11, 20, 30, 36)]
            # wrong-reading check: L read as phase inductance
            m2 = Motor(name); m2.L_ph *= 2
            out[name]['if_L_were_phase'] = [dict(torque_Nm=t, maker_rpm=r, model_rpm=round(
                m2.max_speed(t, 48.0) * 60 / (2 * math.pi), 1)) for t, r in p['TN48']]
    (HERE / 'results').mkdir(exist_ok=True)
    (HERE / 'results' / 'motor_validation.json').write_text(json.dumps(out, indent=1) + '\n')
    try:
        import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
        f, ax = plt.subplots(1, 3, figsize=(13, 4))
        for a, (name, (tn, m)) in zip(ax, fig_data.items()):
            ts = np.linspace(0.5, m.tau_peak, 60)
            for fac, ls, lab in ((1.0, '-', 'model, Ke nominal'),):
                a.plot([m.max_speed(t, 48) * 60 / (2 * math.pi) for t in ts], ts, ls, label=lab)
            for k, ls in ((1.1, ':'), (0.9, ':')):
                mm = Motor(name); mm.ke_ph *= k
                a.plot([mm.max_speed(t, 48) * 60 / (2 * math.pi) for t in ts], ts, ls, color='gray',
                       label=f'Ke x{k}')
            a.plot([r for _, r in tn], [t for t, _ in tn], 'ko', label='maker 48 V table')
            if name == 'RS06':
                a.plot([r for _, r in MOTORS['RS06']['TN48_canfd']], [t for t, _ in MOTORS['RS06']['TN48_canfd']],
                       'rx', label='maker CAN-FD curve')
            a.set_title(f'{name}: torque-speed at 48 V'); a.set_xlabel('rpm'); a.set_ylabel('N m'); a.grid(alpha=.3)
            a.legend(fontsize=7)
        f.tight_layout(); f.savefig(HERE / 'figures' / 'motor_tn_validation.png', dpi=110)
    except ImportError:
        pass
    return out


if __name__ == '__main__':
    r = validate()
    for k, v in r.items():
        print(k, 'T-N 48 V:', ', '.join(f"{x['torque_Nm']}@{x['maker_rpm']}->{x['model_rpm']} ({x['error_pct']:+}%)"
                                         for x in v['tn48']))
        print('   no-load model', v['noload_rpm_model'], 'rpm; Kt from Ke', v['kt_out_from_Ke_per_Arms'],
              'printed', v['kt_printed_per_Arms'], 'at peak', v['kt_at_peak_per_Arms'], '; 0.87 Apk bound ok:',
              v['bound_ok'])
