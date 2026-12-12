"""Tinfox exterior body v4 (concept C, closed front): one flat warm-white crown from the face to the pack dock; the
nose ends in one flat face at or behind the front thigh discs (X 265.9); its graphite lower shell wraps the front hip
actuators with surfaces concentric to the roll axes (R77 over the harness fold lane, R66 ahead of it); one 5052
sensor plate carries the lidar and a D435i-class stereo module (90 x 25 x 25) bolted to its rear flange.

Every coordinate is an expression of the named parameters below. Motion-derived values were measured once from the
roll-swept leg envelope (sweptdist2.py, freelow.py, derive_cam.py) and are named here; the rest are packaging and look
parameters. The section is drawn relative to roll_y.

  python3 gen_body_c.py  -> body_c.json, body_c_params.json
Bodies: Crown (white), Band (graphite), Nose (white) + NoseKeel (graphite: second filament of the same print),
Visor (dark acrylic), SensorPlate (5052-H32), reserves CameraReserve (D435i + USB-C plug), FanReserve, LogicSink.
"""
import json, math
CAM = {r['zL']: r for r in json.load(open('derive_cam_d435.json'))}   # CAM_W=57 CAM_H=12.5 CAM_D=25 derive_cam.py
LENS = CAM[76.0]

P, C = [], []


def par(name, expr, note):
    P.append((name, expr, note))
    C.append(dict(command='parameters.add', params=dict(name=name, expression=expr)))


def cmd(command, **params):
    C.append(dict(command=command, params=params))


# ---------------------------------------------------------------- parameters
par('roll_y', '78 mm', 'roll axis |Y| (owner decision); hard stops inward -45, outward +60 deg')
par('bf_rb', '36.5 mm', 'barrel about each roll axis (concentric with the hip drums): leg r_min 43.0 (X 60-140) less 6.5')
par('bf_kap', '42 deg', 'keel slope, tangent to the barrel: steepest line inside the free boundary of the -45 deg stop (freelow.py: 42.6)')
par('bf_beta', '28 deg', 'chest facet lean from vertical: +60 deg limit face of the tucked thigh')
par('bf_gam', '20 deg', 'chest facet yaw in plan: the tucked thigh tapers 20 deg toward the knee')
par('bf_yc', 'roll_y - 11 mm', 'chest facet Y at X 145, Z 60 (guarded envelope)')
par('bf_yn', 'roll_y - 24 mm', 'nose side plane Y at Z 60 between the hips')
par('bf_xm', '100 mm', 'band ends: roll-motor can rear face (can r 39 at X 100-143, legs pass at r 43)')
par('bf_xs', 'bf_xm + 1 mm', 'crown / nose split: one reveal across the flat crown')
par('bf_xa', '27 mm', 'chest facet start: ruled loft to the facet stays inside the 20 deg envelope taper')
par('bf_xk', '145 mm + (bf_yc - bf_yn)/tan(bf_gam)', 'facet meets the nose plane')
par('bf_zc', '112 mm', 'crown, one level from the face to the pack dock: pdn2 board top 108.2 + 1.4 + wall; = sensor plate top + 0.5 + wall')
par('bf_t', '2.4 mm', 'printed wall')
par('sp_t', '4.83 mm', 'sensor plate: 5052-H32 0.190 in; its 1 t inside bend under the deck must clear the camera top-rear edge (95.9): tangent at 97.9 (0.250 in: 94.4, interferes); 3 g check in plate_calc.py')
par('bf_zs', 'bf_zc - bf_t - 0.5 mm', 'lidar seat = sensor plate top (109.1)')
par('bf_B', '100 mm', 'torso half width: packs 97.4 + 2.6')
par('bf_zb', '-64.2 mm + 2 mm', 'belly flat: 2 mm over the -64.2 depth limit')
par('bf_bw', '40 mm', 'belly flat half width: carries the two wear strips')
par('bf_rbel', '(cos(bf_kap)*(bf_zb + bf_rb/cos(bf_kap) + roll_y*tan(bf_kap)) - sin(bf_kap)*bf_bw)/(1 - cos(bf_kap))', 'belly round tangent to the flat and the keel')
par('bf_xp', '-26 mm', 'crown rear face = pack dock: pack front -28.05 + 2')
par('bf_zd', '47.2 mm', 'band top = parting line: pack-bridge top, just above the hip drums (r 43.5)')
par('bf_xb', '-61 mm', 'pack-bridge front face: the crown deck slab spans from here to the crown rear face')
par('hd_xL', '%.1f mm' % LENS['lens_x'], '[derive_cam.py, D435i 90 x 25 x 25 + USB-C plug to |Y| 57] lens X at lens Z 76: the legs bound (module + wall keeps guard 5.25 over the motion set at roll -45..+60); lane 247.6, view 211.4, static poses pass')
par('hd_zL', '76 mm', 'lowest lens Z whose face top stays behind the front thigh disc front edge (X 265.9): Z 76 -> 264.1; Z 74 -> 270.4')
par('bf_tilt', '%.1f deg' % LENS['tilt'], 'camera pitch: lower 29 deg FOV edge meets the ground 340 mm ahead from lens height 76 + 297.4')
par('hd_w', 'bf_t + 1 mm', 'wall + 1 mm air round the camera reserve')
par('hd_f', '0.5 mm + bf_t', 'face skin ahead of the module front glass: air + wall (the module bolts to the plate flange behind it)')
par('bf_r1', '2*5 mm', 'R1 primary round: 2 x the limb r1 (5)')
par('bf_r2', '2*3.2 mm', 'R2 feature blend: 2 x the limb r2 (3.2)')
par('bf_rc', '1.5*bf_r1', 'concave blend = 1.5 R1')
par('bf_r3', '0.8 mm', 'R3 edge break')
par('cm_w', '45 mm', 'stereo module half length (D435i 90 mm; 50 mm baseline)')
par('cm_h', '12.5 mm', 'module half height (25)')
par('cm_d', '25 mm', 'module depth (25)')
par('sc_r', '77 mm', 'scoop radius about each roll axis over the harness fold lane: lane r 70 + cable 3.61 + 2 moving + 1 air (76.6)')
par('sc_rf', '66 mm', 'scoop radius ahead of the lane: largest free radius over X 225-265 for phi <= 74 deg (radial2.py)')
par('sc_x0', '181.4 mm - 3 mm - bf_rc*tan(22.5 deg)', 'scoop full radius from here: its concave root round (bf_rc) ends 3 mm short of the lane cable edge X 181.4')
par('sc_ra', '45 mm', 'root cone start radius: inside the nose floor corner (r 53), so the cone rises out of the floor')
par('sc_xa', 'sc_x0 - (sc_r - sc_ra)', 'root cone start: 45 deg up to the full scoop radius')
par('sc_x1', '215.3 mm + 3 mm', 'scoop step: lane cable edge X 215.3 + 3 clearance')
par('sc_x2', 'sc_x1 + (sc_r - sc_rf)', 'scoop step end: 45 deg cone, coaxial with the roll axis')
par('bf_zk', '43.3 mm', 'nose keel underside: 0.5 above the end-frame top ahead of its flange (Z 42.8, X 146-177), so no slot shows under the face')
par('nc_x', '246.2 mm', 'cheek facet anchor X: USB-C plug front end (plug X 234.1-246.2, |Y| 57, Z 74.6-85.4)')
par('nc_y', '57 mm + 0.5 mm + bf_t + 0.5 mm', 'cheek facet |Y| at nc_x: plug + gap + wall + 0.5. Yawed bf_gam (the chest facet yaw) it passes |Y| 59.0 at X 250 and 55.4 at X 260, inside the sphinx foot (65.7 / 63.3 at Z 100-102) less guard 5.25')
par('bf_xl', '170 mm', 'lidar centre: base rear (X 125) on the deck flat behind the riser bend (126.7 - 1.7 overhang); collar root front (X 223) ahead of the cap facet loft')
par('bf_fx', '6 mm', 'fan centre X: straddles the pdn2 plate')
par('bf_fz', '21 mm', 'fan centre Z: logic layer Z 2.6..40 (fins 7.25..22.75), the 76 % branch of the parallel duct')
par('bf_zf', '49.25 mm', 'end-frame top flange')
par('bf_zh', '52 mm', 'crown bulkhead bottom: end-frame top 49.25 + 2.75')
par('bf_hw', '40 mm', 'harness slot half width in the crown bulkhead')
par('bf_hz', '20 mm', 'harness slot height')
par('bf_px', '138.7 mm', 'plate foot screws X: middle of the end-frame top flange (X 132.4-145)')
par('bf_py', '9 mm', 'plate foot screws |Y|: inside the foot half width (16)')
par('bf_fx2', '118 mm', 'band bottom screws X: end-frame bottom tab, inner face 112 + 6')
par('bf_fz2', '-46 mm', 'end-frame bottom tab underside')
par('bf_hx', '-80 mm', 'band / crown rear screws X: pack-bridge side wall')
par('bf_hzt', 'sqrt((bf_rb + bf_rc)^2 - (bf_B + bf_rc - roll_y)^2)', 'band side flat starts here (barrel concave tangent, 35.8)')
par('bf_hz2', '(bf_zd + bf_hzt)/2', 'band / crown rear screws Z: middle of the band side flat (41.5)')
par('bf_yb2', '80 mm', 'pack-bridge side wall |Y|')

