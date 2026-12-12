"""Tinfox exterior body: Hood, Pan and Nose from one section language.

Every coordinate is an expression of the named parameters below. Motion-derived values
(barrel, keel, shoulder facet, nose plane, crown, nose floor) were measured once from the
roll-swept leg envelope (sweptdist.py, extract.py, keel check in notes.md) and are named
here; the rest are packaging and look parameters. The section is drawn relative to roll_y.

  python3 gen_body.py  -> body_form.json, body_params.json
"""
import json, sys, math, os
DV = json.load(open('derive_head.json'))
DH = DV['A']

P, C = [], []


def par(name, expr, note):
    P.append((name, expr, note))
    C.append(dict(command='parameters.add', params=dict(name=name, expression=expr)))


def cmd(command, **params):
    C.append(dict(command=command, params=params))


# ---------------------------------------------------------------- parameters
par('roll_y', '78 mm', 'roll axis |Y| (owner decision); legs roll +-62 deg about X at Z 0')
par('bf_rb', '36.5 mm', 'barrel about each roll axis: leg r_min 43.0 (X 60-140) less 6.5 (r_min does not depend on the roll range)')
par('bf_kap', '42 deg', 'keel slope, tangent to the barrel: the steepest line that stays inside the free boundary left by the -45 deg inward stop (freelow.py: 42.6; the boundary runs at ~45 deg, Y 66 at Z -62.2 to 106 at Z -25)')
par('bf_beta', '28 deg', 'side lean from vertical at chest and nose: +62 deg limit face of the tucked thigh')
par('bf_gam', '20 deg', 'chest facet yaw in plan: the tucked thigh tapers 20 deg toward the knee')
par('bf_yc', 'roll_y - 11 mm', 'chest facet Y at X 145, Z 60 (guarded envelope)')
par('bf_yn', 'roll_y - 24 mm', 'nose side plane Y at Z 60 between the hips (X 182-300)')
par('bf_xm', '100 mm', 'skin ends: roll-motor can rear face (can r 39 at X 100-143, legs pass at r 43)')
par('bf_xs', 'bf_xm + 1 mm', 'hood / nose split: just ahead of the bulkhead, on the flat 112 crown')
par('bf_xa', '27 mm', 'shoulder start: ruled loft to the facet stays inside the 20 deg envelope taper')
par('bf_xk', '145 mm + (bf_yc - bf_yn)/tan(bf_gam)', 'facet meets the nose plane')
par('bf_znf', '81 mm', 'nose floor over the frames: roll-fold reserve top 73.7 + 7')
par('bf_zc', '112 mm', 'crown (RectBay lid); swept leg top 109 at X 200-220 incl. guard')
par('bf_zs', '121.29 mm', 'lidar seat')
par('bf_B', '100 mm', 'torso half width: packs 97.4 + 2.6')
par('bf_zb', '-64.2 mm + 2 mm', 'belly flat: 2 mm over the -64.2 depth limit; wear strips stand 1 mm below it, and the rest-pose legs (lowest -60) stay above')
par('bf_bw', '40 mm', 'belly flat half width: carries the two wear strips (|Y| 29-37)')
par('bf_rbel', '(cos(bf_kap)*(bf_zb + bf_rb/cos(bf_kap) + roll_y*tan(bf_kap)) - sin(bf_kap)*bf_bw)/(1 - cos(bf_kap))', 'belly round: tangent to the flat at bf_bw and to the keel (62.3)')
par('bf_xp', '-26 mm', 'crown rear face: pack front -28.05 + 2')
par('bf_zd', '47.2 mm', 'rear deck: pack-bridge top')
par('bf_xb', '-61 mm', 'pack-bridge front face: the deck slab spans from here to the crown rear face')
par('bf_tilt', '19 deg', 'camera pitch: lower 29 deg FOV edge meets ground 0.34 m ahead (ground Z -297.4)')
par('bf_t', '2.4 mm', 'printed wall')
par('hd_w', 'bf_t + 1 mm', 'wall + 1 mm air round the camera reserve')
par('bf_r1', 'hd_w + 30 mm*sin(bf_tilt)/(1 + sin(bf_tilt))', 'R1 primary round = the face rounds: the arc tangent to the head top that keeps one wall + 1 mm round the reserve top edge (10.8). Open: its concave 1.5 R1 leaves 5.00 (guard 5.25) at the hood end waist X 100, |Y| 80, Z 47; R1 10 clears it but the kernel then fails the face edge round')
par('bf_rc', '1.5*bf_r1', 'concave blend = 1.5 R1')
par('hd_xL', '%.2f mm' % DH['lens_x'], '[derived] lens X: max of legs %.1f (reserve keeps guard + wall over the roll window), view %.1f (standing legs out of the depth field), fold %.1f (reserve underside over the fold-lane floor)' % (DH['lens_legs'], DV['view'], DV['fold']))
par('hd_zL', 'bf_zs - hd_w - 15 mm*cos(bf_tilt) - 30 mm*sin(bf_tilt)', 'lens Z: reserve top-rear edge one wall + 1 mm under the head top (= lidar seat)')
par('hd_c1x', 'hd_xL + (hd_w - bf_r1)*cos(bf_tilt) + 15 mm*sin(bf_tilt)', 'upper face round centre X; the round meets the head top here')
par('bf_xl', '(bf_xs + hd_c1x)/2', 'lidar centre: middle of the head-top flat (split to the upper face round)')
par('bf_lb', '39 mm', 'lidar cable bore radius (inside the 45 mm puck)')
par('bf_cw', '60 mm', 'camera reserve half width: body 100 + USB end 20, centred (body Y -40..60)')
par('bf_fx', '6 mm', 'fan centre X: straddles the pdn2 plate (X 3-8)')
par('bf_fz', '61 mm', 'fan centre Z: pdn2 plate and logic top within the 60 mm stream')
par('bf_zh', '52 mm', 'front bulkhead lower edge: end-frame top 49.25 + 2.75')
par('bf_hw', '40 mm', 'harness slot half width in the bulkhead (fold corridor 160 wide, slot inside it)')
par('bf_hz', '20 mm', 'harness slot height above the bulkhead edge (corridor 31.7 tall to the nose floor)')
par('bf_zf', '49.25 mm', 'end-frame top flange')
par('bf_px', '138.7 mm', 'nose posts X: middle of the end-frame top flange (X 132.4-145, Z 49.2; probed)')
par('bf_py', '54 mm', 'nose posts |Y|: on the flange, outboard of the lidar puck and the harness slot')
par('bf_fx2', '118 mm', 'pan screws X: end-frame bottom tab, inner face 112 + 6')
par('bf_fz2', '-46 mm', 'end-frame bottom tab underside')
par('bf_hx', '-80 mm', 'hood rear screws X: pack-bridge side wall')
par('bf_hz2', '38 mm', 'hood rear screws Z: flat side land and bridge side wall overlap (Z 31-47)')
par('bf_yb2', '80 mm', 'pack-bridge side wall |Y|')
par('bf_r2', '4.5 mm', 'R2 feature blend, 0.42 R1 (largest that turns the A nose floor edge at the facet seam: 4.9)')
par('bf_r3', '0.8 mm', 'R3 edge break')

