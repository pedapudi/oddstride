"""Candidate part changes (scratch only): carrier lane relief and fascia end trim.
Builds the variant STLs from parts/*.json plus the named-parameter edits below and swaps them into
the checker's installed world. `python variants.py build` writes work/variants/*.stl."""
import sys, json, pathlib, math
import numpy as np
ROOT = pathlib.Path('/home/sunil/git/oddstride/tinfox/solidcraft')
OUT = ROOT/'scratch/delegate/harness-opus2/work/variants'

# Carrier: second turn about the pitch axis outboard of carrier-local y = ca_lane_y0.
# ca_lane_c is the fold lane radius (loop.R): cup_r_out + 2 mm rule + D/2 + 0.35 mm
# (0.35 = checker chord 0.09 + tube tessellation 0.10 + mesh facet 0.16).
CARRIER_RELIEF = [
 {"command": "parameters.add", "params": {"name": "ca_lane_d", "expression": "5.67 mm"}},
 {"command": "parameters.add", "params": {"name": "ca_lane_c", "expression": "cup_r_out + 2 mm + ca_lane_d/2 + 0.35 mm"}},
 {"command": "parameters.add", "params": {"name": "ca_lane_r", "expression": "ca_lane_c + ca_lane_d/2 + 2 mm + 0.35 mm"}},
 {"command": "parameters.add", "params": {"name": "ca_lane_y0", "expression": "17 mm"}},
 {"command": "sketch.create", "params": {"plane": "XY", "name": "LaneReliefSk"}},
 {"command": "sketch.line", "params": {"points": [[0, "ca_lane_y0"], ["-ca_lane_r", "ca_lane_y0"], ["-ca_lane_r", "cup_flange_t + 40 mm"], [0, "cup_flange_t + 40 mm"]], "closed": True}},
 {"command": "sketch.finish", "params": {}},
 {"command": "solid.revolve", "params": {"sketch": "LaneReliefSk", "axis": "Y", "operation": "cut", "targets": ["Carrier"], "name": "LaneRelief"}}]

# Fascia: lateral ends stop 2 mm (+0.35 mm allowance) inside the knee-plug bend jacket
# (plug centre at body y = roll_y + knee_motor_back_y + 8 mm = 88, jacket D/2 = 2.835).
# The horizontal crown radius is frozen at the 200 mm design width (629 mm) so the face is unchanged
# inside the new ends. Window and bezel keep the bezel-hole camera field (see notes).
FASCIA_EDITS = {
    "fs_hw": "roll_y + knee_motor_back_y + 8 mm - 2.835 mm - 2 mm - 0.35 mm",
    "fs_rh": "(fs_hw0^2 + fs_ch^2)/(2*fs_ch)",
    "wn_hw": "cam_y + cam_d/2 + 3 mm",
    "bz_hw": "wn_hw + 5 mm",
}

def carrier_cmds():
    src = json.loads((ROOT/'parts/chassis_d_carrier.json').read_text())['commands']
    i = next(k for k, c in enumerate(src) if c['params'].get('name') == 'NeckBlend')
    return src[:i+1] + CARRIER_RELIEF + src[i+1:]

def fascia_cmds():
    src = json.loads((ROOT/'parts/sensor_fascia.json').read_text())['commands']
    out = []
    moved = [c for c in src if c['command'] == 'parameters.add' and c['params']['name'] in ('cam_y', 'cam_d', 'wn_hw')]
    for c in src:
        p = c['params']
        if c in moved: continue
        if c['command'] == 'parameters.add' and p['name'] == 'bz_hw':
            out.extend({"command": "parameters.add", "params": {"name": m['params']['name'],
                        "expression": FASCIA_EDITS.get(m['params']['name'], m['params']['expression'])}}
                       for m in moved[1:] + moved[:1])
        if c['command'] == 'parameters.add' and p['name'] == 'fs_hw':
            out.append({"command": "parameters.add", "params": {"name": "fs_hw0", "expression": "100 mm"}})
        if c['command'] == 'parameters.add' and p['name'] in FASCIA_EDITS:
            c = {"command": "parameters.add", "params": {"name": p['name'], "expression": FASCIA_EDITS[p['name']]}}
        out.append(c)
    return out

