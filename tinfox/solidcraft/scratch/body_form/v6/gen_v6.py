"""Body v6 massing concepts A (monocoque slab), B (keel band), C (flush deck). Massing only: solid shells, no interiors.
Every value is derived from the hard space of the v4 study (body_c_params.json) or is a named look parameter.
usage: gen_v6.py  -> v6/body_v6_{A,B,C}.json"""
import json, math, sys
T28 = math.tan(math.radians(28))
RY = 78.0                     # roll axes |Y| (owner)
RB = 36.5                     # barrel about each roll axis: leg r_min 43 less 6.5 (bf_rb)
KAP = 42.0                    # keel slope tangent to the barrel (bf_kap, -45 deg inward stop)
ZB = -62.2                    # belly flat (bf_zb)
RBEL = 62.3                   # belly round tangent to flat and keel (bf_rbel)
YS = 100.3                    # torso side: packs 97.4 + 0.5 air + 2.4 wall (v4 bf_B 100; 104 fails the sweep at Z 27-88)
PHI2 = 35.0                   # upper barrel tangent angle: barrel turns into the side flat with an R15 waist
ZK = 43.3                     # neck floor over the hip complex (bf_zk: end-frame pad top 42.8 + 0.5)
XT = 100.0                    # torso ends: roll-motor can rear faces (bf_xm)
XR = 272.0                    # cap rear face: capmap.py, |Y|<=70 Z -40..100 keeps the guard from X 271
TILT = math.atan((36 + 297.4) / 340) - math.radians(29)   # camera pitch, v4 ground rule (lens Z 36)
XL = XR + 2.4 + 0.5 + 25 * math.cos(TILT) + 12.5 * math.sin(TILT)   # lens X: module behind the cap rear wall
XF = XL + 12.5 * math.sin(TILT) + 0.5 + 2.4                           # face: module top-front corner + air + wall
ZL = 36.0                     # lens Z: hip-height visor (v5q block-out)
ZCB = -24.0                   # cap bottom: lens Z 36 - 60 (face mid-height at the lens, as v5q)
ZSPL = -RB * math.cos(math.radians(KAP))   # keel/barrel tangent height (-27.1): dark belly below (A, C)
YCAP = 80.0                   # cap and neck top half width: free to |Y| 80+ ahead of X 272 (facemap); = lean plane at Z 112
R1, RC = 10.0, 15.0           # radius family as v4: R1 10, concave 1.5 R1
PACK = dict(x0=-162.65, x1=-28.05, yi=11.0, yo=97.4, z0=51.89, z1=140.79)
CON = {'A': dict(zt=112.0, split=ZSPL, ch=45.0, taper=False),
       'B': dict(zt=112.0, split=76.0, ch=45.0, taper=False),
       'C': dict(zt=141.0, split=76.0, ch=45.0, taper=True)}
LIGHT, DARK, GLASS, VENT = '#e8e3d9', '#2f3336', '#0b0e11', '#55595c'
def lean_y(z, yc=54.0): return yc + (z - 60) * T28