YF = lambda x: f'(bf_yc + tan(bf_gam)*(145 mm - ({x})))'      # chest facet Y at Z 60


def section(name, x0, y0, beta, off='0 mm', floor=None, crown='bf_zc'):
    """Closed section on the YZ plane at X = x0. Side line through (y0, 60) leaning `beta`.
    floor=None: torso (belly, keel, barrel, concave blend); else a flat floor at Z `floor`."""
    o = f'({off})'
    sb, cb, tb = f'sin({beta})', f'cos({beta})', f'tan({beta})'
    r1, zc = f'(bf_r1 - {o})', f'({crown} - {o})'
    Y0 = f'({y0} - {o}/{cb})'
    side = lambda z: f'({Y0} + (({z}) - 60 mm)*{tb})'
    c1z = f'({zc} - {r1})'
    c1y = f'({side(c1z)} - {r1}/{cb})'
    cmd('sketch.create', plane='YZ', offset=x0, name=name)
    if floor is None:
        rb, rc, zb = f'(bf_rb - {o})', f'(bf_rc + {o})', f'(bf_zb + {o})'
        ty, tz = f'(roll_y + {rb}*sin(bf_kap))', f'(-{rb}*cos(bf_kap))'
        rr = f'(bf_rbel - {o})'                                          # belly round (centre fixed)
        rx, ry_ = f'(bf_bw + {rr}*sin(bf_kap))', f'({zb} + {rr}*(1 - cos(bf_kap)))'  # round / keel tangent
        R = f'({rb} + {rc})'
        u = f'({Y0} - roll_y + {rc}*{cb} - 60 mm*{tb})'
        bq, aq = f'({u}*{tb} - {rc}*{sb})', f'(1 + {tb}^2)'
        cq = f'({u}^2 + {rc}^2*{sb}^2 - {R}^2)'
        zs = f'((-{bq} + sqrt({bq}^2 - {aq}*{cq}))/{aq})'      # blend centre foot on the side line
        ccy, ccz = f'(roll_y + {u} + {zs}*{tb})', f'({zs} - {rc}*{sb})'
        bty, btz = f'(roll_y + {rb}*({ccy} - roll_y)/{R})', f'({rb}*{ccz}/{R})'
        sty, stz = f'({ccy} - {rc}*{cb})', f'({ccz} + {rc}*{sb})'
        cmd('sketch.line', points=[['-bf_bw', zb], ['bf_bw', zb]])                              # l1 belly flat
        cmd('sketch.arc.center_point', center=['bf_bw', f'({zb} + {rr})'], start='l1.end', end=[rx, ry_])  # a1 round
        cmd('sketch.line', points=['a1.end', [ty, tz]])                                         # l2 keel
        cmd('sketch.arc.center_point', center=['roll_y', '0 mm'], start='l2.end', end=[bty, btz])  # a2 barrel
        cmd('sketch.arc.center_point', center=[ccy, ccz], start='a2.end', end=[sty, stz], clockwise=True)  # a3
        cmd('sketch.line', points=['a3.end', [f'({c1y} + {r1}*{cb})', f'({c1z} - {r1}*{sb})']])  # l3 side
        cmd('sketch.arc.center_point', center=[c1y, c1z], start='l3.end', end=[c1y, zc])       # a4 R1
        cmd('sketch.line', points=['a4.end', [f'-{c1y}', zc]])                                  # l4 crown
        cmd('sketch.arc.center_point', center=[f'-{c1y}', c1z], start='l4.end',
            end=[f'-({c1y} + {r1}*{cb})', f'({c1z} - {r1}*{sb})'])                             # a5
        cmd('sketch.line', points=['a5.end', [f'-{sty}', stz]])                                 # l5
        cmd('sketch.arc.center_point', center=[f'-{ccy}', ccz], start='l5.end', end=[f'-{bty}', btz],
            clockwise=True)                                                                     # a6
        cmd('sketch.arc.center_point', center=['-roll_y', '0 mm'], start='a6.end', end=[f'-{ty}', tz])  # a7
        cmd('sketch.line', points=['a7.end', [f'-{rx}', ry_]])                                  # l6 keel
        cmd('sketch.arc.center_point', center=['-bf_bw', f'({zb} + {rr})'], start='l6.end', end='l1.start')  # a8 round
    else:
        zf = f'({floor} + {o})'
        c0z = f'({zf} + {r1})'
        c0y = f'({side(c0z)} - {r1}/{cb})'
        cmd('sketch.line', points=[[f'-{c0y}', zf], [c0y, zf]])                                # l1 floor
        cmd('sketch.arc.center_point', center=[c0y, c0z], start='l1.end',
            end=[f'({c0y} + {r1}*{cb})', f'({c0z} - {r1}*{sb})'])                             # a1
        cmd('sketch.line', points=['a1.end', [f'({c1y} + {r1}*{cb})', f'({c1z} - {r1}*{sb})']])  # l2 side
        cmd('sketch.arc.center_point', center=[c1y, c1z], start='l2.end', end=[c1y, zc])       # a2
        cmd('sketch.line', points=['a2.end', [f'-{c1y}', zc]])                                  # l3 crown
        cmd('sketch.arc.center_point', center=[f'-{c1y}', c1z], start='l3.end',
            end=[f'-({c1y} + {r1}*{cb})', f'({c1z} - {r1}*{sb})'])                             # a3
        cmd('sketch.line', points=['a3.end', [f'-({c0y} + {r1}*{cb})', f'({c0z} - {r1}*{sb})']])  # l4
        cmd('sketch.arc.center_point', center=[f'-{c0y}', c0z], start='l4.end', end='l1.start')  # a4
    cmd('sketch.finish')


