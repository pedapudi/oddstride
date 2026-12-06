"""Tinfox body v8 (integration pass): one body-form family over the two-deck layout (scratch/layout_2deck, fix_noopi).
usage: gen_v8.py params            -> params_v8.json (inputs of derive_v8.py)
       gen_v8.py [cap] [--beta B]  -> body_v8.json / body_v8_cap.json (SolidCraft recipe), body_v8_params.json
Pieces (each one master profile, R1 perimeter rounds, 0.8 reveals at the joints):
  band (2 dark side skins below the deck) + flat 5052 belly pan; peripheral bay = fixed fence + hinged hat (one low block,
  one plan outline x one crowned section, R16 shoulder); neck (loft of crowned, leaning sections derived from the sweep);
  head (tapered wedge on the neck's rising top line: brow face square to the L2 axis, chin face along the lower view
  boundary, top hatch over the Orange Pi); L2 guard bail; sensor plate carrying the L2 bracket, cameras and Pi.
Every value is derived from a stated requirement (comment) or is a named look parameter (LOOK)."""
import json, math, sys
A = sys.argv[1:]
CAP = 'cap' in A
HERE = '/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form/v8/'
W = 2.4                       # ASA wall
R1, R2, R3 = 10.0, 4.0, 0.8   # radius family: perimeter round, feature blends, edge breaks
REV = 0.8; H = REV / 2        # constant reveal at every split joint
# ---- band: v7 torso master section below the deck (v4/v6, derived from the -45/+60 roll stops; settled in v7)
RY = 78.0
RB, KAP, ZB, RBEL = 36.5, 42.0, -62.2, 62.3
RC = 15.0
YS = 100.3                    # side: packs 97.4 + 0.5 air + 2.4 wall
XT = 100.0                    # band ends: roll-motor can rear faces
ZS = 49.25                    # deck top of the end frames = band top = fence bottom joint
# ---- belly pan (layout_2deck: frame to frame, Z -62.2..-59.8, 6 M4): 5052-H32 3/32 in sheet, bent
PAN_T = 3.175                 # 1/8 in: its underside (-63.0) sits 0.5 below the folded legs' lowest point (-62.5) at the
                              # power-off rest, so the robot settles on the pan (v7's wear strips did this at -63.2)
PAN_Z0 = ZB + 2.4 - PAN_T     # top face stays at the layout's pan inner face -59.8
FOOT = dict(x0=118.78, x1=132.45, y=24.0, z=-46.0)    # end-frame feet (ef_foot_x0 118.78; was 112, then 118.1), bottom face Z -46
FLOOR_TAP = (139.0, 14.0)     # the end plates' floor taps (ef_floor_x1 139, ef_floor_y 14; M4 x 9 into the 13 mm plate)
PLATE_X1 = 145.45             # end plate outer face (frame_face_x); the frame bottom is flat at Z -46 from X 118.78 to here, |Y| <= 24
# ---- peripheral bay block (layout_2deck: hat top 96.525, hinge at the pack front line, fence deck -> hat)
HAT_PLATE = (95.025, 96.525)  # 5052 hat plate carrying pdn2 and the front breakout (layout)
ZPK = 101.5                   # block crown peak: the plate (|Y| <= 76 rear, 56 front) clears the skin's inner crown and
                              # R16 shoulder by 0.3 (crown drop at 76: 1.93; inner shoulder at 56 front: 4.22) -> 96.525 + 2.4 + 2.6
RCR = 1500.0                  # crown radius (v7 family)
RSH = 16.0                    # shoulder (1.6 R1), v7 family
XB0, XB1 = -27.5, 145.45      # block rear (0.55 off the pack fronts -28.05) and front (end-frame outer face = fixed front wall)
W_FRONT = 67.0                # block front half-width: union sweep frees 68 at X 145-150, Z 55-60 (freeneck), 1 mm reveal
PLAN = [(XB0, YS), (52.0, YS), (124.0, W_FRONT), (XB1, W_FRONT)]   # taper: free map >= line + 2 over X 52-124 (layout w78)
PLAN_R = [None, 120.0, 60.0, None]                                     # LOOK plan blends at the taper ends
ZSPLIT = 76.0                 # fence | hat reveal: low enough for the 16 mm fin inlet on the hat skirt (pdn2 fins Z 79-95),
                              # and the fixed front wall below the front breakout's forward swing (it passes X 142.2 at Z 76)
HINGE = (XB0, ZPK)            # hinge axis at the crown peak on the rear face: opened 90 deg, every hat point lies at X >= -27.5
KNUCKLE_R, PIN_D = 3.5, 3.0
C1 = (114.65, -39.2)          # C1 on the hat top (layout lidar.py at Y -44.2, moved 5 inboard: base edge flush with the 67 side)
C1_BASE, C1_H, C1_ROT = 55.6, 23.1, (25.0, 18.2)
# ---- neck: from the block front (X 146.25) to the head back; top = one rising line from the crown peak to the head top
NECK_X0 = XB1 + REV
XFB = 277.0                   # neck front (v7: first X where the union sweep frees the head width at every height)
XH0 = XFB + REV               # head back
HW = 60.0                     # head back half-width (camera window 44 + R1 + 6 land)
HW_FACE = 56.0                # LOOK head plan taper to the face (wedge)
ZH_BACK = 104.0               # head top at the back: Orange Pi cooler top 101 + 1 air + 2.4 wall (rounded up)
KTOP = (ZH_BACK - ZPK) / (XH0 - NECK_X0)
def ztop(x): return ZPK + KTOP * (x - NECK_X0)
NECK_X = [NECK_X0, 176.0, 200.0, 225.0, 250.0, XFB]
NECK_UNDER = [(NECK_X0, 48.5), (180.0, 48.5), (200.0, 60.0), (256.0, 60.0), (XFB, 42.0)]   # +2 on the derived line: the 5 mm
# free-map grid under-read the sweep by 1.3 at the flank bottom (union sweep on the built neck: 3.9 -> >= 5.25 at +2)
NECK_UNDER_DERIVE = [(NECK_X0, 46.5), (180.0, 46.5), (200.0, 58.0), (256.0, 58.0), (XFB, 42.0)]   # over the cradle pad (42.8 + tabs
                              # 3.2), up over the drums (free |Y| >= 48 at Z 58 for X 200-256), down to the head
NECK_FIL = [30.0, 30.0, 20.0]
REV_NECK = 1.0
# ---- head L2 (lidars.json; head_derive.py concept B): O, pitch BETA
BETA = float(A[A.index('--beta') + 1]) if '--beta' in A else 30.0
XO, ZO = 370.0, 42.0
ca, sa = math.cos(math.radians(BETA)), math.sin(math.radians(BETA))
ax, nx_ = (ca, -sa), (sa, ca)
MX, MZ = XO - 44.5 * ax[0], ZO - 44.5 * ax[1]           # L2 mounting face centre (optical centre 44.5 above it)
def axP(s_, r_): return (MX + s_ * ax[0] + r_ * nx_[0], MZ + s_ * ax[1] + r_ * nx_[1])
RBORE = 37.5 + 3.0            # bore: 3 mm air all round the L2 base (it needs air at its base); the annulus is the head outlet
CT_R = -46.0                  # brow | chin corner below the axis: bore 40.5 + 5.5 land
WIN_HW, WIN_HH = 44.0, 13.0   # camera window (board 85 + 3 air; 22 + 2 land each side)
dlo = (math.cos(math.radians(-BETA - 96)), math.sin(math.radians(-BETA - 96)))   # lower L2 view boundary (96 deg)
def add(p, v, k=1.0): return (p[0] + k * v[0], p[1] + k * v[1])
Ct = axP(24, CT_R); Cb = add(Ct, dlo, 2 * WIN_HH + 3.0 + 14.0); ZBH = Cb[1]
Ft = axP(24, 0)
# brow top: the top line meets the brow plane s = 24
def _brow(t): p = axP(24, t); return p[1] - ztop(p[0])
lo_, hi_ = 0.0, 120.0
for _ in range(60):
    m_ = (lo_ + hi_) / 2
    lo_, hi_ = (m_, hi_) if _brow(m_) < 0 else (lo_, m_)
