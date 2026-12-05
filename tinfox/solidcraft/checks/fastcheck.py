#!/home/sunil/git/oddstride/tinfox/.venv/bin/python
"""Fast mesh clearance checks on a SolidCraft Tinfox assembly (python-fcl, local, at most 4 processes).

  checks/fastcheck.py [--asm PATH | --frame A|B] [--chord 0.05] [--procs 4] [--out FILE] COMMAND ...

  export                      tessellate once: one STL per body at --chord, occurrences, joints, holes
                              -> build/fastcheck_cache/<sha256[:16] of the assembly file>/ (reused by every command)
  static  [--pose P] [--near 1]          every body pair at one pose: overlaps (sampled volume, depth), touching, near
  sweep   [--every N] [--margin 5]       the kit's 698 working poses: per pose contacts and min non-adjacent distance
  removal --leg FL [--dx 1.5] [--slope -0.35] [--dist 225] [--step 0.5] [--q 0,0,0]
                              whole leg module: dx outward along X, then outward in Y descending `slope` mm per mm
                              (dist measured along the path, as checks/leg_swap.py does)
  path    --move RE [--path "x,y,z;x,y,z"] [--rotate "px,py,pz;dx,dy,dz" --angles a:b:s] [--step 0.5]
                              rigid motion of the bodies matching RE (body or occurrence name): pack withdrawal,
                              cover lift, door slide, or a door swing about a hinge axis
  access  (--holes RE [--dia D] | --axis "px,py,pz,dx,dy,dz") [--tool-d 3.5] [--length 80] [--skip RE]
                              straight tool cylinder from each hole entry outward along its axis: free or blocked, by what
  compare --pose P [--clearance 5] [--nearest 3] [--pairs "a|b;c|d"]
                              the same pose in SolidCraft (joint.drive + inspect.clearance, exact B-rep) next to fastcheck
  kincheck                    drive legs in SolidCraft, compare occurrence placements and loop joints with the model here

Poses (P): `saved` (default), `stand`, `kit:N` (index into the kit's joint_range.json), or
"FL=r,h,k;RR=r,h,k;*=r,h,k" in the kit's convention: roll positive outward (the SolidCraft roll joint
value is negated on the right legs), hip and knee as the SolidCraft joints. Legs not named keep the saved pose.
Kinematics: each leg is a chain roll -> hip -> knee (shin), with crank = knee and crankpin = -knee (the
parallelogram; verified by `kincheck`, closure error reported per run). Joint frames, values and limits come from
`joint.list` at the saved pose; values outside a joint's limits are clamped, as joint.drive does, and reported.
Results: checks/fastcheck-<command>-<assembly folder>[-label].json with checker versions, file hashes, tolerances, timings.
Never contacts Fusion; reads the kit's joint_range.json only.
"""
import argparse, hashlib, json, os, re, subprocess, sys, time, importlib.metadata as md
from multiprocessing import get_context
from pathlib import Path
import numpy as np, fcl
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fastcheck_kernels as K

ROOT = Path(__file__).resolve().parent.parent
SC = str(ROOT / 'bin' / 'sc')
KIT_POSES = ROOT.parent / 'proposals/sculpted/model/fusion_native/kit/data/joint_range.json'
CPUS = '0-3'                                  # SolidCraft calls run under taskset on 4 cores
_W = {}                                       # worker globals (fork, copy-on-write)


def sha(p, n=None):
    h = hashlib.sha256(Path(p).read_bytes()).hexdigest(); return h[:n] if n else h


def sc(args, script=None, check=True):
    r = subprocess.run(['taskset', '-c', CPUS, SC] + args, input=json.dumps(script) if script else None,
                       text=True, capture_output=True, cwd=ROOT)
    if check and r.returncode:
        sys.exit(f'solidcraft failed: {args[:3]} {r.stderr[-1500:]}')
    return r


def sc_run(asm, cmds, tag):
    out = ROOT / 'scratch' / 'fastcheck' / f'{tag}-{os.getpid()}.json'; out.parent.mkdir(parents=True, exist_ok=True)
    r = sc(['run', '-', '--in', str(asm), '--quiet', '--results', '--json-out', str(out)], {'commands': cmds}, check=False)
    d = json.loads(out.read_text()) if out.exists() else None; out.unlink(missing_ok=True)
    if r.returncode or d is None or isinstance(d, dict) and d.get('error'):
        sys.exit(f'solidcraft run failed: {(d or {}).get("error") if isinstance(d, dict) else ""} {r.stderr[-1500:]}')
    return d['results'] if isinstance(d, dict) else d


# ------------------------------------------------------------------ export and cache
def read_stl(p):
    b = Path(p).read_bytes(); n = int.from_bytes(b[80:84], 'little')
    rec = np.frombuffer(b, np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]), count=n, offset=84)
    v = rec['v'].reshape(-1, 3).astype(np.float64)
    u, inv = np.unique(np.round(v, 5), axis=0, return_inverse=True)
    return u, inv.reshape(-1, 3).astype(np.int32)