def xz_poly(name, pts):
    """Closed polygon on XZ (sketch y = -Z); pts given as (X, Z) expressions."""
    cmd('sketch.create', plane='XZ', name=name)
    cmd('sketch.line', points=[[x, f'-({z})'] for x, z in pts], closed=True)
    cmd('sketch.finish')


def envelope(p, off, body):
    """Torso (prism + shoulder loft) and nose (taper loft + prism) as one new body.
    off = 0: outer skin; off = bf_t: the cavity, run past the open ends."""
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
    fl = 'bf_znf - 30 mm'                                    # section floor below the side profile (the cut sets it)
    # the nose top is the head top (lidar seat): it steps up from the hood crown at the split reveal; the leaned
    # facet sides and the nose plane hold the raised camera reserve, so no flare is needed
    st = [('bf_xm', YF('bf_xm'), 'bf_beta', 'bf_zc'), ('bf_xs', YF('bf_xs'), 'bf_beta', 'bf_zc'),
          ('bf_xs', YF('bf_xs'), 'bf_beta', 'bf_zs'), ('bf_xk', 'bf_yn', 'bf_beta', 'bf_zs'),
          ('hd_c1x + bf_r1 + 30 mm', 'bf_yn', 'bf_beta', 'bf_zs')]
    for k, (x, y, b_, cr) in enumerate(st):
        section(f'{p}N{k}', x, y, b_, off, floor=fl, crown=cr)
    for k in range(len(st) - 1):
        if st[k][0] == st[k + 1][0]: continue                 # the step at the split: no volume between
        cmd('solid.loft', sections=[{'sketch': f'{p}N{k}'}, {'sketch': f'{p}N{k+1}'}], operation='join',
            targets=[body], name=f'{p}NoseLoft{k}')
    head_cut(p, e, body)


