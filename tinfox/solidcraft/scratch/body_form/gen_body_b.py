"""Tinfox exterior body v3 (concept B, keel): one flat warm-white crown from the camera face to the pack dock on a
graphite band at hip height; the camera is the front face; one 5052 sensor plate carries the lidar and the camera.

Every coordinate is an expression of the named parameters below. Motion-derived values were measured once from the
roll-swept leg envelope (sweptdist2.py, freelow.py, derive_cam.py) and are named here; the rest are packaging and look
parameters. The section is drawn relative to roll_y.

  python3 gen_body_b.py  -> body_b.json, body_b_params.json
Bodies: Crown (white), Band (graphite), Nose (white face skin), Visor (dark acrylic), SensorPlate (5052-H32),
reserves CameraReserve, FanReserve, LogicSink.
"""
import json, math
CAM = {r['zL']: r for r in json.load(open('derive_cam.json'))}
LENS = CAM[66.0]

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
par('bf_znf', '90 mm', 'nose floor over the front hips: >= cap rear round top (68.7) + the R15 concave tangent length (20.6 x cos tilt); also R70 fold lane top 68.6 + 2 moving + 1 air + wall (75), hip modules (free half width 66 at Z 80); the cap below it is the camera housing')
par('bf_zc', '112 mm', 'crown, one level from the face to the pack dock: pdn2 board top 108.2 + 1.4 + wall; = sensor plate top + 0.5 + wall')
par('bf_t', '2.4 mm', 'printed wall')
par('sp_t', '6.35 mm', 'sensor plate: 5052-H32 0.250 in; the 3 g extrinsic check with the deck narrowed to +-39 by the R28 crown shoulder sets it (plate_calc.py)')
par('bf_zs', 'bf_zc - bf_t - 0.5 mm', 'lidar seat = sensor plate top (109.1)')
par('bf_B', '100 mm', 'torso half width: packs 97.4 + 2.6')
par('bf_zb', '-64.2 mm + 2 mm', 'belly flat: 2 mm over the -64.2 depth limit')
par('bf_bw', '40 mm', 'belly flat half width: carries the two wear strips')
par('bf_rbel', '(cos(bf_kap)*(bf_zb + bf_rb/cos(bf_kap) + roll_y*tan(bf_kap)) - sin(bf_kap)*bf_bw)/(1 - cos(bf_kap))', 'belly round tangent to the flat and the keel')
par('bf_xp', '-26 mm', 'crown rear face = pack dock: pack front -28.05 + 2')
par('bf_zd', '47.2 mm', 'band top = parting line: pack-bridge top, just above the hip drums (r 43.5)')
par('bf_xb', '-61 mm', 'pack-bridge front face: the crown deck slab spans from here to the crown rear face')
par('hd_xL', '%.1f mm' % LENS['lens_x'], '[derive_cam.py] lens X: smallest over lens height (min at Z 66) of legs (reserve keeps guard + wall over the motion set at roll -45..+60), sphinx and tuck, R70 lane, view')
par('hd_zL', '66 mm', '[derive_cam.py] lens Z that minimises the lens X (sphinx binds above, legs below)')
par('bf_tilt', '%.1f deg' % LENS['tilt'], 'camera pitch: lower 29 deg FOV edge meets the ground 340 mm ahead from lens height 66 + 297.4')
par('hd_w', 'bf_t + 1 mm', 'wall + 1 mm air round the camera reserve')
par('hd_f', 'sp_t + 0.5 mm + bf_t', 'face skin ahead of the lens plane: camera flange + air + wall')
par('bf_r1', '2*5 mm', 'R1 primary round: 2 x the limb r1 (5)')
par('bf_r2', '2*3.2 mm', 'R2 feature blend: 2 x the limb r2 (3.2)')
par('bf_rc', '1.5*bf_r1', 'concave blend = 1.5 R1')
par('bf_r3', '0.8 mm', 'R3 edge break')
par('hd_rg', '4 mm', 'gap behind the camera reserve: the inner R1 - wall round must clear its square rear-bottom corner (needs >= 3.9)')
par('hd_zk', '92 mm', 'cap knee: the cavity stays vertical (|Y| 61) up to the R2 knee centre (Z 90), above the camera reserve top-rear edge (Z 89.5)')
par('hd_phi', '38 deg', 'cap upper facet lean: the sphinx foot (roll 40, hip -90, knee -154) at Z 101 needs the wall <= 58 (>= 32 deg); 38 adds 1 mm')
par('hd_lo', '15 mm + 0.5 mm + bf_t - bf_r1', 'chin and lower face round centres below the camera axis: reserve half height + gap + wall - R1')
par('bf_cw', '60 mm', 'camera reserve half width: body 100 + USB end 20')
par('hd_xt', 'hd_xL - 30 mm*cos(bf_tilt) - hd_w - 20 mm', 'face cap starts: the nose turns from the leaned facet sides to vertical sides (camera half width + wall) 20 mm behind the camera reserve')
par('bf_xl', '170 mm', 'lidar centre: base rear (X 125) on the deck flat behind the riser bend (126.7 - 1.7 overhang); collar root front (X 223) ahead of the cap facet loft')
par('bf_fx', '6 mm', 'fan centre X: straddles the pdn2 plate')
par('bf_fz', '21 mm', 'fan centre Z: logic layer Z 2.6..40 (fins 7.25..22.75), the 76 % branch of the parallel duct')
par('bf_zf', '49.25 mm', 'end-frame top flange')
par('bf_zh', '52 mm', 'crown front tab top: end-frame top 49.25 + 2.75')
par('bf_hw', '40 mm', 'harness slot half width in the crown bulkhead')
par('bf_hz', '20 mm', 'harness slot height')
par('bf_px', '138.7 mm', 'plate foot screws X: middle of the end-frame top flange (X 132.4-145)')
par('bf_py', '40 mm', 'plate foot screws |Y|: inside the plate half width; the harness passes outboard of the riser (|Y| 56-80)')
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
    fl = 'bf_zd - 25 mm'                     # section floor: its R1 bottom rounds stay below the chin (the side profile cut sets it)
    st = [('bf_xm', YF('bf_xm'), 'bf_beta'), ('bf_xk', 'bf_yn', 'bf_beta'), ('hd_xt', 'bf_cw + hd_w', '0 deg'),
          ('hd_xL + 60 mm', 'bf_cw + hd_w', '0 deg')]
    for k, (x, y, b_) in enumerate(st):
        section(f'{p}N{k}', x, y, b_, off, floor=fl, knee=k >= 2)
    for k in range(len(st) - 1):
        cmd('solid.loft', sections=[{'sketch': f'{p}N{k}'}, {'sketch': f'{p}N{k+1}'}], operation='join',
            targets=[body], name=f'{p}NoseLoft{k}')
    head_cut(p, e, body)