YF = lambda x: f'(bf_yc + tan(bf_gam)*(145 mm - ({x})))'      # chest facet Y at Z 60


def section(name, x0, y0, beta, off='0 mm', floor=None, crown='bf_zc', knee=False):
    """Closed section on the YZ plane at X = x0. Side line through (y0, 60) leaning `beta`.
    floor=None: torso (belly, keel, barrel, concave blend). Else the nose: leaned side down to the knee hd_zk, a
    vertical side below it (camera half width + wall), R1 rounds, flat floor at Z `floor`."""
    o = f'({off})'
    sb, cb, tb = f'sin({beta})', f'cos({beta})', f'tan({beta})'
    r1, zc = f'(bf_r1 - {o})', f'({crown} - {o})'
    Y0 = f'({y0} - {o}/{cb})'
    side = lambda z: f'({Y0} + (({z}) - 60 mm)*{tb})'
    rt = r1
    c1z = f'({zc} - {r1})'
    c1y = f'({side(c1z)} - {r1}/{cb})'
    cmd('sketch.create', plane='YZ', offset=x0, name=name)
    if floor is None:
        rb, rc, zb = f'(bf_rb - {o})', f'(bf_rc + {o})', f'(bf_zb + {o})'
        ty, tz = f'(roll_y + {rb}*sin(bf_kap))', f'(-{rb}*cos(bf_kap))'
        rr = f'(bf_rbel - {o})'
        rx, ry_ = f'(bf_bw + {rr}*sin(bf_kap))', f'({zb} + {rr}*(1 - cos(bf_kap)))'
        R = f'({rb} + {rc})'
        u = f'({Y0} - roll_y + {rc}*{cb} - 60 mm*{tb})'
        bq, aq = f'({u}*{tb} - {rc}*{sb})', f'(1 + {tb}^2)'
        cq = f'({u}^2 + {rc}^2*{sb}^2 - {R}^2)'
        zs = f'((-{bq} + sqrt({bq}^2 - {aq}*{cq}))/{aq})'
        ccy, ccz = f'(roll_y + {u} + {zs}*{tb})', f'({zs} - {rc}*{sb})'
        bty, btz = f'(roll_y + {rb}*({ccy} - roll_y)/{R})', f'({rb}*{ccz}/{R})'
        sty, stz = f'({ccy} - {rc}*{cb})', f'({ccz} + {rc}*{sb})'
        cmd('sketch.line', points=[['-bf_bw', zb], ['bf_bw', zb]])
        cmd('sketch.arc.center_point', center=['bf_bw', f'({zb} + {rr})'], start='l1.end', end=[rx, ry_])
        cmd('sketch.line', points=['a1.end', [ty, tz]])
        cmd('sketch.arc.center_point', center=['roll_y', '0 mm'], start='l2.end', end=[bty, btz])
        cmd('sketch.arc.center_point', center=[ccy, ccz], start='a2.end', end=[sty, stz], clockwise=True)
        cmd('sketch.line', points=['a3.end', [f'({c1y} + {rt}*{cb})', f'({c1z} - {rt}*{sb})']])
        cmd('sketch.arc.center_point', center=[c1y, c1z], start='l3.end', end=[c1y, zc])
        cmd('sketch.line', points=['a4.end', [f'-{c1y}', zc]])
        cmd('sketch.arc.center_point', center=[f'-{c1y}', c1z], start='l4.end',
            end=[f'-({c1y} + {rt}*{cb})', f'({c1z} - {rt}*{sb})'])
        cmd('sketch.line', points=['a5.end', [f'-{sty}', stz]])
        cmd('sketch.arc.center_point', center=[f'-{ccy}', ccz], start='l5.end', end=[f'-{bty}', btz], clockwise=True)
        cmd('sketch.arc.center_point', center=['-roll_y', '0 mm'], start='a6.end', end=[f'-{ty}', tz])
        cmd('sketch.line', points=['a7.end', [f'-{rx}', ry_]])
        cmd('sketch.arc.center_point', center=['-bf_bw', f'({zb} + {rr})'], start='l6.end', end='l1.start')
    else:
        zf = f'({floor} + {o})'
        c0z = f'({zf} + {r1})'
        c0y = f'({side(c0z)} - {r1}/{cb})'
        cmd('sketch.line', points=[[f'-{c0y}', zf], [c0y, zf]])                                    # l1 floor
        cmd('sketch.arc.center_point', center=[c0y, c0z], start='l1.end',
            end=[f'({c0y} + {r1}*{cb})', f'({c0z} - {r1}*{sb})'])                                 # a1
        if not knee:
            cmd('sketch.line', points=['a1.end', [f'({c1y} + {rt}*{cb})', f'({c1z} - {rt}*{sb})']])   # l2 side
            cmd('sketch.arc.center_point', center=[c1y, c1z], start='l2.end', end=[c1y, zc])          # a2
            cmd('sketch.line', points=['a2.end', [f'-{c1y}', zc]])                                     # l3 crown
            cmd('sketch.arc.center_point', center=[f'-{c1y}', c1z], start='l3.end',
                end=[f'-({c1y} + {rt}*{cb})', f'({c1z} - {rt}*{sb})'])                                # a3
            cmd('sketch.line', points=['a3.end', [f'-({c0y} + {r1}*{cb})', f'({c0z} - {r1}*{sb})']])  # l4
            cmd('sketch.arc.center_point', center=[f'-{c0y}', c0z], start='l4.end', end='l1.start')    # a4
        else:
            # cap: vertical side up to the knee hd_zk, R2 knee, upper facet leaning in by hd_phi, R1 shoulder, crown
            rk = f'(bf_r2 - {o})'; cp, sp_, tp = 'cos(hd_phi)', 'sin(hd_phi)', 'tan(hd_phi)'
            kz = f'(hd_zk - bf_r2*tan(hd_phi/2))'                       # knee round centre Z (concentric)
            ky = f'({Y0} - {rk})'
            # upper facet line (offset o inward): y = Y0o - (z - hd_zk)*tan + (offset correction), Y0o = Y0
            Yk = f'({Y0} - {o}*(1/{cp} - 1))'
            up = lambda z: f'({Yk} - (({z}) - hd_zk)*{tp} + bf_r2*0)'
            s1z = f'({zc} - {r1})'
            s1y = f'({up(s1z)} - ({r1})/{cp} + 0*{tp})'
            pts = dict(k0=[Y0, kz], k1=[f'({ky} + {rk}*{cp})', f'({kz} + {rk}*{sp_})'],
                       s0=[f'({s1y} + {r1}*{cp})', f'({s1z} + {r1}*{sp_})'], s1=[s1y, zc])
            neg = lambda P_: [f'-({P_[0]})', P_[1]]
            cmd('sketch.line', points=['a1.end', pts['k0']])                                            # l2 side
            cmd('sketch.arc.center_point', center=[ky, kz], start='l2.end', end=pts['k1'])              # a2 knee
            cmd('sketch.line', points=['a2.end', pts['s0']])                                            # l3 facet
            cmd('sketch.arc.center_point', center=[s1y, s1z], start='l3.end', end=pts['s1'])            # a3
            cmd('sketch.line', points=['a3.end', neg(pts['s1'])])                                       # l4 crown
            cmd('sketch.arc.center_point', center=neg([s1y, s1z]), start='l4.end', end=neg(pts['s0']))  # a4
            cmd('sketch.line', points=['a4.end', neg(pts['k1'])])                                       # l5
            cmd('sketch.arc.center_point', center=neg([ky, kz]), start='l5.end', end=neg(pts['k0']))    # a5
            cmd('sketch.line', points=['a5.end', [f'-({c0y} + {r1}*{cb})', f'({c0z} - {r1}*{sb})']])     # l6
            cmd('sketch.arc.center_point', center=[f'-{c0y}', c0z], start='l6.end', end='l1.start')     # a6
    cmd('sketch.finish')