def export(asm, chord, cache):
    t0 = time.time(); stl = cache / 'stl'; stl.mkdir(parents=True, exist_ok=True)
    cl, jl = sc_run(asm, [{'command': 'component.list', 'params': {'compact': True, 'bodies': True}},
                          {'command': 'joint.list', 'params': {}}], 'export-tree')
    occ, bodies, grounded = {}, [], []
    for c in cl['components']:
        if not c['bodies'] and not c['occurrences']:
            continue
        if len(c['occurrences']) != 1 or c['occurrences'][0]['parent'] != 0:
            sys.exit(f'component {c["name"]}: placed {len(c["occurrences"])} times or nested; fastcheck needs one top-level placement')
        o = c['occurrences'][0]; occ[o['id']] = o['name']
        if o.get('grounded'):
            grounded.append(o['id'])
        bodies += [{'name': b, 'occ': o['id'], 'component': c['name']} for b in c['bodies']]
    t1 = time.time()
    sc_run(asm, [{'command': 'file.export', 'params': {'path': str(stl / f'{i:04d}.stl'), 'bodies': [b['name']], 'chord': chord}}
                 for i, b in enumerate(bodies)], 'export-stl')
    t2 = time.time()
    hr = sc(['exec', '--in', str(asm), 'inspect.holes', '{}'], check=False)
    holes = json.loads(hr.stdout)['holes'] if hr.returncode == 0 else []
    t3 = time.time(); arrays = {}; ntri = 0
    for i, b in enumerate(bodies):
        v, f = read_stl(stl / f'{i:04d}.stl'); arrays[f'v{i}'] = v.astype(np.float32); arrays[f'f{i}'] = f
        b['triangles'] = len(f); ntri += len(f); (stl / f'{i:04d}.stl').unlink()
    stl.rmdir(); np.savez(cache / 'meshes.npz', **arrays)
    joints = [{'name': j['name'], 'type': j['type'], 'a': j['a'], 'b': j['b'], 'origin': j['frame_a']['origin'],
               'z': j['frame_a']['z'], 'origin_b': j['frame_b']['origin'], 'suppressed': j.get('suppressed', False),
               'values': [[v['value'], v.get('limits')] for v in j.get('values', [])]} for j in jl['joints']]
    scene = {'assembly': str(asm), 'assembly_sha256': sha(asm), 'chord_mm': chord,
             'solidcraft': sc(['--version']).stdout.strip(), 'occurrences': occ, 'grounded': grounded,
             'bodies': bodies, 'joints': joints, 'holes': holes, 'triangles': ntri,
             'export_s': {'tree': round(t1 - t0, 2), 'stl': round(t2 - t1, 2), 'holes': round(t3 - t2, 2),
                          'convert': round(time.time() - t3, 2), 'total': round(time.time() - t0, 2)},
             'exported_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
    (cache / 'scene.json').write_text(json.dumps(scene))
    return scene


# ------------------------------------------------------------------ kinematics
def rotm(o, z, deg):
    z = np.asarray(z, float); z = z / np.linalg.norm(z); t = np.radians(deg); c, s = np.cos(t), np.sin(t)
    x = np.array([[0, -z[2], z[1]], [z[2], 0, -z[0]], [-z[1], z[0], 0]])
    R = np.eye(3) + s * x + (1 - c) * x @ x; M = np.eye(4); M[:3, :3] = R; M[:3, 3] = np.asarray(o) - R @ np.asarray(o); return M


def trans(v):
    M = np.eye(4); M[:3, 3] = v; return M


class Kin:
    """Rigid deltas (4x4, relative to the saved pose) per occurrence for given SolidCraft joint values."""
    def __init__(self, S):
        self.J = {j['name']: j for j in S['joints'] if not j['suppressed']}
        occ = {int(k): v for k, v in S['occurrences'].items()}; self.occ = occ
        fixed = set(S['grounded']); grow = True
        while grow:
            grow = False
            for j in self.J.values():
                if j['type'] == 'rigid' and (j['a'] in fixed) != (j['b'] in fixed):
                    fixed |= {j['a'], j['b']}; grow = True
        self.fixed = fixed; self.order = []; seen = set(fixed); front = list(fixed); self.loops = []
        while front:
            nxt = []
            for o in front:
                for j in self.J.values():
                    if j['type'] != 'revolute' or o not in (j['a'], j['b']):
                        continue
                    other = j['b'] if j['a'] == o else j['a']
                    if other in seen:
                        if j['name'] not in [x[0] for x in self.order] and j['name'] not in self.loops:
                            self.loops.append(j['name'])
                        continue
                    seen.add(other); nxt.append(other); self.order.append((j['name'], o, other, 1 if other == j['b'] else -1))
            front = nxt
        self.legs = sorted(n[:-5] for n in self.J if n.endswith('_roll'))
        self.side = {l: (1 if self.J[f'{l}_roll']['origin'][1] > 0 else -1) for l in self.legs}
        self.saved = {n: j['values'][0][0] for n, j in self.J.items() if j['type'] == 'revolute'}
        self.leg_of = {o: next((l for l in self.legs if n.startswith(l + '_')), None) for o, n in occ.items() if o not in fixed}
        self.adjacent = {frozenset((j['a'], j['b'])) for j in self.J.values() if j['type'] == 'revolute'}

    def sc_values(self, leg, q):
        """Kit pose (roll outward, hip, knee) -> SolidCraft (roll, hip, knee) joint values."""
        return (self.side[leg] * q[0], q[1], q[2])

    def clamp(self, leg, v, limits=True):
        out = []; miss = []
        for n, x in zip(('roll', 'hip', 'knee'), v):
            lim = self.J[f'{leg}_{n}']['values'][0][1]
            y = min(max(x, lim[0]), lim[1]) if (limits and lim) else x; out.append(y)
            if abs(y - x) > 1e-6:
                miss.append([n, x, y])
        return tuple(out), miss

    def deltas(self, legvals):
        """legvals {leg: (roll, hip, knee) SolidCraft values}; legs not given stay at the saved pose."""
        val = dict(self.saved)
        for leg, (r, h, k) in legvals.items():
            dk = k - self.saved[f'{leg}_knee']
            val.update({f'{leg}_roll': r, f'{leg}_hip': h, f'{leg}_knee': k,
                        f'{leg}_crank': self.saved[f'{leg}_crank'] + dk, f'{leg}_crankpin': self.saved[f'{leg}_crankpin'] - dk,
                        f'{leg}_rodpin': self.saved[f'{leg}_rodpin'] + dk})
        D = {o: np.eye(4) for o in self.fixed}
        for name, parent, child, s in self.order:
            j = self.J[name]; D[child] = D[parent] @ rotm(j['origin'], j['z'], s * (val[name] - self.saved[name]))
        return D

    def closure(self, D):
        """Largest gap (mm) at the loop-closing joints for deltas D."""
        e = 0.0
        for n in self.loops:
            j = self.J[n]; p = np.r_[j['origin'], 1]
            e = max(e, float(np.linalg.norm((D[j['a']] @ p - D[j['b']] @ p)[:3])))
        return e


# ------------------------------------------------------------------ scene
class Scene:
    def __init__(self, cache):
        self.S = json.loads((cache / 'scene.json').read_text()); z = np.load(cache / 'meshes.npz')
        self.B = self.S['bodies']; self.names = [b['name'] for b in self.B]; self.kin = Kin(self.S)
        self.occ = np.array([b['occ'] for b in self.B]); self.v = []; self.f = []; self.obj = []
        for i in range(len(self.B)):
            v = z[f'v{i}'].astype(np.float64); f = z[f'f{i}']; self.v.append(v); self.f.append(f)
            self.obj.append(fcl.CollisionObject(K.bvh(v, f)))
        self.lo = np.array([v.min(0) for v in self.v]); self.hi = np.array([v.max(0) for v in self.v])
        self.fixed = np.array([o in self.kin.fixed for o in self.occ])
        self.leg = [self.kin.leg_of.get(o) for o in self.occ]

    def occname(self, i):
        return self.kin.occ[int(self.occ[i])]

    def select(self, rx):
        r = re.compile(rx); return [i for i, n in enumerate(self.names) if r.search(n) or r.search(self.occname(i))]

    def relation(self, i, j):
        a, b = int(self.occ[i]), int(self.occ[j])
        if a == b:
            return 'same occurrence'
        if a in self.kin.fixed and b in self.kin.fixed:
            return 'same rigid set'
        return 'adjacent' if frozenset((a, b)) in self.kin.adjacent else 'other'

    def world(self, i, T):
        return self.v[i] @ T[:3, :3].T + T[:3, 3]

    def aabb(self, i, T):
        c = np.array([[x, y, z] for x in (self.lo[i, 0], self.hi[i, 0]) for y in (self.lo[i, 1], self.hi[i, 1]) for z in (self.lo[i, 2], self.hi[i, 2])])
        w = c @ T[:3, :3].T + T[:3, 3]; return w.min(0), w.max(0)

    def pair(self, i, j, Ti, Tj):
        """(distance mm, nearest points). Contact or containment -> 0."""
        self.obj[i].setTransform(fcl.Transform(Ti[:3, :3], Ti[:3, 3])); self.obj[j].setTransform(fcl.Transform(Tj[:3, :3], Tj[:3, 3]))
        d, r = K.dist(self.obj[i], self.obj[j])
        if d > 0:
            (li, hi_), (lj, hj) = self.aabb(i, Ti), self.aabb(j, Tj)
            for p, q, Tp, Tq, lp, hp, lq, hq in ((i, j, Ti, Tj, li, hi_, lj, hj), (j, i, Tj, Ti, lj, hj, li, hi_)):
                if np.all(lp >= lq) and np.all(hp <= hq) and K.contains(self.world(q, Tq), self.f[q], self.world(p, Tp)[0] + 1e-4):
                    return 0.0, None
        return d, (np.round(r.nearest_points, 3).tolist() if d > 0 else None)

    def hit(self, i, j, Ti, Tj):
        """Sweep pair test: distance for non-adjacent pairs; for joint-adjacent pairs only whether they touch
        (0) or not (inf), unless --adjacent-distances (they sit at their joints by design and dominate the time)."""
        if not _W.get('adj_dist') and self.relation(i, j) == 'adjacent':
            self.obj[i].setTransform(fcl.Transform(Ti[:3, :3], Ti[:3, 3])); self.obj[j].setTransform(fcl.Transform(Tj[:3, :3], Tj[:3, 3]))
            return 0.0 if K.collides(self.obj[i], self.obj[j]) else float('inf')
        return self.pair(i, j, Ti, Tj)[0]

    def overlap(self, i, j, Ti, Tj, eps=0.1, fine=False):
        """Sampled overlap: 3e5 grid points classify overlap (depth >= eps) vs touch; fine=True re-samples an
        overlap with 2e7 points (grid about 0.2-0.4 mm, about 1.5 s) for a reportable volume."""
        A, B = (self.world(i, Ti), self.f[i]), (self.world(j, Tj), self.f[j])
        vol, depth, h = K.overlap_volume(*A, *B, depth_eps=eps)
        if fine and depth >= eps:
            vol, depth, h = K.overlap_volume(*A, *B, max_pts=2e7, depth_eps=eps)
        return {'overlap_mm3': round(vol, 3), 'depth_mm': round(depth, 3), 'grid_mm': round(h, 3) if h else None,
                'kind': 'overlap' if depth >= eps else 'touch'}


def pmap(fn, tasks, procs):
    if procs <= 1 or len(tasks) <= 1:
        return [fn(t) for t in tasks]
    with get_context('fork').Pool(min(procs, len(tasks))) as p:
        return p.map(fn, tasks, chunksize=1)


def chunks(seq, n):
    k = max(1, (len(seq) + n - 1) // n); return [seq[i:i + k] for i in range(0, len(seq), k)]


def parse_pose(sc_, spec):
    kin = sc_.kin
    if spec in (None, 'saved'):
        return {}, 'saved'
    if spec == 'stand':
        spec = '*=0,30,-60'
    if spec.startswith('kit:'):
        p = json.loads(KIT_POSES.read_text())['poses'][int(spec[4:])]
        return {l: tuple(p['joints_deg'][l]) for l in kin.legs}, f'{spec} {p["motion"]}/{p["phase"]}'
    out = {}
    for part in spec.split(';'):
        k, v = part.split('='); q = tuple(float(x) for x in v.split(','))
        for l in (kin.legs if k.strip() == '*' else [k.strip()]):
            out[l] = q
    return out, spec


def pose_deltas(sc_, kitq, limits=True):
    vals = {}; miss = {}
    for l, q in kitq.items():
        vals[l], m = sc_.kin.clamp(l, sc_.kin.sc_values(l, q), limits)
        if m:
            miss[l] = m
    return sc_.kin.deltas(vals), vals, miss


# ------------------------------------------------------------------ static (one pose, every pair)
def _static_task(pairs):
    S = _W['S']; D = _W['D']; out = []
    for i, j in pairs:
        Ti, Tj = D[int(S.occ[i])], D[int(S.occ[j])]; d, pts = S.pair(i, j, Ti, Tj)
        if d <= _W['near']:
            row = {'a': S.names[i], 'b': S.names[j], 'mm': round(d, 4), 'relation': S.relation(i, j)}
            if d == 0:
                row.update(S.overlap(i, j, Ti, Tj, fine=True))
            else:
                row['points'] = pts
            out.append(row)
    return out


def static(S, a):
    kitq, label = parse_pose(S, a.pose); D, vals, miss = pose_deltas(S, kitq)
    n = len(S.names); box = [S.aabb(i, D[int(S.occ[i])]) for i in range(n)]
    L = np.array([b[0] for b in box]); H = np.array([b[1] for b in box])
    m = np.all(L[:, None] <= H[None] + a.near, axis=2) & np.all(H[:, None] >= L[None] - a.near, axis=2)
    pairs = list(zip(*np.nonzero(np.triu(m, 1))))
    _W.update(S=S, D=D, near=a.near)
    rows = sorted((r for c in pmap(_static_task, chunks(pairs, 8 * a.procs), a.procs) for r in c), key=lambda r: (r['mm'], -r.get('overlap_mm3', 0)))
    grp = lambda f: {rel: [r for r in rows if f(r) and r['relation'] == rel] for rel in ('other', 'adjacent', 'same occurrence', 'same rigid set')}
    return {'check': 'static', 'pose': label, 'joint_values_sc': vals, 'clamped': miss, 'loop_closure_mm': round(S.kin.closure(D), 6),
            'bodies': n, 'aabb_pairs': len(pairs), 'near_mm': a.near,
            'overlaps': grp(lambda r: r.get('kind') == 'overlap'), 'touching': grp(lambda r: r.get('kind') == 'touch'),
            'near': grp(lambda r: r['mm'] > 0)}


# ------------------------------------------------------------------ sweep
def _leg_task(task):
    """Pairs that depend on one leg's joint values only: its moving bodies against the fixed set and each other."""
    S = _W['S']; out = []
    for leg, vals in task:
        D = S.kin.deltas({leg: vals}); mov = [i for i in range(len(S.names)) if S.leg[i] == leg]
        fx = _W['fixed']; res = []
        for i in mov:
            Ti = D[int(S.occ[i])]; lo, hi = S.aabb(i, Ti); mg = _W['margin']
            cand = fx[np.all(S.lo[fx] <= hi + mg, axis=1) & np.all(S.hi[fx] >= lo - mg, axis=1)]
            cand = list(cand) + [j for j in mov if j > i and S.occ[j] != S.occ[i]]
            for j in cand:
                Tj = D[int(S.occ[j])]
                if j in mov:
                    lj, hj = S.aabb(j, Tj)
                    if np.any(lj > hi + mg) or np.any(hj < lo - mg):
                        continue
                d = S.hit(i, j, Ti, Tj)
                if d <= mg:
                    res.append((i, j, d, classify(S, i, j, Ti, Tj) if d == 0 else None))
        out.append(((leg, vals), res, S.kin.closure(D)))
    return out


def _cross_task(task):
    """Pairs between moving bodies of different legs, per pose."""
    S = _W['S']; out = []; mg = _W['margin']
    for n, legvals in task:
        D = S.kin.deltas(legvals); mov = [i for i in range(len(S.names)) if S.leg[i]]
        box = {i: S.aabb(i, D[int(S.occ[i])]) for i in mov}; res = []
        for x, i in enumerate(mov):
            for j in mov[x + 1:]:
                if S.leg[i] == S.leg[j]:
                    continue
                (li, hi), (lj, hj) = box[i], box[j]
                if np.any(li > hj + mg) or np.any(lj > hi + mg):
                    continue
                Ti, Tj = D[int(S.occ[i])], D[int(S.occ[j])]; d = S.hit(i, j, Ti, Tj)
                if d <= mg:
                    res.append((i, j, d, classify(S, i, j, Ti, Tj) if d == 0 else None))
        out.append((n, res))
    return out


def invariant_fits(S):
    """Joint-adjacent pairs touching at the saved pose where one body is a solid of revolution about the joint
    between them (bearing rings, spacers, sleeves): their relative motion leaves the contact unchanged, so the sweep
    reuses the saved-pose classification instead of sampling it at every pose. Revolution test: 400 vertices turned
    23 deg about the joint axis lie within 0.1 mm of the body's own mesh."""
    import trimesh
    jax = {frozenset((j['a'], j['b'])): j for j in S.kin.J.values() if j['type'] == 'revolute'}
    I = np.eye(4); sym = {}; out = {}; rng = np.random.default_rng(0)
    for i in range(len(S.names)):
        for j in range(i + 1, len(S.names)):
            J = jax.get(frozenset((int(S.occ[i]), int(S.occ[j]))))
            if J is None or np.any(S.lo[i] > S.hi[j]) or np.any(S.lo[j] > S.hi[i]):
                continue
            S.obj[i].setTransform(fcl.Transform()); S.obj[j].setTransform(fcl.Transform())
            if not K.collides(S.obj[i], S.obj[j]):
                continue
            for b in (i, j):
                if (b, J['name']) not in sym:
                    v = S.v[b][rng.choice(len(S.v[b]), min(400, len(S.v[b])), replace=False)]; R = rotm(J['origin'], J['z'], 23.0)
                    d = trimesh.proximity.closest_point(trimesh.Trimesh(S.v[b], S.f[b], process=False), v @ R[:3, :3].T + R[:3, 3])[1]
                    sym[(b, J['name'])] = bool(d.max() < 0.1)
            if sym[(i, J['name'])] or sym[(j, J['name'])]:
                out[frozenset((i, j))] = S.overlap(i, j, I, I)
    return out


def classify(S, i, j, Ti, Tj):
    f = _W.get('fits', {}).get(frozenset((i, j)))
    return dict(f, invariant_fit=True) if f else S.overlap(i, j, Ti, Tj)


def sweep(S, a):
    t0 = time.time(); poses = json.loads(KIT_POSES.read_text())['poses'][::a.every]; kin = S.kin
    vals = []; miss = []
    for p in poses:
        v = {}; m = {}
        for l in kin.legs:
            v[l], mm = kin.clamp(l, kin.sc_values(l, p['joints_deg'][l]))
            if mm:
                m[l] = mm
        vals.append(v); miss.append(m)
    uniq = sorted({(l, v[l]) for v in vals for l in kin.legs})
    fits = invariant_fits(S); t_fit = time.time() - t0
    _W.update(S=S, margin=a.margin, fixed=np.nonzero(S.fixed)[0], adj_dist=a.adjacent_distances, fits=fits)
    leg = {k: (r, c) for part in pmap(_leg_task, chunks(uniq, 6 * a.procs), a.procs) for k, r, c in part}
    t1 = time.time()
    cross = {n: r for part in pmap(_cross_task, chunks(list(enumerate(vals)), 6 * a.procs), a.procs) for n, r in part}
    t2 = time.time(); rows = []; best = {}; contact_pairs = {}
    for n, (p, v) in enumerate(zip(poses, vals)):
        hits = [h for l in kin.legs for h in leg[(l, v[l])][0]] + cross[n]
        other = [(d, i, j) for i, j, d, _ in hits if S.relation(i, j) == 'other' and d > 0]
        mn = min(other) if other else None
        rows.append({'n': n, 'motion': p['motion'], 'phase': p['phase'], 'joints_deg': p['joints_deg'], 'clamped': miss[n],
                     'collisions': [{'a': S.names[i], 'b': S.names[j], 'relation': S.relation(i, j), **x} for i, j, d, x in hits if x and x['kind'] == 'overlap'],
                     'touching': len([1 for *_, x in hits if x and x['kind'] == 'touch']),
                     'min_mm': round(mn[0], 4) if mn else f'>{a.margin}', 'min_pair': [S.names[mn[1]], S.names[mn[2]]] if mn else None})
        for i, j, d, x in hits:
            k = (i, j)
            if k not in best or d < best[k][0]:
                best[k] = (d, n)
            if x:
                c = contact_pairs.setdefault(k, {'a': S.names[i], 'b': S.names[j], 'relation': S.relation(i, j), 'touch_poses': 0, 'overlap_poses': 0,
                                                 'max_overlap_mm3': 0.0, 'max_depth_mm': 0.0, 'first_overlap_pose': None})
                c[x['kind'] + '_poses'] += 1
                if x['kind'] == 'overlap':
                    c['first_overlap_pose'] = n if c['first_overlap_pose'] is None else c['first_overlap_pose']
                    c['max_overlap_mm3'] = max(c['max_overlap_mm3'], x['overlap_mm3']); c['max_depth_mm'] = max(c['max_depth_mm'], x['depth_mm'])
    detail = sorted(contact_pairs.values(), key=lambda c: (-c['overlap_poses'], -c['touch_poses']))
    close = sorted(([S.names[i], S.names[j], S.relation(i, j), round(d, 4), n, poses[n]['motion']] for (i, j), (d, n) in best.items()), key=lambda r: r[3])
    return {'check': 'sweep', 'poses': len(rows), 'unique_leg_poses': len(uniq), 'margin_mm': a.margin,
            'invariant_fits': sorted(' | '.join(sorted(S.names[k] for k in p)) for p in fits),
            'fit_detection_s': round(t_fit, 2),
            'poses_with_collisions': sum(1 for r in rows if r['collisions']), 'contact_pairs': detail,
            'poses_clamped': sum(1 for m in miss if m),
            'min_non_adjacent_mm': min((r[3] for r in close if r[2] == 'other' and r[3] > 0), default=f'>{a.margin}'),
            'closest_non_adjacent': [r for r in close if r[2] == 'other'][:30],
            'closest_adjacent': [r for r in close if r[2] == 'adjacent'][:15],
            'loop_closure_max_mm': round(max(c for _, c in leg.values()), 6),
            'secs': {'leg_pairs': round(t1 - t0, 2), 'cross_leg': round(t2 - t1, 2), 'total': round(time.time() - t0, 2)},
            'rows': rows}


# ------------------------------------------------------------------ rigid paths (removal, pack, cover, door)
def _path_task(steps):
    S = _W['S']; out = []
    for s, M in steps:
        hits = {}
        for i in _W['mov']:
            Ti = M @ _W['D'][int(S.occ[i])]; lo, hi = S.aabb(i, Ti); ob = _W['obs']; mg = _W['margin']
            for j in ob[np.all(_W['olo'] <= hi + mg, axis=1) & np.all(_W['ohi'] >= lo - mg, axis=1)]:
                Tj = _W['D'][int(S.occ[j])]; d, pts = S.pair(i, j, Ti, Tj)
                if d <= mg:
                    hits[(i, j)] = (d, pts, S.overlap(i, j, Ti, Tj) if d == 0 else None)
        out.append((s, hits))
    return out


def rigid_path(S, a, mov, transforms, labels, D, name, extra=None):
    """Per (moving body, obstacle) pair: the smallest gap on the clear samples (as inspect.sweep_clearance reports
    min_clearance) and the samples where they touch (zero-volume contact) or overlap (sampled depth >= 0.1 mm)."""
    t0 = time.time(); skip = set(S.select(a.skip)) if a.skip else set()
    obs = np.array([j for j in range(len(S.names)) if j not in set(mov) and j not in skip])
    boxes = [S.aabb(j, D[int(S.occ[j])]) for j in obs]
    _W.update(S=S, mov=mov, obs=obs, D=D, margin=a.margin, olo=np.array([b[0] for b in boxes]), ohi=np.array([b[1] for b in boxes]))
    res = sorted((r for c in pmap(_path_task, chunks(list(enumerate(transforms)), 4 * a.procs), a.procs) for r in c), key=lambda r: r[0])
    per = {}
    for s, hits in res:
        for k, (d, pts, x) in hits.items():
            p = per.setdefault(k, {'moving': S.names[k[0]], 'obstacle': S.names[k[1]], 'min_clear_mm': None, 'at': None, 'points': None,
                                   'touch_steps': [], 'overlap_steps': [], 'max_depth_mm': 0.0})
            if x:
                p[x['kind'] + '_steps'].append(s); p['max_depth_mm'] = max(p['max_depth_mm'], x['depth_mm'])
            elif p['min_clear_mm'] is None or d < p['min_clear_mm']:
                p.update(min_clear_mm=round(d, 4), at=labels[s], points=pts)
    rng = lambda st: [labels[st[0]], labels[st[-1]], len(st)] if st else None
    rows = []
    for p in per.values():
        p['touch'] = rng(p.pop('touch_steps')); p['overlap'] = rng(p.pop('overlap_steps')); rows.append(p)
    rows.sort(key=lambda p: (p['overlap'] is None, p['touch'] is None, p['min_clear_mm'] if p['min_clear_mm'] is not None else 0))
    clear = [p['min_clear_mm'] for p in rows if p['min_clear_mm'] is not None]
    return {'check': name, **(extra or {}), 'moving': sorted({S.occname(i) for i in mov}), 'moving_bodies': len(mov),
            'obstacles': len(obs), 'skipped': sorted(S.names[i] for i in skip), 'steps': len(transforms), 'margin_mm': a.margin,
            'overlapping_pairs': sum(1 for p in rows if p['overlap']), 'touching_pairs': sum(1 for p in rows if p['touch']),
            'min_clear_mm': min(clear) if clear else f'>{a.margin}', 'pairs': rows[:40], 'secs': round(time.time() - t0, 2)}


def polyline(points, step):
    pts = [np.array(p, float) for p in points]; out = [pts[0]]
    for p, q in zip(pts, pts[1:]):
        n = max(1, int(np.ceil(np.linalg.norm(q - p) / step))); out += [p + (q - p) * k / n for k in range(1, n + 1)]
    return [trans(p) for p in out], [np.round(p, 3).tolist() for p in out]


def removal(S, a):
    kin = S.kin; leg = a.leg; q = tuple(float(x) for x in a.q.split(','))
    occs = {o for o, n in kin.occ.items() if n.startswith(leg + '_')}
    mov = [i for i in range(len(S.names)) if int(S.occ[i]) in occs]
    vals, miss = kin.clamp(leg, kin.sc_values(leg, q), limits=False); D = kin.deltas({leg: vals})
    sx = 1 if kin.J[f'{leg}_roll']['origin'][0] > 0 else -1; sy = kin.side[leg]
    u = np.array([0, sy, a.slope]); u /= np.linalg.norm(u)
    pts = [(0, 0, 0), (sx * a.dx, 0, 0), tuple(np.array([sx * a.dx, 0, 0]) + u * a.dist)]
    tr, labels = polyline(pts, a.step)
    return rigid_path(S, a, mov, tr, labels, D, f'removal-{leg}', {'leg_pose_kit': q, 'path': f'+{a.dx} mm along {sx:+d}X, then {a.dist} mm along {np.round(u, 4).tolist()}'})


def path(S, a):
    kitq, label = parse_pose(S, a.pose); D, _, _ = pose_deltas(S, kitq); mov = S.select(a.move)
    if not mov:
        sys.exit(f'no body or occurrence matches {a.move}')
    if a.rotate:
        p, d = ([float(x) for x in s.split(',')] for s in a.rotate.split(';')); lo, hi, st = (float(x) for x in a.angles.split(':'))
        ang = np.arange(lo, hi + 1e-9, st); tr = [rotm(p, d, x) for x in ang]; labels = [float(x) for x in ang]
    else:
        tr, labels = polyline([[float(x) for x in s.split(',')] for s in a.path.split(';')], a.step)
    return rigid_path(S, a, mov, tr, labels, D, 'swing' if a.rotate else 'path', {'pose': label, 'moved': a.rotate or a.path})


# ------------------------------------------------------------------ tool access
def first_hit(V, F, origin, d):
    """Distance along unit d from origin to the first triangle of (V, F) (Moller-Trumbore), or None."""
    A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; e1, e2 = B - A, C - A; p = np.cross(d, e2); det = np.einsum('ij,ij->i', e1, p)
    ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); tv = origin - A
    u = np.einsum('ij,ij->i', tv, p) * inv; q = np.cross(tv, e1); v = (q @ d) * inv; t = np.einsum('ij,ij->i', e2, q) * inv
    m = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0)
    return float(t[m].min()) if m.any() else None


