"""v9 gate on the exported bodies (out/, out_cap/), methods as v8/gate_v8.py:
swept clearance against the current RS06 leg cloud (sweep9: roll -45..+60, roll_y 68, guard 5.25; +2 at the carrier stop
fingers), stand and rest leg-to-body distances (fcl; RS06 legs from cloud/limbs, hips at +-HIP), rest settling and the
sideways tip angle on the trough (19.7 kg), L2 view (rays on a 2 deg sphere to 96 deg off axis), camera frustum,
256 bed fit of the printed parts. Writes gate_v10.json and snaps/view_map_v10.png."""
import sys, os, json, math, numpy as np, trimesh, fcl
D = '/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form/v10/'
sys.path[:0] = [D, D + '..']
import common, sweep9
P = json.load(open(D + 'body_v10_params.json')); SH = P['DL'] / 2
LAY = json.load(open('/home/sunil/git/oddstride/tinfox/solidcraft/scratch/layout_2deck/layout_belly_top.json'))
GROUND, FOOTX = -297.4, P['HIP'] - 11.0
only = sys.argv[1:]
def load(dirn, names): return {n: trimesh.load(f'{D}{dirn}/{n}.stl') for n in names}
BODY = ['SkinL', 'SkinR', 'InletMesh', 'ExhMesh', 'BottomPanel', 'Shell', 'Cowl', 'TrackL', 'TrackR', 'RadioBlock', 'GnssBlock', 'KnobRadio', 'KnobGnss', 'Grommets', 'GrommetB', 'CamPane']
M = load('out', BODY + ['L2Base', 'L2Head', 'L2Window', 'L2Bracket', 'CamBoard'])
MC = load('out_cap', ['BlankCap', 'C1Base', 'C1Rotor', 'Cowl'])
R = {}
R['watertight'] = {n: bool(m.is_watertight) for n, m in {**M, **{'cap/' + k: v for k, v in MC.items()}}.items()}
# ---------- swept
if not only or 'swept' in only:
    sw = R.get('swept', {}) if os.environ.get('SWEPT_ONLY') else {}
    allm = {**M, 'cap/BlankCap': MC['BlankCap'], 'cap/C1Base': MC['C1Base'], 'cap/C1Rotor': MC['C1Rotor']}
    for n, m in allm.items():
        if n in ('CamBoard', 'InletMesh', 'ExhMesh'): continue
        if os.environ.get('SWEPT_ONLY') and n not in os.environ['SWEPT_ONLY'].split(','): continue
        Pt, _ = trimesh.sample.sample_surface_even(m, 20000); Pt = np.vstack([Pt, m.vertices])
        d = sweep9.swept(Pt); i = int(np.argmin(d))
        fz = (Pt[:, 0] > 190 - 6) & (Pt[:, 0] < 202 + 6)
        sw[n] = dict(min=round(float(d[i]), 2), at=[round(float(v), 1) for v in Pt[i]],
                     finger_zone_min=round(float(d[fz].min()), 2) if fz.any() else None)
        print(n, sw[n], flush=True)
    if os.environ.get('SWEPT_ONLY'): R['swept'] = sw; R['swept_min_body'] = min(v['min'] for v in sw.values()); json.dump(R, open(D + 'gate_v10.json', 'w'), indent=1); sys.exit()
    # internals (layout boxes in the v9 frame, the front stepped plate set +0.6): plates, webs, fans, pcbs
    rows = []
    for q in LAY['boxes']:
        if q['kind'] not in ('plate', 'web', 'fan', 'pcb', 'deck'): continue
        a, b = np.array(q['a'], float), np.array(q['b'], float)
        if q['kind'] == 'deck' and a[0] > -100: continue
        if a[2] >= 48.6 and a[0] >= 51.0: a[2] += .6; b[2] += .6
        a[0] -= SH; b[0] -= SH
        g = np.stack(np.meshgrid(*[np.linspace(a[k], b[k], max(2, int((b[k] - a[k]) / 2) + 1)) for k in range(3)], indexing='ij'), -1).reshape(-1, 3)
        on = np.isclose(g, a).any(1) | np.isclose(g, b).any(1); g = g[on]
        d = sweep9.swept(g); i = int(np.argmin(d))
        rows.append(dict(kind=q['kind'], board=q.get('board'), a=a.round(2).tolist(), b=b.round(2).tolist(), min=round(float(d[i]), 2), at=g[i].round(1).tolist()))
    R['swept'] = sw; R['swept_min_body'] = min(v['min'] for v in sw.values())
    R['swept_internals_below_5.25'] = [r for r in rows if r['min'] < 5.25]
    print('internals < 5.25:', json.dumps(R['swept_internals_below_5.25']), flush=True)