def xz_poly(name, pts):
    cmd('sketch.create', plane='XZ', name=name)
    cmd('sketch.line', points=[[x, f'-({z})'] for x, z in pts], closed=True)
    cmd('sketch.finish')


def envelope(p, off, body):
    out = off == '0 mm'
    e = '0 mm' if out else 'bf_t'
    section(f'{p}Torso', f'-bf_xm - {e}', 'bf_B', '0 deg', off)
    cmd('solid.extrude', sketch=f'{p}Torso', distance=f'bf_xa + bf_xm + {e}', operation='new', body_name=body,
        name=f'{p}TorsoPrism')
    section(f'{p}ShoulderA', 'bf_xa', 'bf_B', '0 deg', off)
    section(f'{p}ShoulderB', 'bf_xm', YF('bf_xm'), 'bf_beta', off)
    cmd('solid.loft', sections=[{'sketch': f'{p}ShoulderA'}, {'sketch': f'{p}ShoulderB'}], operation='join',
        targets=[body], name=f'{p}Shoulder')
    if not out:
        cmd('solid.extrude', sketch=f'{p}ShoulderB', distance='bf_t', operation='join', targets=[body],
            name=f'{p}FrontOpen')
    # nose: chest facets taper into the nose side plane (bf_yn, leaning bf_beta) down to a floor on the end-frame top
    # flange; one constant section to the face; scoops about the roll axes and the face cut shape the rest
    st = [('bf_xm', YF('bf_xm')), ('bf_xk', 'bf_yn'), ('hd_xL + 60 mm', 'bf_yn')]
    for k, (x, y) in enumerate(st):
        section(f'{p}N{k}', x, y, 'bf_beta', off, floor='bf_zk')
    for k in range(len(st) - 1):
        cmd('solid.loft', sections=[{'sketch': f'{p}N{k}'}, {'sketch': f'{p}N{k+1}'}], operation='join',
            targets=[body], name=f'{p}NoseLoft{k}')
    for sy in ('', '-'):
        scoop(p, e, body, sy)
    face_cut(p, e, body)
    cheek_cut(p, e, body)


