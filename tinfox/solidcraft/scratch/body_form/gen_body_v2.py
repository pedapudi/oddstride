"""Tinfox exterior body: Hood, Pan and Nose from one section language.

Every coordinate is an expression of the named parameters below. Motion-derived values
(barrel, keel, shoulder facet, nose plane, crown, nose floor) were measured once from the
roll-swept leg envelope (sweptdist.py, extract.py, keel check in notes.md) and are named
here; the rest are packaging and look parameters. The section is drawn relative to roll_y.

  python3 gen_body.py  -> body_form.json, body_params.json
"""
import json

P, C = [], []


def par(name, expr, note):
    P.append((name, expr, note))
    C.append(dict(command='parameters.add', params=dict(name=name, expression=expr)))


def cmd(command, **params):
    C.append(dict(command=command, params=params))


# ---------------------------------------------------------------- parameters
par('roll_y', '78 mm', 'roll axis |Y| (owner decision); legs roll +-62 deg about X at Z 0')
par('bf_rb', '36.5 mm', 'barrel about each roll axis: leg r_min 43.0 (X 60-140) less 6.5, so the 25 deg keel tangent clears the tucked shin by 5.25')
par('bf_kap', '25 deg', 'keel slope, tangent to the barrel: -62 deg limit face of the tucked shin (X 35-85)')
par('bf_beta', '28 deg', 'side lean from vertical at chest and nose: +62 deg limit face of the tucked thigh')
par('bf_gam', '20 deg', 'chest facet yaw in plan: the tucked thigh tapers 20 deg toward the knee')
par('bf_yc', 'roll_y - 11 mm', 'chest facet Y at X 145, Z 60 (guarded envelope)')
par('bf_yn', 'roll_y - 24 mm', 'nose side plane Y at Z 60 between the hips (X 182-300)')
par('bf_xm', '100 mm', 'skin ends: roll-motor can rear face (can r 39 at X 100-143, legs pass at r 43)')
par('bf_xs', '112 mm', 'hood / nose split: front end-frame inner face')
par('bf_xa', '27 mm', 'shoulder start: ruled loft to the facet stays inside the 20 deg envelope taper')
par('bf_xk', '145 mm + (bf_yc - bf_yn)/tan(bf_gam)', 'facet meets the nose plane')
par('bf_znf', '81 mm', 'nose floor over the frames: roll-fold reserve top 73.7 + 7')
par('bf_xch', '219 mm', 'chin ramp start: carrier fold lane X 211.7 + 7')
par('bf_zch', '66 mm', 'chin floor ahead of the hips: camera reserve 30 x 30 tilted 19 deg + wall')
par('bf_zc', '112 mm', 'crown (RectBay lid); swept leg top 109 at X 200-220 incl. guard')
par('bf_zs', '121.29 mm', 'lidar seat')
par('bf_B', '100 mm', 'torso half width: packs 97.4 + 2.6')
par('bf_zb', '-64.2 mm + 2 mm', 'belly low point: 2 mm over the roll-fold low point -64.2; an R141.6 arc tangent to both keels (2.7 mm under the lower boards at |Y| 34.5)')
par('bf_xp', '-26 mm', 'crown rear face: pack front -28.05 + 2')
par('bf_zd', '47.2 mm', 'rear deck: pack-bridge top')
par('bf_xb', '-61 mm', 'pack-bridge front face: the deck slab spans from here to the crown rear face')
par('bf_xn', '270 mm', 'face at the crown edge: camera reserve 8.65 mm (guard + wall) from every leg over continuous roll needs 269.2 (nose_len.py); standing legs leave the depth field from 217')
par('bf_tilt', '19 deg', 'camera pitch: lower 29 deg FOV edge meets ground 0.34 m ahead (ground Z -297.4)')
par('bf_zcam', '84 mm', 'camera window centre on the face')
par('bf_cw', '60 mm', 'camera reserve half width: body 100 + USB end 20, centred (body Y -40..60)')
par('bf_cy', '10 mm', 'camera body centre Y (lens window centre)')
par('bf_xh0', '228 mm', 'head flare start: nose side plane binds the legs up to X 226')
par('bf_xh', '243 mm', 'head flare end: reserve lower edge needs the head side by X 243')
par('bf_bh', '22.6 deg', 'head side lean: through the reserve lower outer edge + wall (63.4, Z 71) and the nose crown shoulder (76.3, Z 102)')
par('bf_yh', '58.8 mm', 'head side Y at Z 60 (same line)')
par('bf_xl', '160 mm', 'lidar centre X (Y 0)')
par('bf_rl', '48 mm', 'lidar collar radius: puck 45 + 3')
par('bf_fx', '6 mm', 'fan centre X: straddles the pdn2 plate (X 3-8)')
par('bf_fz', '61 mm', 'fan centre Z: pdn2 plate and logic top within the 60 mm stream')
par('bf_zh', '52 mm', 'front bulkhead lower edge: end-frame top 49.25 + 2.75')
par('bf_hw', '40 mm', 'harness slot half width in the bulkhead (fold corridor 160 wide, slot inside it)')
par('bf_hz', '20 mm', 'harness slot height above the bulkhead edge (corridor 31.7 tall to the nose floor)')
par('bf_zf', '49.25 mm', 'end-frame top flange')
par('bf_px', '120 mm', 'nose posts X: front end-frame inner face 112 + 8')
par('bf_py', '50 mm', 'nose posts |Y|: inside the nose floor, outboard of the harness slot')
par('bf_fx2', '118 mm', 'pan screws X: end-frame bottom tab, inner face 112 + 6')
par('bf_fz2', '-46 mm', 'end-frame bottom tab underside')
par('bf_hx', '-80 mm', 'hood rear screws X: pack-bridge side wall')
par('bf_hz2', '38 mm', 'hood rear screws Z: flat side land and bridge side wall overlap (Z 31-47)')
par('bf_yb2', '80 mm', 'pack-bridge side wall |Y|')
par('bf_r1', '10 mm', 'R1 primary round')
par('bf_rc', '15 mm', 'concave blend = 1.5 R1')
par('bf_r2', '4 mm', 'R2 feature blend')
par('bf_r3', '0.8 mm', 'R3 edge break')
par('bf_t', '2.4 mm', 'printed wall')