def head_cut(p, e, body):
    """Side master profile of the nose and head, cut from the section prisms: nose floor (fold reserve + 7) -> concave
    -> chin line under the camera reserve (offset hd_w) -> lower face round R1 -> flat window face square to the camera
    axis -> upper face round R1 -> head top (lidar seat). e = 0 outer skin, bf_t the cavity."""
    c, s_ = 'cos(bf_tilt)', 'sin(bf_tilt)'
    r = f'(bf_r1 - {e})'
    Lx, Lz = 'hd_xL', 'hd_zL'
    a = f'(hd_w - {e})'                                                   # face line ahead of the lens plane
    FT = (f'({Lx} + {a}*{c} + 15 mm*{s_})', f'({Lz} - {a}*{s_} + 15 mm*{c})')
    FB = (f'({Lx} + {a}*{c} - 15 mm*{s_})', f'({Lz} - {a}*{s_} - 15 mm*{c})')
    C1 = (f'({Lx} + (hd_w - bf_r1)*{c} + 15 mm*{s_})', f'({Lz} - (hd_w - bf_r1)*{s_} + 15 mm*{c})')
    C0 = (f'({Lx} + (hd_w - bf_r1)*{c} - 15 mm*{s_})', f'({Lz} - (hd_w - bf_r1)*{s_} - 15 mm*{c})')
    K = (C1[0], f'({C1[1]} + {r})')
    J = (f'({C0[0]} - {r}*{s_})', f'({C0[1]} - {r}*{c})')
    lam = f'((bf_znf + {e} - {J[1]})/{s_})'
    Q1 = (f'({J[0]} - {lam}*{c})', f'(bf_znf + {e})')
    far = 'hd_c1x + 120 mm'
    yz = lambda P: [P[0], f'-({P[1]})']
    cmd('sketch.create', plane='XZ', name=f'{p}Profile')
    cmd('sketch.line', points=[yz((f'bf_xm + {e}', f'bf_znf + {e}')), yz(Q1), yz(J)])                        # l1 floor, l2 chin
    cmd('sketch.arc.center_point', center=yz(C0), start='l2.end', end=yz(FB), clockwise=True)                 # a1 lower round
    cmd('sketch.line', points=['a1.end', yz(FT)])                                                             # l3 window face
    cmd('sketch.arc.center_point', center=yz(C1), start='l3.end', end=yz(K), clockwise=True)                  # a2 upper round
    cmd('sketch.line', points=['a2.end', yz((K[0], 'bf_zs + 40 mm')), yz((far, 'bf_zs + 40 mm')),
                               yz((far, 'bf_znf - 80 mm')), yz((f'bf_xm + {e}', 'bf_znf - 80 mm')), 'l1.start'])
    cmd('sketch.finish')
    cmd('solid.extrude', sketch=f'{p}Profile', distance='2*bf_B + 80 mm', direction='symmetric', operation='cut',
        targets=[body], name=f'{p}SideProfile')


# ---------------------------------------------------------------- outer skin
envelope('', '0 mm', 'Body')
xz_poly('DeckCut', [('-bf_xm - 10 mm', 'bf_zd'), ('bf_xp', 'bf_zd'), ('bf_xp', 'bf_zc + 10 mm'),
                    ('-bf_xm - 10 mm', 'bf_zc + 10 mm')])