Ft = axP(24, lo_)
WC, WUP = add(Ct, dlo, 3.0 + WIN_HH), (-dlo[0], -dlo[1])
FOOT_X, GROUND = 210.9, -297.4
AHEAD, VFOV = 350.0, 50.0
def cam_tilt(xl, zl): return math.degrees(math.atan((zl - GROUND) / (FOOT_X + AHEAD - xl))) - VFOV / 2
fnw = (WUP[1], -WUP[0]); LENS = add(WC, fnw, -3.4); TILT = cam_tilt(*LENS)
CAM_W, CAM_H, CAM_D, CAM_F, TP = 85.0, 24.0, 20.0, 8.0, 3.175     # TP: L2 bracket (5052 1/8 in)
TPL = 4.763                   # sensor plate 5052 3/16 in: cross-bolt bearing at the root block (strike) needs t >= 4.5 for 1.5x
PAD_Z1, RB_X, RB_HY, RB_TOP, RB_SLOT = 42.8, (146.5, 175.5), 33.0, 54.0, 45.0   # root block on the pad (X 145.45..175.5, Z top 42.8)
RB_S0 = 148.5                 # slot closed at the rear: the plate's rear-bottom end bears on it (strike's rearward component)
RB_VX, RB_VY, RB_CX, RB_CZ = (160.0,), 28.0, (154.0, 171.5), 49.5   # the frame's 2 existing root taps (160, +-28); 2 M4 cross bolts
# ---- Orange Pi Zero 3W in the head (COMPUTE.md: 65 x 32, CSI x2 bottom side, USB-C on a long edge, fan kit ~15)
OPI_C = (300.0, 0.0)          # board centre: long axis along Y, behind the L2 mounting plane (29 mm clear at its top)
OPI_PCB = (84.4, 86.0)        # PCB Z (bottom side with the CSI connectors faces down)
OPI_COOL = 15.0               # heatsink + fan above the board
# ---- guard bail: 6061-T6 rod 3/8 in, U in the L2 frame plane r = GR, crossbar at s = GS (guard_v8.py sizes it)
GD = 9.525
GS, GR, GY, GBEND = 82.7, -18.1, 46.0, 24.0   # crossbar centre ahead of the dome, legs at +-46 (outside the bore wall)
# ---- band vents (layout_2deck cooling2_fix_noopi: inlet 13,173 gross of which the hat fin inlet 1,124; exhaust 9,009)
INLET_GROSS, EXH_GROSS, FIN_INLET = 13172.6 - 1123.5, 9009.3, 1123.5
LIGHT, DARK, GLASS, VENT, AL, STEEL = '#e8e3d9', '#2f3336', '#0b0e11', '#55595c', '#9a9b98', '#b8bbbd'

C = []
def cmd(n, **p): C.append(dict(command=n, params=p))
f2 = lambda p: [f'{p[0]:.9f} mm', f'{p[1]:.9f} mm']
def poly(name, plane, pts, fil=(), offset=None, closed=True):
    kw = dict(plane=plane, name=name)
    if offset is not None: kw['offset'] = f'{offset:.4f} mm'
    cmd('sketch.create', **kw)
    cmd('sketch.line', closed=closed, points=[f2(p) for p in pts])
    for i, r in fil:
        if r: cmd('sketch.fillet', point=f'l{i}.end', radius=f'{r:.4f} mm')
    cmd('sketch.finish')
def xz_poly(name, pts, fil=()): poly(name, 'XZ', [(x, -z) for x, z in pts], fil)
def box(name, x0, x1, y0, y1, z0, z1, op='new', targets=None):
    kw = dict(length=f'{x1 - x0:.4f} mm', width=f'{y1 - y0:.4f} mm', height=f'{z1 - z0:.4f} mm',
              corner=[f'{x0:.4f} mm', f'{y0:.4f} mm', f'{z0:.4f} mm'], operation=op, body_name=name, name=name)
    if targets: kw['targets'] = targets
    cmd('solid.box', **kw)
def cut(target, tools, keep=False, name=None):
    cmd('solid.combine', target=target, tools=tools, operation='cut', keep_tools=keep, **({'name': name} if name else {}))
def join(target, tools, name=None):
    cmd('solid.combine', target=target, tools=tools, operation='join', **({'name': name} if name else {}))
def hole(target, x, y, z, axis, d, depth, name):
    cmd('solid.cylinder', diameter=f'{d} mm', height=f'{depth} mm', base=[f'{x:.3f} mm', f'{y:.3f} mm', f'{z:.3f} mm'],
        axis=axis, operation='cut', targets=[target], name=name)
def cyl(name, x, y, z, axis, r, h_, op='new', targets=None):
    kw = dict(radius=f'{r} mm', height=f'{h_} mm', base=[f'{x:.4f} mm', f'{y:.4f} mm', f'{z:.4f} mm'], axis=axis, operation=op, name=name)
    if op == 'new': kw['body_name'] = name
    else: kw['targets'] = targets
    cmd('solid.cylinder', **kw)
def extract(name, src, boxes, keep=True):
    for i, bx in enumerate(boxes): box(f'{name}T{i}', *bx)
    if len(boxes) > 1: join(f'{name}T0', [f'{name}T{i}' for i in range(1, len(boxes))])
    cmd('solid.combine', target=f'{name}T0', tools=[src], operation='intersect', keep_tools=keep, name=name + 'Int')
    cmd('body.rename', body=f'{name}T0', name=name)
# L2-frame placement: build at the origin with the L2 axis along +Z (local X = -r, Y = Y), then turn and move to M
L2_ROT = math.degrees(math.atan2(ax[0], ax[1]))        # about world Y: +Z -> ax (120 deg at BETA 30)
def to_l2(bodies, s0=0.0):
    cmd('solid.move', bodies=bodies, axis=[0, 1, 0], angle=f'{L2_ROT:.6f} deg', origin=['0 mm', '0 mm', '0 mm'],
        translate=[f'{MX + s0 * ax[0]:.6f} mm', '0 mm', f'{MZ + s0 * ax[1]:.6f} mm'])

# ================= torso section (YZ) below the deck: belly, belly round, keel, barrel, waist groove, side to the deck
def torso_chain(w, ztop_=70.0):
    a1 = math.radians(-90 + KAP)
    rb = RB - w
    t1 = (RY + rb * math.cos(a1), rb * math.sin(a1))
    zb = ZB + w
    yb = t1[0] - (t1[1] - zb) / math.tan(math.radians(KAP))
    rbel = RBEL - w
    bw = yb - rbel * math.tan(math.radians(KAP / 2))
    cb = (bw, zb + rbel); kb = (cb[0] + rbel * math.cos(a1), cb[1] + rbel * math.sin(a1))
    ys = YS - w; rc = RC + w
    cc = (ys + rc, math.sqrt((rb + rc) ** 2 - (ys + rc - RY) ** 2))
    a2 = math.atan2(cc[1], cc[0] - RY); t2 = (RY + rb * math.cos(a2), rb * math.sin(a2))
    at = math.atan2(t2[1] - cc[1], t2[0] - cc[0]); gm = (at - math.pi) / 2
    gmid = (cc[0] + rc * math.cos(gm), cc[1] + rc * math.sin(gm))
    mid = lambda c_, r, p, q: (lambda a: (c_[0] + r * math.cos(a), c_[1] + r * math.sin(a)))(
        (math.atan2(p[1] - c_[1], p[0] - c_[0]) + math.atan2(q[1] - c_[1], q[0] - c_[0])) / 2)
    segs = [('L', (bw, zb)), ('A', mid(cb, rbel, (bw, zb), kb), kb), ('L', t1),
            ('A', mid((RY, 0), rb, t1, t2), t2), ('A', gmid, (ys, cc[1])), ('L', (ys, ztop_))]
    return (0, zb), segs, dict(bw=bw, cb=cb, rbel=rbel, kb=kb, t1=t1, t2=t2, cc=cc, rc=rc, ys=ys)
# drum scoop (v7, both sides): the folded front thigh sweeps, over the roll range, every point outboard of a ray from the
# roll axis at ~85 deg above outboard-horizontal at X 100; the band's upper corner ahead of SC_X gives way to one sector
# revolved about the roll axis (barrel radius RB up to SC_PSI1, a radial face there, a rear face at SC_X 46)
SC_X, SC_PSI0, SC_PSI1 = 46.0, 30.0, 87.0
def scoop_cut(target, sy, w, tag):
    pm = math.radians((SC_PSI0 + SC_PSI1) / 2); dw = math.degrees(w / RB) * 2 if w else 0.0
    cmd('sketch.create', plane={'origin': ['0 mm', f'{sy * RY} mm', '0 mm'], 'x_dir': [1, 0, 0], 'y_dir': [0, sy * math.cos(pm), math.sin(pm)]}, name=f'{tag}Sk')
    pts = [(SC_X - w, RB - w), (130.0, RB - w), (130.0, 160.0), (SC_X - w, 160.0)]
    cmd('sketch.line', closed=True, points=[f2(p) for p in pts])
    cmd('sketch.fillet', point='l4.end', radius=f'{RC + (-w if w else 0)} mm')
    cmd('sketch.finish')
    cmd('solid.revolve', sketch=f'{tag}Sk', axis={'origin': ['0 mm', f'{sy * RY} mm', '0 mm'], 'dir': [1, 0, 0]},
        angle=f'{SC_PSI1 - SC_PSI0 + dw} deg', direction='symmetric', operation='cut', targets=[target], name=f'{tag}Cut')