YF = lambda x: f'(bf_yc + tan(bf_gam)*(145 mm - ({x})))'      # chest facet Y at Z 60


def section(name, x0, y0, beta, off='0 mm', floor=None):
    """Closed section on the YZ plane at X = x0. Side line through (y0, 60) leaning `beta`.
    floor=None: torso (belly, keel, barrel, concave blend); else a flat floor at Z `floor`."""
    o = f'({off})'
    sb, cb, tb = f'sin({beta})', f'cos({beta})', f'tan({beta})'
    r1, zc = f'(bf_r1 - {o})', f'(bf_zc - {o})'
    Y0 = f'({y0} - {o}/{cb})'
    side = lambda z: f'({Y0} + (({z}) - 60 mm)*{tb})'
    c1z = f'({zc} - {r1})'
    c1y = f'({side(c1z)} - {r1}/{cb})'
    cmd('sketch.create', plane='YZ', offset=x0, name=name)
    if floor is None:
        rb, rc, zb = f'(bf_rb - {o})', f'(bf_rc + {o})', f'(bf_zb + {o})'
        ty, tz = f'(roll_y + {rb}*sin(bf_kap))', f'(-{rb}*cos(bf_kap))'
        kc = f'(-{rb}/cos(bf_kap) - roll_y*tan(bf_kap))'                 # keel line Z at Y 0
        rk = f'(({zb} - {kc})*cos(bf_kap)/(1 - cos(bf_kap)))'            # belly arc tangent to both keels
        sk, zk = f'({rk}*sin(bf_kap))', f'({zb} + {rk}*(1 - cos(bf_kap)))'
        R = f'({rb} + {rc})'
        u = f'({Y0} - roll_y + {rc}*{cb} - 60 mm*{tb})'
        bq, aq = f'({u}*{tb} - {rc}*{sb})', f'(1 + {tb}^2)'
        cq = f'({u}^2 + {rc}^2*{sb}^2 - {R}^2)'
        zs = f'((-{bq} + sqrt({bq}^2 - {aq}*{cq}))/{aq})'      # blend centre foot on the side line
        ccy, ccz = f'(roll_y + {u} + {zs}*{tb})', f'({zs} - {rc}*{sb})'
        bty, btz = f'(roll_y + {rb}*({ccy} - roll_y)/{R})', f'({rb}*{ccz}/{R})'
        sty, stz = f'({ccy} - {rc}*{cb})', f'({ccz} + {rc}*{sb})'
        cmd('sketch.arc.center_point', center=['0 mm', f'({zb} + {rk})'], start=[f'-{sk}', zk], end=[sk, zk])  # a1 belly
        cmd('sketch.line', points=['a1.end', [ty, tz]])                                         # l1 keel
        cmd('sketch.arc.center_point', center=['roll_y', '0 mm'], start='l1.end', end=[bty, btz])  # a2 barrel
        cmd('sketch.arc.center_point', center=[ccy, ccz], start='a2.end', end=[sty, stz], clockwise=True)  # a3
        cmd('sketch.line', points=['a3.end', [f'({c1y} + {r1}*{cb})', f'({c1z} - {r1}*{sb})']])  # l2 side
        cmd('sketch.arc.center_point', center=[c1y, c1z], start='l2.end', end=[c1y, zc])       # a4 R1
        cmd('sketch.line', points=['a4.end', [f'-{c1y}', zc]])                                  # l3 crown
        cmd('sketch.arc.center_point', center=[f'-{c1y}', c1z], start='l3.end',
            end=[f'-({c1y} + {r1}*{cb})', f'({c1z} - {r1}*{sb})'])                             # a5
        cmd('sketch.line', points=['a5.end', [f'-{sty}', stz]])                                 # l4
        cmd('sketch.arc.center_point', center=[f'-{ccy}', ccz], start='l4.end', end=[f'-{bty}', btz],
            clockwise=True)                                                                     # a6
        cmd('sketch.arc.center_point', center=['-roll_y', '0 mm'], start='a6.end', end=[f'-{ty}', tz])  # a7
        cmd('sketch.line', points=['a7.end', 'a1.start'])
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
    section(f'{p}NoseA', 'bf_xm', YF('bf_xm'), 'bf_beta', off, floor='bf_zch')
    section(f'{p}NoseB', 'bf_xk', 'bf_yn', 'bf_beta', off, floor='bf_zch')
    cmd('solid.loft', sections=[{'sketch': f'{p}NoseA'}, {'sketch': f'{p}NoseB'}], operation='join',
        targets=[body], name=f'{p}NoseTaper')
    cmd('solid.extrude', sketch=f'{p}NoseB', distance='bf_xh0 - bf_xk', operation='join', targets=[body],
        name=f'{p}NosePrism')
    section(f'{p}HeadA', 'bf_xh0', 'bf_yn', 'bf_beta', off, floor='bf_zch')
    section(f'{p}HeadB', 'bf_xh', 'bf_yh', 'bf_bh', off, floor='bf_zch')
    cmd('solid.loft', sections=[{'sketch': f'{p}HeadA'}, {'sketch': f'{p}HeadB'}], operation='join',
        targets=[body], name=f'{p}HeadFlare')
    cmd('solid.extrude', sketch=f'{p}HeadB', distance='bf_xn + 20 mm - bf_xh', operation='join', targets=[body],
        name=f'{p}HeadPrism')
    # nose underside: flat floor over the frames and the fold reserve, 45 deg ramp down to the chin
    s = f'1.4142*{e}'
    xz_poly(f'{p}Under', [(f'bf_xm + {e}', f'bf_znf + {e}'), (f'bf_xch + {s}', f'bf_znf + {e}'),
                          (f'bf_xch + {s} + bf_znf - bf_zch', f'bf_zch + {e}'), ('bf_xn + 40 mm', f'bf_zch + {e}'),
                          ('bf_xn + 40 mm', 'bf_zch - 40 mm'), (f'bf_xm + {e}', 'bf_zch - 40 mm')])
    cmd('solid.extrude', sketch=f'{p}Under', distance='2*bf_B + 60 mm', direction='symmetric',
        operation='cut', targets=[body], name=f'{p}NoseUnder')
    # camera face, square to the camera axis (pitched bf_tilt down)
    xz_poly(f'{p}Face', [(f'bf_xn - {e}/cos(bf_tilt)', 'bf_zc + 10 mm'),
                         (f'bf_xn - {e}/cos(bf_tilt) - (bf_zc + 10 mm - bf_zch + 10 mm)*tan(bf_tilt)', 'bf_zch - 10 mm'),
                         ('bf_xn + 60 mm', 'bf_zch - 10 mm'), ('bf_xn + 60 mm', 'bf_zc + 10 mm')])
    cmd('solid.extrude', sketch=f'{p}Face', distance='2*bf_B + 60 mm', direction='symmetric', operation='cut',
        targets=[body], name=f'{p}CameraFace')