cmd('solid.extrude', sketch='DeckCut', distance='2*bf_B + 80 mm', direction='symmetric', operation='cut',
    targets=['Body'], name='PackDeck')
# secondary rounds (each pick takes its whole tangent chain). Pick points are evaluated once from the same values.
T_ = math.radians(19); sn, cs = math.sin(T_), math.cos(T_)
r1 = 3.4 + 30 * sn / (1 + sn); zL = 121.29 - 3.4 - 15 * cs - 30 * sn; xL = DH['lens_x']
C0 = (xL + (3.4 - r1) * cs - 15 * sn, zL - (3.4 - r1) * sn - 15 * cs)
def chin_x(e):
    Jx, Jz = C0[0] - (r1 - e) * sn, C0[1] - (r1 - e) * cs
    return Jx - (81 + e - Jz) / sn * cs
def fillet(body, name, pt, r, **kw):
    cmd('solid.fillet', body=body, edges=[[round(v, 3) for v in pt]], radius=r, name=name, **kw)
cs_b = math.cos(math.radians(28))
def side_y(z):   # head side |Y| at height z
    return 54. + math.tan(math.radians(28)) * (z - 60.)
def fillets(body, e):
    i = 'Inner' if e else ''
    fillet(body, 'CrownRear' + i, (-26 + e, 0, 112 - e), f'bf_r1 - {e} mm')                    # convex
    fillet(body, 'ChinFloor' + i, (chin_x(e), 0, 81 + e), f'bf_rc + {e} mm')                    # concave
    for sy in ((1, -1) ):                         # face, chin and floor edges
        fillet(body, f'FaceEdge{i}' + ('L' if sy > 0 else 'R'),
               (xL + (3.4 - e) * cs, sy * (side_y(zL - 3.4 * sn) - e / cs_b), zL - (3.4 - e) * sn), f'bf_r2 - {e} mm')   # R2: R1 cannot turn the corner where the face rounds meet the crown rounds

fillets('Body', 0)

# ---------------------------------------------------------------- cavity
envelope('In', 'bf_t', 'Cavity')
# keep the rear deck and the crown rear wall
xz_poly('DeckKeep', [('bf_xb', 'bf_zd - bf_t'), ('bf_xp + bf_t', 'bf_zd - bf_t'),
                     ('bf_xp + bf_t', 'bf_zc + 20 mm'), ('bf_xb', 'bf_zc + 20 mm')])
cmd('solid.extrude', sketch='DeckKeep', distance='2*bf_B + 80 mm', direction='symmetric', operation='cut',
    targets=['Cavity'], name='KeepDeck')
# front bulkhead closes the bay above the end frame; one harness slot into the fold corridor
xz_poly('Bulkhead', [('bf_xm - bf_t', 'bf_zh'), ('bf_xm', 'bf_zh'), ('bf_xm', 'bf_zc + 20 mm'), ('bf_xm - bf_t', 'bf_zc + 20 mm')])
cmd('solid.extrude', sketch='Bulkhead', distance='2*bf_B + 80 mm', direction='symmetric', operation='cut',
    targets=['Cavity'], name='KeepBulkhead')
cmd('sketch.create', plane='YZ', offset='bf_xm - bf_t - 1 mm', name='HarnessSlot')
cmd('sketch.line', points=[['-bf_hw', 'bf_zh + 3 mm'], ['bf_hw', 'bf_zh + 3 mm'], ['bf_hw', 'bf_zh + 3 mm + bf_hz'],
                           ['-bf_hw', 'bf_zh + 3 mm + bf_hz']], closed=True)
cmd('sketch.finish')
cmd('solid.extrude', sketch='HarnessSlot', distance='bf_t + 2 mm', operation='join', targets=['Cavity'],
    name='HarnessSlotCut')