def hole_entry(S, i, T, c, out, r):
    """Entry face of a hole on its own body: rays parallel to the axis, from outside, on a ring of radius r + 0.25
    around it; the median first hit. inspect.holes misplaces some entries (see the report), so this is measured."""
    V = S.world(i, T); n = out / np.linalg.norm(out); u = np.cross(n, [0, 0, 1] if abs(n[2]) < 0.9 else [1, 0, 0]); u /= np.linalg.norm(u); w = np.cross(n, u)
    ts = []
    for k in range(8):
        o = c + n * 500 + (r + 0.25) * (np.cos(k * np.pi / 4) * u + np.sin(k * np.pi / 4) * w); t = first_hit(V, S.f[i], o, -n)
        if t is not None:
            ts.append(500 - t)
    return (c + n * float(np.median(ts)), len(ts)) if ts else (c, 0)


def access(S, a):
    t0 = time.time(); kitq, label = parse_pose(S, a.pose); D, _, _ = pose_deltas(S, kitq); targets = []
    if a.axis:
        x = [float(v) for v in a.axis.split(',')]; targets.append({'body': None, 'center': x[:3], 'out': x[3:], 'label': a.axis})
    else:
        r = re.compile(a.holes)
        for h in S.S['holes']:
            if r.search(h['body']) and (a.dia is None or abs(h['diameter'] - a.dia) < 0.06):
                i = S.names.index(h['body']); T = D[int(S.occ[i])]; c = (T @ np.r_[h['center'], 1])[:3]; o = -(T[:3, :3] @ np.array(h['axis']))
                e, nh = hole_entry(S, i, T, c, o, h['diameter'] / 2)
                targets.append({'body': h['body'], 'center': e.tolist(), 'out': o.tolist(), 'label': f'{h["body"]} Ø{h["diameter"]} at {h["center"]}',
                                'reported_entry': np.round(c, 3).tolist(), 'entry_moved_mm': round(float(np.linalg.norm(e - c)), 3), 'ring_hits': nh})
    skip = set(S.select(a.skip)) if a.skip else set(); rows = []
    for t in targets:
        own = {S.names.index(t['body'])} if t['body'] else set(); o = np.array(t['out']) / np.linalg.norm(t['out'])
        p0 = np.array(t['center']) + o * 0.3; obs = [j for j in range(len(S.names)) if j not in own | skip]

        def blockers(r):
            v, f = K.cyl(p0, o, r, a.length, 32); tool = fcl.CollisionObject(K.bvh(v, f)); lo, hi = v.min(0), v.max(0); out = []; dmin = 1e9
            for j in obs:
                Tj = D[int(S.occ[j])]; lj, hj = S.aabb(j, Tj)
                if np.any(lj > hi + 20) or np.any(hj < lo - 20):
                    continue
                S.obj[j].setTransform(fcl.Transform(Tj[:3, :3], Tj[:3, 3])); d, _ = K.dist(tool, S.obj[j]); dmin = min(dmin, d)
                if d == 0:
                    vol, depth, _ = K.overlap_volume(v, f, S.world(j, Tj), S.f[j])
                    out.append({'body': S.names[j], 'overlap_mm3': round(vol, 2), 'depth_mm': round(depth, 2)})
            return out, dmin
        blk, clear = blockers(a.tool_d / 2); lo_r, hi_r = 0.0, 10.0
        if not blockers(hi_r)[0]:
            lo_r = hi_r
        else:
            while hi_r - lo_r > 0.02:
                mid = (lo_r + hi_r) / 2; lo_r, hi_r = (mid, hi_r) if not blockers(mid)[0] else (lo_r, mid)
        rows.append({'hole': t['label'], 'entry': np.round(t['center'], 3).tolist(), 'tool_dir': np.round(o, 4).tolist(),
                     **{k: t[k] for k in ('reported_entry', 'entry_moved_mm', 'ring_hits') if k in t},
                     'free': not blk, 'blocked_by': blk, 'clearance_mm': (round(clear, 3) if clear < 1e8 else '>20') if not blk else 0.0,
                     'free_tool_radius_mm': round(lo_r, 2)})
    return {'check': 'access', 'pose': label, 'tool': f'straight cylinder Ø{a.tool_d} x {a.length} from 0.3 mm outside the hole entry',
            'skipped': sorted(S.names[i] for i in skip), 'holes': len(rows), 'blocked': sum(not r['free'] for r in rows),
            'rows': rows, 'secs': round(time.time() - t0, 2)}