def head_cut(p, e, body):
    """Side master profile of the nose: nose floor -> chin line under the camera reserve (offset R1) -> lower face
    round R1 -> flat face square to the camera axis (hd_f ahead of the lens) -> upper face round R1 tangent to the flat
    crown. e = 0 outer skin, bf_t the cavity (concentric rounds)."""
    c, s_ = 'cos(bf_tilt)', 'sin(bf_tilt)'
    r = f'(bf_r1 - {e})'
    Lx, Lz = 'hd_xL', 'hd_zL'
    a = f'(hd_f - {e})'
    C0 = (f'({Lx} + (hd_f - bf_r1)*{c} - hd_lo*{s_})', f'({Lz} - (hd_f - bf_r1)*{s_} - hd_lo*{c})')
    C1z = '(bf_zc - bf_r1)'
    C1 = (f'({Lx} + (hd_f - bf_r1 + ({C1z} - {Lz})*{s_})/{c})', C1z)
    FB = (f'({C0[0]} + {r}*{c})', f'({C0[1]} - {r}*{s_})')
    FT = (f'({C1[0]} + {r}*{c})', f'({C1[1]} - {r}*{s_})')
    K = (C1[0], f'(bf_zc - {e})')
    J = (f'({C0[0]} - {r}*{s_})', f'({C0[1]} - {r}*{c})')
    # cap rear: a face parallel to the window face, one camera depth + wall behind the lens plane, rounded R1 into
    # the chin; it meets the nose floor in a concave blend (filleted after the cut)
    C2 = (f'({Lx} + (bf_r1 - 30 mm - hd_w - hd_rg)*{c} - hd_lo*{s_})', f'({Lz} - (bf_r1 - 30 mm - hd_w - hd_rg)*{s_} - hd_lo*{c})')
    J2 = (f'({C2[0]} - {r}*{s_})', f'({C2[1]} - {r}*{c})')
    R2 = (f'({C2[0]} - {r}*{c})', f'({C2[1]} + {r}*{s_})')
    lam = f'((bf_znf + {e} - {R2[1]})/{c})'
    Q1 = (f'({R2[0]} + {lam}*{s_})', f'(bf_znf + {e})')
    far = 'hd_xL + 120 mm'
    yz = lambda P_: [P_[0], f'-({P_[1]})']
    cmd('sketch.create', plane='XZ', name=f'{p}Profile')
    dq = f'((bf_rc + {e})*tan((90 deg + bf_tilt)/2))'
    Fq = (f'({Q1[0]} - {dq})', Q1[1])
    Rq = (f'({Q1[0]} - {dq}*{s_})', f'({Q1[1]} - {dq}*{c})')
    Cq = (f'({Q1[0]} - {dq})', f'({Q1[1]} - bf_rc - {e})')
    cmd('sketch.line', points=[yz((f'bf_xm + {e}', f'bf_znf + {e}')), yz(Fq)])
    cmd('sketch.arc.center_point', center=yz(Cq), start='l1.end', end=yz(Rq))
    cmd('sketch.line', points=['a1.end', yz(R2)])
    cmd('sketch.arc.center_point', center=yz(C2), start='l2.end', end=yz(J2), clockwise=True)
    cmd('sketch.line', points=['a2.end', yz(J)])
    cmd('sketch.arc.center_point', center=yz(C0), start='l3.end', end=yz(FB), clockwise=True)
    cmd('sketch.line', points=['a3.end', yz(FT)])
    cmd('sketch.arc.center_point', center=yz(C1), start='l4.end', end=yz(K), clockwise=True)
    cmd('sketch.line', points=['a4.end', yz((K[0], 'bf_zc + 40 mm')), yz((far, 'bf_zc + 40 mm')),
                               yz((far, 'bf_znf - 120 mm')), yz((f'bf_xm + {e}', 'bf_znf - 120 mm')), 'l1.start'])
    cmd('sketch.finish')
    cmd('solid.extrude', sketch=f'{p}Profile', distance='2*bf_B + 80 mm', direction='symmetric', operation='cut',
        targets=[body], name=f'{p}SideProfile')