# cavity rounds concentric with the skin rounds, so the wall stays bf_t
fillets('Cavity', 2.4)
cmd('solid.combine', target='Body', tools=['Cavity'], operation='cut', name='Hollow')
# lidar cable bore through the head top (the puck sits on the flat head top)
# lidar collar: grows out of the head top as a 45 deg cone that wraps the puck's stationary base (R45 x 8; the R38
# scan head rises clear), blended to the head top with the concave R and rounded on top with R2
par('bf_lr', '45.5 mm + bf_t', 'collar outer radius at its top: lidar base R45 + 0.5 gap + wall')
par('hd_ch', '8 mm', "collar height = the lidar's stationary base height; the R38 scan head stays uncovered")
par('bf_lc', '45 deg', 'collar flank; with the root blend the footprint is R62.6, inside the head-top flat (half length 65)')
cmd('sketch.create', plane='XY', offset='bf_zs - 1 mm', name='CollarRoot')
cmd('sketch.circle.center', center=['bf_xl', '0 mm'], radius='bf_lr + (hd_ch + 1 mm)/tan(bf_lc)')
cmd('sketch.finish')
cmd('sketch.create', plane='XY', offset='bf_zs + hd_ch', name='CollarTop')
cmd('sketch.circle.center', center=['bf_xl', '0 mm'], radius='bf_lr')
cmd('sketch.finish')
cmd('solid.loft', sections=[{'sketch': 'CollarRoot'}, {'sketch': 'CollarTop'}], operation='join', targets=['Body'], name='Collar')
_xl = (101. + xL + (3.4 - r1) * cs + 15 * sn) / 2; _lr = 45.5 + 2.4
fillet('Body', 'CollarRootBlend', (_xl + _lr + 8., 0, 121.29), 'bf_rc')
fillet('Body', 'CollarTopRound', (_xl - _lr * .866, _lr * .5, 121.29 + 8.), 'bf_r2')   # off the loft seam
cmd('sketch.create', plane='XY', offset='bf_zs', name='CollarBore')
cmd('sketch.circle.center', center=['bf_xl', '0 mm'], radius='45.5 mm')
cmd('sketch.finish')
cmd('solid.extrude', sketch='CollarBore', distance='hd_ch + 1 mm', operation='cut', targets=['Body'], name='CollarBoreCut')
cmd('sketch.create', plane='XY', offset='bf_zs - bf_t - 5 mm', name='LidarBore')
cmd('sketch.circle.center', center=['bf_xl', '0 mm'], radius='bf_lb')
cmd('sketch.finish')
cmd('solid.extrude', sketch='LidarBore', distance='bf_t + 10 mm', operation='cut',
    targets=['Body'], name='LidarBoreCut')

# ---------------------------------------------------------------- camera window and fan grilles
# window: a shallow land square to the camera axis across the flat face, and the opening through it
uy = [round(math.sin(math.radians(19)), 6), 0, round(math.cos(math.radians(19)), 6)]
for nm, d0, hw_, hh, depth in (('WindowLand', 'hd_w - 0.8 mm', '52 mm', '13 mm', '20 mm'),
                               ('CameraWindow', '0 mm', '46 mm', '10 mm', '20 mm')):
    cmd('sketch.create', plane=dict(origin=[f'hd_xL + ({d0})*cos(bf_tilt)', '0 mm', f'hd_zL - ({d0})*sin(bf_tilt)'],
                                    x_dir=[0, 1, 0], y_dir=uy), name=nm)
    cmd('sketch.rectangle.rounded', p0=[f'-{hw_}', f'-{hh}'], p1=[hw_, hh], radius='bf_r2')
    cmd('sketch.finish')
    cmd('solid.extrude', sketch=nm, distance=depth, operation='cut', targets=['Body'], name=nm + 'Cut')
# intake (left) and exhaust (right): one slot field through both flat side lands
cmd('sketch.create', plane='XZ', name='Grille')
x0, x1, h = 'bf_xp + 8.5 mm', 'bf_xa - 4.5 mm', '2.2 mm'
for k in range(7):
    z = f'(bf_fz + ({k} - 3)*8 mm)'
    cmd('sketch.line', points=[[x0, f'-{z} + {h}'], [x1, f'-{z} + {h}']])
    cmd('sketch.arc.center_point', center=[x1, f'-{z}'], start=f'l{2*k+1}.end', end=[x1, f'-{z} - {h}'], clockwise=True)
    cmd('sketch.line', points=[f'a{2*k+1}.end', [x0, f'-{z} - {h}']])
    cmd('sketch.arc.center_point', center=[x0, f'-{z}'], start=f'l{2*k+2}.end', end=f'l{2*k+1}.start', clockwise=True)
cmd('sketch.finish')
cmd('solid.extrude', sketch='Grille', distance='2*bf_B + 20 mm', direction='symmetric', operation='cut',
    targets=['Body'], name='GrilleCut')