def scoop(p, e, body, sy):
    """Lower shell master profile, revolved about the roll axis: a 45 deg root cone rising out of the nose floor
    (concave root round bf_rc), r < sc_r over the harness fold lane, a 45 deg step cone at sc_x1 (convex R1, concave
    bf_rc), r < sc_rf ahead of it.
    The cut leaves the body outside these radii: surfaces concentric with the roll axis, clear of the swept legs."""
    n = f'{p}Scoop{"R" if sy else "L"}'
    q = '(sqrt(2) - 1)'
    xa, x0, x1, x2 = f'(sc_xa - {e})', f'(sc_x0 - {e}*{q})', f'(sc_x1 + {e}*{q})', f'(sc_x2 + {e}*{q})'
    R, Rf, ra = f'(sc_r + {e})', f'(sc_rf + {e})', f'(sc_ra + {e})'
    far = 'hd_xL + 120 mm'
    cmd('sketch.create', plane=dict(origin=['0 mm', f'{sy}roll_y', '0 mm'], x_dir=[1, 0, 0], y_dir=[0, 0, 1]), name=n)
    cmd('sketch.line', points=[[xa, '0 mm'], [xa, ra], [x0, R], [x1, R], [x2, Rf], [far, Rf], [far, '0 mm']], closed=True)
    cmd('sketch.fillet', point='l2.end', radius=f'bf_rc + {e}')
    cmd('sketch.fillet', point='l3.end', radius=f'bf_r1 - {e}')
    cmd('sketch.fillet', point='l4.end', radius=f'bf_rc + {e}')
    cmd('sketch.finish')
    cmd('solid.revolve', sketch=n, axis={'origin': ['0 mm', f'{sy}roll_y', '0 mm'], 'dir': [1, 0, 0]},
        operation='cut', targets=[body], name=n + 'Cut')


def cheek_cut(p, e, body):
    """Cheek facets: one vertical plane per side, yawed bf_gam in plan, through (nc_x, +-nc_y). The nose narrows toward
    the face above the camera so the folded front foot (sphinx) keeps the guard; the plug stays enclosed."""
    Y = lambda x: f'(nc_y - (({x}) - nc_x)*tan(bf_gam) - ({e})/cos(bf_gam))'
    x0, x1 = '160 mm', 'hd_xL + 120 mm'
    for sy, n in (('', 'L'), ('-', 'R')):
        cmd('sketch.create', plane='XY', name=f'{p}Cheek{n}')
        cmd('sketch.line', points=[[x0, f'{sy}{Y(x0)}'], [x1, f'{sy}{Y(x1)}'], [x1, f'{sy}250 mm'], [x0, f'{sy}250 mm']], closed=True)
        cmd('sketch.finish')
        cmd('solid.extrude', sketch=f'{p}Cheek{n}', distance='400 mm', direction='symmetric', operation='cut',
            targets=[body], name=f'{p}Cheek{n}Cut')


def face_cut(p, e, body):
    """Side master profile of the face: flat face square to the camera axis, hd_f ahead of the module glass, from
    below the keel up through the crown. Its whole border is then one closed R2 tangent loop (fillets()).
    e = 0 outer skin, bf_t the cavity."""
    c, s_ = 'cos(bf_tilt)', 'sin(bf_tilt)'
    a = f'(hd_f - {e})'
    X = lambda z: f'(hd_xL + ({a} + ({z} - hd_zL)*{s_})/{c})'
    zlo, zhi = '(bf_zf - 30 mm)', '(bf_zc + 40 mm)'
    far = 'hd_xL + 120 mm'
    cmd('sketch.create', plane='XZ', name=f'{p}Profile')
    cmd('sketch.line', points=[[X(zlo), f'-{zlo}'], [X(zhi), f'-{zhi}'], [far, f'-{zhi}'], [far, f'-{zlo}']], closed=True)
    cmd('sketch.finish')
    cmd('solid.extrude', sketch=f'{p}Profile', distance='2*bf_B + 80 mm', direction='symmetric', operation='cut',
        targets=[body], name=f'{p}FaceProfile')


# ---------------------------------------------------------------- numbers for pick points (same values)
T_ = math.radians(LENS['tilt']); sn, cs = math.sin(T_), math.cos(T_)
xL, zL = LENS['lens_x'], 76.
TB = math.tan(math.radians(28))
def side_y(z, e): return 54 - e / math.cos(math.radians(28)) + (z - 60) * TB
def junction(R, e):      # side plane meets the scoop circle about (78, 0)
    lo, hi = 30., 110.
    f = lambda z: (78 - side_y(z, e)) - math.sqrt(max(R * R - z * z, 0))
    for _ in range(60):
        m = (lo + hi) / 2; lo, hi = (m, hi) if f(m) < 0 else (lo, m)
    return side_y(lo, e), lo
def fillet(body, name, pt, r, **kw):
    cmd('solid.fillet', body=body, edges=[[round(v, 3) for v in pt]], radius=r, name=name, **kw)
def fillets(body, e):
    i = 'Inner' if e else ''
    fillet(body, 'CrownRear' + i, (-26 + e, 0, 112 - e), f'bf_r1 - {e} mm')
    yj, zj = junction(77 + e, e); zk = 43.3 + e; yk = 78 - math.sqrt((77 + e) ** 2 - zk ** 2)
    pts = lambda y, z: [[200., sy * y, z] for sy in (1, -1)]
    # one R2 loop: the scoop edges to the side and to the keel floor join round the scoop root and the step face
    # (the chain runs down the step face to the floor round; R1 tops out at 8.3 there)
    cmd('solid.fillet', body=body, edges=pts(yj, zj) + pts(yk, zk), radius=f'bf_r2 - {e} mm', name='ScoopEdges' + i)
    zf = 112. - e; xf = xL + ((2.9 - e) + (zf - zL) * sn) / cs     # face / crown edge: the loop's tangent chain
    G = math.radians(20); yc = 57 + 0.5 + 2.4 + 0.5 + (246.2 - 230) * math.tan(G) - e / math.cos(G)
    zc_ = 60 + (yc - 54 + e / math.cos(math.radians(28))) / TB
    cmd('solid.fillet', body=body, edges=[[230., round(yc, 3), round(zc_, 3)], [230., -round(yc, 3), round(zc_, 3)]],
        radius=f'bf_r2 - {e} mm', name='CheekEdges' + i)
    cmd('solid.fillet', body=body, edges=[[round(xf, 3), 0., zf]], radius=f'bf_r2 - {e} mm', name='FaceEdge' + i)
# ---------------------------------------------------------------- outer skin
envelope('', '0 mm', 'Body')
xz_poly('DeckCut', [('-bf_xm - 10 mm', 'bf_zd'), ('bf_xp', 'bf_zd'), ('bf_xp', 'bf_zc + 10 mm'),
                    ('-bf_xm - 10 mm', 'bf_zc + 10 mm')])
cmd('solid.extrude', sketch='DeckCut', distance='2*bf_B + 80 mm', direction='symmetric', operation='cut',
    targets=['Body'], name='PackDeck')
fillets('Body', 0)
# over the end-frame top flange (X 132-145, Z 49.2) the nose walls stop at the flange
xz_poly('FlangeTrim', [('bf_xm - 1 mm', 'bf_zk - 10 mm'), ('bf_px + 13.3 mm', 'bf_zk - 10 mm'),
                       ('bf_px + 13.3 mm', 'bf_zf'), ('bf_xm - 1 mm', 'bf_zf')])
