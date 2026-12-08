#!/usr/bin/env python3
"""Tinfox scenarios in MuJoCo with scripted, PD-tracked joint targets (no walking controller exists).

Model: tinfox/solidcraft/export/mjcf/tinfox_sim.xml (all RS06, 20.4 kg; export/README.md). Its position actuators
are the PD loop: torque = kp (q_ref - q) - kv qdot, clipped each step to the RS06 torque available at the joint's
speed on a 36 V bus (motor.py, validated voltage limit) and to the 36 N m command limit. Every scenario runs at
0.5x, 1x and 2x the nominal gains (kp 80 N m/rad, kv 2 N m s/rad): the spread is uncertainty, not a choice.

Scenarios: stand-up from lying, sit/stand, pose moves, trot in place, trot forward, crouch-jump and landing,
15 and 30 cm drops, 15 degree downhill trot, E-stop mid-stride (motors become passive dampers: the maker's
unpowered "damper" protection, modelled as shorted windings from motor.py constants), and a soft shutdown after a
descent (sit, zero torque).

Checks per run (results/tinfox/checks.json):
  * energy: actuator work in - work out = change in mechanical energy (MuJoCo KE + PE) + joint damping loss +
    contact loss, with the contact loss as the remainder, which must not be negative; and the work the actuators
    absorb is at most the work they put in plus the mechanical energy the robot lost.
  * static support: knee (crank) and hip torque while standing against m g / 4 x horizontal lever from the CAD
    leg geometry.
Outputs: results/tinfox/<scenario>_g<gain>.npz with t, tau[12], omega[12] for the bus model.
Usage: tinfox_scenarios.py [scenario ...]
"""
import json, math, pathlib, sys
import numpy as np
import mujoco
from motor import Motor

HERE = pathlib.Path(__file__).resolve().parent
XML = HERE.parents[2] / 'tinfox/solidcraft/export/mjcf/tinfox_sim.xml'
OUT = HERE / 'results' / 'tinfox'
L1, L2, FOOT_R = .170, .148, .022
LEGS = ('FL', 'FR', 'RL', 'RR')
KP0, KV0 = 80., 2.
GAINS = (.5, 1., 2.)
VBUS = 36.
STAND = (0., math.radians(30), math.radians(-60))
H0 = -(L1 + L2) * math.cos(math.radians(30))          # foot centre below the hip at the stand pose, -0.275 m
RS06 = Motor('RS06')
# shorted-winding damping at low speed, output side: kt_out (N m per Apk) x ke_ph x N / R_ph
B_SHORT = RS06.kt_out * RS06.ke_ph * RS06.N / RS06.R_ph


def ik(x, z):
    """Hip pitch and knee for a foot at (x forward, z up) from the hip axis (FK checked against the MJCF)."""
    r2 = x * x + z * z
    c = max(-1., min(1., (r2 - L1 * L1 - L2 * L2) / (2 * L1 * L2)))
    k = -math.acos(c)
    A, B = L1 + L2 * math.cos(k), L2 * math.sin(k)
    return math.atan2(-x, -z) - math.atan2(B, A), k


def smooth(s):
    s = min(1., max(0., s))
    return s * s * (3 - 2 * s)


def pose(feet, roll=(0, 0, 0, 0)):
    """feet: four (x, z) foot targets relative to each hip -> 12 targets (roll, hip, crank) in actuator order."""
    q = []
    for (x, z), r in zip(feet, roll):
        h, k = ik(x, z)
        q += [r, h, k]
    return np.array(q)


def stand_feet(dz=0., dx=0.):
    return [(.011 + dx, H0 + dz)] * 4


def trot(t, freq=2., lift=.05, stride=0., t0=0.):
    """Diagonal trot: FL+RR then FR+RL; stance feet sweep backward by `stride`, swing feet lift a half sine."""
    ph = ((t - t0) * freq) % 1.
    feet = []
    for leg in LEGS:
        p = ph if leg in ('FL', 'RR') else (ph + .5) % 1.
        if p < .5:          # swing
            s = p / .5
            x = -stride / 2 + stride * s
            z = H0 + lift * math.sin(math.pi * s)
        else:               # stance
            s = (p - .5) / .5
            x = stride / 2 - stride * s
            z = H0
        feet.append((.011 + x, z))
    return feet


LYING = np.array([0., math.radians(127), math.radians(-150)] * 4)
STAND_Q = pose(stand_feet())