# ---------------------------------------------------------------- split: Pan below the barrel equator, Nose ahead of the motor faces
cmd('construct.plane.offset', base='YZ', offset='bf_xs', name='NoseSplit')
cmd('solid.split_body', body='Body', plane='NoseSplit', name='SplitNose')
cmd('body.rename', body='Body', name='Nose')
cmd('body.rename', body='Body (1)', name='Hood')
cmd('solid.split_body', body='Hood', plane='XY', name='SplitPan')
cmd('body.rename', body='Hood (1)', name='Pan')

cmd('browser.visibility', visible=False, folder='sketches') if False else None
# ---------------------------------------------------------------- fastener lands (ISO 4762; counterbores on flat lands)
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
# nose + hood front: two ISO 4762 M4 x 40 down a hex-key bore in each nose post, through the hood tab, into M4 threads
# tapped 8 deep (2 d) in the 13.8 mm front-frame top flange (probed Z 49.25 to 35.4); the head seats 32 mm above it
par('bf_nl', '40 mm', 'nose screw length, ISO 4762 M4 (common stock)')
for k, sy in ((1, ''), (2, '-')):
    rect(f'HoodTab{k}', 'XY', 'bf_zf', 'bf_xm - bf_t', f'{sy}bf_py - 8 mm', 'bf_px + 8 mm', f'{sy}bf_py + 8 mm',
         'bf_zh - bf_zf + 0.05 mm', 'join', ['Hood'])   # bears on the flange
    disc(f'NosePost{k}', 'XY', 'bf_zh + 0.05 mm', ['bf_px', f'{sy}bf_py'], '6.5 mm', 'bf_zs - bf_zh - 1 mm', 'join', ['Nose'])
    disc(f'NoseBore{k}', 'XY', 'bf_zf - 1 mm', ['bf_px', f'{sy}bf_py'], '2.25 mm', 'bf_zs - bf_zf + 5 mm', 'cut', ['Nose', 'Hood'])
    disc(f'NoseCbore{k}', 'XY', 'bf_zf + bf_nl - 8 mm', ['bf_px', f'{sy}bf_py'], '4.25 mm', 'bf_zs - bf_zf - bf_nl + 8 mm + hd_ch', 'cut', ['Nose'])
    # hood rear: one M3 x 25 per side through the flat side land into a rivet nut in the pack-bridge side wall
    off = 'bf_yb2 + 0.5 mm' if k == 1 else '-(bf_B)'
    disc(f'HoodSleeve{k}', 'XZ', off, ['bf_hx', '-bf_hz2'], '5 mm', 'bf_B - bf_yb2 - 0.5 mm', 'join', ['Hood'])
    disc(f'HoodBore{k}', 'XZ', '-bf_B - 5 mm', ['bf_hx', '-bf_hz2'], '1.7 mm', '2*bf_B + 10 mm', 'cut', ['Hood'])
# hood rear counterbores (both sides): depth 3.3 from the side face
disc('HoodCbore', 'XZ', '-bf_B - 1 mm', ['bf_hx', '-bf_hz2'], '3.25 mm', '4.3 mm', 'cut', ['Hood'])
disc('HoodCbore2', 'XZ', 'bf_B - 3.3 mm', ['bf_hx', '-bf_hz2'], '3.25 mm', '4.3 mm', 'cut', ['Hood'])
# pan: four M3 x 25 up through tongues and sleeves into the end-frame bottom tabs
for e, sx in (('F', ''), ('R', '-')):
    x0, x1 = (f'bf_xm - 10 mm', 'bf_fx2 + 6 mm') if not sx else ('-bf_fx2 - 6 mm', '-bf_xm + 10 mm')
    rect(f'PanTongue{e}', 'XY', 'bf_zb', x0, '-22 mm', x1, '22 mm', 'bf_t', 'join', ['Pan'])
    for k, sy in ((1, ''), (2, '-')):
        c = [f'{sx}bf_fx2', f'{sy}12 mm']
        disc(f'PanSleeve{e}{k}', 'XY', 'bf_zb', c, '5 mm', 'bf_fz2 - bf_zb', 'join', ['Pan'])   # bears on the tab
        disc(f'PanBore{e}{k}', 'XY', 'bf_zb - 5 mm', c, '1.7 mm', '30 mm', 'cut', ['Pan'])
        disc(f'PanCbore{e}{k}', 'XY', 'bf_zb - 1 mm', c, '3.25 mm', '5 mm', 'cut', ['Pan'])   # head 1 mm above the contact plane