cmd('solid.extrude', sketch='FlangeTrim', distance='2*bf_B + 80 mm', direction='symmetric', operation='cut',
    targets=['Body'], name='FlangeTrimX')

# ---------------------------------------------------------------- cavity
envelope('In', 'bf_t', 'Cavity')
xz_poly('DeckKeep', [('bf_xb', 'bf_zd - bf_t'), ('bf_xp + bf_t', 'bf_zd - bf_t'),
                     ('bf_xp + bf_t', 'bf_zc + 20 mm'), ('bf_xb', 'bf_zc + 20 mm')])
cmd('solid.extrude', sketch='DeckKeep', distance='2*bf_B + 80 mm', direction='symmetric', operation='cut',
    targets=['Cavity'], name='KeepDeck')
xz_poly('Bulkhead', [('bf_xm - bf_t', 'bf_zh'), ('bf_xm', 'bf_zh'), ('bf_xm', 'bf_zc + 20 mm'), ('bf_xm - bf_t', 'bf_zc + 20 mm')])
cmd('solid.extrude', sketch='Bulkhead', distance='2*bf_B + 80 mm', direction='symmetric', operation='cut',
    targets=['Cavity'], name='KeepBulkhead')
cmd('sketch.create', plane='YZ', offset='bf_xm - bf_t - 1 mm', name='HarnessSlot')
cmd('sketch.line', points=[['-bf_hw', 'bf_zh + 3 mm'], ['bf_hw', 'bf_zh + 3 mm'], ['bf_hw', 'bf_zh + 3 mm + bf_hz'],
                           ['-bf_hw', 'bf_zh + 3 mm + bf_hz']], closed=True)
cmd('sketch.finish')
cmd('solid.extrude', sketch='HarnessSlot', distance='bf_t + 2 mm', operation='join', targets=['Cavity'],
    name='HarnessSlotCut')
fillets('Cavity', 2.4)
xz_poly('FloorOpen', [('bf_xm - 1 mm', 'bf_zf - 10 mm'), ('bf_px + 13.3 mm', 'bf_zf - 10 mm'),
                       ('bf_px + 13.3 mm', 'bf_zf + bf_t + 1 mm'), ('bf_xm - 1 mm', 'bf_zf + bf_t + 1 mm')])
cmd('solid.extrude', sketch='FloorOpen', distance='2*(bf_yn - 9 mm)', direction='symmetric', operation='join',
    targets=['Cavity'], name='FloorOpenX')
cmd('solid.combine', target='Body', tools=['Cavity'], operation='cut', name='Hollow')

# lidar collar: one revolved master profile about the lidar axis: concave root blend tangent to the flat crown,
# a 45 deg flank, convex top round, flat top ring at the base top; no fillets after the fact
par('bf_lr', '45.5 mm + bf_t + 1 mm', 'collar outer radius at its top: lidar base R45 + 0.5 gap + wall + 1 (a 3.4 ring takes the R2 top round)')
par('hd_ch', '8 mm', "lidar stationary base height; the collar top meets the base top (seat + 8)")
par('bf_rc2', '1.5*bf_r2', 'collar root concave blend = 1.5 x its R2 top round')
zt = '(bf_zs + hd_ch)'
rt = '(bf_lr + bf_r2*(1 - sqrt(2)))'                                   # top round centre radius
rc = f'(bf_lr + {zt} - bf_zc + bf_rc2*(sqrt(2) - 1))'                 # root blend centre radius
X = lambda r: f'(bf_xl + {r})'
cmd('sketch.create', plane='XZ', name='CollarProfile')
cmd('sketch.line', points=[[X('0 mm'), '-(bf_zc - 1 mm)'], [X(rc), '-(bf_zc - 1 mm)'], [X(rc), '-bf_zc']])
cmd('sketch.arc.center_point', center=[X(rc), '-(bf_zc + bf_rc2)'], start='l2.end',
    end=[X(f'({rc} - bf_rc2/sqrt(2))'), '-(bf_zc + bf_rc2 - bf_rc2/sqrt(2))'])
cmd('sketch.line', points=['a1.end', [X(f'({rt} + bf_r2/sqrt(2))'), f'-({zt} - bf_r2 + bf_r2/sqrt(2))']])
cmd('sketch.arc.center_point', center=[X(rt), f'-({zt} - bf_r2)'], start='l3.end', end=[X(rt), f'-{zt}'], clockwise=True)
cmd('sketch.line', points=['a2.end', [X('0 mm'), f'-{zt}'], 'l1.start'])
cmd('sketch.finish')
cmd('solid.revolve', sketch='CollarProfile', axis={'origin': ['bf_xl', '0 mm', '0 mm'], 'dir': [0, 0, 1]},
    operation='join', targets=['Body'], name='Collar')
cmd('sketch.create', plane='XY', offset='bf_zs', name='CollarBore')
cmd('sketch.circle.center', center=['bf_xl', '0 mm'], radius='45.5 mm')
cmd('sketch.finish')
cmd('solid.extrude', sketch='CollarBore', distance='hd_ch + 5 mm', operation='cut', targets=['Body'], name='CollarBoreCut')

# ---------------------------------------------------------------- visor: one dark band across the face
uy = [round(sn, 6), 0, round(cs, 6)]
par('vz_w', '44 mm', 'visor half width: lens window 76 (50 mm baseline, lens and RGB fields within +-32, + 2.9 x tan 43.5 spread) + 2 x 6 land')
par('vz_h', '13 mm', 'visor half height: lens window 20 + 2 x 3')
for nm, d0, hw_, hh, depth in (('VisorLand', 'hd_f - 2 mm', 'vz_w', 'vz_h', '20 mm'),):
    cmd('sketch.create', plane=dict(origin=[f'hd_xL + ({d0})*cos(bf_tilt)', '0 mm', f'hd_zL - ({d0})*sin(bf_tilt)'],
                                    x_dir=[0, 1, 0], y_dir=uy), name=nm)
    cmd('sketch.rectangle.rounded', p0=[f'-{hw_}', f'-{hh}'], p1=[hw_, hh], radius='bf_r2')
    cmd('sketch.finish')
    cmd('solid.extrude', sketch=nm, distance=depth, operation='cut', targets=['Body'], name=nm + 'Cut')
# visor glass: 2 mm dark cast acrylic, flush with the face, bonded on the land
cmd('sketch.create', plane=dict(origin=[f'hd_xL + (hd_f - 2 mm)*cos(bf_tilt)', '0 mm', f'hd_zL - (hd_f - 2 mm)*sin(bf_tilt)'],
                                x_dir=[0, 1, 0], y_dir=uy), name='VisorGlass')
