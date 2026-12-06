"""v7 gate numbers on the exported bodies (out/*.stl) and the leg meshes at the nominal stand: L2 head view and pitch
check, lidar occlusion (L2 head; C1 side seat; C1 on the head seat; L2 on the side seat level and on a wedge), camera
frustum, GNSS sky mask, face-first contact order, module mass/CoG, plate stress at 3 g, harness lengths.
Packs are their M18 envelopes (gen_v7 PACK boxes). Rays: trimesh, 0.5 deg azimuth / 2 deg sphere grids."""
import sys, os, json, numpy as np, trimesh
os.chdir('/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form'); sys.path.insert(0, os.getcwd())
from common import *
P = json.load(open('v7/body_v7_params.json'))
O_L2 = np.array([P['O'][0], 0.0, P['O'][1]]); BETA = P['BETA']; PX, PY, ZSEAT = P['pod']
GROUND, FOOTX = -297.4, 210.9
L = lambda n: trimesh.load(f'v7/out/{n}.stl')
SK = {n: L(n) for n in ['CrownFrontLight', 'BayLid', 'BellyPan', 'CrownFront_1', 'CrownFront_2', 'HeadShell', 'VisorPane', 'SensorPlate']}
L2W, L2B, C1B, C1R = L('L2HeadWindow'), L('L2HeadBase'), L('C1SideBase'), L('C1SideRotor')
PACK = dict(x0=-162.65, x1=-28.05, yi=11.0, yo=97.4, z0=51.89, z1=140.79)
packs = [trimesh.creation.box(bounds=[[PACK['x0'], s * PACK['yi'] if s > 0 else -PACK['yo'], PACK['z0']],
                                      [PACK['x1'], PACK['yo'] if s > 0 else -PACK['yi'], PACK['z1']]]) for s in (1, -1)]
kin, meshes = kinematics(); rows = json.loads((ROOT / 'checks/fastcheck-sweep-asm_lite_p1.json').read_text())['rows']
legs = []
for l in ('FL', 'FR', 'RL', 'RR'):
    st = rows[0]['joints_deg'][l]; D = kin.deltas({l: kin.sc_values(l, (0, st[1], st[2]))})
    for nm, (o, V_, F_) in meshes.items():
        if not kin.occ[o].startswith(l + '_'): continue
        M = D[o].copy(); M[1, 3] += 10 if l[1] == 'L' else -10
        legs.append(trimesh.Trimesh(V_ @ M[:3, :3].T + M[:3, 3], F_, process=False))
LEGS = trimesh.util.concatenate(legs)
def scene(*ms): return trimesh.util.concatenate(list(ms))
def hits(mesh, o, dirs, rmax=20000.0, chunk=150):
    hit = np.zeros(len(dirs), bool)
    for i in range(0, len(dirs), chunk):
        dd = dirs[i:i + chunk]
        loc, ri, _ = mesh.ray.intersects_location(np.repeat(o[None], len(dd), 0), dd, multiple_hits=False)
        if len(ri): d = np.linalg.norm(loc - o, axis=1); hit[i + ri[d < rmax]] = True
    return hit
def sph(step=2.0):
    out = []
    for el in np.arange(-90 + step / 2, 90, step):
        n = max(1, int(round(360 * np.cos(np.radians(el)) / step)))
        for az in np.arange(n) * 360 / n:
            e, a = np.radians(el), np.radians(az); out.append((np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)))
    return np.array(out)
S = sph(2.0)
R = {}
BODY = scene(*SK.values(), C1B, C1R, *packs)
# --- L2 in the head: axis forward, pitched BETA down; view = within 96 deg of the axis
ax = np.array([np.cos(np.radians(BETA)), 0, -np.sin(np.radians(BETA))])
inv = S[S @ ax >= np.cos(np.radians(96))]
o = O_L2 + 0.0
hb, hl = hits(BODY, o, inv), hits(LEGS, o, inv)
gd = inv[:, 2] < 0; tg = (GROUND - o[2]) / np.where(gd, inv[:, 2], -1); gx = o[0] + inv[:, 0] * tg
R['L2_head'] = dict(O=o.tolist(), beta=BETA, view_dirs=len(inv), blocked_by_body_pct=round(100 * hb.mean(), 2), blocked_by_legs_pct=round(100 * hl.mean(), 2),
                    nearest_ground_ahead_x=round(float(gx[gd & ~hb & ~hl & (np.abs(inv[:, 1]) < 0.05)].min()), 1))