# ---------- legs (RS06, current build) at stand / rest
common.REF_ASM = __import__('pathlib').Path('/home/sunil/git/oddstride/tinfox/solidcraft/build/asm_lite_D/tinfox.sc')
common.HERE = __import__('pathlib').Path(D + '../v9/cloud')
kin, meshes = common.kinematics()
rows_ = json.loads((common.ROOT / 'checks/fastcheck-sweep-asm_lite_p1.json').read_text())['rows']
def legs_at(q):
    out = []
    for l in ('FL', 'FR', 'RL', 'RR'):
        st = rows_[0]['joints_deg'][l]
        vals = kin.sc_values(l, (0, st[1], st[2]) if q is None else q)
        Dl = kin.deltas({l: vals})
        for nm, (o, V_, F_) in meshes.items():
            if not kin.occ[o].startswith(l + '_'): continue
            T_ = Dl[o]; Q = V_ @ T_[:3, :3].T + T_[:3, 3]; Q[:, 0] += SH if l[0] == 'F' else -SH
            out.append((l, nm, Q, F_))
    return out
def obj(V_, F_):
    m = fcl.BVHModel(); m.beginModel(len(V_), len(F_)); m.addSubModel(np.asarray(V_, float), np.asarray(F_, np.int32)); m.endModel()
    return fcl.CollisionObject(m, fcl.Transform())
STAND = legs_at(None); LEGS = trimesh.util.concatenate([trimesh.Trimesh(V_, F_, process=False) for _, _, V_, F_ in STAND])
REST = legs_at((29., 64., -154.))
PACK = dict(x0=-162.6 - SH, x1=-28.0 - SH, yi=11.0, yo=97.4, z0=51.9, z1=140.8)
packs = [trimesh.creation.box(bounds=[[PACK['x0'], PACK['yi'] if s > 0 else -PACK['yo'], PACK['z0']], [PACK['x1'], PACK['yo'] if s > 0 else -PACK['yi'], PACK['z1']]]) for s in (1, -1)]
if not only or 'rest' in only:
    SK = {n: obj(m.vertices, m.faces) for n, m in M.items() if n != 'CamBoard'}
    for pose, legs in (('stand', STAND), ('rest', REST)):
        best = (1e9, None); low = 1e9
        for l, nm, Q, F_ in legs:
            low = min(low, Q[:, 2].min()); ob = obj(Q, F_)
            for s_, so in SK.items():
                r = fcl.DistanceResult(); d = fcl.distance(ob, so, fcl.DistanceRequest(), r)
                if d < best[0]: best = (round(float(d), 2), (l, nm, s_))
        R[pose] = dict(min_leg_to_body=best, lowest_leg_z=round(float(low), 2), body_lowest_z=round(float(min(m.bounds[0][2] for m in M.values())), 2))
        print(pose, R[pose], flush=True)
    # rest settling and sideways tip (19.7 kg): legs 4 x 2.6 kg at their rest volume centroid (RS06 x3 621 g + parts),
    # packs 2 x 1.4 kg at the pack box centres, the remaining 6.5 kg (frames, plates, boards, body) at the chassis centre Z 0
    LR = trimesh.util.concatenate([trimesh.Trimesh(Q, F_, process=False) for _, _, Q, F_ in REST])
    lc = np.mean([trimesh.Trimesh(Q, F_, process=False).vertices.mean(0) for _, _, Q, F_ in REST], 0)
    parts = [(10.4, lc), (2.8, np.array([(PACK['x0'] + PACK['x1']) / 2, 0, (PACK['z0'] + PACK['z1']) / 2])), (6.5, np.array([0., 0., 0.]))]
    cog = sum(m * c for m, c in parts) / sum(m for m, _ in parts)
    pts = np.vstack([LR.vertices] + [m.vertices for n, m in M.items() if n != 'CamBoard'] + [p.vertices for p in packs])
    zg = pts[:, 2].min(); con = pts[pts[:, 2] < zg + 0.5]
    tip = {}
    for sy, tag in ((1, '+Y'), (-1, '-Y')):
        yp = (sy * con[:, 1]).max()                         # outermost ground contact on this side
        th_c = math.degrees(math.atan2(yp - sy * cog[1], cog[2] - zg))
        dy, dz = sy * pts[:, 1] - yp, pts[:, 2] - zg
        out = dy > 1.0; th2 = np.degrees(np.arctan2(dz[out], dy[out]))
        j = int(np.argmin(th2)); w = pts[out][j]
        tip[tag] = dict(pivot_y=round(float(sy * yp), 1), cog_over_pivot_deg=round(th_c, 1), next_contact_deg=round(float(th2[j]), 1),
                        next_contact_at=w.round(1).tolist())
    R['rest_settle'] = dict(ground_z=round(float(zg), 2), contacts_n=int(len(con)), contact_x=[round(float(con[:, 0].min()), 1), round(float(con[:, 0].max()), 1)],
                            contact_y=[round(float(con[:, 1].min()), 1), round(float(con[:, 1].max()), 1)], cog=cog.round(1).tolist(), cog_height=round(float(cog[2] - zg), 1),
                            settles_on='BottomPanel trough' if R['rest']['body_lowest_z'] < R['rest']['lowest_leg_z'] - 0.5 else 'legs', tip=tip,
                            assumptions='19.7 kg: legs 4 x 2.6 kg at their rest mesh centroid, packs 2 x 1.4 kg, chassis and body 6.5 kg at (0,0,0) - estimates')
    print('rest_settle', R['rest_settle'], flush=True)