cmd('sketch.rectangle.rounded', p0=['-vz_w + 0.3 mm', '-vz_h + 0.3 mm'], p1=['vz_w - 0.3 mm', 'vz_h - 0.3 mm'], radius='bf_r2 - 0.3 mm')
cmd('sketch.finish')
cmd('solid.extrude', sketch='VisorGlass', distance='2 mm', operation='new', body_name='Visor', name='VisorX')
# lens window through the skin behind the glass
cmd('sketch.create', plane=dict(origin=[f'hd_xL', '0 mm', f'hd_zL'], x_dir=[0, 1, 0], y_dir=uy), name='LensWindow')
cmd('sketch.rectangle.rounded', p0=['-38 mm', '-10 mm'], p1=['38 mm', '10 mm'], radius='bf_r2')
cmd('sketch.finish')
cmd('solid.extrude', sketch='LensWindow', distance='hd_f', operation='cut', targets=['Body'], name='LensWindowCut')

# ---------------------------------------------------------------- grilles in the graphite band (parallel duct)
# eight slots 4.4 x 170 each flank: 5,984 mm^2 projected free area per side (duct.py: 6,000); intake +Y, exhaust -Y
par('gr_n', '8', 'slots per flank')
par('gr_p', '8 mm', 'slot pitch')
par('gr_h', '2.25 mm', 'slot half height (4.5 slot, 3.5 bar): 8 x 4.5 x 170 = 6,120 mm2 free per side >= 6,000 (duct.py)')
par('gr_x', '85 mm', 'slot half length: clear of the shoulder loft and the rear screws (X -80, counterbore Z 38.3)')
cmd('sketch.create', plane='XZ', name='Grille')
for k in range(8):
    z = f'(({k} - 3.5)*gr_p)'
    cmd('sketch.line', points=[['-gr_x', f'-{z} + gr_h'], ['gr_x', f'-{z} + gr_h']])
    cmd('sketch.arc.center_point', center=['gr_x', f'-{z}'], start=f'l{2*k+1}.end', end=['gr_x', f'-{z} - gr_h'], clockwise=True)
    cmd('sketch.line', points=[f'a{2*k+1}.end', ['-gr_x', f'-{z} - gr_h']])
    cmd('sketch.arc.center_point', center=['-gr_x', f'-{z}'], start=f'l{2*k+2}.end', end=f'l{2*k+1}.start', clockwise=True)
cmd('sketch.finish')
cmd('solid.extrude', sketch='Grille', distance='2*bf_B + 40 mm', direction='symmetric', operation='cut',
    targets=['Body'], name='GrilleCut')

# ---------------------------------------------------------------- splits: Nose ahead of the reveal, Band below the parting line
cmd('construct.plane.offset', base='YZ', offset='bf_xs', name='NoseSplit')
cmd('solid.split_body', body='Body', plane='NoseSplit', name='SplitNose')
cmd('body.rename', body='Body', name='Nose')
cmd('body.rename', body='Body (1)', name='Crown')
cmd('construct.plane.offset', base='XY', offset='bf_zd', name='Parting')
cmd('solid.split_body', body='Crown', plane='Parting', name='SplitBand')
cmd('body.rename', body='Crown (1)', name='Band')
# one parting line: the band top (bf_zd) runs to the crown front face; on the nose it runs along the R77 scoop
# junction, steps down at the scoop step cone and crosses the face under the visor. Below it the nose prints in the
# graphite filament (NoseKeel: same printed piece, second filament).
par('pt_z1', '74 mm', 'parting at the R77 scoop junction (Z 75.4): above the R15 and R10 step tori (66-72.8, 74.1-79.4), which a level plane would touch')
par('pt_z2', '56 mm', 'parting under the R66 scoop junction (Z 62.5) and its R1 round; visor bottom at the face Z 63.7')
par('pt_x', '(sc_x1 + sc_x2)/2', 'parting step: middle of the scoop step cone, where the junction drops')
cmd('construct.plane.offset', base='XY', offset='pt_z1', name='PartingHigh')
cmd('construct.plane.offset', base='XY', offset='pt_z2', name='PartingLow')
cmd('construct.plane.offset', base='YZ', offset='pt_x', name='PartingStep')
cmd('solid.split_body', body='Nose', plane='PartingHigh', name='SplitNoseHigh')
cmd('body.rename', body='Nose (1)', name='NoseMid')
cmd('solid.split_body', body='NoseMid', plane='PartingLow', name='SplitNoseLow')
cmd('body.rename', body='NoseMid (1)', name='NoseKeel')
cmd('solid.split_body', body='NoseMid', plane='PartingStep', name='SplitNoseStep')
cmd('solid.combine', target='Nose', tools=['NoseMid'], operation='join', name='NoseFaceBand')
cmd('solid.combine', target='NoseKeel', tools=['NoseMid (1)', 'NoseMid (2)'], operation='join', name='NoseKeelJoin')

# crown deck slab under the pack fronts: give it to the crown (|Y| <= 97.5 so the crown lifts out of the band walls)
xz_poly('SlabCut', [('bf_xb - 1 mm', 'bf_zd - bf_t - 0.1 mm'), ('bf_xp + bf_t + 0.1 mm', 'bf_zd - bf_t - 0.1 mm'),
                    ('bf_xp + bf_t + 0.1 mm', 'bf_zd + 0.1 mm'), ('bf_xb - 1 mm', 'bf_zd + 0.1 mm')])
cmd('solid.extrude', sketch='SlabCut', distance='2*bf_B - 2*bf_t - 0.2 mm', direction='symmetric', operation='cut',
    targets=['Band'], name='SlabFromBand')
cmd('sketch.create', plane='XY', offset='bf_zd - bf_t', name='Slab')
cmd('sketch.line', points=[['bf_xb', '-(bf_B - bf_t - 0.1 mm)'], ['bf_xp + 1 mm', '-(bf_B - bf_t - 0.1 mm)'],
                           ['bf_xp + 1 mm', 'bf_B - bf_t - 0.1 mm'], ['bf_xb', 'bf_B - bf_t - 0.1 mm']], closed=True)
cmd('sketch.finish')
cmd('solid.extrude', sketch='Slab', distance='bf_t', operation='join', targets=['Crown'], name='SlabX')

def disc(name, plane, offset, c, r, dist, op, targets, body_name=None, **kw):
    cmd('sketch.create', plane=plane, offset=offset, name=name)
    cmd('sketch.circle.center', center=c, radius=r)
    cmd('sketch.finish')
    p = dict(sketch=name, distance=dist, operation=op, name=name + 'X', **kw)
    p.update(dict(body_name=body_name) if op == 'new' else dict(targets=targets))
    cmd('solid.extrude', **p)