# pan ground contact (power-off belly rest): the belly arc bottom plus two skid ribs share the contact plane bf_zb;
# the pan screw heads sit in counterbores above it. Ribs are slots on XY with rounded ends.
par('bf_sy', '33 mm', 'wear strip |Y|: on the belly flat, outer edge 37 (the swept legs allow 66 at the contact plane)')
par('bf_sx', '88 mm', 'wear strip half length (inside the pan screw tongues)')
par('bf_sw', '4 mm', 'wear strip half width')
for k, sy in ((1, ''), (2, '-')):
    cmd('sketch.create', plane='XY', offset='bf_zb', name=f'Skid{k}')
    y0, y1 = f'{sy}bf_sy - bf_sw', f'{sy}bf_sy + bf_sw'
    cmd('sketch.line', points=[['-bf_sx', y0], ['bf_sx', y0]])
    cmd('sketch.arc.center_point', center=['bf_sx', f'{sy}bf_sy'], start='l1.end', end=['bf_sx', y1])
    cmd('sketch.line', points=['a1.end', ['-bf_sx', y1]])
    cmd('sketch.arc.center_point', center=['-bf_sx', f'{sy}bf_sy'], start='l2.end', end='l1.start')
    cmd('sketch.finish')
    cmd('solid.extrude', sketch=f'Skid{k}', distance='-1 mm', operation='join', targets=['Pan'], name=f'Skid{k}X')

# ---------------------------------------------------------------- reserves (purchased parts, not printed)
# logic buck sink (electronics/layout/logic/airflow.md, 2026-12-05): 6061 base 41.5 x 38.5 x 3 under the land, face at
# Z 22.75 on a 1 mm pad (25 % compression), ten fins down to Z 7.25; ears share the board screws (no extra fasteners)
par('lg_z', '23.5 mm', 'logic board bottom')
par('lg_face', 'lg_z - 0.75 mm', 'sink face: compresses the 1.0 mm pad 25 %')
par('lg_fin', '7.25 mm', 'fin tips')
rect('LogicSink', 'XY', 'lg_fin', '-41.5 mm', '-48.5 mm', '0 mm', '-10 mm', 'lg_face - lg_fin', 'new', None, body_name='LogicPlate')
rect('LogicPad', 'XY', 'lg_face', '-41.5 mm', '-48.5 mm', '0 mm', '-10 mm', 'lg_z - lg_face', 'join', ['LogicPlate'])
cmd('sketch.create', plane='XZ', offset='bf_B - bf_t - 0.5 mm - 25 mm', name='Fan')
cmd('sketch.line', points=[['bf_fx - 30 mm', '-(bf_fz - 30 mm)'], ['bf_fx + 30 mm', '-(bf_fz - 30 mm)'],
                           ['bf_fx + 30 mm', '-(bf_fz + 30 mm)'], ['bf_fx - 30 mm', '-(bf_fz + 30 mm)']], closed=True)
cmd('sketch.finish')
cmd('solid.extrude', sketch='Fan', distance='25 mm', operation='new', body_name='FanReserve', name='FanBox')
# camera 100 x 30 x 30 + 20 mm cable end on +Y, square to the tilted face, 1 mm behind the wall
cx = 'hd_xL'
cz = 'hd_zL'
n = ('cos(bf_tilt)', 'sin(bf_tilt)')        # forward normal (X, -Z)
u = ('sin(bf_tilt)', 'cos(bf_tilt)')        # face up (X, Z)
corner = lambda a, b: (f'({cx}) - {a}*30 mm*{n[0]} + {b}*15 mm*{u[0]}', f'({cz}) + {a}*30 mm*{n[1]} + {b}*15 mm*{u[1]}')
xz_poly('Camera', [corner(0, -1), corner(0, 1), corner(1, 1), corner(1, -1)])
cmd('solid.extrude', sketch='Camera', distance='bf_cw', distance2='bf_cw', operation='new', body_name='CameraReserve',
    name='CameraBox')

# functional colour: one skin colour; pan a shade darker (underside, handled), purchased reserves dark
for b, col in (('Hood', '#6b7779'), ('Nose', '#6b7779'), ('Pan', '#566163'), ('FanReserve', '#2b3133'),
               ('CameraReserve', '#14201f'), ('LogicPlate', '#b9c0c4')):
    cmd('appearance.assign', bodies=[b], color=col)

cmd('browser.visibility', visible=False, folder='sketches')
json.dump(dict(meta=dict(material='ASA', process='FDM'), commands=C), open('body_form.json', 'w'), indent=1)
json.dump([dict(name=n_, expression=e, note=t) for n_, e, t in P], open('body_params.json', 'w'), indent=1)
print(len(C), 'commands', len(P), 'parameters')
