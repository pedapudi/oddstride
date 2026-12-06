"""v8 gate on the exported bodies (out/*.stl), methods as v7/checks_v7.py and v7/gate_v7.py:
union swept clearance (RS02 + RS06 leg clouds, roll -45..+60, guard 5.25), stand / power-off rest distances (fcl, legs at
roll_y 78), watertightness, L2 and C1 view maps (rays on a 2 deg sphere / 0.5 deg plane), camera frustum, fall contact
order (pitch about the front feet line), head module 3 g, head mass and robot CoG vs v7. Packs are their M18 envelopes.
Writes gate_v8.json, out/skin_v8.stl (for checks/motor_complex.py) and the view-map image."""
import sys, os, json, math, numpy as np, trimesh, fcl
os.chdir('/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form'); sys.path.insert(0, os.getcwd()); sys.path.insert(0, 'v7')
from common import *
import uswept
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
D = 'v8/'; P = json.load(open(D + 'body_v8_params.json'))
GROUND, FOOTX, MR = -297.4, 210.9, 16700.0
L = lambda n: trimesh.load(f'{D}out/{n}.stl')
SKIN = ['BandL', 'BandR', 'BellyPan', 'Fence', 'Hat', 'HatPlate', 'Neck', 'HeadShell', 'HeadHatch', 'VisorPane']
SENS = ['L2Base', 'L2Head', 'L2Window', 'GuardBail', 'L2Bracket', 'SensorPlate', 'C1Base', 'C1Rotor', 'HingePin']
M = {n: L(n) for n in SKIN + SENS}
trimesh.util.concatenate([M[n] for n in SKIN]).export(D + 'out/skin_v8.stl')
R = {'watertight': {n: bool(m.is_watertight) for n, m in M.items()}}
only = sys.argv[1:]
# ---------- swept
if not only or 'swept' in only:
    sw = json.load(open(D + 'gate_v8.json')).get('swept', {}) if os.environ.get('SWEPT_ONLY') else {}
    for n in (os.environ['SWEPT_ONLY'].split(',') if os.environ.get('SWEPT_ONLY') else SKIN + ['L2Head', 'L2Base', 'GuardBail', 'SensorPlate', 'C1Base', 'C1Rotor']):
        m = M[n]; Pt, _ = trimesh.sample.sample_surface_even(m, 20000); Pt = np.vstack([Pt, m.vertices])
        d = uswept.swept(Pt, per_model=True); sw[n] = {k: round(float(v.min()), 2) for k, v in d.items()}
        i = int(np.argmin(np.minimum(d['RS02'], d['RS06']))); sw[n]['at'] = [round(float(x), 1) for x in Pt[i]]
        print(n, sw[n], flush=True)
    R['swept'] = sw; R['swept_min'] = min(min(v['RS02'], v['RS06']) for v in sw.values())
kin, meshes = kinematics(); rows = json.loads((ROOT / 'checks/fastcheck-sweep-asm_lite_p1.json').read_text())['rows']
def legs_at(q):
    out = []
    for l in ('FL', 'FR', 'RL', 'RR'):
        if q is None: st = rows[0]['joints_deg'][l]; vals = kin.sc_values(l, (0, st[1], st[2]))
        else: vals = kin.sc_values(l, q)
        Dl = kin.deltas({l: vals})
        for nm, (o, V_, F_) in meshes.items():
            if not kin.occ[o].startswith(l + '_'): continue
            T_ = Dl[o].copy(); T_[1, 3] += 10 if l[1] == 'L' else -10
            out.append((l, nm, V_ @ T_[:3, :3].T + T_[:3, 3], F_))
    return out
def obj(V_, F_):
    m = fcl.BVHModel(); m.beginModel(len(V_), len(F_)); m.addSubModel(np.asarray(V_, float), np.asarray(F_, np.int32)); m.endModel()
    return fcl.CollisionObject(m, fcl.Transform())