def scenario(name):
    """-> (duration, init dict, target(t) -> (q_ref, mode), events for the bus)"""
    if name == 'stand_up':
        return 3.0, dict(q=LYING, z=.052), lambda t: (LYING + (STAND_Q - LYING) * smooth((t - .5) / 1.5), 'pd'), []
    if name == 'sit_stand':
        return 4.5, dict(), lambda t: (pose(stand_feet(dz=.085 * (.5 - .5 * math.cos(2 * math.pi * min(t, 4) / 2)))), 'pd'), []
    if name == 'pose_moves':
        def f(t):
            s = smooth((t % 1.5) / .75) - smooth(((t % 1.5) - .75) / .75)
            k = int(t // 1.5)
            if k == 0:    # pitch: front low, rear high
                feet = [(.011, H0 + .05 * s)] * 2 + [(.011, H0 - .02 * s)] * 2; roll = (0,) * 4
            elif k == 1:  # lean left: roll the legs
                feet = stand_feet(); roll = (math.radians(12) * s,) * 4
            elif k == 2:  # shift forward and back
                feet = stand_feet(dx=-.05 * s); roll = (0,) * 4
            else:         # deep crouch and height
                feet = stand_feet(dz=.10 * s); roll = (0,) * 4
            return pose(feet, roll), 'pd'
        return 6.0, dict(), f, []
    if name == 'trot_place':
        return 4.0, dict(), lambda t: (pose(trot(t) if t > .3 else stand_feet()), 'pd'), []
    if name == 'trot_fwd':
        return 4.0, dict(), lambda t: (pose(trot(t, stride=.10 * smooth((t - .3) / .5)) if t > .3 else stand_feet()), 'pd'), []
    if name.startswith('crouch_jump'):   # crouch_jump_ext<ms>: the push-off reference takes <ms> (default 60 ms)
        ext = int(name.split('_ext')[1]) / 1e3 if '_ext' in name else .06
        def f(t):
            if t < .3:
                return STAND_Q, 'pd'
            if t < .9:
                return pose(stand_feet(dz=.085 * smooth((t - .3) / .6))), 'pd'
            t1 = .9 + ext + .04                 # push done; return to the stand height over 0.15 s, no step
            if t < t1:
                return pose(stand_feet(dz=.085 - .115 * smooth((t - .9) / ext))), 'pd'
            return pose(stand_feet(dz=-.03 * (1 - smooth((t - t1) / .15)))), 'pd'
        return 2.5, dict(), f, []
    if name.startswith('drop'):
        h = int(name[4:]) / 100
        return 1.5, dict(z=-H0 + FOOT_R + h + .004), lambda t: (STAND_Q, 'pd'), []
    if name == 'downhill15':
        return 4.0, dict(slope=15), lambda t: (pose(trot(t, stride=.10 * smooth((t - .3) / .5)) if t > .3 else stand_feet()), 'pd'), []
    if name == 'estop_trot':
        def f(t):
            if t < 2.0:
                return pose(trot(t, stride=.10 * smooth((t - .3) / .5)) if t > .3 else stand_feet()), 'pd'
            return STAND_Q, 'damper'
        return 3.5, dict(), f, [(2.0, 'ESTOP')]
    if name == 'shutdown_after_descent':
        sit = pose([(-.06, -.03)] * 4)
        def f(t):
            if t < 3.0:
                return pose(trot(t, stride=.10 * smooth((t - .3) / .5)) if t > .3 else stand_feet()), 'pd'
            if t < 3.5:
                return STAND_Q, 'pd'
            if t < 5.0:
                return STAND_Q + (sit - STAND_Q) * smooth((t - 3.5) / 1.5), 'pd'
            return sit, 'zero'
        return 6.0, dict(slope=15), f, [(5.0, 'ZERO_CURRENT'), (5.1, 'DISARM'), (7.5, 'AUX_OFF')]
    raise KeyError(name)


SCENARIOS = ('stand_up', 'sit_stand', 'pose_moves', 'trot_place', 'trot_fwd', 'crouch_jump', 'drop15', 'drop30',
             'downhill15', 'estop_trot', 'shutdown_after_descent')


def build_limit_table(vbus):
    w = np.linspace(-60, 60, 241)
    up = np.array([RS06.torque_limit(x, +1, vbus) for x in w])
    dn = np.array([RS06.torque_limit(x, -1, vbus) for x in w])
    return w, up, dn


def run(name, gain, vbus=VBUS):
    m = mujoco.MjModel.from_xml_path(str(XML))
    m.opt.enableflags |= mujoco.mjtEnableBit.mjENBL_ENERGY
    d = mujoco.MjData(m)
    T, init, target, events = scenario(name)
    if 'slope' in init:   # downhill along +x: tilt gravity instead of the floor
        a = math.radians(init['slope'])
        m.opt.gravity[:] = (9.81 * math.sin(a), 0, -9.81 * math.cos(a))
    act_j = [m.actuator_trnid[i, 0] for i in range(m.nu)]
    qadr = np.array([m.jnt_qposadr[j] for j in act_j])
    vadr = np.array([m.jnt_dofadr[j] for j in act_j])
    knee_adr = [m.jnt_qposadr[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, f'{l}_knee')] for l in LEGS]
    rod_adr = [m.jnt_qposadr[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, f'{l}_rodpin')] for l in LEGS]
    q0 = init.get('q', STAND_Q)
    d.qpos[qadr] = q0
    for i, l in enumerate(LEGS):   # the loop: knee = crank, rod pin closes the parallelogram
        d.qpos[knee_adr[i]] = q0[3 * i + 2]
        d.qpos[rod_adr[i]] = q0[3 * i + 2]      # parallelogram: rod-pin angle equals the knee (qpos0: both -1.047)
    d.qpos[2] = init.get('z', -H0 + FOOT_R + .001)
    kp, kv = KP0 * gain, KV0 * gain
    m.actuator_gainprm[:, 0] = kp
    m.actuator_biasprm[:, 1] = -kp
    m.actuator_biasprm[:, 2] = -kv
    w_tab, up_tab, dn_tab = build_limit_table(vbus)
    hinge_dofs = [m.jnt_dofadr[j] for j in range(m.njnt) if m.jnt_type[j] == mujoco.mjtJoint.mjJNT_HINGE]
    damp = m.dof_damping[hinge_dofs].copy()
    mujoco.mj_forward(m, d)
    dt = m.opt.timestep
    n = int(round(T / dt))
    rec = {k: [] for k in ('t', 'tau', 'w', 'E', 'z', 'tilt', 'pdamp', 'contact_n')}
    mode_prev = 'pd'
    for k in range(n):
        t = d.time
        qref, mode = target(t)
        w = d.qvel[vadr]
        if mode == 'pd':
            hi = np.interp(w, w_tab, up_tab); lo = -np.interp(w, w_tab, dn_tab)
            m.actuator_forcerange[:, 0] = lo; m.actuator_forcerange[:, 1] = hi
            d.ctrl[:] = qref
        else:
            if mode != mode_prev:
                m.actuator_gainprm[:, 0] = 0.; m.actuator_biasprm[:, 1] = 0.
                m.actuator_biasprm[:, 2] = -(B_SHORT if mode == 'damper' else 0.)
            # shorted-winding torque saturates as the winding reactance grows: I = E / |Z|
            wr = np.abs(w) * RS06.N
            tmax = RS06.kt_out * RS06.ke_ph * wr / np.hypot(RS06.R_ph, wr * RS06.pp * RS06.L_ph)
            m.actuator_forcerange[:, 0] = -np.maximum(tmax, 1e-6); m.actuator_forcerange[:, 1] = np.maximum(tmax, 1e-6)
            d.ctrl[:] = 0.
        mode_prev = mode
        mujoco.mj_step(m, d)
        rec['t'].append(d.time)
        rec['tau'].append(d.actuator_force.copy())
        rec['w'].append(d.qvel[vadr].copy())
        rec['E'].append(d.energy[0] + d.energy[1])
        rec['z'].append(d.qpos[2])
        qw = d.qpos[3:7]
        rec['tilt'].append(math.degrees(math.acos(min(1., abs(1 - 2 * (qw[1] ** 2 + qw[2] ** 2))))))
        rec['pdamp'].append(float(np.sum(damp * d.qvel[hinge_dofs] ** 2)))
        rec['contact_n'].append(d.ncon)
    r = {k: np.array(v) for k, v in rec.items()}
    r['events'] = events
    r['mass'] = float(np.sum(m.body_mass))
    return r