def section_sketch(name, w, x, ztop_=70.0):
    start, segs, info = torso_chain(w, ztop_)
    cmd('sketch.create', plane='YZ', offset=f'{x:.3f} mm', name=name)
    mir = lambda p: (-p[0], p[1])
    def run(cur, sg):
        for g in sg:
            if g[0] == 'L': cmd('sketch.line', points=[f2(cur), f2(g[1])]); cur = g[1]
            else: cmd('sketch.arc.three_point', start=f2(cur), through=f2(g[1]), end=f2(g[2])); cur = g[2]
        return cur
    p_b = segs[0][1]
    cmd('sketch.line', points=[f2(mir(p_b)), f2(p_b)])
    right = segs[1:]
    end = run(p_b, right)
    cmd('sketch.line', points=[f2(end), f2(mir(end))])
    pts = [p_b] + [g[-1] for g in right]
    back = []
    for i in range(len(right) - 1, -1, -1):
        g = right[i]; back.append(('L', mir(pts[i])) if g[0] == 'L' else ('A', mir(g[1]), mir(pts[i])))
    run(mir(end), back)
    cmd('sketch.finish')
    return info
def section_samples(w=0.0, n=40):
    """(y, z) polyline of the outer half-section, belly centre to the deck (for vent developed lengths)."""
    s0, segs, info = torso_chain(w, ZS)
    out = [s0]; cur = s0
    centres = {1: info['cb'], 3: (RY, 0.0), 4: info['cc']}
    for k, g in enumerate(segs):
        if g[0] == 'L': out.append(g[1]); cur = g[1]; continue
        c_ = centres[k]; r_ = math.hypot(cur[0] - c_[0], cur[1] - c_[1])
        a0 = math.atan2(cur[1] - c_[1], cur[0] - c_[0]); am = math.atan2(g[1][1] - c_[1], g[1][0] - c_[0]); a1_ = math.atan2(g[2][1] - c_[1], g[2][0] - c_[0])
        # sweep through the mid point
        def norm(a): return (a + math.pi) % (2 * math.pi) - math.pi
        d1 = norm(am - a0); d2 = norm(a1_ - am)
        for i in range(1, n + 1):
            a = a0 + (d1 + d2) * i / n; out.append((c_[0] + r_ * math.cos(a), c_[1] + r_ * math.sin(a)))
        cur = g[2]
    return out

if A and A[0] == 'params':
    json.dump(dict(NECK_X0=NECK_X0, XFB=XFB, ZPK=ZPK, KTOP=KTOP, W_FRONT=W_FRONT, HW=HW, RSH=RSH, NECK_X=NECK_X,
                   NECK_UNDER=NECK_UNDER_DERIVE, REV_NECK=REV_NECK, SECTION=section_samples(),
                   INLET_GROSS=INLET_GROSS, EXH_GROSS=EXH_GROSS, INLET_X=[-88.0, 88.0], INLET_Z0=-40.0,
                   EXH_X=[-88.0, 25.5], EXH_Z0=-46.0), open(HERE + 'params_v8.json', 'w'), indent=1)
    print('params_v8.json'); sys.exit()
DV = json.load(open(HERE + 'derive_v8.json'))

# ======================= band (two dark side skins) =======================
section_sketch('BandSec', 0.0, -XT)
cmd('solid.extrude', sketch='BandSec', distance=f'{2 * XT} mm', operation='new', body_name='Band', name='BandX')
cmd('solid.fillet', edges=[[-XT, YS, 40.0]], radius=f'{R1} mm', body='Band', name='BandR1Rear')
cmd('solid.fillet', edges=[[XT, YS, 40.0]], radius=f'{R1} mm', body='Band', name='BandR1Front')
for sy in (1, -1): scoop_cut('Band', sy, 0.0, f'BandScoop{sy}')
box('BandTop', -150, 150, -150, 150, ZS - H, 200); cut('Band', ['BandTop'])
section_sketch('BandInSec', W, -XT - 5)
cmd('solid.extrude', sketch='BandInSec', distance=f'{2 * XT + 10} mm', operation='new', body_name='BandIn', name='BandInX')
for sy in (1, -1): scoop_cut('BandIn', sy, W, f'BandInScoop{sy}')
cut('Band', ['BandIn'], name='BandHollow')
# flanges (captured joint, no screws): top flange under the deck border (|Y| 92.5-97.9), bottom flange on the pan
for sy in (1, -1):
    y0, y1 = sorted((sy * 92.5, sy * (YS - W + 0.01)))
    box(f'TopFl{sy}', -XT + R1, SC_X - 2.0, y0, y1, ZS - H - W, ZS - H); join('Band', [f'TopFl{sy}'])   # stops behind the drum scoop
    y0, y1 = sorted((sy * 31.6, sy * 47.0))
    box(f'BotFl{sy}', -XT + R1, XT - R1, y0, y1, ZB + 2.4, ZB + 2.4 + W); join('Band', [f'BotFl{sy}'])
    for k, x_ in enumerate((-60.0, 30.0)):          # locating pegs (front peg behind the drum scoop at X 46) up into deck-border holes (4.2)
        cyl(f'Peg{sy}{k}', x_, sy * 95.2, ZS - H, 'Z', 1.9, 3.5, 'join', ['Band'])
# belly flat goes to the pan: the skins start 0.4 outboard of the pan edge (pan |Y| <= 39.15)
_, _, TI = torso_chain(0.0)
PAN_HW = TI['bw'] - H
box('PanSlot', -150, 150, -(PAN_HW + REV), PAN_HW + REV, ZB - 5, ZB + 2.4 - 0.001); cut('Band', ['PanSlot'])
# vents: flush ribbed panels through the barrel and keel (one framed window a side, ribs at even pitch)
RIB_W = 1.2                   # 3 perimeters; with the cooling model's frame open fraction 0.90 the pitch is RIB_W / 0.10 = 12 -> n = span/12 - 1
def grille_y(target, tag, sy, x0, x1, z0, z1, nr):
    cmd('sketch.create', plane={'origin': ['0 mm', f'{sy * 60} mm', '0 mm'], 'x_dir': [1, 0, 0], 'y_dir': [0, 0, 1]}, name=tag + 'Sk')
    cmd('sketch.line', closed=True, points=[f2((x0, z0)), f2((x1, z0)), f2((x1, z1)), f2((x0, z1))])
    for i in (1, 2, 3, 4): cmd('sketch.fillet', point=f'l{i}.end', radius=f'{R2} mm')
    cmd('sketch.finish')
    cmd('solid.extrude', sketch=tag + 'Sk', distance='70 mm', distance2='70 mm', operation='new', body_name=tag, name=tag + 'X')
    for k in range(nr):
        x = x0 + (x1 - x0) * (k + 1) / (nr + 1)
        y0, y1 = sorted((sy * 60, sy * 140))
        box(f'{tag}Rib{k}', x - RIB_W / 2, x + RIB_W / 2, y0, y1, z0 - 10, z1 + 10)
    cut(tag, [f'{tag}Rib{k}' for k in range(nr)])
    cut(target, [tag])
VI, VE = DV['vents']['inlet'], DV['vents']['exhaust']
NR_IN = round((VI['x1'] - VI['x0']) * 0.10 / RIB_W) - 1; NR_EX = round((VE['x1'] - VE['x0']) * 0.10 / RIB_W) - 1
grille_y('Band', 'InletCut', 1, VI['x0'], VI['x1'], VI['z0'], VI['z1'], NR_IN)
grille_y('Band', 'ExhCut', -1, VE['x0'], VE['x1'], VE['z0'], VE['z1'], NR_EX)
# dark mesh behind each grille (the cooling model's dust mesh at the inlet, insect mesh at the exhaust): a 0.6 sheet on the
# band's inner surface, one cylindrical bend, adhesive-backed; it hides the interior
def mesh_behind(tag, sy, v):
    section_sketch(tag + 'OSec', W, v['x0'] - 3); cmd('solid.extrude', sketch=tag + 'OSec', distance=f"{v['x1'] - v['x0'] + 6} mm", operation='new', body_name=tag, name=tag + 'OX')
    section_sketch(tag + 'ISec', W + 0.6, v['x0'] - 4); cmd('solid.extrude', sketch=tag + 'ISec', distance=f"{v['x1'] - v['x0'] + 8} mm", operation='new', body_name=tag + 'I', name=tag + 'IX')
    cut(tag, [tag + 'I'])
    cmd('sketch.create', plane={'origin': ['0 mm', f'{sy * 60} mm', '0 mm'], 'x_dir': [1, 0, 0], 'y_dir': [0, 0, 1]}, name=tag + 'WSk')
    cmd('sketch.line', closed=True, points=[f2((v['x0'] - 3, v['z0'] - 3)), f2((v['x1'] + 3, v['z0'] - 3)), f2((v['x1'] + 3, v['z1'] + 3)), f2((v['x0'] - 3, v['z1'] + 3))])
    cmd('sketch.finish')
    cmd('solid.extrude', sketch=tag + 'WSk', distance='70 mm', distance2='70 mm', operation='new', body_name=tag + 'W', name=tag + 'WX')
    box(tag + 'Side', -200, 200, -200 if sy > 0 else 0, 0 if sy > 0 else 200, -200, 200); cut(tag + 'W', [tag + 'Side'])
    cmd('solid.combine', target=tag, tools=[tag + 'W'], operation='intersect', name=tag + 'Int')
