#!/usr/bin/env python3
"""Tinfox's battery power and per-cell current, from the scenario simulations in electronics/sim/scenarios.

Runs the MuJoCo scenarios of tinfox_scenarios.py (stand, trot in place, trot forward at about 0.4 m/s, 15 degree
downhill trot, crouch-jump) at the three gain sets, converts joint torque and speed to battery power with motor.py
(RS06 model) at both loss ends, and reports
  - the mean battery power over the steady part (stand: after 4.1 s of sit_stand; trots: after 1 s), and
  - the largest 1 s moving average, which is what the core's INA237 sees with its ~1 s averaging (pdn P60).
Nothing here is new modelling: the motor model, the gaits and their validation are those of
electronics/sim/scenarios/REPORT.md sections 3-4. The traces reproduce checks.json's W_in and W_out exactly.

Regen: f = 1 (braking power returned) and f = 0 (none) are both reported, as in REPORT.md section 3.

Meshes: the STL files are not committed (tinfox/.gitignore). Pass --mjcf to an export directory that has them
(for example the main checkout's tinfox/solidcraft/export/mjcf). The five '*-collision.stl' visual meshes may be
missing there too; their geoms have contype 0 and every body has an explicit <inertial>, so they change nothing in
the dynamics, and the script drops them into a temporary copy of the XML.

Usage: python robot_current.py --mjcf <dir with tinfox_sim.xml and the STLs>   -> data/robot_power.json
Needs numpy and mujoco (the Tinfox CAD venv has both, electronics/sim/scenarios/README.md).
"""
import argparse, json, os, pathlib, sys, tempfile
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
SCEN = HERE.parents[1] / 'sim' / 'scenarios'
sys.path.insert(0, str(SCEN))
import tinfox_scenarios as ts          # noqa: E402
from motor import Motor               # noqa: E402

CASES = {'stand': ('sit_stand', 4.1), 'trot_place': ('trot_place', 1.0), 'trot_fwd': ('trot_fwd', 1.0),
         'downhill15': ('downhill15', 1.0), 'crouch_jump': ('crouch_jump', 0.0)}


def stripped_xml(src_dir):
    src = pathlib.Path(src_dir) / 'tinfox_sim.xml'
    tmp = pathlib.Path(tempfile.mkdtemp(prefix='tinfox_mjcf_'))
    for f in pathlib.Path(src_dir).glob('*.stl'):
        os.symlink(f, tmp / f.name)
    lines = [l for l in src.read_text().splitlines()
             if not ('collision.stl' in l or ('-collision"' in l and 'contype="0"' in l))]
    (tmp / 'tinfox_sim.xml').write_text('\n'.join(lines) + '\n')
    return tmp / 'tinfox_sim.xml'


def max_window_mean(t, p, win=1.0):
    dt = np.gradient(t)
    cs = np.r_[0., np.cumsum(p * dt)]
    tc = np.r_[t[0], t + dt]
    j = np.searchsorted(tc, tc + win)
    ok = j < len(tc)
    if not ok.any():
        return None
    i = np.nonzero(ok)[0]
    return float(((cs[j[i]] - cs[i]) / (tc[j[i]] - tc[i])).max())


def main(mjcf):
    ts.XML = stripped_xml(mjcf)
    m = Motor('RS06')
    out = {}
    for case, (name, t0) in CASES.items():
        for g in ts.GAINS:
            r = ts.run(name, g)
            t, tau, w = r['t'], r['tau'], r['w']
            P = (tau * w).sum(1)
            dt = t[1] - t[0]
            rec = dict(W_in_J=round(float(np.maximum(P, 0).sum() * dt), 1),
                       W_out_J=round(float(-np.minimum(P, 0).sum() * dt), 1))
            k = t >= t0
            for end in ('regen_max', 'loss_max'):
                Pj = m.bus_power(tau, w, end, vbus=36.)
                for f in (1, 0):
                    Pb = (Pj if f else np.maximum(Pj, 0.)).sum(1)[k]
                    tk = t[k]
                    rec[f'{end}_f{f}'] = dict(mean_W=round(float(np.trapezoid(Pb, tk) / (tk[-1] - tk[0])), 1),
                                              max_1s_W=(round(max_window_mean(tk, Pb), 1)
                                                        if tk[-1] - tk[0] > 1.05 else None))
            out[f'{case}_g{g}'] = rec
            print(case, g, json.dumps(rec))
    (HERE / 'data' / 'robot_power.json').write_text(json.dumps(out, indent=1) + '\n')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--mjcf', default=str(HERE.parents[2] / 'tinfox/solidcraft/export/mjcf'))
    main(ap.parse_args().mjcf)