# ---------------------------------------------------------------- outer skin
envelope('', '0 mm', 'Body')
xz_poly('DeckCut', [('-bf_xm - 10 mm', 'bf_zd'), ('bf_xp', 'bf_zd'), ('bf_xp', 'bf_zc + 10 mm'),
                    ('-bf_xm - 10 mm', 'bf_zc + 10 mm')])
cmd('solid.extrude', sketch='DeckCut', distance='2*bf_B + 80 mm', direction='symmetric', operation='cut',
    targets=['Body'], name='PackDeck')
# lidar collar: grows from the crown to the seat
cmd('sketch.create', plane='XY', offset='bf_zc - bf_r1', name='Collar')
cmd('sketch.circle.center', center=['bf_xl', '0 mm'], radius='bf_rl')
cmd('sketch.finish')
cmd('solid.extrude', sketch='Collar', distance='bf_zs - bf_zc + bf_r1', operation='join', targets=['Body'],
    name='LidarCollar')

# secondary rounds on the skin (each pick takes its whole tangent chain; on the symmetry plane)
import math
V = dict(bf_xp=-26, bf_zc=112, bf_xn=270, bf_xch=219, bf_znf=81, bf_zch=66, bf_xl=160, bf_rl=48, bf_zs=121.29,
         bf_t=2.4, tilt=math.radians(19))   # pick points only (edge picks are resolved once, then tracked)