ang = np.degrees(np.arccos(np.clip((LEGS.vertices - o) @ ax / np.linalg.norm(LEGS.vertices - o, axis=1), -1, 1)))
R['L2_head']['legs_min_angle_from_axis'] = round(float(ang.min()), 2)
hs = SK['HeadShell'].vertices; a2 = np.degrees(np.arccos(np.clip((hs - o) @ ax / np.linalg.norm(hs - o, axis=1), -1, 1)))
R['L2_head']['headshell_min_angle_from_axis'] = round(float(a2.min()), 2)
# --- planar scanners: blocked azimuth in a plane through c, normal n
def plane_block(c, n, others, step=0.5):
    n = n / np.linalg.norm(n); u = np.cross(n, [0, 1, 0]); u = u / np.linalg.norm(u) if np.linalg.norm(u) > 1e-6 else np.array([1, 0, 0]); v = np.cross(n, u)
    az = np.radians(np.arange(0, 360, step)); dirs = np.outer(np.cos(az), u) + np.outer(np.sin(az), v)
    h = hits(others, c, dirs, rmax=12000)
    worldaz = np.degrees(np.arctan2(dirs[:, 1], dirs[:, 0])) % 360
    return round(float(h.mean() * 360), 1), sorted(set(int(a // 10 * 10) for a in worldaz[h]))
zc1 = ZSEAT + 29.8
deg, sect = plane_block(np.array([PX, PY, zc1]), np.array([0, 0, 1.0]), scene(*SK.values(), L2B, L2W, LEGS, *packs))
R['C1_side'] = dict(plane_z=zc1, blocked_deg=deg, blocked_world_az_10deg_bins=sect)
# C1 on the head seat (axis pitched BETA forward-down; base on the L2 face, plane 29.8 up the axis from the L2 mounting face)
base = O_L2 - 44.5 * ax; c_h = base + 29.8 * ax
deg, sect = plane_block(c_h, ax, scene(*SK.values(), C1B, C1R, LEGS, *packs))
tgt = (GROUND - c_h[2]) / -np.sin(np.radians(BETA))
R['C1_head'] = dict(centre=c_h.round(1).tolist(), pitch=BETA, blocked_deg=deg, blocked_bins=sect, plane_meets_ground_ahead_mm=round(float(tgt), 0))
# L2 on the side seat: level (a), and on a wedge tilted tau forward (b)
for tau in (0.0, 15.0, 20.0, 24.0):
    a_ = np.array([np.sin(np.radians(tau)), 0, np.cos(np.radians(tau))]); oc = np.array([PX, PY, ZSEAT]) + 44.5 * a_
    inv = S[S @ a_ >= np.cos(np.radians(96))]
    h = hits(scene(*SK.values(), L2W, L2B, LEGS, *packs), oc, inv)
    low = np.radians(-6 - tau); gx = oc[0] + (oc[2] - GROUND) / np.tan(-low) if tau or True else None
    R[f'L2_side_tau{int(tau)}'] = dict(centre=oc.round(1).tolist(), blocked_pct=round(100 * h.mean(), 2), ground_ahead_x=round(float(gx), 0))
# --- camera frustum (73 x 50, tilt TILT down), lenses at Y +-30 at (XL, ZL)
t = np.radians(P['TILT']); fw = np.array([np.cos(t), 0, -np.sin(t)]); up = np.array([np.sin(t), 0, np.cos(t)]); lf = np.array([0, 1.0, 0])
hh, vv = np.meshgrid(np.radians(np.linspace(-36.5, 36.5, 37)), np.radians(np.linspace(-25, 25, 26)))
dirs = (fw[None] + np.tan(hh).ravel()[:, None] * lf + np.tan(vv).ravel()[:, None] * up); dirs /= np.linalg.norm(dirs, axis=1)[:, None]
cam = {}
for yl in (30.0, -30.0):
    c = np.array([P['XL'] + 1.0, yl, P['ZL']])
    hbod = hits(scene(*[m for k, m in SK.items() if k != 'VisorPane'], L2W, L2B), c, dirs); hleg = hits(LEGS, c, dirs)
    lowd = dirs[np.argmin(dirs[:, 2])]; gx = c[0] + lowd[0] * (GROUND - c[2]) / lowd[2]
    cam[f'y{int(yl)}'] = dict(blocked_by_body_pct=round(100 * hbod.mean(), 2), blocked_by_legs_pct=round(100 * hleg.mean(), 2), ground_near_x=round(float(gx), 1))
R['camera'] = dict(tilt=P['TILT'], lens=[P['XL'], P['ZL']], **cam)
# --- GNSS sky (patch at the reserve top centre, under the ASA neck roof): mask above 10 deg elevation
g = np.array([P['XG'], 27.5, 57.5]); sky = S[S[:, 2] > np.sin(np.radians(10))]
hg = hits(scene(*packs, C1B, C1R, SK['HeadShell'], L2W, L2B, LEGS), g, sky)
R['gnss'] = dict(at=g.tolist(), sky_above_10deg_blocked_pct=round(100 * hg.mean(), 1),
                 blocked_with_L2_side_instead_of_C1=None)
# --- face-first: forward pitch about the front feet line; first contact = least elevation angle seen from the pivot
def elev(m): v = m.vertices; f = v[:, 0] > FOOTX; return float(np.degrees(np.arctan2(v[f, 2] - GROUND, v[f, 0] - FOOTX)).min()) if f.any() else None
R['face_first_pitch_to_contact_deg'] = {k: round(elev(m), 1) for k, m in (('L2_window', L2W), ('HeadShell', SK['HeadShell']), ('VisorPane', SK['VisorPane']),
                                                                           ('legs_stand', LEGS))}
# --- masses (ASA 1.07, 5052 2.68, PC pane 1.20 g/cc) and CoG; purchased: L2 230 g, C1 110 g, camera ~30 g (unverified)
def mc(m, rho): return m.volume * rho / 1000.0, m.center_mass
parts = {'HeadShell': (*mc(SK['HeadShell'], 1.07),), 'VisorPane': (*mc(SK['VisorPane'], 1.20),), 'SensorPlate': (*mc(SK['SensorPlate'], 2.68),),
         'L2': (230.0, (L2W.center_mass * L2W.volume + L2B.center_mass * L2B.volume) / (L2W.volume + L2B.volume)),
         'camera': (30.0, np.array([P['XL'] - 12.0, 0.0, P['ZL']])), 'screws_head': (8.0, np.array([300.0, 0, 20.0]))}
def tot(keys):
    m = sum(parts[k][0] for k in keys); x = sum(parts[k][0] * np.asarray(parts[k][1]) for k in keys) / m; return m, x
mod = ['HeadShell', 'VisorPane', 'SensorPlate', 'L2', 'camera', 'screws_head']
m1, x1 = tot(mod); parts['cap'] = (12.0, O_L2 - 30 * ax)
m0, x0 = tot([k for k in mod if k != 'L2'] + ['cap'])
MR = 16700.0; WB = 2 * FOOTX
dF = lambda m, x: m / 1000 * 9.81 * (x[0] + FOOTX) / WB
R['module'] = dict(L2_head=dict(mass_g=round(m1), cog=x1.round(1).tolist(), front_feet_added_N=round(dF(m1, x1), 2)),
                   C1_only_head=dict(mass_g=round(m0), cog=x0.round(1).tolist(), front_feet_added_N=round(dF(m0, x0), 2)),
                   robot_cog_shift_x_mm_L2_vs_C1only=round(float((m1 * x1[0] - m0 * x0[0]) / MR), 1),
                   parts={k: [round(v[0], 1), np.asarray(v[1]).round(1).tolist()] for k, v in parts.items()})
# --- plate root at 3 g: cantilever from the pad end (X 175.5), vertical 5052 plate t 3.175, root section from the outline
sec = SK['SensorPlate'].section(plane_origin=[177.0, 0, 0], plane_normal=[1, 0, 0])
zs = sec.vertices[np.abs(sec.vertices[:, 1]) < 1.7][:, 2]; h = float(zs.max() - zs.min()); tp = 3.175
I = tp * h ** 3 / 12; Mb = 3 * 9.81 * m1 / 1000 * (x1[0] - 175.5)
R['plate_3g'] = dict(root_x=177, root_h=round(h, 1), moment_Nmm=round(Mb), stress_MPa=round(Mb * (h / 2) / I, 1), yield_5052H32_MPa=193,
                     foot_M4_pair_pitch_mm=15.0, foot_M4_tension_N=round(Mb / 15.0))
# --- harness lengths (routes stated in the report): camera FPC from the board back, along the plate, over the end frame
cam_back = np.array([P['XL'] - 28.0, 0, P['ZL']])
route_pi = [cam_back, [278.0, 0, 20.0], [218.0, 8, 30.0], [176.0, 8, 47.0], [140.0, 8, 47.0], [100.0, 8, 40.0], [60.0, 0, 20.0]]
route_orin = route_pi[:-1] + [[20.0, 0, 30.0]]
plen = lambda r: round(float(sum(np.linalg.norm(np.subtract(r[i + 1], r[i])) for i in range(len(r) - 1))), 0)
R['harness'] = dict(fpc_to_orange_pi_at_x60_z20=plen(route_pi), fpc_to_F_ORIN_at_x20_z30=plen(route_orin),
                    note='add 40 mm service loop at the module joint; both FPCs and the IMU 4-pin lead share the route')
json.dump(R, open('v7/gate_v7.json', 'w'), indent=1); print(json.dumps(R, indent=1))
