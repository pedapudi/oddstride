#!/home/sunil/git/oddstride/tinfox/.venv/bin/python
"""Which part of chassis E reaches the ground first when the robot pitches nose-down.

Reads the fastcheck mesh cache of the chassis E assembly (build/asm_lite_E_e, read only) and poses the legs with
fastcheck's own kinematics. For each leg pose it rotates the whole robot nose-down about the rear feet's ground
line (the rear legs hold, the front of the body falls) and reports, per body, the pitch angle at which it first
touches the ground plane. The smallest angle is the first contact. Also prints the joint limits used.

Usage: fall_geometry.py [CACHE_DIR]   (default: the main checkout's cache for asm_lite_E_e at chord 0.05)
"""
import sys, json, pathlib, hashlib
import numpy as np
SC_ROOT = pathlib.Path('/home/sunil/git/oddstride/tinfox/solidcraft')
sys.path.insert(0, str(SC_ROOT / 'checks'))
import fastcheck as F

asm = SC_ROOT / 'build/asm_lite_E_e/tinfox.sc'
h = hashlib.sha256(asm.read_bytes()).hexdigest()[:16]
cache = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else SC_ROOT / 'build/fastcheck_cache' / f'{h}-chord0.05'
S = F.Scene(cache)
print('assembly', asm, 'sha256[:16]', h)
for l in S.kin.legs:
    print(l, {n: S.kin.J[f'{l}_{n}']['values'][0][1] for n in ('roll', 'hip', 'knee')})

FRONT = [l for l in S.kin.legs if l.startswith('F')]


def world(pose):
    D, vals, miss = F.pose_deltas(S, pose)
    return {S.names[i]: S.world(i, D[int(S.occ[i])]) for i in range(len(S.names))}, miss


def first_contacts(W, rear_pose_label):
    feet = np.vstack([W[n] for n in W if n.startswith('Foot')])
    zg = feet[:, 2].min()
    rear = np.vstack([W[n] for n in W if n in ('Foot (3)', 'Foot (4)')])   # resolved below by x
    # rear feet: the two feet with the smallest x
    fx = {n: W[n][:, 0].mean() for n in W if n.startswith('Foot')}
    rn = sorted(fx, key=fx.get)[:2]
    rear = np.vstack([W[n] for n in rn])
    lowr = rear[rear[:, 2] < zg + 0.5]
    px = lowr[:, 0].max()                 # pivot: the front edge of the rear feet's contact
    out = []
    for n, v in W.items():
        if n in rn:
            continue
        dx = v[:, 0] - px; dz = v[:, 2] - zg
        m = dx > 1.0
        if not m.any():
            continue
        ang = np.degrees(np.arctan2(dz[m], dx[m])).min()   # nose-down pitch that brings the point to the ground
        k = np.argmin(np.arctan2(dz[m], dx[m]))
        out.append((ang, n, v[m][k].round(1).tolist()))
    out.sort()
    return zg, px, rn, out


cases = {'stand (all legs 0,30,-60)': {l: (0, 30, -60) for l in S.kin.legs},
         'front legs folded (hip 30, knee at its limit), rear stand': {**{l: (0, 30, -60) for l in S.kin.legs},
                                                                      **{l: (0, 30, -170) for l in FRONT}},
         'front legs swept back (hip -30, knee -60), rear stand': {**{l: (0, 30, -60) for l in S.kin.legs},
                                                                   **{l: (0, -30, -60) for l in FRONT}},
         'front legs folded back flat (hip 90, knee at its limit), rear stand': {**{l: (0, 30, -60) for l in S.kin.legs},
                                                                               **{l: (0, 90, -156) for l in FRONT}},
         'front legs folded back past flat (hip 135, knee at its limit), rear stand': {**{l: (0, 30, -60) for l in S.kin.legs},
                                                                                    **{l: (0, 135, -156) for l in FRONT}}}
res = {}
for label, pose in cases.items():
    W, miss = world(pose)
    zg, px, rn, out = first_contacts(W, label)
    print(f'\n== {label}  (clamped: {miss})  ground z {zg:.1f}, rear pivot x {px:.1f} ({rn})')
    seen = set()
    for ang, n, p in out:
        key = n.split(' (')[0]
        if len(seen) >= 12:
            break
        seen.add(n)
        print(f'  {ang:6.2f} deg  {n:28s} at {p}')
    for ang, n, p in out:
        if n in ('L2', 'Brow', 'Nose', 'Belly') or n.startswith('RollHousing') or n.startswith('EndFrame'):
            print(f'    body: {ang:6.2f} deg  {n:20s} at {p}')
    l2 = next(a for a, n, p in out if n == 'L2'); brow = next(a for a, n, p in out if n == 'Brow')
    res[label] = {'first': out[0][1], 'first_deg': round(out[0][0], 2), 'L2_deg': round(l2, 2), 'Brow_deg': round(brow, 2),
                  'ground_z': round(zg, 1), 'pivot_x': round(px, 1)}
pathlib.Path(__file__).with_name('fall_geometry.json').write_text(json.dumps({'assembly_sha256_16': h, 'cases': res}, indent=1))