def checks(name, gain, r):
    dt = r['t'][1] - r['t'][0]
    P = np.sum(r['tau'] * r['w'], axis=1)
    W_in = float(np.sum(np.maximum(P, 0)) * dt)
    W_out = float(-np.sum(np.minimum(P, 0)) * dt)
    dE = float(r['E'][-1] - r['E'][0])
    D_damp = float(np.sum(r['pdamp']) * dt)
    contact = W_in - W_out - dE - D_damp
    E_lost_max = float(r['E'][0] - r['E'].min())
    out = dict(scenario=name, gain=gain, fell=bool(r['tilt'].max() > 45), tilt_max_deg=round(float(r['tilt'].max()), 1),
               z_min=round(float(r['z'].min()), 3), z_max=round(float(r['z'].max()), 3),
               peak_tau=round(float(np.abs(r['tau']).max()), 1),
               peak_tau_joint=int(np.unravel_index(np.argmax(np.abs(r['tau'])), r['tau'].shape)[1]),
               rms_tau_max=round(float(np.sqrt((r['tau'] ** 2).mean(axis=0)).max()), 2),
               peak_speed=round(float(np.abs(r['w']).max()), 1),
               W_in_J=round(W_in, 1), W_out_J=round(W_out, 1), dE_mech_J=round(dE, 1), D_damping_J=round(D_damp, 2),
               D_contact_J=round(contact, 1),
               energy_ok=bool(contact > -.02 * max(W_in, 1.) and W_out <= W_in + E_lost_max + .02 * max(W_in, 1.)),
               W_out_bound_J=round(W_in + E_lost_max, 1))
    # landing: first contact after the start of flight to the lowest base height
    if name.startswith('drop') or name.startswith('crouch_jump'):
        z = r['z']
        k_land = int(np.argmax(r['contact_n'] > 0)) if name.startswith('drop') else \
            int(np.argmax(z)) + int(np.argmax(r['contact_n'][int(np.argmax(z)):] > 0))
        k_low = k_land + int(np.argmin(z[k_land:k_land + 600]))
        out['landing_s'] = round(float(r['t'][k_low] - r['t'][k_land]), 4)
        out['landing_W_out_J'] = round(float(-np.sum(np.minimum(P[k_land:k_low + 200], 0)) * dt), 1)
        out['jump_height_m'] = round(float(z.max() - z[0]), 3) if name.startswith('crouch_jump') else None
    return out