STAND = legs_at(None); LEGS = trimesh.util.concatenate([trimesh.Trimesh(V_, F_, process=False) for _, _, V_, F_ in STAND])
if not only or 'rest' in only:
    SK = {n: obj(m.vertices, m.faces) for n, m in M.items()}
    for pose, q in (('stand', None), ('rest', (29., 64., -154.))):
        best = (1e9, None); low = 1e9
        for l, nm, Q, F_ in (STAND if q is None else legs_at(q)):
            low = min(low, Q[:, 2].min()); ob = obj(Q, F_)
            for s_, so in SK.items():
                r = fcl.DistanceResult(); d = fcl.distance(ob, so, fcl.DistanceRequest(), r)
                if d < best[0]: best = (round(float(d), 2), (l, nm, s_))
        R[pose] = dict(min_leg_to_body=best, lowest_leg_z=round(float(low), 2), body_lowest_z=round(float(min(m.bounds[0][2] for m in M.values())), 2))
        print(pose, R[pose], flush=True)
    R['rest']['settles_on'] = 'BellyPan' if R['rest']['body_lowest_z'] < R['rest']['lowest_leg_z'] else 'feet/legs'
# ---------- rays
PACK = dict(x0=-162.65, x1=-28.05, yi=11.0, yo=97.4, z0=51.89, z1=140.79)
packs = [trimesh.creation.box(bounds=[[PACK['x0'], PACK['yi'] if s > 0 else -PACK['yo'], PACK['z0']], [PACK['x1'], PACK['yo'] if s > 0 else -PACK['yi'], PACK['z1']]]) for s in (1, -1)]
def hits(mesh, o, dirs, chunk=200):
    hit = np.zeros(len(dirs), bool)
    for i in range(0, len(dirs), chunk):
        dd = dirs[i:i + chunk]; _, ri, _ = mesh.ray.intersects_location(np.repeat(o[None], len(dd), 0), dd, multiple_hits=False); hit[i + ri] = True
    return hit
def sph(step=2.0):
    out = []
    for el in np.arange(-90 + step / 2, 90, step):
        n = max(1, int(round(360 * np.cos(np.radians(el)) / step)))
        for az in np.arange(n) * 360 / n:
            e, a = np.radians(el), np.radians(az); out.append((np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)))
    return np.array(out)