def build(k):
    c = CON[k]; ZT = c['zt']; C = []
    def cmd(n, **p): C.append(dict(command=n, params=p))
    def poly(name, plane, pts, fil=(), offset=None):
        pl = plane if offset is None else plane
        kw = dict(plane=plane, name=name)
        if offset is not None: kw['offset'] = f'{offset} mm'
        cmd('sketch.create', **kw)
        cmd('sketch.line', closed=True, points=[[f'{a:.3f} mm', f'{b:.3f} mm'] for a, b in pts])
        for i, r in fil:
            if r: cmd('sketch.fillet', point=f'l{i}.end', radius=f'{r} mm')
        cmd('sketch.finish')
    # ---- torso section (YZ), v4 construction: belly flat, R62.3 belly round, 42 deg keel tangent to the barrel R36.5
    # about each roll axis, the barrel up to where an R15 concave groove turns it into the side flat |Y| YS, R1 shoulder
    a1 = math.radians(-90 + KAP)
    t1 = (RY + RB * math.cos(a1), RB * math.sin(a1))
    yb = t1[0] - (t1[1] - ZB) / math.tan(math.radians(KAP))
    bw = yb - RBEL * math.tan(math.radians(KAP / 2))                  # belly flat half width (40)
    cc = (YS - RC, math.sqrt((RB + RC) ** 2 - (YS - RC - RY) ** 2))   # groove centre: tangent to barrel and side
    a2 = math.atan2(cc[1], cc[0] - RY)
    t2 = (RY + RB * math.cos(a2), RB * math.sin(a2))
    def arcpt(c_, r, a): return (c_[0] + r * math.cos(a), c_[1] + r * math.sin(a))
    cb = (bw, ZB + RBEL); kb = arcpt(cb, RBEL, a1)
    ag0 = math.atan2(t2[1] - cc[1], t2[0] - cc[0])
    segs = [('L', (bw, ZB)),
            ('A', arcpt(cb, RBEL, (-math.pi / 2 + a1) / 2), kb), ('L', t1),
            ('A', arcpt((RY, 0), RB, (a1 + a2) / 2), t2),
            ('A', arcpt(cc, RC, ag0 / 2), (YS, cc[1])), ('L', (YS, ZT - R1)),
            ('A', arcpt((YS - R1, ZT - R1), R1, math.pi / 4), (YS - R1, ZT))]
    cmd('sketch.create', plane='YZ', offset=f'{-XT} mm', name='TorsoSec')
    f3 = lambda p: [f'{p[0]:.4f} mm', f'{p[1]:.4f} mm']
    def run(start, sg):
        cur = start
        for sgm in sg:
            if sgm[0] == 'L': cmd('sketch.line', points=[f3(cur), f3(sgm[1])]); cur = sgm[1]
            else: cmd('sketch.arc.three_point', start=f3(cur), through=f3(sgm[1]), end=f3(sgm[2])); cur = sgm[2]
        return cur
    end = run((-bw, ZB), segs)
    cmd('sketch.line', points=[f3(end), f3((-(YS - R1), ZT))])
    mir = lambda p: (-p[0], p[1])
    back = []; pts = [(-bw, ZB)] + [g[-1] for g in segs]
    for i in range(len(segs) - 1, -1, -1):
        g = segs[i]; tgt = mir(pts[i])
        back.append(('L', tgt) if g[0] == 'L' else ('A', mir(g[1]), tgt))
    run(mir(pts[-1]), back)
    cmd('sketch.finish')
    K = t2; zw = cc[1]
    cmd('solid.extrude', sketch='TorsoSec', distance=f'{2*XT} mm', operation='new', body_name='Torso', name='TorsoX')
    # ---- front: one side master profile (XZ, y -> -Z): neck over the hips on the floor ZK, cap ahead of XR, chamfered
    # front end from the visor top to the crown
    zc1 = ZL + 28.0                                  # chamfer starts 28 above the lens (visor top + bezel)
    xc0 = XF - (ZT - zc1) / math.tan(math.radians(c['ch']))
    x0 = XT - (5 if c['taper'] else 5)
    prof = [(x0, ZT), (xc0, ZT), (XF, zc1), (XF, ZCB), (XR, ZCB), (XR, ZK), (x0, ZK)]
    poly('FrontProfile', 'XZ', [(x, -z) for x, z in prof], [(1, 40), (2, 20), (3, R1), (4, R1), (5, RC)])
    cmd('solid.extrude', sketch='FrontProfile', distance=f'{2*YCAP} mm', direction='symmetric', operation='new',
        body_name='Front', name='FrontX')
    if c['taper']:   # C: plan tapers from the torso width to the cap width; the deep neck carries it over the hips
        cmd('solid.remove', bodies=['Front'])
        cmd('solid.extrude', sketch='FrontProfile', distance=f'{2*(YS-R1-1)} mm', direction='symmetric', operation='new',
            body_name='Front', name='FrontXC')
        for s_, n in ((1, 'L'), (-1, 'R')):
            poly(f'Taper{n}', 'XY', [(XT, s_ * (YS - R1 - 1)), (XR, s_ * YCAP), (XF + 10, s_ * YCAP), (XF + 10, s_ * 160), (XT, s_ * 160)], offset=-100)
            cmd('solid.extrude', sketch=f'Taper{n}', distance='400 mm', operation='cut', targets=['Front'], name=f'Taper{n}X')
    # neck sides: the +60 deg limit face of the tucked thigh, leaning 28 deg; chest facet yawed 20 deg (bf_gam) from
    # |Y| 83.4 at X 100 to 54 at X 181 (bf_yc, bf_xk), then 54 to the cap rear face
    LEANS = []
    for s, n in ((1, 'L'), (-1, 'R')):
        for nm, x, yc in ((f'Lean{n}0', 27.0, 67 + math.tan(math.radians(20)) * (145 - 27)), (f'Lean{n}1', 180.7, 54.0)):
            z0, z1 = 20.0, 220.0
            poly(nm, 'YZ', [(s * lean_y(z0, yc), z0), (s * 260, z0), (s * 260, z1), (s * lean_y(z1, yc), z1)], offset=x)
        cmd('solid.loft', sections=[{'sketch': f'Lean{n}0'}, {'sketch': f'Lean{n}1'}], operation='new', body_name=f'Chest{n}', name=f'Chest{n}')
        cmd('solid.extrude', sketch=f'Lean{n}1', distance=f'{XR - 180.7} mm', operation='new', body_name=f'Neck{n}', name=f'Neck{n}')
        cmd('solid.combine', target='Front', tools=[f'Neck{n}'], operation='cut', name=f'NeckCut{n}')
        LEANS.append(f'Chest{n}')
    # keel between the front hip drums: facemap free |Y| 12 at Z 0 (X 200, 245), 16 at Z +-20, 26 at +-40
    poly('KeelSec', 'YZ', [(-8, ZCB), (8, ZCB), (8, ZK + 4), (-8, ZK + 4)], [(1, 4), (2, 4)], offset=140)
    cmd('solid.extrude', sketch='KeelSec', distance=f'{XR + 1 - 140} mm', operation='new', body_name='Keel', name='KeelX')
    # arches: lower shell revolved about each roll axis (v4 scoop, ending at the cap rear face): 45 deg root cone,
    # R77 over the harness fold lane (lane R70 + cable + 2 moving + 1 air), 45 deg step at X 218.3, R66 ahead (radial2.py)
    for s, n in ((1, 'L'), (-1, 'R')):
        cmd('sketch.create', plane=dict(origin=['0 mm', f'{s*RY} mm', '0 mm'], x_dir=[1, 0, 0], y_dir=[0, 0, 1]), name=f'Arch{n}')
        P = [(140.2, 0), (140.2, 45), (172.2, 77), (218.3, 77), (229.3, 66), (XR, 66), (XR, 0)]
        cmd('sketch.line', closed=True, points=[[f'{a} mm', f'{b} mm'] for a, b in P])
        cmd('sketch.fillet', point='l2.end', radius=f'{RC} mm')
        cmd('sketch.fillet', point='l3.end', radius=f'{R1} mm')
        cmd('sketch.fillet', point='l4.end', radius=f'{RC} mm')
        cmd('sketch.finish')
        cmd('solid.revolve', sketch=f'Arch{n}', axis={'origin': ['0 mm', f'{s*RY} mm', '0 mm'], 'dir': [1, 0, 0]},
            operation='cut', targets=['Front', 'Keel'], name=f'Arch{n}Cut')
    cmd('solid.combine', target='Torso', tools=['Front'], operation='join', name='OneShell')
    cmd('solid.combine', target='Torso', tools=LEANS, operation='cut', name='ChestFacets')
    # pack pockets: the M18 packs sit in two pockets open to the top and to the rear (slide-off -X), 0.5 air, the
    # spine between them and the side walls rise to the crown
    for s, n in ((1, 'L'), (-1, 'R')):
        y0, y1 = sorted((s * (PACK['yi'] - 0.5), s * (PACK['yo'] + 0.5)))
        cmd('solid.box', corner=[f'{PACK["x0"]-20} mm', f'{y0} mm', f'{PACK["z0"]-0.5} mm'],
            length=f'{PACK["x1"]+0.5-PACK["x0"]+20} mm', width=f'{y1-y0} mm', height='200 mm', operation='cut',
            targets=['Torso'], name=f'Pocket{n}')
    # visor: wide dark window in the face (stereo baseline 50, lens field +-32, RGB) with a light bezel
    poly('VisorCut', 'YZ', [(-58, ZL - 16), (58, ZL - 16), (58, ZL + 16), (-58, ZL + 16)], [(1, 8), (2, 8), (3, 8), (4, 8)], offset=XF - 1.5)
    cmd('solid.extrude', sketch='VisorCut', distance='5 mm', operation='cut', targets=['Torso'], name='VisorRecess')
    poly('VisorSk', 'YZ', [(-58, ZL - 16), (58, ZL - 16), (58, ZL + 16), (-58, ZL + 16)], [(1, 8), (2, 8), (3, 8), (4, 8)], offset=XF - 1.5)
    cmd('solid.extrude', sketch='VisorSk', distance='1 mm', operation='new', body_name='Visor', name='VisorGlass')
    # two tones on one split plane
    cmd('construct.plane.offset', base='XY', offset=f'{c["split"]:.3f} mm', name='Split')
    cmd('solid.split_body', body='Torso', plane='Split', name='SplitTone')
    up, lo = ('Shell', 'Belly') if k == 'A' else ('Crown', 'Band')
    cmd('body.rename', body='Torso', name=up)
    cmd('body.rename', body='Torso (1)', name=lo)
    # cooling placeholders (flat, 0.6 proud): inlet and exhaust, ~3,500 mm2 gross each
    if k == 'A':
        vents = [('Inlet', 'YZ', XF, [(-50, -18), (50, -18), (50, 17), (-50, 17)])]
    else:
        vents = [('Inlet', 'XY', ZCB - 0.6, [(XR + 6, -70), (XR + 31, -70), (XR + 31, 70), (XR + 6, 70)])]
    vents.append(('Exhaust', 'YZ', -XT - 0.6, [(-50, 5), (50, 5), (50, 40), (-50, 40)]))
    for nm, pl, off, pts in vents:
        poly(nm + 'Sk', pl, pts, [(1, 4), (2, 4), (3, 4), (4, 4)], offset=off)
        cmd('solid.extrude', sketch=nm + 'Sk', distance='0.6 mm', operation='new', body_name=nm, name=nm + 'X')
    cmd('appearance.assign', bodies=[up], color=LIGHT)
    cmd('appearance.assign', bodies=[lo, 'Keel'], color=DARK)
    cmd('appearance.assign', bodies=['Visor'], color=GLASS)
    cmd('appearance.assign', bodies=['Inlet', 'Exhaust'], color=VENT)
    cmd('browser.visibility', visible=False, folder='sketches')
    json.dump(dict(meta=dict(material='ASA', process='FDM (massing)'), commands=C), open(f'v6/body_v6_{k}.json', 'w'), indent=1)
    return dict(XF=round(XF, 1), XL=round(XL, 1), tilt=round(math.degrees(TILT), 1), ZT=ZT, xc0=round(xc0, 1), K=[round(v, 1) for v in K], zw=round(zw, 1), yb=round(yb, 1))
for k in (sys.argv[1:] or 'ABC'): print(k, build(k))