# ---------------------------------------------------------------- numbers for pick points (same values)
T_ = math.radians(LENS['tilt']); sn, cs = math.sin(T_), math.cos(T_)
R1, RC, TW = 10., 15., 2.4
HF = 4.83 + .5 + TW
xL, zL = LENS['lens_x'], 66.
LO = 15 + .5 + TW - R1
C0 = (xL + (HF - R1) * cs - LO * sn, zL - (HF - R1) * sn - LO * cs)
YV = 63.4                                 # vertical nose side (= bf_cw + hd_w)
def chin_x(e):     # X where the cap rear face meets the nose floor
    C2 = (xL + (R1 - 30 - 3.4 - 4) * cs - LO * sn, zL - (R1 - 30 - 3.4 - 4) * sn - LO * cs)
    R2 = (C2[0] - (R1 - e) * cs, C2[1] + (R1 - e) * sn)
    return R2[0] + (90 + e - R2[1]) / cs * sn
def fillet(body, name, pt, r, **kw):
    cmd('solid.fillet', body=body, edges=[[round(v, 3) for v in pt]], radius=r, name=name, **kw)
def fillets(body, e):
    i = 'Inner' if e else ''
    fillet(body, 'CrownRear' + i, (-26 + e, 0, 112 - e), f'bf_r1 - {e} mm')
    return   # face side edges left sharp (deviation): every radius 1.2-6.4 fails on the side-silhouette tangent chain at the cap knee
    cmd('solid.fillet', body=body, edges=[[round(xL + (HF - e) * cs, 3), round(sy * (YV - e), 3), round(zL - (HF - e) * sn, 3)]
                                         for sy in (1, -1)], radius='2 mm', name='FaceEdge' + i)   # kernel limit: a narrow face where the R28 shoulder meets the R1 face round (3.2 fails)
# ---------------------------------------------------------------- outer skin
envelope('', '0 mm', 'Body')
xz_poly('DeckCut', [('-bf_xm - 10 mm', 'bf_zd'), ('bf_xp', 'bf_zd'), ('bf_xp', 'bf_zc + 10 mm'),
                    ('-bf_xm - 10 mm', 'bf_zc + 10 mm')])
cmd('solid.extrude', sketch='DeckCut', distance='2*bf_B + 80 mm', direction='symmetric', operation='cut',
    targets=['Body'], name='PackDeck')
fillets('Body', 0)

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
cmd('solid.combine', target='Body', tools=['Cavity'], operation='cut', name='Hollow')