# ---------- rays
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
if not only or 'view' in only:
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    b = math.radians(P['BETA']); ax = np.array([math.cos(b), 0, -math.sin(b)]); e1 = np.array([math.sin(b), 0, math.cos(b)]); e2 = np.array([0, 1.0, 0])
    O = np.array([P['M'][0], 0, P['M'][1]]) + 44.5 * ax
    S = sph(2.0); inv = S[S @ ax >= math.cos(math.radians(96))]
    BD = trimesh.util.concatenate([M[n] for n in BODY + ['L2Bracket']] + packs)
    hb, hl = hits(BD, O, inv), hits(LEGS, O, inv)
    th = np.degrees(np.arccos(np.clip(inv @ ax, -1, 1))); az = np.degrees(np.arctan2(inv @ e2, inv @ e1)) % 360
    gd = inv[:, 2] < -1e-6; tg = (GROUND - O[2]) / np.where(gd, inv[:, 2], -1); gx = O[0] + inv[:, 0] * tg; gy = inv[:, 1] * tg
    free = ~(hb | hl); cl = gd & free & (np.abs(gy) < 60) & (gx > FOOTX)
    hor = np.abs(inv[:, 2]) < math.sin(math.radians(1.0))
    R['L2'] = dict(O=O.round(2).tolist(), beta=P['BETA'], view_dirs=len(inv), blocked_body_pct=round(100 * hb.mean(), 1),
                   blocked_legs_pct=round(100 * (hl & ~hb).mean(), 1), blocked_total_pct=round(100 * (~free).mean(), 1),
                   ground_strip_near_ahead_of_feet_mm=round(float(gx[cl].min() - FOOTX)) if cl.any() else None,
                   forward_up_limit_deg=round(float(max(np.degrees(np.arcsin(inv[free & (np.abs(inv[:, 1]) < 0.05) & (inv[:, 0] > 0), 2])))), 1),
                   note='the guard is later: two M4 lands ahead of the L2, no bail modelled')
    print('L2', R['L2'], flush=True)
    fig, a0 = plt.subplots(1, 1, figsize=(8, 4.6))
    for msk, col, lab in ((free, '#d9dde1', 'free'), (hl & ~hb, '#c46a2e', 'legs'), (hb, '#5c6166', 'body')):
        a0.scatter(az[msk], th[msk], s=5, c=col, label=lab, marker='s', linewidths=0)
    a0.set_xlabel('azimuth about the L2 axis (deg; 0 = toward the head top, 90 = left, 180 = toward the body underside)'); a0.set_ylabel('angle from the L2 axis (deg)')
    a0.set_ylim(97, 0); a0.set_xlim(0, 360); a0.legend(loc='lower right', fontsize=8, markerscale=3)
    a0.set_title(f"L2 view (96 deg from axis): body {R['L2']['blocked_body_pct']} %, legs {R['L2']['blocked_legs_pct']} %", fontsize=10)
    plt.tight_layout(); os.makedirs(D + 'snaps', exist_ok=True); plt.savefig(D + 'snaps/view_map_v10.png', dpi=110)
    # C1 scan plane (C1 build): blank cap, cowl with the empty seat... the C1 build cowl, packs, legs at stand
    c1c = np.array([P['C1']['x'], P['C1']['y'], P['C1']['z'] + 29.8])
    azs = np.radians(np.arange(0, 360, 0.5)); dirs = np.c_[np.cos(azs), np.sin(azs), np.zeros_like(azs)]
    base = trimesh.util.concatenate([M[n] for n in BODY if n != 'Cowl'] + [MC['Cowl'], MC['BlankCap']] + packs)
    h = hits(base, c1c, dirs) | hits(LEGS, c1c, dirs)
    R['C1'] = dict(scan_plane=c1c.round(1).tolist(), blocked_deg=round(float(h.mean() * 360), 1), blocked_az_10deg_bins=sorted({int(np.degrees(a) // 10 * 10) for a in azs[h]}),
                   head_top_z=P['QC'][1], margin_to_plane_mm=round(c1c[2] - P['QC'][1], 1))
    print('C1', R['C1'], flush=True)
    # camera frustum 73 x 50, lenses at Y +-30, pupil LENS
    t = math.radians(P['TILT']); fw = np.array([math.cos(t), 0, -math.sin(t)]); upv = np.array([math.sin(t), 0, math.cos(t)])
    hh_, vv_ = np.meshgrid(np.radians(np.linspace(-36.5, 36.5, 37)), np.radians(np.linspace(-25, 25, 26)))
    cd = fw[None] + np.tan(hh_).ravel()[:, None] * e2 + np.tan(vv_).ravel()[:, None] * upv; cd /= np.linalg.norm(cd, axis=1)[:, None]
    BL = trimesh.util.concatenate([M[n] for n in ('Cowl', 'L2Base', 'L2Head', 'L2Window', 'L2Bracket', 'Shell')])
    cam = {}
    for yl in (30.0, -30.0):
        o = np.array([P['LENS'][0] + 0.3 * fw[0], yl, P['LENS'][1] + 0.3 * fw[2]])
        cam[f'y{yl:+.0f}'] = dict(body_pct=round(100 * hits(BL, o, cd).mean(), 2), legs_pct=round(100 * hits(LEGS, o, cd).mean(), 2))
    lowd = cd[np.argmin(cd[:, 2])]; o = np.array([P['LENS'][0], 0, P['LENS'][1]])
    cam['tilt_deg'] = round(P['TILT'], 1); cam['ground_near_ahead_of_feet_mm'] = round(float(o[0] + lowd[0] * (GROUND - o[2]) / lowd[2] - FOOTX))
    cb = M['CamBoard']; cam['board_inside_cowl'] = bool(M['Cowl'].contains(cb.vertices).sum() == 0 and (cb.vertices[:, 2].max() < P['QC'][1]))
    R['camera'] = cam; print('camera', cam, flush=True)
# ---------- 256 bed
PRINTED = ['SkinL', 'SkinR', 'Shell', 'Cowl', 'RadioBlock', 'GnssBlock']
bed = {n: sorted(np.round(M[n].extents, 1).tolist()) for n in PRINTED}
bed['cap/BlankCap'] = sorted(np.round(MC['BlankCap'].extents, 1).tolist())
R['bed_256'] = {n: dict(extents_sorted=e, fits=e[-1] <= 256.0) for n, e in bed.items()}
R['mass_g'] = {n: round(M[n].volume * rho / 1000, 1) for n, rho in (('SkinL', 1.07), ('SkinR', 1.07), ('Shell', 1.07), ('Cowl', 1.07), ('BottomPanel', 2.68),
                                                                    ('TrackL', 2.70), ('TrackR', 2.70), ('L2Bracket', 2.68))}
# ---------- header pull and removal directions (v10)
sh = M['Shell']; strip = (sh.vertices[:, 0] > 38.95) & (sh.vertices[:, 0] < 90.0) & (sh.vertices[:, 1] > 84.0) & (sh.vertices[:, 1] < 91.0)
ins = sh.vertices[strip & (sh.vertices[:, 2] > P['ZSK'] + 1)]
R['header_pull'] = dict(need_z=83.4, shell_lowest_over_strip=round(float(ins[:, 2].min()), 2) if len(ins) else None)
# shell lifts +Z: no fixed body (skins, cowl, panel, packs) above any shell footprint point; panel drops -Z: nothing below it
riders = {'Shell', 'TrackL', 'TrackR', 'RadioBlock', 'GnssBlock', 'KnobRadio', 'KnobGnss', 'Grommets'}
fixed = trimesh.util.concatenate([M[n] for n in ('SkinL', 'SkinR', 'Cowl', 'BottomPanel')] + packs)
o = sh.vertices[::7] + [0, 0, 0.05]; up = np.tile([0, 0, 1.0], (len(o), 1))
R['shell_lift_up_blocked_rays'] = int(fixed.ray.intersects_any(o, up).sum())
bp = M['BottomPanel']; fixed2 = trimesh.util.concatenate([M[n] for n in M if n not in ('BottomPanel', 'CamBoard') and n not in riders] + [M[n] for n in riders])
o2 = bp.vertices[::5] - [0, 0, 0.05]; dn = np.tile([0, 0, -1.0], (len(o2), 1))
R['panel_drop_down_blocked_rays'] = int(fixed2.ray.intersects_any(o2, dn).sum())
print('header', R['header_pull'], 'lift', R['shell_lift_up_blocked_rays'], 'drop', R['panel_drop_down_blocked_rays'])
print('bed', R['bed_256'], '\nmass', R['mass_g'])
json.dump(R, open(D + 'gate_v10.json', 'w'), indent=1)