# ------------------------------------------------------------------ SolidCraft side (validation, native confirmation)
def drive_cmds(S, vals):
    c = []
    for l, (r, h, k) in vals.items():
        c += [{'command': 'joint.drive', 'params': {'joint': f'{l}_{n}', 'value': x}} for n, x in (('knee', k), ('hip', h), ('roll', r))]
    return c


def compare(S, a, asm):
    kitq, label = parse_pose(S, a.pose); D, vals, miss = pose_deltas(S, kitq)
    p = {'pairs': [x.split('|') for x in a.pairs.split(';')], 'clearance': a.clearance} if a.pairs else {'clearance': a.clearance, 'nearest': a.nearest}
    t0 = time.time(); res = sc_run(asm, drive_cmds(S, vals) + [{'command': 'inspect.clearance', 'params': p}], 'compare'); t_sc = time.time() - t0
    c = res[-1]; rows = {}
    for x in c.get('near', []) + c.get('overlaps', []):
        rows[tuple(sorted((x['a'], x['b'])))] = {'sc_mm': x.get('distance_mm', 0.0), 'sc_overlap_mm3': x.get('volume_mm3')}
    for b, lst in c.get('nearest', {}).items():
        for x in lst:
            rows.setdefault(tuple(sorted((b, x['body']))), {'sc_mm': x['distance_mm']})
    t1 = time.time(); out = []
    for (na, nb), r in rows.items():
        i, j = S.names.index(na), S.names.index(nb); Ti, Tj = D[int(S.occ[i])], D[int(S.occ[j])]; d, _ = S.pair(i, j, Ti, Tj)
        row = {'a': na, 'b': nb, 'relation': S.relation(i, j), **r, 'fast_mm': round(d, 4), 'diff_mm': round(d - r['sc_mm'], 4)}
        if d == 0 or r['sc_mm'] == 0:
            row.update(S.overlap(i, j, Ti, Tj, fine=True))
        out.append(row)
    out.sort(key=lambda r: r['sc_mm']); gap = [r for r in out if r['sc_mm'] > 1e-6 and r['fast_mm'] > 0]
    return {'check': 'compare', 'pose': label, 'joint_values_sc': vals, 'clamped': miss, 'solidcraft_request': p,
            'sc_overlaps': len(c.get('overlaps', [])), 'pairs': len(out), 'non_touching_pairs': len(gap),
            'max_abs_diff_non_touching_mm': round(max((abs(r['diff_mm']) for r in gap), default=0), 4),
            'max_abs_diff_nearest10_mm': round(max((abs(r['diff_mm']) for r in gap[:10]), default=0), 4),
            'disagree_contact': [r for r in out if (r['sc_mm'] <= 1e-6) != (r['fast_mm'] == 0)],
            'rows': out, 'secs': {'solidcraft': round(t_sc, 2), 'fast': round(time.time() - t1, 3)}}