# lidar collar: a low 45 deg cone round the lidar's stationary base, from the crown to the base top
par('bf_lr', '45.5 mm + bf_t', 'collar outer radius at its top: lidar base R45 + 0.5 gap + wall')
par('hd_ch', '8 mm', "lidar stationary base height; the collar top meets the base top (seat + 8)")
par('bf_lc', '45 deg', 'collar flank')
cmd('sketch.create', plane='XY', offset='bf_zc - 1 mm', name='CollarRoot')
cmd('sketch.circle.center', center=['bf_xl', '0 mm'], radius='bf_lr + (bf_zs + hd_ch - bf_zc + 1 mm)/tan(bf_lc)')
cmd('sketch.finish')
cmd('sketch.create', plane='XY', offset='bf_zs + hd_ch', name='CollarTop')
cmd('sketch.circle.center', center=['bf_xl', '0 mm'], radius='bf_lr')
cmd('sketch.finish')
cmd('solid.loft', sections=[{'sketch': 'CollarRoot'}, {'sketch': 'CollarTop'}], operation='join', targets=['Body'], name='Collar')
_xl = 170.; _lr = 45.5 + 2.4; _zt = 112 - 2.9 + 8
# CollarRootBlend omitted (deviation): R0.8-R6.4 all refused on the faceted-cap build; root left as a sharp 135 deg concave
fillet('Body', 'CollarTopRound', (_xl - _lr * .866, _lr * .5, _zt), 'bf_r2')
cmd('sketch.create', plane='XY', offset='bf_zs', name='CollarBore')
cmd('sketch.circle.center', center=['bf_xl', '0 mm'], radius='45.5 mm')
cmd('sketch.finish')
cmd('solid.extrude', sketch='CollarBore', distance='hd_ch + 5 mm', operation='cut', targets=['Body'], name='CollarBoreCut')

# ---------------------------------------------------------------- visor: one dark band across the face
uy = [round(sn, 6), 0, round(cs, 6)]
par('vz_w', '52 mm', 'visor half width: lens window 92 (stereo baseline 50 + lens fields) + 2 x 6 land')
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
cmd('sketch.rectangle.rounded', p0=['-46 mm', '-10 mm'], p1=['46 mm', '10 mm'], radius='bf_r2')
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

# crown front: two tabs on the end-frame top flange, clamped under the sensor-plate foot by its two M4 screws
for k, sy in ((1, ''), (2, '-')):
    rect(f'CrownTab{k}', 'XY', 'bf_zf', 'bf_xm - bf_t', f'{sy}bf_py - 8 mm', 'bf_px + 8 mm', f'{sy}bf_py + 8 mm',
         'bf_zh - bf_zf + 0.05 mm', 'join', ['Crown'])
    disc(f'TabBore{k}', 'XY', 'bf_zf - 1 mm', ['bf_px', f'{sy}bf_py'], '2.25 mm', '6 mm', 'cut', ['Crown'])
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

# ---------------------------------------------------------------- sensor plate: 5052-H32, laser cut, three 90/90/108 deg bends
# foot on the crown tabs over the end-frame flange (2 x ISO 4762 M4 x 16), riser behind the lidar, deck under the
# crown (lidar seat), flange square to the camera axis (camera bolts to its rear face). One stiff reference for both.
par('sp_w', '56 mm', 'plate half width: lidar base R45, camera body 100; inside the face cap walls (61)')
par('sp_xr', 'bf_xm + 14 mm', 'riser rear face X: over the end-frame body, ahead of the crown bulkhead')
par('sp_xf', 'bf_px + 11.3 mm', 'foot front edge')
par('sp_zf', 'bf_zh + 0.05 mm', 'foot underside on the crown tabs')
par('sp_zd', 'bf_zs - sp_t', 'deck underside')
par('sp_lo', '9 mm', 'flange below the lens axis: inside the lower face round (cavity at -10.6 there); the window leaves an open notch')
c_, s__ = 'cos(bf_tilt)', 'sin(bf_tilt)'
Db = (f'(hd_xL + (sp_zd - hd_zL)*tan(bf_tilt))', 'sp_zd')
Bb = (f'(hd_xL - sp_lo*{s__})', f'(hd_zL - sp_lo*{c_})')
Fb = (f'({Bb[0]} + sp_t*{c_})', f'({Bb[1]} - sp_t*{s__})')
sF = f'((bf_zs - hd_zL + sp_t*{s__})/{c_})'
Ft = (f'(hd_xL + sp_t*{c_} + {sF}*{s__})', 'bf_zs')
xz_poly('PlateProfile', [('sp_xf', 'sp_zf'), ('sp_xr', 'sp_zf'), ('sp_xr', 'bf_zs'), Ft, Fb, Bb, Db,
                         ('sp_xr + sp_t', 'sp_zd'), ('sp_xr + sp_t', 'sp_zf + sp_t'), ('sp_xf', 'sp_zf + sp_t')])