mesh_behind('InletMesh', 1, VI); mesh_behind('ExhMesh', -1, VE)
# pdn2 battery posts (layout P_BAT+/-: X 16.9-28.9 and 61.9-73.9, Y 50-62, bottom Z -55.95) cut the belly round's inner face by
# up to 0.56: a local inner pocket 0.5 below the posts (wall >= 1.3 left), +Y skin only
for k, (xa_, xb_) in enumerate(((16.9, 28.9), (61.9, 73.9))):
    box(f'PostPocket{k}', xa_ - 1.0, xb_ + 1.0, 57.0, 62.5, -56.45, -50.0); cut('Band', [f'PostPocket{k}'])
for sy in (1, -1):            # pack strap slot (v7): 25 x 4 in the side flat
    ys0, ys1 = sorted((sy * (YS - 6), sy * (YS + 5)))
    box(f'StrapSlot{sy}', -84.5, -59.5, ys0, ys1, 40.0, 44.0); cut('Band', [f'StrapSlot{sy}'])
extract('BandL', 'Band', [(-150, 150, 0, 150, -100, 100)])
extract('BandR', 'Band', [(-150, 150, -150, 0, -100, 100)], keep=False)

# ======================= belly pan: 5052 3/32 sheet, flat between the skins, joggled tabs to the frame feet =======================
cmd('sketch.create', plane='XY', offset=f'{PAN_Z0} mm', name='PanSk')
cmd('sketch.line', closed=True, points=[f2((-104, -PAN_HW)), f2((104, -PAN_HW)), f2((104, PAN_HW)), f2((-104, PAN_HW))])
for i in (1, 2, 3, 4): cmd('sketch.fillet', point=f'l{i}.end', radius=f'{R1} mm')
cmd('sketch.finish')
cmd('solid.extrude', sketch='PanSk', distance=f'{PAN_T} mm', operation='new', body_name='BellyPan', name='PanX')
zt = FOOT['z'] - PAN_T        # tab underside
# Tab (round 3b, joggle.py): the land moves under the end plate onto its existing X 139 floor taps, ending at the plate's
# outer face. The land starts where the M4 clearance hole's edge is 2t + R (9.5 mm) from the upper bend, so the hole does not
# distort in bending: X_L = 139 - 2.25 - 9.53 = 127.2, a land flat of 18.25 (>= 4t). Two standard 45 deg air bends (1t inside
# radius) leave 15.6 mm of straight ramp (>= 4t). The ramp starts at X 109.5, 3.11 mm clear of the turned breakout's fuse
# holders, and passes under the floor foot; the frame bottom is one flat face at Z -46 over X 118.78..145.45, |Y| <= 24.
JOG, BEND_R = math.radians(45.0), PAN_T
X_L = FLOOR_TAP[0] - 2.25 - (2 * PAN_T + BEND_R)
x_t = X_L - BEND_R * math.tan(JOG / 2); x_b = x_t - (zt - PAN_Z0) / math.tan(JOG)      # underside sharp corners
dx_top = -PAN_T * math.sin(JOG) + PAN_T * math.tan(JOG / 2) * math.cos(JOG)            # top corners sit dx_top from them
for sx in (1, -1):
    xa = sx * 96.0; xe = sx * PLATE_X1
    pts = [(xa, PAN_Z0), (sx * x_b, PAN_Z0), (sx * x_t, zt), (xe, zt), (xe, zt + PAN_T), (sx * (x_t + dx_top), zt + PAN_T),
           (sx * (x_b + dx_top), PAN_Z0 + PAN_T), (xa, PAN_Z0 + PAN_T)]
    fil = {1: BEND_R + PAN_T, 2: BEND_R, 5: BEND_R + PAN_T, 6: BEND_R}                       # bend radii at the point index
    if sx < 0: pts = pts[::-1]; fil = {7 - i: r for i, r in fil.items()}
    xz_poly(f'PanTab{sx}Sk', pts, sorted(fil.items()))
    cmd('solid.extrude', sketch=f'PanTab{sx}Sk', distance='22 mm', distance2='22 mm', operation='new', body_name=f'PanTab{sx}', name=f'PanTab{sx}X')
    join('BellyPan', [f'PanTab{sx}'])
    for k, y_ in enumerate((-FLOOR_TAP[1], FLOOR_TAP[1])):     # on the plates' floor taps; the tab's flat land runs X 127.2..145.45
        hole('BellyPan', sx * FLOOR_TAP[0], y_, zt - 1, 'Z', 4.5, PAN_T + 2, f'PanH{sx}{k}')

# ======================= peripheral bay block: one plan outline x one crowned section, R16 shoulder =======================
P0 = [(x, -y) for x, y in PLAN] + [(x, y) for x, y in PLAN[::-1]]            # (-27.5,-100.3) (52,-100.3) (124,-67) (145.45,-67) (145.45,67) (124,67) (52,100.3) (-27.5,100.3)
cmd('sketch.create', plane='XY', offset='40 mm', name='BlockPlan')
cmd('sketch.line', closed=True, points=[f2(p) for p in P0])
for i, r in ((1, PLAN_R[1]), (2, PLAN_R[2]), (5, PLAN_R[2]), (6, PLAN_R[1])):
    cmd('sketch.fillet', point=f'l{i}.end', radius=f'{r} mm')
cmd('sketch.finish')
cmd('solid.extrude', sketch='BlockPlan', distance=f'{ZPK + 20 - 40} mm', operation='new', body_name='Block', name='BlockX')
zc_ = ZPK - RCR; yy = 130.0; zz = zc_ + math.sqrt(RCR ** 2 - yy ** 2)
cmd('sketch.create', plane='YZ', offset='-60 mm', name='CrownSk')
cmd('sketch.line', points=[f2((-yy, zz)), f2((-yy, ZS + H)), f2((yy, ZS + H)), f2((yy, zz))])
cmd('sketch.arc.three_point', start=f2((yy, zz)), through=f2((0, ZPK)), end=f2((-yy, zz)))
cmd('sketch.finish')
cmd('solid.extrude', sketch='CrownSk', distance='260 mm', operation='new', body_name='Crown', name='CrownX')
cmd('solid.combine', target='Block', tools=['Crown'], operation='intersect', name='BlockCrown')
def crown_z(y): return zc_ + math.sqrt(RCR ** 2 - y ** 2)
cmd('solid.fillet', edges=[[10.0, YS, crown_z(YS)]], radius=f'{RSH} mm', body='Block', name='BlockShoulderL', tangent_chain=True)
cmd('solid.fillet', edges=[[10.0, -YS, crown_z(YS)]], radius=f'{RSH} mm', body='Block', name='BlockShoulderR', tangent_chain=True)
cmd('solid.shell', faces=[[60.0, 0.0, ZS + H], [XB0, 0.0, 70.0]], thickness=f'{W} mm', body='Block', name='BlockShell')
# fence (fixed): below the split; hat (hinged): above it
extract('Fence', 'Block', [(-60, 160, -150, 150, ZS, ZSPLIT - H)])
extract('Hat', 'Block', [(-60, 160, -150, 150, ZSPLIT + H, 200)], keep=False)
# fence: neck grommet 30 x 15 (Z 54-69) in the front wall; rear sill and hinge post (in the pack gap |Y| < 11)
cmd('sketch.create', plane='YZ', offset=f'{XB1 - 5} mm', name='GrommetSk')
cmd('sketch.line', closed=True, points=[f2((-15, 54)), f2((15, 54)), f2((15, 69)), f2((-15, 69))])
for i in (1, 2, 3, 4): cmd('sketch.fillet', point=f'l{i}.end', radius='3 mm')
cmd('sketch.finish')
cmd('solid.extrude', sketch='GrommetSk', distance='10 mm', operation='cut', targets=['Fence'], name='GrommetCut')
box('RearSill', XB0, XB0 + W, -(YS - 1), YS - 1, 52.45, 55.0); join('Fence', ['RearSill'])
box('HingePost', XB0 - 4.0, XB0 - 0.1, -KNUCKLE_R, KNUCKLE_R, 52.45, ZPK); join('Fence', ['HingePost'])
box('PostFoot', XB0 - 4.0, -26.2, -KNUCKLE_R, 10.5, 52.45, 55.0); join('Fence', ['PostFoot'])
hole('Fence', -29.0, 7.0, 51.0, 'Z', 3.4, 6.0, 'PostFootH')        # 1 M3 into the deck rear strip (new tap), in the pack gap
for sy in (1, -1):            # front-wall feet on the front end frame's top, over its existing deck taps (138.95, +-56; M4)
    y0, y1 = sorted((sy * 51.5, sy * 60.5)); box(f'FrontFoot{sy}', 134.5, XB1 - W + 0.3, y0, y1, ZS, ZS + W); join('Fence', [f'FrontFoot{sy}'])
    hole('Fence', 138.95, sy * 56.0, ZS - 1, 'Z', 4.5, W + 2, f'FrontFootH{sy}')