def fillet(body, name, pt, r):
    cmd('solid.fillet', body=body, edges=[[round(eval(str(c).replace(' mm', '').replace('cos(bf_tilt)', 'math.cos(tilt)')
                                                   .replace('tan(bf_tilt)', 'math.tan(tilt)'), {'math': math}, V), 3)
                                           for c in pt]], radius=r, name=name)
fillet('Body', 'CrownRearRound', ['bf_xp', '0 mm', 'bf_zc'], 'bf_r1')           # convex
fillet('Body', 'FaceRound', ['bf_xn', '0 mm', 'bf_zc'], 'bf_r2')                # whole camera-face loop
fillet('Body', 'RampTopRound', ['bf_xch', '0 mm', 'bf_znf'], 'bf_r1')           # concave
fillet('Body', 'RampLowRound', ['bf_xch + bf_znf - bf_zch', '0 mm', 'bf_zch'], 'bf_r2')   # convex, R2: meets the head flare
fillet('Body', 'CollarEdge', ['bf_xl + bf_rl', '0 mm', 'bf_zs'], 'bf_r3')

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
fillet('Cavity', 'CrownRearInner', ['bf_xp + bf_t', '0 mm', 'bf_zc - bf_t'], 'bf_r1 - bf_t')
fillet('Cavity', 'FaceInner', ['bf_xn - bf_t/cos(bf_tilt) - bf_t*tan(bf_tilt)', '0 mm', 'bf_zc - bf_t'], 'bf_r2 - bf_t')
fillet('Cavity', 'RampTopInner', ['bf_xch + 1.4142*bf_t', '0 mm', 'bf_znf + bf_t'], 'bf_r1 + bf_t')
cmd('solid.combine', target='Body', tools=['Cavity'], operation='cut', name='Hollow')
# lidar bore through the collar into the nose (puck base and cable)
cmd('sketch.create', plane='XY', offset='bf_zc - bf_t - 5 mm', name='LidarBore')
cmd('sketch.circle.center', center=['bf_xl', '0 mm'], radius='bf_rl - 2*bf_t - 4 mm')
cmd('sketch.finish')
cmd('solid.extrude', sketch='LidarBore', distance='bf_zs - bf_zc + bf_t + 10 mm', operation='cut',
    targets=['Body'], name='LidarBoreCut')