def kincheck(S, a, asm):
    tests = [('FL', (0, 30, -100)), ('FL', (0, 30, -150)), ('FL', (0, 30, -48)), ('FL', (20, 100, -120)), ('FR', (20, 100, -120)), ('RR', (35, 200, -70))]
    groups = ('carrier', 'thigh', 'crank', 'rod', 'shin'); occid = {v: k for k, v in S.kin.occ.items()}
    snap = lambda l: [{'command': 'occurrence.properties', 'params': {'occurrence': f'{l}_{g}:1', 'descendants': False}} for g in groups] + \
        [{'command': 'joint.list', 'params': {'moving_only': True, 'quiet': True, 'occurrences': [f'{l}_{g}:1' for g in groups]}}]
    cmds = [c for l in S.kin.legs for c in snap(l)]
    for l, q in tests:
        v = S.kin.sc_values(l, q); cmds += drive_cmds(S, {l: v}) + snap(l) + drive_cmds(S, {l: tuple(S.kin.saved[f'{l}_{n}'] for n in ('roll', 'hip', 'knee'))})
    res = sc_run(asm, cmds, 'kincheck'); k = len(groups) + 1
    mat = lambda r: np.vstack([np.array(r['placement']['in_parent']['matrix'], float)[:3], [0, 0, 0, 1]])
    P0 = {}
    for n, l in enumerate(S.kin.legs):
        for g, r in zip(groups, res[n * k:(n + 1) * k]):
            P0[f'{l}_{g}:1'] = mat(r)
    pos = len(S.kin.legs) * k; out = []
    for l, q in tests:
        pos += 3; blk = res[pos:pos + k]; pos += k + 3; v = S.kin.sc_values(l, q); D = S.kin.deltas({l: v})
        rot = trn = moved = 0.0
        for g, r in zip(groups, blk):
            n = f'{l}_{g}:1'; pred = D[occid[n]] @ P0[n]; got = mat(r); moved = max(moved, float(np.linalg.norm(got[:3, 3] - P0[n][:3, 3])))
            rot = max(rot, float(np.abs(pred[:3, :3] - got[:3, :3]).max())); trn = max(trn, float(np.linalg.norm(pred[:3, 3] - got[:3, 3])))
        jv = {j['name'].split('_', 1)[1]: j['values'][0]['value'] for j in blk[-1]['joints']}
        out.append({'leg': l, 'kit_q': q, 'sc_values': v, 'sc_moved_mm': round(moved, 3), 'max_placement_error_mm': round(trn, 6), 'max_rotation_entry_error': round(rot, 8),
                    'loop_joints_sc': {n: round(jv[n], 4) for n in ('knee', 'crank', 'crankpin', 'rodpin')},
                    'predicted': {'crank': v[2], 'crankpin': -v[2], 'rodpin': v[2]}, 'closure_mm': round(S.kin.closure(D), 6)})
    return {'check': 'kincheck', 'rows': out, 'max_error_mm': max(r['max_placement_error_mm'] for r in out)}


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('command'); ap.add_argument('--asm'); ap.add_argument('--frame', default='B'); ap.add_argument('--chord', type=float, default=0.05)
    ap.add_argument('--procs', type=int, default=4); ap.add_argument('--out'); ap.add_argument('--label', default='')
    ap.add_argument('--pose'); ap.add_argument('--near', type=float, default=1.0); ap.add_argument('--margin', type=float, default=5.0)
    ap.add_argument('--every', type=int, default=1); ap.add_argument('--leg', default='FL'); ap.add_argument('--q', default='0,0,0')
    ap.add_argument('--dx', type=float, default=1.5); ap.add_argument('--slope', type=float, default=-0.35); ap.add_argument('--dist', type=float, default=225)
    ap.add_argument('--step', type=float, default=0.5); ap.add_argument('--move'); ap.add_argument('--path'); ap.add_argument('--rotate'); ap.add_argument('--angles')
    ap.add_argument('--skip'); ap.add_argument('--holes'); ap.add_argument('--dia', type=float); ap.add_argument('--axis')
    ap.add_argument('--tool-d', type=float, default=3.5); ap.add_argument('--length', type=float, default=80)
    ap.add_argument('--clearance', type=float, default=5); ap.add_argument('--nearest', type=int, default=3); ap.add_argument('--pairs')
    ap.add_argument('--force-export', action='store_true'); ap.add_argument('--adjacent-distances', action='store_true')
    a = ap.parse_args(); a.procs = max(1, min(4, a.procs))
    asm = Path(a.asm).resolve() if a.asm else ROOT / 'build' / ('asm_lite' + ('' if a.frame.upper() == 'B' else '_' + a.frame.upper())) / 'tinfox.sc'
    h = sha(asm); cache = ROOT / 'build' / 'fastcheck_cache' / f'{h[:16]}-chord{a.chord:g}'
    t0 = time.time(); exported = False
    if a.force_export or not (cache / 'scene.json').exists():
        cache.mkdir(parents=True, exist_ok=True); export(asm, a.chord, cache); exported = True
    t1 = time.time(); S = Scene(cache); t2 = time.time()
    if S.S['assembly_sha256'] != h:
        sys.exit('cache does not match the assembly; rerun with --force-export')
    fn = {'static': static, 'sweep': sweep, 'removal': removal, 'path': path, 'access': access}
    if a.command == 'export':
        res = {'check': 'export'}
    elif a.command in ('compare', 'kincheck'):
        res = {'compare': compare, 'kincheck': kincheck}[a.command](S, a, asm)
    else:
        res = fn[a.command](S, a)
    head = {'checker': {'tool': 'checks/fastcheck.py', 'fastcheck_sha256': sha(__file__), 'kernels_sha256': sha(K.__file__),
                        'kit_checks_sha256 (kernels copied from)': K.kit_sha256(), 'python_fcl': md.version('python-fcl'),
                        'trimesh': md.version('trimesh'), 'numpy': np.__version__, 'mesh_chord_mm': S.S['chord_mm'], 'procs': a.procs},
            'assembly': str(asm.relative_to(ROOT)) if asm.is_relative_to(ROOT) else str(asm), 'assembly_sha256': h,
            'solidcraft_export': S.S['solidcraft'], 'cache': str(cache.relative_to(ROOT)), 'bodies': len(S.names), 'triangles': S.S['triangles'],
            'tolerances': {'distance_note': 'mesh chord 0.05 mm: distances within about 0.1 mm of exact; contact = meshes intersect',
                           'overlap_vs_touch_depth_mm': 0.1},
            'timings_s': {'export_this_run': round(t1 - t0, 2) if exported else None, 'export_recorded': S.S['export_s'],
                          'load_and_bvh': round(t2 - t1, 2), 'check': round(time.time() - t2, 2)},
            'utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
    out = Path(a.out) if a.out else ROOT / 'checks' / f'fastcheck-{a.command}{"-" + a.leg if a.command == "removal" else ""}-{asm.parent.name}{"-" + a.label if a.label else ""}.json'
    out.write_text(json.dumps({**head, **res}, indent=1))
    summ = {k: v for k, v in res.items() if k not in ('rows', 'closest', 'pairs', 'invariant_fits', 'overlaps', 'touching', 'near', 'closest_non_adjacent', 'closest_adjacent', 'contact_pairs')}
    print(json.dumps(summ)[:1500]); print('timings', head['timings_s'], '->', out.relative_to(ROOT) if out.is_relative_to(ROOT) else out)


if __name__ == '__main__':
    main()