cyl('FenceKnuckle', HINGE[0], -KNUCKLE_R, HINGE[1], 'Y', KNUCKLE_R, 2 * KNUCKLE_R, 'join', ['Fence'])
for sy in (1, -1):            # closing lugs (M3 heat-set insert) inside the side walls, behind the C1
    yin = 100.3 - 0.4625 * (66 - 52) - W
    y0, y1 = sorted((sy * 79.0, sy * (yin + 1.0)))
    box(f'Lug{sy}', 60.0, 72.0, y0, y1, ZSPLIT - H - 8.0, ZSPLIT - H); join('Fence', [f'Lug{sy}'])
    hole('Fence', 66.0, sy * 84.0, ZSPLIT - H - 8.5, 'Z', 4.0, 9, f'LugH{sy}')
# hat: hinge ears on the axis (|Y| 4.3-10.5) with a web to the rear edge; pin; fin inlet (+Y skirt, at pdn2's fin channels)
for sy in (1, -1):
    y0 = sy * (KNUCKLE_R + 0.8) if sy > 0 else -(3 * KNUCKLE_R)
    cyl(f'Ear{sy}', HINGE[0], (KNUCKLE_R + 0.8) if sy > 0 else -(3 * KNUCKLE_R), HINGE[1], 'Y', KNUCKLE_R, 2 * KNUCKLE_R - 0.8, 'new')
    box(f'EarWeb{sy}', HINGE[0], HINGE[0] + 8.0, *sorted((sy * (KNUCKLE_R + 0.8), sy * 3 * KNUCKLE_R)), ZPK - 4.0, ZPK)
    join(f'Ear{sy}', [f'EarWeb{sy}'])
    join('Hat', [f'Ear{sy}'])
for nm, d_ in (('PinBore', PIN_D + 0.1),):
    cyl(nm, HINGE[0], -3 * KNUCKLE_R - 1, HINGE[1], 'Y', d_ / 2, 6 * KNUCKLE_R + 2, 'new')
    cut('Hat', [nm], keep=True); cut('Fence', [nm])
cyl('HingePin', HINGE[0], -3 * KNUCKLE_R, HINGE[1], 'Y', PIN_D / 2, 6 * KNUCKLE_R, 'new')
cmd('sketch.create', plane={'origin': ['0 mm', '98 mm', '0 mm'], 'x_dir': [1, 0, 0], 'y_dir': [0, 0, 1]}, name='FinInSk')
FIN = dict(x0=-25.0, x1=46.0, z0=77.6, z1=93.6)
cmd('sketch.line', closed=True, points=[f2((FIN['x0'], FIN['z0'])), f2((FIN['x1'], FIN['z0'])), f2((FIN['x1'], FIN['z1'])), f2((FIN['x0'], FIN['z1']))])
for i in (1, 2, 3, 4): cmd('sketch.fillet', point=f'l{i}.end', radius=f'{R2} mm')
cmd('sketch.finish')
cmd('solid.extrude', sketch='FinInSk', distance='10 mm', distance2='10 mm', operation='new', body_name='FinIn', name='FinInX')
for k in range(5):
    x = FIN['x0'] + (FIN['x1'] - FIN['x0']) * (k + 1) / 6
    box(f'FinInRib{k}', x - 0.8, x + 0.8, 50, 140, 70, 100)
cut('FinIn', [f'FinInRib{k}' for k in range(5)]); cut('Hat', ['FinIn'])
# closing screw columns (M3 x 30 from the top into the fence lugs), skin-to-plate screws (4 M3), C1 seat land
for sy in (1, -1):
    cyl(f'Col{sy}', 66.0, sy * 84.0, ZSPLIT + H, 'Z', 4.5, ZPK - ZSPLIT - 2, 'join', ['Hat'])
    hole('Hat', 66.0, sy * 84.0, ZPK - 4.0, 'Z', 6.5, 10, f'ColCb{sy}')
    hole('Hat', 66.0, sy * 84.0, ZSPLIT - 5, 'Z', 3.4, 40, f'ColH{sy}')
for (x_, y_) in ((-12.0, 60.0), (-12.0, -60.0), (84.0, 40.0), (84.0, -8.0)):
    cyl(f'SkinBoss{x_:.0f}{y_:.0f}', x_, y_, HAT_PLATE[1] + 0.1, 'Z', 4.5, ZPK - W - HAT_PLATE[1] + 0.4, 'join', ['Hat'])
    hole('Hat', x_, y_, ZPK - 6.0, 'Z', 3.4, 10, f'SkinH{x_:.0f}{y_:.0f}')
    hole('Hat', x_, y_, ZPK - 3.2, 'Z', 6.5, 5, f'SkinCb{x_:.0f}{y_:.0f}')
SEAT_Z = ZPK + 0.6
cmd('sketch.create', plane='XY', offset=f'{HAT_PLATE[1] + 0.5} mm', name='SeatSk')
cmd('sketch.line', closed=True, points=[f2((C1[0] - 29.8, C1[1] - 27.8)), f2((C1[0] + 29.8, C1[1] - 27.8)), f2((C1[0] + 29.8, C1[1] + 29.8)), f2((C1[0] - 29.8, C1[1] + 29.8))])
for i in (1, 2, 3, 4): cmd('sketch.fillet', point=f'l{i}.end', radius=f'{R2} mm')
cmd('sketch.finish')
cmd('solid.extrude', sketch='SeatSk', distance=f'{SEAT_Z - HAT_PLATE[1] - 0.5} mm', operation='new', body_name='Seat', name='SeatX')
box('SeatClip', 60, 160, -W_FRONT, 0, 0, 200)     # the land stays inside the block side
cmd('solid.combine', target='Seat', tools=['SeatClip'], operation='intersect', name='SeatClipInt')
join('Hat', ['Seat'])
C1H = json.load(open('/home/sunil/git/oddstride/tinfox/solidcraft/lidars.json'))['models']['C1']['holes']
for k, a in enumerate(C1H['angles_deg']):
    r_ = C1H['pitch'] / math.sqrt(2); xx, yy_ = C1[0] - r_ * math.sin(math.radians(a)), C1[1] + r_ * math.cos(math.radians(a))
    hole('Hat', xx, yy_, ZPK - 8, 'Z', 2.7, 12, f'C1H{k}')
box('C1Notch', C1[0] - 32.0, C1[0] - 20.0, C1[1] - 6, C1[1] + 6, ZPK - 8, SEAT_Z + 1); cut('Hat', ['C1Notch'])
# hat plate (5052, layout) under the skin: outline follows the skin inside (|Y| <= 76 rear, 56 front), GNSS window
cmd('sketch.create', plane='XY', offset=f'{HAT_PLATE[0]} mm', name='HatPlateSk')
cmd('sketch.line', closed=True, points=[f2(p) for p in [(-26.5, -76), (60, -76), (100, -56), (142.0, -56), (142.0, 56), (100, 56), (60, 76), (-26.5, 76)]])
for i in (1, 2, 5, 6): cmd('sketch.fillet', point=f'l{i}.end', radius='20 mm')
cmd('sketch.finish')
cmd('solid.extrude', sketch='HatPlateSk', distance=f'{HAT_PLATE[1] - HAT_PLATE[0]} mm', operation='new', body_name='HatPlate', name='HatPlateX')
box('GnssWin', 100.0, 125.0, 30.0, 57.0, 90, 100); cut('HatPlate', ['GnssWin'])
# reserves in the bay (hidden in renders): GNSS patch front-left under the skin, sub-GHz radio on the +Y fence wall
box('GnssReserve', 100.0, 125.0, 30.0, 55.0, 90.6, 96.6)
box('SubGhzReserve', 72.0, 122.0, 54.6, 64.6, 60.0, 74.0)

# ======================= neck: loft of crowned, leaning sections (derive_v8.json) =======================
def station_pts(s, w, zcut=None):
    lean = math.radians(s['lean'])
    nx, nz = -math.cos(lean), math.sin(lean)
    p0 = (s['yb'] + w * nx, s['zb'] + w * nz); d = (math.sin(lean), math.cos(lean))
    zb = (s['zb'] + w) if zcut is None else zcut
    br = (p0[0] + d[0] * (zb - p0[1]) / d[1], zb)
    zc, r = s['zp'] - RCR, RCR - w
    px, pz = p0[0], p0[1] - zc
    b = px * d[0] + pz * d[1]; c = px * px + pz * pz - r * r
    t = -b + math.sqrt(b * b - c); tr = (p0[0] + t * d[0], p0[1] + t * d[1])
    pk = (0.0, zc + r)
    return [(-br[0], zb), br, tr, pk, (-tr[0], tr[1])], [max(s['rb'] - w, 0.5), max(s['rs'] - w, 0.5)]
def station_sketch(name, s, w, zcut=None):
    pts, rr = station_pts(s, w, zcut)
    bl, br, tr, pk, tl = pts
    cmd('sketch.create', plane='YZ', offset=f"{s['x']:.4f} mm", name=name)
    cmd('sketch.line', points=[f2(bl), f2(br)]); cmd('sketch.line', points=[f2(br), f2(tr)])
    cmd('sketch.arc.three_point', start=f2(tr), through=f2(pk), end=f2(tl))
    cmd('sketch.line', points=[f2(tl), f2(bl)])
    for p, r in (('l1.end', rr[0]), ('l2.end', rr[1]), ('a1.end', rr[1]), ('l3.end', rr[0])):
        cmd('sketch.fillet', point=p, radius=f'{r:.4f} mm')
    cmd('sketch.finish')