def static_check(r):
    """Standing support torque against m g / 4 x lever (CAD geometry), from the first stand scenario."""
    k = r['t'] > 4.1                                       # sit_stand holds the stand pose from 4.0 s
    tau = np.abs(r['tau'][k]).mean(axis=0)
    F = r['mass'] * 9.81 / 4
    knee_lever = L2 * math.sin(math.radians(30))           # knee to foot, horizontal, at hip 30 / knee -60
    hip_lever = abs(-L1 * math.sin(math.radians(30)) - L2 * math.sin(math.radians(-30)))   # 0.011 m
    return dict(mass_kg=round(r['mass'], 2), F_per_foot_N=round(F, 1),
                knee_static_Nm=round(F * knee_lever, 2), knee_sim_Nm=[round(float(tau[3 * i + 2]), 2) for i in range(4)],
                hip_static_Nm=round(F * hip_lever, 2), hip_sim_Nm=[round(float(tau[3 * i + 1]), 2) for i in range(4)],
                note='static share is equal per foot; the sim shares by the real centre of mass, and the leg weight '
                     'adds to the hip torque')


def main(names):
    OUT.mkdir(parents=True, exist_ok=True)
    allc = json.loads((OUT / 'checks.json').read_text()) if (OUT / 'checks.json').exists() else {}
    for name in names:
        for g in GAINS:
            r = run(name, g)
            np.savez_compressed(OUT / f'{name}_g{g}.npz', t=r['t'], tau=r['tau'], w=r['w'], z=r['z'],
                                tilt=r['tilt'], E=r['E'], events=np.array(r['events'], dtype=object))
            c = checks(name, g, r)
            if name == 'sit_stand' and g == 1.:
                allc['static_support'] = static_check(r)
            allc[f'{name}_g{g}'] = c
            print(json.dumps(c))
    (OUT / 'checks.json').write_text(json.dumps(allc, indent=1) + '\n')


if __name__ == '__main__':
    main(sys.argv[1:] or SCENARIOS)