def rect(name, plane, offset, x0, y0, x1, y1, dist, op, targets, body_name=None, **kw):
    cmd('sketch.create', plane=plane, offset=offset, name=name)
    cmd('sketch.line', points=[[x0, y0], [x1, y0], [x1, y1], [x0, y1]], closed=True)
    cmd('sketch.finish')
    p = dict(sketch=name, distance=dist, operation=op, name=name + 'X', **kw)
    p.update(dict(body_name=body_name) if op == 'new' else dict(targets=targets))
    cmd('solid.extrude', **p)

# nose retention: two crown tabs reach forward under the nose top; ISO 4762 M3 x 8 down through counterbores on the
# nose's flat crown into heat-set inserts in the tabs (the rear-mounted stereo module no longer clamps the skin)
par('nr_x', 'bf_xm + 5 mm', 'nose screw X: on the flat crown behind the collar root (X 112)')
par('nr_y', '40 mm', 'nose screw |Y|')
for k, sy in ((1, ''), (2, '-')):
    rect(f'NoseTab{k}', 'XY', 'bf_zc - bf_t - 4 mm', 'bf_xm - bf_t', f'{sy}nr_y - 6 mm', 'nr_x + 6 mm', f'{sy}nr_y + 6 mm',
         '4 mm', 'join', ['Crown'])
    disc(f'NoseScrew{k}', 'XY', 'bf_zc - bf_t - 5 mm', ['nr_x', f'{sy}nr_y'], '2 mm', 'bf_t + 6 mm', 'cut', ['Crown', 'Nose'])
    disc(f'NoseCbore{k}', 'XY', 'bf_zc - 1.5 mm', ['nr_x', f'{sy}nr_y'], '3.25 mm', '2 mm', 'cut', ['Nose'])
# crown rear: a tongue from the deck slab down inside each band flank; one ISO 4762 M3 x 20 per side clamps the band
# sleeve and the crown tongue together into a rivet nut in the pack-bridge side wall (shared fastening)
par('tg_y', 'bf_yb2 + 6 mm', 'tongue outer face |Y|: 5.5 mm tongue on the bridge wall (|Y| 80)')
for k, sy in ((1, ''), (2, '-')):
    rect(f'Tongue{k}', 'XZ', f'{sy}(bf_yb2 + 0.5 mm)' if sy == '' else '-(tg_y)', 'bf_hx - 8 mm', '-(bf_zd)',
         'bf_xb + 6 mm', '-(bf_hz2 - 8 mm)', 'tg_y - bf_yb2 - 0.5 mm', 'join', ['Crown'])
    disc(f'BandSleeve{k}', 'XZ', 'tg_y' if sy == '' else '-(bf_B - 0.5 mm)', ['bf_hx', '-bf_hz2'], '5 mm',
         'bf_B - 0.5 mm - tg_y', 'join', ['Band'])
disc('RearBore', 'XZ', '-bf_B - 5 mm', ['bf_hx', '-bf_hz2'], '1.7 mm', '2*bf_B + 10 mm', 'cut', ['Crown', 'Band'])
disc('RearCbore1', 'XZ', 'bf_B - 3.3 mm', ['bf_hx', '-bf_hz2'], '3.25 mm', '4.3 mm', 'cut', ['Band'])
disc('RearCbore2', 'XZ', '-bf_B - 1 mm', ['bf_hx', '-bf_hz2'], '3.25 mm', '4.3 mm', 'cut', ['Band'])
# band bottom: four M3 x 25 up through tongues and sleeves into the end-frame bottom tabs
for e, sx in (('F', ''), ('R', '-')):
    x0, x1 = (f'bf_xm - 10 mm', 'bf_fx2 + 6 mm') if not sx else ('-bf_fx2 - 6 mm', '-bf_xm + 10 mm')
    rect(f'BandTongue{e}', 'XY', 'bf_zb', x0, '-22 mm', x1, '22 mm', 'bf_t', 'join', ['Band'])
    for k, sy in ((1, ''), (2, '-')):
        c = [f'{sx}bf_fx2', f'{sy}12 mm']
        disc(f'BandSleeve{e}{k}', 'XY', 'bf_zb', c, '5 mm', 'bf_fz2 - bf_zb', 'join', ['Band'])
        disc(f'BandBore{e}{k}', 'XY', 'bf_zb - 5 mm', c, '1.7 mm', '30 mm', 'cut', ['Band'])
        disc(f'BandCbore{e}{k}', 'XY', 'bf_zb - 1 mm', c, '3.25 mm', '5 mm', 'cut', ['Band'])
par('bf_sy', '33 mm', 'wear strip |Y| on the belly flat')
par('bf_sx', '88 mm', 'wear strip half length')
par('bf_sw', '4 mm', 'wear strip half width')
for k, sy in ((1, ''), (2, '-')):
    cmd('sketch.create', plane='XY', offset='bf_zb', name=f'Skid{k}')
    y0, y1 = f'{sy}bf_sy - bf_sw', f'{sy}bf_sy + bf_sw'
    cmd('sketch.line', points=[['-bf_sx', y0], ['bf_sx', y0]])
    cmd('sketch.arc.center_point', center=['bf_sx', f'{sy}bf_sy'], start='l1.end', end=['bf_sx', y1])
    cmd('sketch.line', points=['a1.end', ['-bf_sx', y1]])
    cmd('sketch.arc.center_point', center=['-bf_sx', f'{sy}bf_sy'], start='l2.end', end='l1.start')
    cmd('sketch.finish')
    cmd('solid.extrude', sketch=f'Skid{k}', distance='-1 mm', operation='join', targets=['Band'], name=f'Skid{k}X')

# ---------------------------------------------------------------- sensor plate: 5052-H32, laser cut, three 90/90/109 deg bends
# foot on the end-frame top flange (2 x ISO 4762 M4 x 12), riser behind the lidar, deck under the crown (lidar seat),
# flange behind the stereo module, square to its axis (the module's two rear M3 screws). One stiff reference for both.
par('sp_w', '36 mm', 'deck and flange half width: inside the nose cavity; lidar base R45 overhangs 9')
par('sp_wf', '16 mm', 'foot and riser half width: inside the nose keel flat (18.8)')
par('sp_xr', 'bf_xm + 14 mm', 'riser rear face X: over the end-frame body, ahead of the crown bulkhead')
par('sp_xf', 'bf_px + 11.3 mm', 'foot front edge')
par('sp_zf', 'bf_zf + 0.05 mm', 'foot underside on the end-frame top flange')
par('sp_zd', 'bf_zs - sp_t', 'deck underside')
par('sp_lo', 'cm_h + 3 mm', 'flange below the module axis: 3 mm past the module bottom')
c_, s__ = 'cos(bf_tilt)', 'sin(bf_tilt)'
Ft = (f'(hd_xL + (-cm_d + (bf_zs - hd_zL)*{s__})/{c_})', 'bf_zs')
Db = (f'(hd_xL + (-cm_d - sp_t + (sp_zd - hd_zL)*{s__})/{c_})', 'sp_zd')
Fb = (f'(hd_xL - cm_d*{c_} - sp_lo*{s__})', f'(hd_zL + cm_d*{s__} - sp_lo*{c_})')
Bb = (f'({Fb[0]} - sp_t*{c_})', f'({Fb[1]} + sp_t*{s__})')
xz_poly('PlateProfile', [('sp_xf', 'sp_zf'), ('sp_xr', 'sp_zf'), ('sp_xr', 'bf_zs'), Ft, Fb, Bb, Db,
                         ('sp_xr + sp_t', 'sp_zd'), ('sp_xr + sp_t', 'sp_zf + sp_t'), ('sp_xf', 'sp_zf + sp_t')])