ST = [dict(x=s['x'], zp=s['zp'], zb=s['zb'], yb=s['yb'], lean=s['lean'], rs=RSH, rb=R1) for s in DV['stations']]
for i, s in enumerate(ST): station_sketch(f'NeckSt{i}', s, 0.0)
cmd('solid.loft', sections=[{'sketch': f'NeckSt{i}'} for i in range(len(ST))], operation='new', body_name='Neck', name='NeckLoft')
for i, s in enumerate(ST):
    s2 = dict(s, x=s['x'] + (-3.0 if i == 0 else (3.0 if i == len(ST) - 1 else 0.0)))
    station_sketch(f'NeckIn{i}', s2, W, s['zb'] - 30)
cmd('solid.loft', sections=[{'sketch': f'NeckIn{i}'} for i in range(len(ST))], operation='new', body_name='NeckIn', name='NeckInLoft')
NS = [(NECK_X0, NECK_UNDER[0][1])] + NECK_UNDER[1:-1] + [(XFB, NECK_UNDER[-1][1]), (XFB, 200.0), (NECK_X0, 200.0)]
xz_poly('NeckSideSk', NS, [(1, NECK_FIL[0]), (2, NECK_FIL[1]), (3, NECK_FIL[2])])
cmd('solid.extrude', sketch='NeckSideSk', distance='130 mm', distance2='130 mm', operation='new', body_name='NeckSide', name='NeckSideX')
cmd('solid.combine', target='Neck', tools=['NeckSide'], operation='intersect', name='NeckSideInt')
cut('Neck', ['NeckIn'], name='NeckHollow')
for (x_, y_) in ((165.0, 12.0), (250.0, -12.0)):     # neck to the sensor plate's top tabs: 2 M3
    hole('Neck', x_, y_, ztop(x_) - 4.0, 'Z', 6.5, 10, f'NeckCb{x_:.0f}')
    hole('Neck', x_, y_, ztop(x_) - 20, 'Z', 3.4, 20, f'NeckH{x_:.0f}')

# ======================= head: tapered wedge on the rising top line =======================
HS0 = dict(x=XH0, zp=ztop(XH0), zb=ZBH - 20, yb=HW, lean=0.0, rs=RSH, rb=R1)
XHF = 400.0
HS1 = dict(x=XHF, zp=ztop(XHF), zb=ZBH - 20, yb=HW + (HW_FACE - HW) * (XHF - XH0) / (Ft[0] - XH0), lean=0.0, rs=RSH, rb=R1)
station_sketch('HeadSt0', HS0, 0.0); station_sketch('HeadSt1', HS1, 0.0)
cmd('solid.loft', sections=[{'sketch': 'HeadSt0'}, {'sketch': 'HeadSt1'}], operation='new', body_name='HeadShell', name='HeadLoft')
PROF = [(XH0, ZBH), Cb, Ct, Ft, (XH0, ztop(XH0))]
poly('HeadSideSk', 'XZ', [(x_, -z_) for x_, z_ in PROF], [(1, R1), (2, R1), (3, R1), (5, R1)])
cmd('solid.extrude', sketch='HeadSideSk', distance='130 mm', distance2='130 mm', operation='new', body_name='HeadSide', name='HeadSideX')
cmd('solid.combine', target='HeadShell', tools=['HeadSide'], operation='intersect', name='HeadSideInt')
def face_block(name, o, fn, hw, target='HeadShell', rr=R1):
    cmd('sketch.create', plane={'origin': [f'{o[0]:.6f} mm', '0 mm', f'{o[1]:.6f} mm'], 'x_dir': [0, 1, 0], 'y_dir': [fn[0], 0, fn[1]]}, name=name + 'Sk')
    cmd('sketch.line', closed=True, points=[f2((-hw - 30, -250)), f2((hw + 30, -250)), f2((hw, 0)), f2((-hw, 0))])
    for i in (2, 3): cmd('sketch.fillet', point=f'l{i}.end', radius=f'{rr} mm')
    cmd('sketch.finish')
    cmd('solid.extrude', sketch=name + 'Sk', distance='250 mm', distance2='250 mm', operation='new', body_name=name, name=name + 'X')
    cmd('solid.combine', target=target, tools=[name], operation='intersect', name=name + 'Int')
FMID = axP(24, 10.0)
CHN = (-dlo[1], dlo[0])
face_block('BrowBlk', FMID, ax, HW_FACE)
face_block('ChinBlk', Ct, CHN, HW_FACE + 2.0)
# inner solid: the same construction offset by the wall (sections, side profile, faces), subtracted
def offset_poly(pts, d):
    n = len(pts); area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n)) / 2
    sg = 1 if area > 0 else -1
    L = []
    for i in range(n):
        a_, b_ = pts[i], pts[(i + 1) % n]; tx, tz = b_[0] - a_[0], b_[1] - a_[1]; l_ = math.hypot(tx, tz)
        nin = (-tz / l_ * sg, tx / l_ * sg)
        L.append(((a_[0] + d * nin[0], a_[1] + d * nin[1]), (tx, tz)))
    out = []
    for i in range(n):
        (p1, d1), (p2, d2) = L[i - 1], L[i]
        den = d1[0] * d2[1] - d1[1] * d2[0]
        t = ((p2[0] - p1[0]) * d2[1] - (p2[1] - p1[1]) * d2[0]) / den
        out.append((p1[0] + t * d1[0], p1[1] + t * d1[1]))
    return out
HSi0 = dict(HS0, x=XH0 + W); HSi1 = dict(HS1, x=XHF + 5)
station_sketch('HeadIn0', HSi0, W); station_sketch('HeadIn1', HSi1, W)
cmd('solid.loft', sections=[{'sketch': 'HeadIn0'}, {'sketch': 'HeadIn1'}], operation='new', body_name='HeadIn', name='HeadInLoft')
PROFI = offset_poly(PROF, W)
poly('HeadSideInSk', 'XZ', [(x_, -z_) for x_, z_ in PROFI], [(1, R1 - W), (2, R1 - W), (3, R1 - W), (5, R1 - W)])
cmd('solid.extrude', sketch='HeadSideInSk', distance='130 mm', distance2='130 mm', operation='new', body_name='HeadSideIn', name='HeadSideInX')
cmd('solid.combine', target='HeadIn', tools=['HeadSideIn'], operation='intersect', name='HeadSideInInt')
face_block('BrowBlkIn', add(FMID, ax, -W), ax, HW_FACE - W, 'HeadIn', R1 - W)
face_block('ChinBlkIn', add(Ct, CHN, -W), CHN, HW_FACE + 2.0 - W, 'HeadIn', R1 - W)
cut('HeadShell', ['HeadIn'], name='HeadHollow')
# L2 bore (3 mm air round the base, open to the head: the annulus is the outlet), camera window, pane
cmd('solid.cylinder', radius=f'{RBORE} mm', height='60 mm', base=[f'{axP(-3.175 - 6, 0)[0]:.4f} mm', '0 mm', f'{axP(-3.175 - 6, 0)[1]:.4f} mm'],
    axis=[ax[0], 0, ax[1]], operation='cut', targets=['HeadShell'], name='L2Bore')
def win_sketch(name, hw, hh, rr, c_):
    cmd('sketch.create', plane={'origin': [f'{c_[0]:.6f} mm', '0 mm', f'{c_[1]:.6f} mm'], 'x_dir': [0, 1, 0], 'y_dir': [WUP[0], 0, WUP[1]]}, name=name)
    cmd('sketch.line', closed=True, points=[f2((-hw, -hh)), f2((hw, -hh)), f2((hw, hh)), f2((-hw, hh))])
    for i in (1, 2, 3, 4): cmd('sketch.fillet', point=f'l{i}.end', radius=f'{rr} mm')
    cmd('sketch.finish')
win_sketch('WinSk', WIN_HW - 1.5, WIN_HH - 1.5, R2 - 1.5, WC)
cmd('solid.extrude', sketch='WinSk', distance='8 mm', distance2='8 mm', operation='cut', targets=['HeadShell'], name='WindowCut')
win_sketch('PaneSk', WIN_HW, WIN_HH, R2, WC)
cmd('solid.extrude', sketch='PaneSk', distance='-1.2 mm', operation='new', body_name='VisorPane', name='PaneX')
cut('HeadShell', ['VisorPane'], keep=True, name='PaneSeat')
# back wall: plate + harness slot; guard leg holes in the brow face
box('HeadBackSlot', XH0 - 2, XH0 + W + 2, -12, 12, 25.0, 98.0); cut('HeadShell', ['HeadBackSlot'])
for sy in (1, -1):
    p_ = axP(10.0, GR)
    cmd('solid.cylinder', diameter=f'{GD + 0.6} mm', height='30 mm', base=[f'{p_[0]:.4f} mm', f'{sy * GY:.4f} mm', f'{p_[1]:.4f} mm'],
        axis=[ax[0], 0, ax[1]], operation='cut', targets=['HeadShell'], name=f'GuardHole{sy}')