cmd('solid.extrude', sketch='PlateProfile', distance='2*sp_w', direction='symmetric', operation='new',
    body_name='SensorPlate', name='PlateX')
# bend radii: inside 1 t, outside 2 t (pick points evaluated once from the same values)
_t = 6.35; _Db = xL + (109.1 - _t - zL) * math.tan(T_); _Ft = xL + _t * cs + ((109.1 - zL + _t * sn) / cs) * sn
for nm, pt, rr in (('BendRearBottom', (114, 0, 52.05), '2*sp_t'), ('BendRearBottomIn', (114 + _t, 0, 52.05 + _t), 'sp_t'),
                   ('BendRearTop', (114, 0, 109.1), '2*sp_t'), ('BendRearTopIn', (114 + _t, 0, 109.1 - _t), 'sp_t'),
                   ('BendFront', (_Ft, 0, 109.1), '2*sp_t'), ('BendFrontIn', (_Db, 0, 109.1 - _t), 'sp_t')):
    fillet('SensorPlate', nm, pt, rr)
for k, sy in ((1, ''), (2, '-')):
    disc(f'FootHole{k}', 'XY', 'sp_zf - 1 mm', ['bf_px', f'{sy}bf_py'], '2.25 mm', 'sp_t + 2 mm', 'cut', ['SensorPlate'])
    disc(f'KeyHole{k}', 'XY', 'sp_zd - 1 mm', ['bf_px', f'{sy}bf_py'], '4.5 mm', 'sp_t + 2 mm', 'cut', ['SensorPlate'])
# deck and its front bend inside the R28 crown shoulder (cavity |Y| 40.4 at the plate top); foot and riser stay +-sp_w
par('sp_wd', '39 mm', 'deck half width: inside the crown shoulder cavity at Z bf_zs (40.4) less 1.4 air')
for k, sy in ((1, ''), (2, '-')):
    rect(f'DeckTrim{k}', 'XY', 'sp_zd - 8 mm', 'sp_xr - 1 mm', f'{sy}sp_wd', 'hd_xL + 40 mm', f'{sy}(sp_w + 5 mm)', 'sp_t + 9 mm', 'cut', ['SensorPlate'])
disc('LidarCable', 'XY', 'sp_zd - 1 mm', ['bf_xl', '0 mm'], '15 mm', 'sp_t + 2 mm', 'cut', ['SensorPlate'])
cmd('sketch.create', plane=dict(origin=['hd_xL', '0 mm', 'hd_zL'], x_dir=[0, 1, 0], y_dir=uy), name='PlateWindow')
cmd('sketch.rectangle.rounded', p0=['-46 mm', '-10 mm'], p1=['46 mm', '10 mm'], radius='bf_r2')
cmd('sketch.finish')
cmd('solid.extrude', sketch='PlateWindow', distance='sp_t + 1 mm', operation='cut', targets=['SensorPlate'], name='PlateWindowCut')
# nose floor slot for the riser (the nose skin drops over the plate)
rect('RiserSlot', 'XY', 'bf_znf - 1 mm', 'sp_xr - 0.5 mm', '-(sp_w + 0.5 mm)', 'sp_xr + sp_t + 0.5 mm', 'sp_w + 0.5 mm',
     'bf_t + 2 mm', 'cut', ['Nose'])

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
corner = lambda a, b: (f'({cx}) - {a}*30 mm*{n[0]} + {b}*15 mm*{u[0]}', f'({cz}) + {a}*30 mm*{n[1]} + {b}*15 mm*{u[1]}')
xz_poly('Camera', [corner(0, -1), corner(0, 1), corner(1, 1), corner(1, -1)])
cmd('solid.extrude', sketch='Camera', distance='bf_cw', distance2='bf_cw', operation='new', body_name='CameraReserve',
    name='CameraBox')

for b, col in (('Crown', '#e8e3d9'), ('Nose', '#e8e3d9'), ('Band', '#3b3f43'), ('Visor', '#0e1216'),
               ('SensorPlate', '#b9bec3'), ('FanReserve', '#2b3133'), ('CameraReserve', '#14201f'), ('LogicSink', '#202326')):
    cmd('appearance.assign', bodies=[b], color=col)
cmd('browser.visibility', visible=False, folder='sketches')
json.dump(dict(meta=dict(material='ASA', process='FDM'), commands=C), open('body_b.json', 'w'), indent=1)
json.dump([dict(name=n_, expression=e, note=t) for n_, e, t in P], open('body_b_params.json', 'w'), indent=1)
print(len(C), 'commands', len(P), 'parameters')