cmd('solid.extrude', sketch='PlateProfile', distance='2*sp_w', direction='symmetric', operation='new',
    body_name='SensorPlate', name='PlateX')
# bend radii: inside 1 t, outside 2 t (pick points evaluated once from the same values)
_t = 4.83; _zs = 109.1; _zd = _zs - _t; _zf = 49.3
_Ft = xL + (-25 + (_zs - zL) * sn) / cs; _Db = xL + (-25 - _t + (_zd - zL) * sn) / cs
for nm, pt, rr in (('BendRearBottom', (114, 0, _zf), '2*sp_t'), ('BendRearBottomIn', (114 + _t, 0, _zf + _t), 'sp_t'),
                   ('BendRearTop', (114, 0, _zs), '2*sp_t'), ('BendRearTopIn', (114 + _t, 0, _zd), 'sp_t'),
                   ('BendFront', (_Ft, 0, _zs), '2*sp_t'), ('BendFrontIn', (_Db, 0, _zd), 'sp_t')):
    fillet('SensorPlate', nm, pt, rr)
for k, sy in ((1, ''), (2, '-')):
    disc(f'FootHole{k}', 'XY', 'sp_zf - 1 mm', ['bf_px', f'{sy}bf_py'], '2.25 mm', 'sp_t + 2 mm', 'cut', ['SensorPlate'])
    disc(f'KeyHole{k}', 'XY', 'sp_zd - 1 mm', ['bf_px', f'{sy}bf_py'], '4.5 mm', 'sp_t + 2 mm', 'cut', ['SensorPlate'])
for k, sy in ((1, ''), (2, '-')):
    rect(f'RiserTrim{k}', 'XY', 'sp_zf - 1 mm', 'sp_xr - 1 mm', f'{sy}sp_wf', 'sp_xf + 1 mm', f'{sy}(sp_w + 1 mm)',
         'sp_zd - 2*sp_t - sp_zf + 1 mm', 'cut', ['SensorPlate'])
disc('LidarCable', 'XY', 'sp_zd - 1 mm', ['bf_xl', '0 mm'], '15 mm', 'sp_t + 2 mm', 'cut', ['SensorPlate'])

# ---------------------------------------------------------------- reserves (purchased parts)
# logic buck sink: Wakefield-Vette 910-40-2-12-2-B-0 pin fin, 40 x 40 x 12 (1.36 K/W at 600 LFM), face on the 1 mm pad
par('lg_z', '23.5 mm', 'logic board bottom')
par('lg_face', 'lg_z - 0.75 mm', 'sink face: compresses the 1.0 mm pad 25 %')
rect('LogicSinkX0', 'XY', 'lg_face - 12 mm', '-41 mm', '-49 mm', '-1 mm', '-9 mm', '12 mm', 'new', None, body_name='LogicSink')
cmd('sketch.create', plane='XZ', offset='bf_B - bf_t - 0.5 mm - 25 mm', name='Fan')
cmd('sketch.line', points=[['bf_fx - 30 mm', '-(bf_fz - 30 mm)'], ['bf_fx + 30 mm', '-(bf_fz - 30 mm)'],
                           ['bf_fx + 30 mm', '-(bf_fz + 30 mm)'], ['bf_fx - 30 mm', '-(bf_fz + 30 mm)']], closed=True)
cmd('sketch.finish')
cmd('solid.extrude', sketch='Fan', distance='25 mm', operation='new', body_name='FanReserve', name='FanBox')
cx, cz = 'hd_xL', 'hd_zL'
n = ('cos(bf_tilt)', 'sin(bf_tilt)')
u = ('sin(bf_tilt)', 'cos(bf_tilt)')
corner = lambda a, b: (f'({cx}) - {a}*cm_d*{n[0]} + {b}*cm_h*{u[0]}', f'({cz}) + {a}*cm_d*{n[1]} + {b}*cm_h*{u[1]}')
xz_poly('Camera', [corner(0, -1), corner(0, 1), corner(1, 1), corner(1, -1)])
cmd('solid.extrude', sketch='Camera', distance='cm_w', distance2='cm_w', operation='new', body_name='CameraReserve',
    name='CameraBox')
# right-angle USB-C plug on the module's -Y end: 12 mm out, 8 mm tall, 10 mm deep about the module mid-depth
pl = lambda a, b: (f'({cx}) - {a}*cm_d*{n[0]} + {b}*4 mm*{u[0]}', f'({cz}) + {a}*cm_d*{n[1]} + {b}*4 mm*{u[1]}')
cmd('sketch.create', plane=dict(origin=['0 mm', '-cm_w', '0 mm'], x_dir=[1, 0, 0], y_dir=[0, 0, 1]), name='UsbPlug')   # normal -Y
cmd('sketch.line', points=[[x_, z_] for x_, z_ in (pl(0.3, -1), pl(0.3, 1), pl(0.7, 1), pl(0.7, -1))], closed=True)
cmd('sketch.finish')
cmd('solid.extrude', sketch='UsbPlug', distance='12 mm', operation='join', targets=['CameraReserve'], name='UsbPlugX')

for b, col in (('Crown', '#e8e3d9'), ('Nose', '#e8e3d9'), ('Band', '#3b3f43'), ('NoseKeel', '#3b3f43'), ('Visor', '#0e1216'),
               ('SensorPlate', '#b9bec3'), ('FanReserve', '#2b3133'), ('CameraReserve', '#14201f'), ('LogicSink', '#202326')):
    cmd('appearance.assign', bodies=[b], color=col)
cmd('browser.visibility', visible=False, folder='sketches')
json.dump(dict(meta=dict(material='ASA', process='FDM'), commands=C), open('body_c.json', 'w'), indent=1)
json.dump([dict(name=n_, expression=e, note=t) for n_, e, t in P], open('body_c_params.json', 'w'), indent=1)
print(len(C), 'commands', len(P), 'parameters')