# hatch over the Orange Pi (removable cover): the head's top behind the L2 bore, split on reveals
XHATCH = 340.0
extract('HeadHatch', 'HeadShell', [(XH0 - 5, XHATCH - H, -150, 150, 90.0 + H, 200)])
box('HatchGap', XH0 - 5, XHATCH + H, -150, 150, 90.0 - H, 200); cut('HeadShell', ['HatchGap'])
def wall_land(name, sy, x0, x1, yi, yw, zt, hi=4.0):
    """Screw land grown from the shell's side wall: flat top at zt, 45 deg underside (prints without support; straight-tool
    reachable from a 45 deg setup), hi deep at its inner face."""
    pts = [(sy * yi, zt), (sy * yw, zt), (sy * yw, zt - hi - (yw - yi)), (sy * yi, zt - hi)]
    poly(name + 'Sk', 'YZ', pts, offset=x0)
    cmd('solid.extrude', sketch=name + 'Sk', distance=f'{x1 - x0} mm', operation='new', body_name=name, name=name + 'X')
    join('HeadShell', [name])
# hatch inlet over the Pi fan (flush ribbed, sized in cooling_head.py), M3 to the shell lugs
HIN = json.load(open(HERE + 'cooling_head.json'))['inlet_panel']
cmd('sketch.create', plane='XY', offset='90 mm', name='HatchInSk')
cmd('sketch.line', closed=True, points=[f2((HIN['x0'], HIN['y0'])), f2((HIN['x1'], HIN['y0'])), f2((HIN['x1'], HIN['y1'])), f2((HIN['x0'], HIN['y1']))])
for i in (1, 2, 3, 4): cmd('sketch.fillet', point=f'l{i}.end', radius=f'{R2} mm')
cmd('sketch.finish')
cmd('solid.extrude', sketch='HatchInSk', distance='30 mm', operation='new', body_name='HatchIn', name='HatchInX')
for k in range(3):
    y = HIN['y0'] + (HIN['y1'] - HIN['y0']) * (k + 1) / 4
    box(f'HatchRib{k}', 280, 320, y - 0.8, y + 0.8, 80, 130)
cut('HatchIn', [f'HatchRib{k}' for k in range(3)]); cut('HeadHatch', ['HatchIn'])
for sy in (1, -1):            # hatch: 2 M3 into shell lugs (flat lands at the hatch gap, M3 heat-set inserts)
    hole('HeadHatch', XHATCH - 9, sy * 45.0, ztop(XHATCH - 9) - 4, 'Z', 6.5, 10, f'HatchCb{sy}')
    hole('HeadHatch', XHATCH - 9, sy * 45.0, 80, 'Z', 3.4, 40, f'HatchH{sy}')
    wall_land(f'HatchLug{sy}', sy, XHATCH - 14.5, XHATCH - 3.5, 39.0, 56.6, 90.0 - H)
    hole('HeadShell', XHATCH - 9, sy * 45.0, 90.0 - H - 6.0, 'Z', 4.0, 7.0, f'HatchIns{sy}')

# ======================= L2 (true envelope) or blank cap; bracket; guard bail =======================
# built at the origin (axis +Z, local X = -r), then turned and moved to the mounting face centre
if not CAP:
    cyl('L2Base', 0, 0, 0, 'Z', 37.5, 1.5); cyl('L2BaseBody', 0, 0, 1.4, 'Z', 35.8, 22.2); join('L2Base', ['L2BaseBody'])
    cyl('L2Head', 0, 0, 24.4, 'Z', 36.6, 65.0 - 24.4)
    cmd('solid.fillet', edges=[[36.6, 0, 65.0]], radius='7 mm', body='L2Head', name='L2HeadTop')
    # U window band 32 wide over the top: recess 1.6 deep on the sides, the top dipped 5 (drawing: 65 -> 60)
    box('L2Slot', -60, 60, -16, 16, 30.0, 80); cyl('L2Keep', 0, 0, 24.0, 'Z', 35.0, 36.0)
    cut('L2Slot', ['L2Keep'])
    box('L2SlotLow', -60, 60, -60, 60, 0, 30.0); cut('L2Slot', ['L2SlotLow'])
    cmd('solid.combine', target='L2Slot', tools=['L2Head'], operation='intersect', keep_tools=True, name='L2WinInt')
    cmd('body.rename', body='L2Slot', name='L2Window')
    box('L2Cut', -60, 60, -16, 16, 30.0, 80); cyl('L2Keep2', 0, 0, 24.0, 'Z', 35.0, 36.0); cut('L2Cut', ['L2Keep2'])
    box('L2CutLow', -60, 60, -60, 60, 0, 30.0); cut('L2Cut', ['L2CutLow'])
    cut('L2Head', ['L2Cut'])
    box('L2WinTrim', -60, 60, -60, 60, 60.0, 80); cut('L2Window', ['L2WinTrim'])
    to_l2(['L2Base', 'L2Head', 'L2Window'])
else:
    cyl('BlankCap', 0, 0, 0, 'Z', 38.0, 24.0)
    cmd('solid.fillet', edges=[[38.0, 0, 24.0]], radius='12 mm', body='BlankCap', name='CapTop')
    to_l2(['BlankCap'])
# L2 / guard bracket: 5052 3.175 flat in the mounting plane behind the L2 (s -3.175..0): 4 M3 for the L2 (PCD 51),
# 2 M4 into the bail's tapped leg ends, 4 M3 to the sensor plate's two tabs
cmd('sketch.create', plane='XY', name='BrkSk')
cmd('sketch.line', closed=True, points=[f2((-34.0, -GY - 7)), f2((-GR + 8.0, -GY - 7)), f2((-GR + 8.0, GY + 7)), f2((-34.0, GY + 7))])
for i in (1, 2, 3, 4): cmd('sketch.fillet', point=f'l{i}.end', radius=f'{R1} mm')
cmd('sketch.finish')
cmd('solid.extrude', sketch='BrkSk', distance=f'{-TP} mm', operation='new', body_name='L2Bracket', name='BrkX')
for k, a_ in enumerate([22.5 + 90 * i for i in range(4)]):
    hole('L2Bracket', 25.5 * math.cos(math.radians(a_)), 25.5 * math.sin(math.radians(a_)), -TP - 1, 'Z', 3.4, TP + 2, f'BrkL2H{k}')
for sy in (1, -1): hole('L2Bracket', -GR, sy * GY, -TP - 1, 'Z', 4.5, TP + 2, f'BrkGH{sy}')
hole('L2Bracket', 0, 0, -TP - 1, 'Z', 30.0, TP + 2, 'BrkCable')
to_l2(['L2Bracket'])
# bail: one bent rod (pipe along a U path in the plane r = GR, local X = -GR)
cmd('sketch.create', plane={'origin': [f'{-GR} mm', '0 mm', '0 mm'], 'x_dir': [0, 0, 1], 'y_dir': [0, 1, 0]}, name='BailPath')
cmd('sketch.line', points=[f2((0.0, -GY)), f2((GS, -GY)), f2((GS, GY)), f2((0.0, GY))])
cmd('sketch.fillet', point='l1.end', radius=f'{GBEND} mm'); cmd('sketch.fillet', point='l2.end', radius=f'{GBEND} mm')
cmd('sketch.finish')
cmd('solid.pipe', path_sketch='BailPath', path=['l1', 'a1', 'l2', 'a2', 'l3'], diameter=f'{GD} mm', operation='new', body_name='GuardBail', name='BailPipe')
to_l2(['GuardBail'])

# ======================= sensor plate (5052 1/8), camera, Orange Pi, reserves =======================
ct, st_ = math.cos(math.radians(TILT)), math.sin(math.radians(TILT)); nF, uP = (ct, -st_), (st_, ct)
def camP(u, v): return (LENS[0] + u * nF[0] + v * uP[0], LENS[1] + u * nF[1] + v * uP[1])
def tilted_box(name, u0, u1, v0, v1, y0, y1):
    xz_poly(name + 'Sk', [camP(u0, v0), camP(u1, v0), camP(u1, v1), camP(u0, v1)])
    cmd('solid.extrude', sketch=name + 'Sk', distance=f'{y1} mm', distance2=f'{-y0} mm', operation='new', body_name=name, name=name + 'X')
tilted_box('CamReserve', -CAM_D, 0.0, -CAM_H / 2, CAM_H / 2, -CAM_W / 2, CAM_W / 2)
tilted_box('CamTabU', -CAM_D - CAM_F - TPL, -CAM_D - CAM_F, 1.0, CAM_H / 2, 0.0, CAM_W / 2)
tilted_box('CamTabL', -CAM_D - CAM_F - TPL, -CAM_D - CAM_F, -CAM_H / 2, -1.0, -CAM_W / 2, 0.0)
fe = [camP(-CAM_D - CAM_F - TPL, CAM_H / 2), camP(-CAM_D - CAM_F - TPL, -CAM_H / 2)]
be = [axP(-TP, 34.0), axP(-TP, -24.0)]          # bracket tab bend line (s = -3.175)
PLATE = [(146.0, ztop(146.0) - 5.5), (146.0, RB_TOP + 0.5), (RB_S0 + 0.1, RB_TOP + 0.5), (RB_S0 + 0.1, RB_SLOT), (176.0, RB_SLOT), (181.0, 49.0), (200.0, 60.6), (256.0, 60.6),
         (272.0, 47.0), (281.0, 30.0), fe[1], fe[0], be[1], be[0], (318.0, OPI_PCB[0] - 8.2), (279.0, OPI_PCB[0] - 8.2),
         (268.0, ztop(268.0) - 5.5)]
