"""Quick numbers for head concepts A/B/C (no full gate): L2 view (96 deg cone, rays on a 2 deg sphere), camera ground view (head shell excluded: the massing head is solid; the lens looks through its pane),
face-first first contact (pitch about the front feet line), union swept leg clearance (uswept, guard 5.25 not subtracted),
head/neck mass estimate and robot CoG shift vs v7. Method and constants as ../gate_v7.py and ../checks_v7.py."""
import sys, os, json, numpy as np, trimesh
os.chdir('/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form'); sys.path.insert(0, os.getcwd()); sys.path.insert(0, 'v7')
from common import *
import uswept
GROUND, FOOTX, MR = -297.4, 210.9, 16700.0
D = 'v7/head_concepts/'
kin, meshes = kinematics(); rows = json.loads((ROOT / 'checks/fastcheck-sweep-asm_lite_p1.json').read_text())['rows']
legs = []
for l in ('FL', 'FR', 'RL', 'RR'):
    st = rows[0]['joints_deg'][l]; Dl = kin.deltas({l: kin.sc_values(l, (0, st[1], st[2]))})
    for nm, (o, V_, F_) in meshes.items():
        if not kin.occ[o].startswith(l + '_'): continue
        M = Dl[o].copy(); M[1, 3] += 10 if l[1] == 'L' else -10
        legs.append(trimesh.Trimesh(V_ @ M[:3, :3].T + M[:3, 3], F_, process=False))
LEGS = trimesh.util.concatenate(legs)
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
S = sph(2.0)
def elev(m): v = m.vertices; f = v[:, 0] > FOOTX; return round(float(np.degrees(np.arctan2(v[f, 2] - GROUND, v[f, 0] - FOOTX)).min()), 1)
# v7 reference masses (same estimate): shell = area x 2.4 x 1.07 (thin-wall), hollow neck pieces by volume
v7 = {n: trimesh.load(f'v7/out/{n}.stl') for n in ('HeadShell', 'VisorPane', 'CrownFrontLight', 'CrownFront_1', 'CrownFront_2')}
def shell(m): return m.area * 2.4 * 1.07 * 1.15 / 1000   # massing solid: outer skin x 2.4 wall, +15 % for the L2 floor, bosses and ribs
def vol(m, rho=1.07): return m.volume * rho / 1000
P7 = json.load(open('v7/body_v7_params.json'))
ref = [(91.4, v7['HeadShell'].center_mass), (5.4, v7['VisorPane'].center_mass), (85.3, np.array([247.8, 0, 42.9])),
       (230.0, np.array([328.1, 0, 65.5])), (30.0, np.array([P7['XL'] - 12, 0, P7['ZL']])), (8.0, np.array([300.0, 0, 20.0]))]