# ---------------------------------------------------------------- camera window and fan grilles
cmd('sketch.create', plane='YZ', offset='bf_xn - 25 mm', name='CameraWindow')
cmd('sketch.line', points=[['bf_cy - 48 mm', 'bf_zcam - 13 mm'], ['bf_cy + 48 mm', 'bf_zcam - 13 mm'],
                           ['bf_cy + 48 mm', 'bf_zcam + 13 mm'], ['bf_cy - 48 mm', 'bf_zcam + 13 mm']], closed=True)
cmd('sketch.finish')
cmd('solid.extrude', sketch='CameraWindow', distance='60 mm', operation='cut', targets=['Body'],
    name='CameraWindowCut')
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
# nose + hood front: two M4 x 65 from the crown through the nose posts and the hood tabs into the front frame top
for k, sy in ((1, ''), (2, '-')):
    rect(f'HoodTab{k}', 'XY', 'bf_zf + 0.4 mm', 'bf_xm - bf_t', f'{sy}bf_py - 8 mm', 'bf_px + 8 mm', f'{sy}bf_py + 8 mm',
         'bf_zh - bf_zf - 0.35 mm', 'join', ['Hood'])
    disc(f'NosePost{k}', 'XY', 'bf_zh + 0.05 mm', ['bf_px', f'{sy}bf_py'], '6.5 mm', 'bf_zc - bf_zh - 1 mm', 'join', ['Nose'])
    disc(f'NoseBore{k}', 'XY', 'bf_zf - 1 mm', ['bf_px', f'{sy}bf_py'], '2.25 mm', 'bf_zc - bf_zf + 5 mm', 'cut', ['Nose', 'Hood'])
    disc(f'NoseCbore{k}', 'XY', 'bf_zc - 4.6 mm', ['bf_px', f'{sy}bf_py'], '4.25 mm', '10 mm', 'cut', ['Nose'])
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
        disc(f'PanSleeve{e}{k}', 'XY', 'bf_zb', c, '5 mm', 'bf_fz2 - 0.4 mm - bf_zb', 'join', ['Pan'])
        disc(f'PanBore{e}{k}', 'XY', 'bf_zb - 5 mm', c, '1.7 mm', '30 mm', 'cut', ['Pan'])
        disc(f'PanCbore{e}{k}', 'XY', 'bf_zb - 1 mm', c, '3.25 mm', '4.3 mm', 'cut', ['Pan'])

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
cx = 'bf_xn - (bf_zc - bf_zcam)*tan(bf_tilt) - (bf_t + 1 mm)*cos(bf_tilt)'
cz = 'bf_zcam + (bf_t + 1 mm)*sin(bf_tilt)'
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

json.dump(dict(meta=dict(material='ASA', process='FDM'), commands=C), open('body_form.json', 'w'), indent=1)
json.dump([dict(name=n_, expression=e, note=t) for n_, e, t in P], open('body_params.json', 'w'), indent=1)
print(len(C), 'commands', len(P), 'parameters')