cat = lambda names: trimesh.util.concatenate([M[n] for n in names])
b = math.radians(P['BETA']); ax = np.array([math.cos(b), 0, -math.sin(b)]); O = np.array([P['O'][0], 0, P['O'][1]])
e1 = np.array([math.sin(b), 0, math.cos(b)]); e2 = np.array([0, 1.0, 0])      # L2 frame: e1 'up' (toward the crown), e2 left
S = sph(2.0)
if not only or 'view' in only:
    inv = S[S @ ax >= math.cos(math.radians(96))]
    BODY = trimesh.util.concatenate([M[n] for n in SKIN + ['C1Base', 'C1Rotor', 'L2Bracket', 'SensorPlate']] + packs)
    hg, hb, hl = hits(M['GuardBail'], O, inv), hits(BODY, O, inv), hits(LEGS, O, inv)
    th = np.degrees(np.arccos(np.clip(inv @ ax, -1, 1))); az = np.degrees(np.arctan2(inv @ e2, inv @ e1)) % 360
    gd = inv[:, 2] < -1e-6; tg = (GROUND - O[2]) / np.where(gd, inv[:, 2], -1); gx = O[0] + inv[:, 0] * tg; gy = inv[:, 1] * tg
    free = ~(hg | hb | hl); cl = gd & free & (np.abs(gy) < 60) & (gx > FOOTX)
    R['L2'] = dict(O=O.round(2).tolist(), beta=P['BETA'], view_dirs=len(inv), blocked_guard_pct=round(100 * hg.mean(), 1), blocked_body_pct=round(100 * (hb & ~hg).mean(), 1),
                   blocked_legs_pct=round(100 * (hl & ~hg & ~hb).mean(), 1), blocked_total_pct=round(100 * (~free).mean(), 1),
                   guard_shadow=dict(angle_from_axis=[round(float(th[hg].min()), 1), round(float(th[hg].max()), 1)],
                                     azimuth_deg_0_up_90_left=[round(float(np.percentile(az[hg], 2)), 0), round(float(np.percentile(az[hg], 98)), 0)],
                                     ground_hits_ahead_x=[round(float(gx[hg & gd].min())), round(float(gx[hg & gd].max()))] if (hg & gd).any() else None),
                   ground_strip_near_ahead_of_feet_mm=round(float(gx[cl].min() - FOOTX)) if cl.any() else None,
                   headshell_min_angle_from_axis=round(float(np.degrees(np.arccos(np.clip((M['HeadShell'].vertices - O) @ ax / np.linalg.norm(M['HeadShell'].vertices - O, axis=1), -1, 1))).min()), 1))
    print('L2', R['L2'], flush=True)
    # C1 planar scan: rotor mid-plane, horizontal, 0.5 deg; with the L2 and with the blank cap
    c1c = np.array([P['C1'][0], P['C1'][1], P['SEAT_Z'] + 23.1 + 9.1])
    azs = np.radians(np.arange(0, 360, 0.5)); dirs = np.c_[np.cos(azs), np.sin(azs), np.zeros_like(azs)]
    base = trimesh.util.concatenate([M[n] for n in SKIN + ['GuardBail']] + packs)
    capm = trimesh.creation.cylinder(radius=38.0, height=24.0); capm.apply_translation([0, 0, 12.0])
    Rm = trimesh.transformations.rotation_matrix(math.radians(P['L2_ROT']), [0, 1, 0]); capm.apply_transform(Rm); capm.apply_translation([P['M'][0], 0, P['M'][1]])
    C1 = {}
    for k, extra in (('with_L2', [M['L2Base'], M['L2Head'], M['L2Window']]), ('C1_only_blank_cap', [capm])):
        h = hits(trimesh.util.concatenate([base] + extra), c1c, dirs) | hits(LEGS, c1c, dirs)
        bins = sorted({int(np.degrees(a) // 10 * 10) for a in azs[h]})
        C1[k] = dict(blocked_deg=round(float(h.mean() * 360), 1), blocked_az_10deg_bins=bins)
    C1['scan_plane'] = c1c.round(1).tolist(); C1['pack_top_z'] = PACK['z1']
    R['C1'] = C1; print('C1', C1, flush=True)
    # map image
    fig, axs = plt.subplots(1, 2, figsize=(13, 4.6))
    a0 = axs[0]
    for msk, col, lab in ((free, '#d9dde1', 'free'), (hl & ~hg & ~hb, '#c46a2e', 'legs'), (hb & ~hg, '#5c6166', 'body'), (hg, '#1f6fb2', 'guard bail')):
        a0.scatter(az[msk], th[msk], s=5, c=col, label=lab, marker='s', linewidths=0)
    a0.set_xlabel('azimuth about the L2 axis (deg; 0 = toward the crown, 90 = left, 180 = ground side)'); a0.set_ylabel('angle from the L2 axis (deg)')
    a0.set_ylim(97, 0); a0.set_xlim(0, 360); a0.legend(loc='lower right', fontsize=8, markerscale=3)
    a0.set_title(f"L2 view (96 deg from axis): guard {R['L2']['blocked_guard_pct']} %, body {R['L2']['blocked_body_pct']} %, legs {R['L2']['blocked_legs_pct']} %", fontsize=10)
    a1 = axs[1]; a1 = plt.subplot(1, 2, 2, projection='polar'); axs[1].remove()
    for k, col in (('with_L2', '#5c6166'), ('C1_only_blank_cap', '#c46a2e')):
        h = hits(trimesh.util.concatenate([base] + ([M['L2Base'], M['L2Head'], M['L2Window']] if k == 'with_L2' else [capm])), c1c, dirs) | hits(LEGS, c1c, dirs)
        a1.scatter(azs[h], np.full(h.sum(), 1.0 if k == 'with_L2' else 0.85), s=3, c=col, label=f"{k.replace('_', ' ')}: {C1[k]['blocked_deg']} deg blocked")
    a1.set_ylim(0, 1.1); a1.set_yticks([]); a1.set_title('C1 scan plane, blocked azimuth (0 = +X forward, 90 = +Y)', fontsize=10); a1.legend(loc='lower left', fontsize=8, bbox_to_anchor=(-0.1, -0.15))
    plt.tight_layout(); plt.savefig(D + 'snaps/view_maps_v8.png', dpi=110)
    # camera frustum 73 x 50, lenses at Y +-30
    t = math.radians(P['TILT']); fw = np.array([math.cos(t), 0, -math.sin(t)]); upv = np.array([math.sin(t), 0, math.cos(t)])
    hh_, vv_ = np.meshgrid(np.radians(np.linspace(-36.5, 36.5, 37)), np.radians(np.linspace(-25, 25, 26)))
    cd = fw[None] + np.tan(hh_).ravel()[:, None] * e2 + np.tan(vv_).ravel()[:, None] * upv; cd /= np.linalg.norm(cd, axis=1)[:, None]
    BL = trimesh.util.concatenate([M[n] for n in ('HeadShell', 'Neck', 'L2Base', 'L2Head', 'L2Window', 'L2Bracket', 'SensorPlate')])
    cam = {}
    for yl in (30.0, -30.0):
        o = np.array([P['LENS'][0] + 0.5, yl, P['LENS'][1]])
        cam[f'y{yl:+.0f}'] = dict(guard_pct=round(100 * hits(M['GuardBail'], o, cd).mean(), 2), body_pct=round(100 * hits(BL, o, cd).mean(), 2), legs_pct=round(100 * hits(LEGS, o, cd).mean(), 2))
    lowd = cd[np.argmin(cd[:, 2])]; o = np.array([P['LENS'][0], 0, P['LENS'][1]])
    cam['ground_near_ahead_of_feet_mm'] = round(float(o[0] + lowd[0] * (GROUND - o[2]) / lowd[2] - FOOTX))
    gv = M['GuardBail'].vertices - o; cam['guard_min_angle_outside_frustum_top_deg'] = round(float((np.degrees(np.arctan2(gv @ upv, gv @ fw)) - 25).min()), 1)
    R['camera'] = cam; print('camera', cam, flush=True)
# ---------- fall order, mass / CoG, 3 g
def elev(m): v = m.vertices; f = v[:, 0] > FOOTX; return round(float(np.degrees(np.arctan2(v[f, 2] - GROUND, v[f, 0] - FOOTX)).min()), 1) if f.any() else None
fo = {n: elev(M[n]) for n in ('GuardBail', 'L2Window', 'L2Head', 'L2Base', 'HeadShell', 'VisorPane', 'HeadHatch', 'Neck')}
fo['legs_stand'] = elev(LEGS); fo = {k: v for k, v in fo.items() if v is not None}
R['fall_order_deg'] = dict(sorted(fo.items(), key=lambda kv: kv[1])); R['first_contact'] = next(iter(R['fall_order_deg']))
mc = lambda n, rho: (M[n].volume * rho / 1000.0, M[n].center_mass)
l2c = sum(M[n].center_mass * M[n].volume for n in ('L2Base', 'L2Head', 'L2Window')) / sum(M[n].volume for n in ('L2Base', 'L2Head', 'L2Window'))
opi = trimesh.load(D + 'out/OpiBoard.stl').center_mass
parts = {'HeadShell': mc('HeadShell', 1.07), 'HeadHatch': mc('HeadHatch', 1.07), 'VisorPane': mc('VisorPane', 1.20), 'SensorPlate': mc('SensorPlate', 2.68),
         'L2Bracket': mc('L2Bracket', 2.68), 'GuardBail': mc('GuardBail', 7.93), 'L2': (230.0, l2c), 'OrangePi_with_cooler_kit': (35.0, opi + [0, 0, 6.0]),
         'camera': (30.0, np.array([P['LENS'][0] - 12.0, 0.0, P['LENS'][1]])), 'screws_head': (10.0, np.array([300.0, 0, 30.0])), 'harness_head': (15.0, np.array([290.0, 0, 60.0]))}
def tot(keys):
    m = sum(parts[k][0] for k in keys); x = sum(parts[k][0] * np.asarray(parts[k][1]) for k in keys) / m; return m, x
mod = list(parts); m1, x1 = tot(mod)
parts['Neck'] = mc('Neck', 1.07); mn, xn = tot(mod + ['Neck'])
# v7 reference (gate_v7 module + its neck pieces, same densities)
g7 = json.load(open('v7/gate_v7.json'))['module']; m7, x7 = g7['L2_head']['mass_g'], np.array(g7['L2_head']['cog'])
nk7 = [trimesh.load(f'v7/out/{n}.stl') for n in ('CrownFrontLight', 'CrownFront_1', 'CrownFront_2')]
m7n = m7 + sum(m.volume * 1.07 / 1000 for m in nk7); x7n = (m7 * x7 + sum(m.volume * 1.07 / 1000 * m.center_mass for m in nk7)) / m7n
WB = 2 * FOOTX
R['mass'] = dict(head_module_g=round(m1), head_module_cog=x1.round(1).tolist(), head_plus_neck_g=round(mn), head_plus_neck_cog=xn.round(1).tolist(),
                 v7_head_module_g=m7, v7_head_module_cog=x7.tolist(), v7_head_plus_neck_g=round(m7n),
                 robot_cog_shift_x_mm_vs_v7=round(float((mn * xn[0] - m7n * x7n[0]) / MR), 1),
                 robot_cog_shift_x_mm_incl_pi_moved_from_bay=round(float((mn * xn[0] - m7n * x7n[0] - 35.0 * 60.0) / MR), 1),
                 front_feet_added_N_vs_v7=round((mn * (xn[0] + FOOTX) - m7n * (x7n[0] + FOOTX)) / 1000 * 9.81 / WB, 2),
                 parts={k: [round(v[0], 1), np.asarray(v[1]).round(1).tolist()] for k, v in parts.items()},
                 assumptions='ASA 1.07, PC 1.20, 5052 2.68, 304 7.93 (bail) g/cc; L2 230 g, Orange Pi + cooler kit 35 g, camera 30 g (unverified purchased masses)')
sec = M['SensorPlate'].section(plane_origin=[177.0, 0, 0], plane_normal=[1, 0, 0])
zs = sec.vertices[np.abs(sec.vertices[:, 1]) < 2.5][:, 2]; h = float(zs.max() - zs.min()); tp = 4.763
Mb = 3 * 9.81 * m1 / 1000 * math.hypot(x1[0] - 175.5, 0); I = tp * h ** 3 / 12
R['head_3g'] = dict(root_x=177, root_h=round(h, 1), moment_Nmm=round(Mb), stress_MPa=round(Mb * (h / 2) / I, 1), allow_5052H32_MPa=round(193 / 1.5, 1),
                    root_screw_arm_mm=13.5, root_M4_tension_N=round(Mb / 13.5 / 2))
print(json.dumps({k: R[k] for k in ('fall_order_deg', 'first_contact', 'mass', 'head_3g')}, indent=1))
old = json.load(open(D + 'gate_v8.json')) if os.path.exists(D + 'gate_v8.json') else {}
old.update(R); json.dump(old, open(D + 'gate_v8.json', 'w'), indent=1)