xz_poly('PlateSk', PLATE)
cmd('solid.extrude', sketch='PlateSk', distance=f'{TPL / 2} mm', distance2=f'{TPL / 2} mm', operation='new', body_name='SensorPlate', name='PlateX')
def l2tab(name, r0, r1, y0, y1):
    xz_poly(name + 'Sk', [axP(-TP - TPL, r0), axP(-TP, r0), axP(-TP, r1), axP(-TP - TPL, r1)])
    cmd('solid.extrude', sketch=name + 'Sk', distance=f'{y1} mm', distance2=f'{-y0} mm', operation='new', body_name=name, name=name + 'X')
l2tab('BrkTabU', 1.0, 34.0, 0.0, 34.0); l2tab('BrkTabL', -24.0, -1.0, -34.0, 0.0)
zt_ = OPI_PCB[0] - 8.2
for nm, x0, x1, y0, y1, z0, z1 in (('NeckTabA', 158, 172, TPL / 2, 22, ztop(165) - 5.5 - TPL, ztop(165) - 5.5), ('NeckTabB', 243, 257, -22, -TPL / 2, ztop(250) - 5.5 - TPL, ztop(250) - 5.5),
                                    ('OpiTabA', 300.0, 316.0, TPL / 2, 50.0, zt_, zt_ + TPL), ('OpiTabB', 284.0, 300.0, -50.0, -TPL / 2, zt_, zt_ + TPL)):
    box(nm, x0, x1, y0, y1, z0, z1)
join('SensorPlate', ['NeckTabA', 'NeckTabB', 'CamTabU', 'CamTabL', 'BrkTabU', 'BrkTabL', 'OpiTabA', 'OpiTabB'], name='PlateTabs')
# root block (6061, machined): the plate's root sits in its slot on the frame's cradle pad. The guard strike (575 N,
# ~89 mm from the pad: 53 N m nose-up) is carried by the plate's bottom edge bearing on the slot floor at the rear and the
# front cross bolt in shear; the block's rear edge bears on the pad and its front screw pair takes the tension. Bent
# sheet tabs cannot carry that prying load. Straight-tool access: slot and vertical holes from +Z, cross holes from +Y.
box('RootBlock', RB_X[0], RB_X[1], -RB_HY, RB_HY, PAD_Z1, RB_TOP)
box('RootSlot', RB_S0, RB_X[1] + 1, -TPL / 2 - 0.1, TPL / 2 + 0.1, RB_SLOT, RB_TOP + 1); cut('RootBlock', ['RootSlot'])
for x_ in RB_VX:
    for sy in (1, -1):
        hole('RootBlock', x_, sy * RB_VY, PAD_Z1 - 1, 'Z', 4.5, RB_TOP - PAD_Z1 + 2, f'RootV{x_:.0f}{sy}')
for x_ in RB_CX:
    for t_ in ('RootBlock', 'SensorPlate'):
        hole(t_, x_, -RB_HY - 1, RB_CZ, 'Y', 4.5, 2 * RB_HY + 2, f'RootC{t_[:2]}{x_:.0f}')
# Orange Pi Zero 3W + fan kit (reserve) on 2 M2.5 standoffs (maker's thread) from the plate's Pi tabs
ox, oy = OPI_C
box('OpiBoard', ox - 16.0, ox + 16.0, oy - 32.5, oy + 32.5, OPI_PCB[0], OPI_PCB[1])
box('OpiCooler', ox - 12.0, ox + 12.0, oy - 15.0, oy + 15.0, OPI_PCB[1], OPI_PCB[1] + OPI_COOL)
box('OpiCsi', ox + 6.0, ox + 15.0, oy - 28.5, oy + 28.5, OPI_PCB[0] - 2.5, OPI_PCB[0])
for sy in (1, -1): cyl(f'OpiStandoff{sy}', ox + sy * 11.5, sy * 29.0, zt_ + TPL, 'Z', 2.5, OPI_PCB[0] - zt_ - TPL, 'new')
# head shell to the plate: the Pi tabs run out to |Y| 50 and sit on two shell bosses (flat lands, M3 heat-set inserts);
# one M3 each from above (hatch off, straight down past the board edge |Y| 32.5)
for sy, xs in ((1, 306.0), (-1, 292.0)):
    hole('SensorPlate', xs, sy * 44.0, zt_ - 1, 'Z', 3.4, TPL + 2, f'ShellScrewH{sy}')
    wall_land(f'ShellBoss{sy}', sy, xs - 6.0, xs + 6.0, 38.5, 58.0, zt_ - 0.1)   # 58: into the tapering wall (inner 57.3 at X 286)
    hole('HeadShell', xs, sy * 44.0, zt_ - 8.0, 'Z', 4.0, 8.0, f'ShellIns{sy}')

# ======================= C1 (hat seat) envelope, colours, exports =======================
box('C1Base', C1[0] - C1_BASE / 2, C1[0] + C1_BASE / 2, C1[1] - C1_BASE / 2, C1[1] + C1_BASE / 2, SEAT_Z, SEAT_Z + C1_H)
cmd('solid.cylinder', radius=f'{C1_ROT[0]} mm', height=f'{C1_ROT[1]} mm', base=[f'{C1[0]} mm', f'{C1[1]} mm', f'{SEAT_Z + C1_H} mm'], axis='Z', operation='new', body_name='C1Rotor', name='C1RotX')
COL = [('BandL', DARK), ('BandR', DARK), ('BellyPan', '#3a3d40'), ('Fence', LIGHT), ('Hat', LIGHT), ('HatPlate', AL), ('HingePin', STEEL), ('Neck', LIGHT),
       ('HeadShell', LIGHT), ('HeadHatch', LIGHT), ('VisorPane', GLASS), ('L2Bracket', AL), ('GuardBail', STEEL), ('SensorPlate', AL), ('RootBlock', AL), ('InletMesh', '#17191b'), ('ExhMesh', '#17191b'),
       ('CamReserve', '#1d2a22'), ('OpiBoard', '#2d5a3a'), ('OpiCooler', '#202224'), ('OpiCsi', '#c9b27a'), ('C1Base', '#2a2c2e'), ('C1Rotor', '#151617'),
       ('GnssReserve', '#c9a227'), ('SubGhzReserve', '#3a6ea5')] + ([('L2Base', '#3b3e42'), ('L2Head', '#d4d5d2'), ('L2Window', '#0d0f11')] if not CAP else [('BlankCap', LIGHT)])
for b_, col in COL: cmd('appearance.assign', bodies=[b_], color=col)
cmd('browser.visibility', visible=False, folder='sketches')
HIDE = ['CamReserve', 'GnssReserve', 'SubGhzReserve', 'OpiCsi']
cmd('browser.visibility', visible=False, items=HIDE)
if not CAP:
    for b_, _ in COL + [('OpiStandoff1', 0), ('OpiStandoff-1', 0)]:
        cmd('file.export', path=HERE + f'out/{b_}.stl', bodies=[b_], chord=0.1)
OUT = dict(O=[XO, ZO], BETA=BETA, M=[round(MX, 3), round(MZ, 3)], ZPK=ZPK, KTOP=round(KTOP, 5), ZBH=round(ZBH, 2), XH0=XH0, XFB=XFB,
           PROF=[[round(a, 2), round(b, 2)] for a, b in PROF], WC=[round(v, 2) for v in WC], LENS=[round(v, 3) for v in LENS], TILT=round(TILT, 3),
           HINGE=HINGE, ZSPLIT=ZSPLIT, C1=C1, SEAT_Z=SEAT_Z, PLAN=PLAN, W_FRONT=W_FRONT, guard=dict(GS=GS, GR=GR, GY=GY, GD=GD, GBEND=GBEND),
           OPI=dict(c=OPI_C, pcb=OPI_PCB, cooler=OPI_COOL), FIN=FIN, PAN_HW=round(PAN_HW, 2), stations=DV['stations'], vents=DV['vents'],
           RBORE=RBORE, plate=[[round(a, 2), round(b, 2)] for a, b in PLATE], HATCH_X=XHATCH, L2_ROT=L2_ROT)
json.dump(dict(meta=dict(material='ASA'), commands=C), open(HERE + f'body_v8{"_cap" if CAP else ""}{"" if BETA == 30.0 else "_b%g" % BETA}.json', 'w'), indent=1)
if not CAP and BETA == 30.0: json.dump(OUT, open(HERE + 'body_v8_params.json', 'w'), indent=1)
print(json.dumps({k: OUT[k] for k in ('O', 'BETA', 'ZBH', 'PROF', 'LENS', 'TILT')}))