ref += [(vol(v7[n]), v7[n].center_mass) for n in ('CrownFrontLight', 'CrownFront_1', 'CrownFront_2')]
mx = lambda L: (sum(m for m, _ in L), sum(m * np.asarray(x) for m, x in L) / sum(m for m, _ in L))
m7, x7 = mx(ref)
R = {}
for c in sys.argv[1:] or ['A', 'B', 'C']:
    P = json.load(open(D + f'body_{c}_params.json'))
    L = lambda n: trimesh.load(D + f'out/{c}_{n}.stl')
    HS, PANE, L2W, L2B = L('HeadShell'), L('VisorPane'), L('L2HeadWindow'), L('L2HeadBase')
    NECK = [L('CrownFrontLight'), L('CrownFront_1'), L('CrownFront_2')]
    BZ = L('Bezel') if c in 'AB' else None
    others = [L(n) for n in ('BayLid', 'BellyPan', 'C1SideBase', 'C1SideRotor')]
    BODY = trimesh.util.concatenate([HS, PANE] + NECK + others + packs + ([BZ] if BZ else []))
    b = np.radians(P['BETA']); ax = np.array([np.cos(b), 0, -np.sin(b)]); O = np.array([P['O'][0], 0, P['O'][1]])
    inv = S[S @ ax >= np.cos(np.radians(96))]
    hb, hl = hits(BODY, O, inv), hits(LEGS, O, inv)
    free = ~hb & ~hl; gd = inv[:, 2] < -1e-6; tg = (GROUND - O[2]) / np.where(gd, inv[:, 2], -1); gx = O[0] + inv[:, 0] * tg; gy = inv[:, 1] * tg
    cl = gd & free & (np.abs(gy) < 60)              # ground strip |Y| < 60 ahead of the robot
    near = float(gx[cl & (gx > FOOTX)].min()) if (cl & (gx > FOOTX)).any() else None
    up = inv[:, 2] > np.sin(np.radians(-6)); 
    lid = dict(O=O.round(1).tolist(), beta=P['BETA'], blocked_body_pct=round(100 * hb.mean(), 1), blocked_legs_pct=round(100 * hl.mean(), 1),
               ground_strip_near_ahead_of_feet_mm=round(near - FOOTX) if near else None,
               headshell_min_angle_from_axis=round(float(np.degrees(np.arccos(np.clip((HS.vertices - O) @ ax / np.linalg.norm(HS.vertices - O, axis=1), -1, 1))).min()), 1))
    if c == 'C':                                    # what it still sees: the horizon band and below
        hor = inv[np.abs(inv[:, 2]) < np.sin(np.radians(6))]; hh = hits(BODY, O, hor) | hits(LEGS, O, hor)
        lid['horizon_band_pm6_blocked_pct'] = round(100 * hh.mean(), 1)
        lid['ground_first_seen_m'] = round(float((O[2] - GROUND) / np.tan(np.radians(6)) / 1000), 2)
    # camera: 73 x 50, tilt down, lenses at Y +-30 on the lens front plane
    t = np.radians(P['TILT']); fw = np.array([np.cos(t), 0, -np.sin(t)]); upv = np.array([np.sin(t), 0, np.cos(t)])
    hh_, vv_ = np.meshgrid(np.radians(np.linspace(-36.5, 36.5, 37)), np.radians(np.linspace(-25, 25, 26)))
    dirs = fw[None] + np.tan(hh_).ravel()[:, None] * np.array([0, 1.0, 0]) + np.tan(vv_).ravel()[:, None] * upv; dirs /= np.linalg.norm(dirs, axis=1)[:, None]
    camb = []
    for yl in (30.0, -30.0):
        o = np.array([P['LENS'][0] + 0.5, yl, P['LENS'][1]])
        camb.append(100 * (hits(trimesh.util.concatenate(NECK + [L2W, L2B] + ([BZ] if BZ else [])), o, dirs) | hits(LEGS, o, dirs)).mean())
    lowd = dirs[np.argmin(dirs[:, 2])]; o = np.array([P['LENS'][0], 0, P['LENS'][1]])
    cam = dict(tilt=P['TILT'], lens=P['LENS'], blocked_pct=round(max(camb), 1), ground_near_ahead_of_feet_mm=round(float(o[0] + lowd[0] * (GROUND - o[2]) / lowd[2] - FOOTX)),
               stack_back_x=round(float(L('CamReserve').bounds[0][0]), 1), head_back_inner_x=round(P['XH0'] + 2.4, 1))
    fall = {k: elev(m) for k, m in (('L2_window', L2W), ('HeadShell', HS), ('VisorPane', PANE)) + ((('Bezel', BZ),) if BZ else ())}
    first = min(fall, key=fall.get)
    # sweep (union RS02 + RS06, roll -45..+60)
    sw = {}
    for n, m in (('HeadShell', HS), ('CrownFrontLight', NECK[0]), ('CrownFront_1', NECK[1]), ('CrownFront_2', NECK[2]), ('L2', trimesh.util.concatenate([L2W, L2B]))):
        Pt, _ = trimesh.sample.sample_surface_even(m, 12000); Pt = np.vstack([Pt, m.vertices]); d = uswept.swept(Pt)
        i = int(np.argmin(d)); sw[n] = [round(float(d[i]), 2), Pt[i].round(1).tolist()]
    # mass / CoG
    parts = [(shell(HS), HS.center_mass), (vol(PANE, 1.2), PANE.center_mass), (85.3, np.array([247.8, 0, 42.9])),
             (230.0, (L2W.center_mass + L2B.center_mass) / 2), (30.0, np.array([P['LENS'][0] - 12, 0, P['LENS'][1]])), (8.0, HS.center_mass)]
    if BZ: parts.append((vol(BZ), BZ.center_mass))
    head_m, head_x = mx(parts)
    parts += [(vol(m), m.center_mass) for m in NECK]
    mc_, xc_ = mx(parts)
    allz = np.vstack([HS.vertices, L2W.vertices]); allx = allz
    R[c] = dict(head_shell_height=round(P['ZH'] - P['ZBH'], 1), head_shell_z=[P['ZBH'], P['ZH']], head_shell_x=[round(float(HS.bounds[0][0]), 1), round(float(HS.bounds[1][0]), 1)],
                overall_height_with_L2=round(float(allz[:, 2].max() - allz[:, 2].min()), 1), overall_x_with_L2=[round(float(allx[:, 0].min()), 1), round(float(allx[:, 0].max()), 1)],
                head_module_g=round(head_m), head_module_cog=head_x.round(1).tolist(), head_plus_neck_g=round(mc_),
                robot_cog_shift_x_mm_vs_v7=round(float((mc_ * xc_[0] - m7 * x7[0]) / MR), 1), L2=lid, camera=cam, fall_deg=fall, first_contact=[first, fall[first]],
                swept_min=sw, leg_min=min(v[0] for v in sw.values()))
    print(c, json.dumps(R[c]), flush=True)
R['v7_ref'] = dict(head_module_plus_neck_g=round(m7), cog=x7.round(1).tolist())
json.dump(R, open(D + 'checks_heads.json', 'w'), indent=1)