# Option (d): move the fascia and the optics-carrier front face forward by the swept clear depth of the
# front knee-plug transition (fascia_depth.py: 10.04 mm over the stock fascia surfaces) + 0.35 mm allowance.
FWD = "hip_px + 52.5 mm + 10.04 mm + 0.35 mm"
SHIFT = 10.04 + 0.35

def forward_cmds(part):
    src = json.loads((ROOT/f'parts/{part}.json').read_text())['commands']
    return [{"command": "parameters.add", "params": {"name": "hd_fx", "expression": FWD}}
            if c['command'] == 'parameters.add' and c['params']['name'] == 'hd_fx' else c for c in src]

def build_forward():
    sys.path.insert(0, str(ROOT)); import build as b
    for name, part in (('optics_fwd', 'chassis_d_optics_carrier'),):
        r, dt = b.run_script(b.shared_params()+forward_cmds(part), save=OUT/f'{name}.sc', outs=[OUT/f'{name}.stl', OUT/f'{name}.step'])
        print(name, r.returncode, round(dt, 1), r.stderr[-600:])

def build():
    sys.path.insert(0, str(ROOT)); import build as b
    OUT.mkdir(parents=True, exist_ok=True)
    for name, cmds in (('carrier_lane', carrier_cmds()), ('fascia_trim', fascia_cmds())):
        r, dt = b.run_script(b.shared_params()+cmds, save=OUT/f'{name}.sc', outs=[OUT/f'{name}.stl', OUT/f'{name}.step'])
        print(name, r.returncode, round(dt, 1), r.stderr[-600:])

def load(stem):
    import trimesh
    m = trimesh.load(OUT/f'{stem}.stl', force='mesh')
    return m

def split_bodies(stem):
    """STL holds all bodies; split into connected pieces."""
    m = load(stem)
    return m.split(only_watertight=False)

import os
FASCIA = os.environ.get('OPUS2_FASCIA', 'fwd')   # 'trim' (option a) or 'fwd' (option d) or 'stock'

def patch_world(world):
    import trimesh
    w = dict(world)
    if FASCIA == 'fwd':
        m = load('optics_fwd')
        w['HeadCradle'] = (w['HeadCradle'][0], np.ascontiguousarray(m.vertices), np.ascontiguousarray(m.faces.astype(np.int32)))
    car = load('carrier_lane')
    names = {'Carrier': (1, 1), 'Carrier (2)': (1, -1), 'Carrier (3)': (-1, 1), 'Carrier (4)': (-1, -1)}
    for n, (sx, sy) in names.items():
        if n not in w: continue
        o = w[n][0]
        v = (car.vertices + [221.9, 68., 0.])*[sx, sy, 1.]
        f = car.faces if sx*sy > 0 else car.faces[:, ::-1]
        w[n] = (o, np.ascontiguousarray(v), np.ascontiguousarray(f.astype(np.int32)))
    parts = split_bodies('fascia_trim') if FASCIA == 'trim' else []
    if FASCIA == 'fwd':
        # rigid move of the stock fascia, bezel and cameras (fillet picks in the part file move with it)
        for n in ('SensorFascia', 'SensorBezel', 'CamL', 'CamR', 'CamCentre'):
            o, v, f = w[n]
            w[n] = (o, v + [SHIFT, 0., 0.], f)
    # classify pieces by bounds against the stock bodies
    for p in parts:
        lo, hi = p.bounds
        dz = hi[2]-lo[2]
        if dz > 60: key = 'SensorFascia'
        elif dz > 30: key = 'SensorBezel'
        elif lo[1] > 40: key = 'CamL'
        elif hi[1] < -40: key = 'CamR'
        else: key = 'CamCentre'
        w[key] = (0, np.ascontiguousarray(p.vertices), np.ascontiguousarray(p.faces.astype(np.int32)))
    return w

if __name__ == '__main__':
    if sys.argv[1] == 'build':
        build()
    elif sys.argv[1] == 'fwd':
        build_forward()
    else:
        for p in split_bodies('fascia_trim'):
            print(p.bounds.round(2).tolist(), round(p.volume, 1), p.is_watertight)
        print(load('carrier_lane').volume)
