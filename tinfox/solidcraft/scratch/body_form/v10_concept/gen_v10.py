"""Tinfox body v10 concept (Round 4): sleek low-slung sculpted body (ZT=95.98, board-limited, 44.8 mm below packs) with
low widest chine crease (Z_CHINE=16.0), tucked belly, 4.2-deg inward-leaning flanks, continuous R1=18 mm shoulder round
into a flat utility top, G1 tangent S-curve plan taper (no straight chamfers), one straight horizontal Skin/Shell split
at Z=72.0/72.4, sculpted lofted neck carrying an accurate Unitree L2 ahead of the front limbs, belly stereo camera,
flat front/rear covers, full-length flush T-tracks & low blocks, plus finished C1 build with front-right shoulder pad
and flush front blanking cap.
usage: gen_v10.py [cap]  -> body_v10.json + l2_only.json (L2 build) / body_v10_cap.json (C1 build); body_v10_params.json"""
import os
import json, math, sys
A = sys.argv[1:]
CAP = 'cap' in A
HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
LAY = json.load(open('/home/sunil/git/oddstride/tinfox/solidcraft/scratch/layout_2deck/layout_belly_top.json'))
# ---------------- chassis length (parametric): unchanged DL, YS, bottom panel & keel, internals & legs
DL = float(A[A.index('--dl') + 1]) if '--dl' in A else 56.7
SH = DL / 2
def LX(x): return x - SH                     # layout X -> v9 X
FI = 132.45 + SH; FO = FI + 13.0            # front end-frame inner / outer face (160.80 / 173.80)
HIP = 221.9 + SH                             # 250.25
RY = 68.0
ZS = 49.25                                   # end-frame top = rear deck underside
PF, PT = LX(-28.0), 140.8                    # pack front (-56.35), pack top (140.8)
W = 2.4                                      # ASA wall
# ---------------- radius family (elegant-part-design section 4)
R1, R2, R3 = 18.0, 8.0, 1.0                 # R1: primary shoulder; R2: neck/pad/cap blends; R3: edge breaks
R_E = R1
REV = 0.8; H = REV / 2                       # reveal at every split
YS = 100.3                                   # widest horizontal chine half-width: fans 97.9 + 2.4 wall (Z_CHINE = 16.0)
Z_CHINE = 16.0                               # widest horizontal crease low on the body (above fans 14.55 & internal web 15.1)
LEAN_DEG = 4.2                               # inward flank tumblehome above Z_CHINE (clears UpperPlate 95.0 at Z=50.9 & OpiPull 90.0 at Z=83.4)
T_LEAN = math.tan(math.radians(LEAN_DEG))
ZSK = 72.0                                   # straight horizontal Skin/Shell split (above Logic 70.95 & OpiHdr 66.55; leaves 23.6 mm Shell > R1=18)
ZSB = ZSK + H                                # 72.4
CAPX = FI - (132.45 - 92.9)
XSK = CAPX - 2.0                             # 119.25: full-height lower skin ends 2 behind roll rear cap
Z_SKIRT = 51.65                              # straight horizontal lower edge over front roll motors (Z <= 45.5) and upper plate (50.9)
# ---------------- board-limited flat top height ZT (NO lidar term)
Z_HDR = 83.6 + W                             # 86.0: Orange Pi header pull (66.55 + 16.85 + 0.2) + wall
Z_TOP_PROF = 95.98                           # layout_belly_top.json top_profile (also clears T-track dado 9.725 + 6.0 boss over 77.45 part & fits R1=18)
ZT = Z_TOP_PROF                              # 95.98 mm: 44.82 mm below packs (140.8), 28.95 mm lower than Round 3
# ---------------- bottom panel and keel (unchanged)
PAN_T = 3.175
TR_HW = 50.0
ZF = -73.45 - PAN_T
KC = TR_HW - ZF
ZJ = -62.2
JY = ZJ + KC
R_BIL = 14.0
KX0, KX1 = 8.0, 44.0
# ---------------- G1 tangent S-curve plan outline (at Z_CHINE=16.0; drafted inward at LEAN_DEG=4.2 deg above Z_CHINE)
# Parallel sides at YS=100.3 to X_ARC0=52.0, then two equal tangent circular arcs (R_S=91.5 mm) inflecting at XM_S=108.0
# to tangent +X at (X_S1=164.0, Y_FRONT=62.0), continuing straight to the vertical front mounting bulkhead at X_MNT=168.0.
# Clears free9.npz across full height with zero step reliefs (Skin min D = 6.03 mm >= 5.25; Shell min D = 13.7 mm).
X_ARC0 = 52.0
X_S1 = 164.0
X_MNT = 168.0                                # flat vertical front mounting bulkhead for bolted NeckHead or flush NoseCap
X_FRONT = 180.0                              # extrusion overshoot before vertical trim at X_MNT
Y_FRONT = 62.0
DX_S = (X_S1 - X_ARC0) / 2.0
DY_S = (YS - Y_FRONT) / 2.0
R_S = (DX_S ** 2 + DY_S ** 2) / (2.0 * DY_S) # 81.91 mm (> 1.5*R1=27 mm so R1=18 fillet runs continuously)
XM_S = (X_ARC0 + X_S1) / 2.0                 # 107.0
YM_S = (YS + Y_FRONT) / 2.0                  # 77.15
def plan_y(x, z=Z_CHINE):
    """outer half-width at (x, z) for z >= Z_CHINE"""
    if x <= X_ARC0: yb = YS
    elif x <= XM_S: yb = (YS - R_S) + math.sqrt(max(0.0, R_S ** 2 - (x - X_ARC0) ** 2))
    elif x <= X_S1: yb = (Y_FRONT + R_S) - math.sqrt(max(0.0, R_S ** 2 - (X_S1 - x) ** 2))
    else: yb = Y_FRONT
    return yb - T_LEAN * max(0.0, z - Z_CHINE)
Q0 = (PF + REV, PT)
Q3 = (X_MNT, ZT)
# ---------------- T-track: flush-mount aluminium woodworking T-track (runs full flat top behind front C1 shoulder)
TT_W, TT_D = 19.05, 9.525
DADO_W, DADO_D, DADO_R = TT_W + 0.4, TT_D + 0.2, 3.2
YT = 32.0                                    # outer dado edge 41.725 stays >= 11 mm inside R1=18 tangent line across full track length
TT_X0, TT_X1 = Q0[0] + 3.0 + DADO_R, 106.0   # 155.35 mm track run (clears C1 shoulder pad at X=140-31=109)
TT_L = TT_X1 - TT_X0
TT_HOLES = [TT_X0 + 50.8, TT_X0 + 50.8 + 101.6]
# ---------------- L2 head & sculpted lofted neck ahead of front limbs (L2 build)
L2_PITCH = float(A[A.index('--pitch') + 1]) if '--pitch' in A else 15.0   # 15 deg down: sees ground from X=233 (7 mm behind front feet) forward
BETA = L2_PITCH
ca, sa = math.cos(math.radians(L2_PITCH)), math.sin(math.radians(L2_PITCH))
ax, nx_ = (ca, -sa), (sa, ca)                # L2 optical axis (forward-down) and upward in-plane normal
MX, MZ = 320.0, 53.5                         # L2 mounting face center ahead of front limbs (min D = 8.00 mm >= 5.25; collar top Z=95.6 <= ZT=95.98)
def axP(s_, r_): return (MX + s_ * ax[0] + r_ * nx_[0], MZ + s_ * ax[1] + r_ * nx_[1])
RBORE = 37.5 + 3.0                           # 40.5: 3 mm air gap around L2 base (maker: air on all sides)
R_COL = RBORE + 2.7                          # 43.2: compact crowned collar OD (holds base s=0..24 only; head s=24..65 100% clear)
OPT_C = axP(44.5, 0.0)                       # optical center (363.0, 42.0)
FOOT_X, GROUND = HIP - 11.0, -297.4          # stand foot X (239.25), ground Z (-297.4)
L2_GROUND_X_NEG6 = OPT_C[0] - (OPT_C[1] - GROUND) * math.tan(math.radians(L2_PITCH + 6.0))   # ~232.6 (6.7 mm behind front feet!)
L2_GROUND_X_0 = OPT_C[0] - (OPT_C[1] - GROUND) * math.tan(math.radians(L2_PITCH))            # ~272.0 (32.8 mm ahead of feet)
# ---------------- belly stereo camera (IMX219-83, 85 x 24 x 18; works in both L2 and C1 builds)
CAM_W, CAM_H, CAM_D = 85.0, 24.0, 18.0
AHEAD, VFOV = 350.0, 50.0
CAM_X_FACE = FO + REV + 12.0                 # 186.60
CAM_Z_C = -59.8
LENS = (CAM_X_FACE - 2.6, CAM_Z_C)
TILT = math.degrees(math.atan((LENS[1] - GROUND) / (FOOT_X + AHEAD - LENS[0]))) - VFOV / 2.0   # 5.38 deg down
uF = (math.sin(math.radians(TILT)), math.cos(math.radians(TILT)))
nF = (math.cos(math.radians(TILT)), -math.sin(math.radians(TILT)))
# ---------------- C1 build: front-right shoulder seat (-Y side, level at ZT=95.98, scan plane at 125.78 -> 51.4 deg blocked by packs only)
C1S = dict(x=140.0, y=-39.0, base=55.6, h=41.3, z=ZT)
ZPAD, PAD_X = 42.8, (FO, FO + 30.05)
LIGHT, DARK, GLASS, AL, STEEL, MESH = '#e8e3d9', '#2f3336', '#0b0e11', '#9a9b98', '#b8bbbd', '#17191b'

C = []
def cmd(n, **p): C.append(dict(command=n, params=p))
f2 = lambda p: [f'{p[0]:.6f} mm', f'{p[1]:.6f} mm']
def poly(name, plane, pts, fil=(), offset=None):
    kw = dict(plane=plane, name=name)
    if offset is not None: kw['offset'] = f'{offset:.4f} mm'
    cmd('sketch.create', **kw)
    cmd('sketch.line', closed=True, points=[f2(p) for p in pts])
    for i, r in fil:
        if r: cmd('sketch.fillet', point=f'l{i}.end', radius=f'{r:.4f} mm')
    cmd('sketch.finish')
def xz_poly(name, pts, fil=()): poly(name, 'XZ', [(x, -z) for x, z in pts], fil)
def yz_poly(name, x, pts, fil=()): poly(name, 'YZ', pts, fil, offset=x)
def box(name, x0, x1, y0, y1, z0, z1):
    cmd('solid.box', length=f'{x1 - x0:.4f} mm', width=f'{y1 - y0:.4f} mm', height=f'{z1 - z0:.4f} mm',
        corner=[f'{x0:.4f} mm', f'{y0:.4f} mm', f'{z0:.4f} mm'], operation='new', body_name=name, name=name)
def cut(target, tools, keep=False, name=None):
    cmd('solid.combine', target=target, tools=tools, operation='cut', keep_tools=keep, **({'name': name} if name else {}))
def join(target, tools, name=None):
    cmd('solid.combine', target=target, tools=tools, operation='join', **({'name': name} if name else {}))
def inter(target, tools, keep=False, name=None):
    cmd('solid.combine', target=target, tools=tools, operation='intersect', keep_tools=keep, **({'name': name} if name else {}))
def hole(target, x, y, z, axis, d, depth, name):
    cmd('solid.cylinder', diameter=f'{d} mm', height=f'{depth} mm', base=[f'{x:.3f} mm', f'{y:.3f} mm', f'{z:.3f} mm'],
        axis=axis, operation='cut', targets=[target], name=name)
def cyl(name, x, y, z, axis, r, h_):
    cmd('solid.cylinder', radius=f'{r} mm', height=f'{h_} mm', base=[f'{x:.4f} mm', f'{y:.4f} mm', f'{z:.4f} mm'], axis=axis,
        operation='new', body_name=name, name=name)
def extrude(sk, d, name, d2=None, op='new', targets=None, taper=None):
    kw = dict(sketch=sk, distance=f'{d} mm', operation=op, name=name + 'X')
    if d2 is not None: kw['distance2'] = f'{d2} mm'
    if taper is not None: kw['taper'] = f'{taper} deg'
    if op == 'new': kw['body_name'] = name
    else: kw['targets'] = targets
    cmd('solid.extrude', **kw)
def extract(name, src, boxes, keep=True):
    for i, bx in enumerate(boxes): box(f'{name}T{i}', *bx)
    if len(boxes) > 1: join(f'{name}T0', [f'{name}T{i}' for i in range(1, len(boxes))])
    inter(f'{name}T0', [src], keep=keep, name=name + 'Int')
    cmd('body.rename', body=f'{name}T0', name=name)
def fillet(body, pts, r, name):
    cmd('solid.fillet', edges=[list(p) for p in pts], radius=f'{r} mm', body=body, name=name)
def mid(a, b): return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)

# Helper: G1 tangent S-curve master plan sketch at height z_pl, inward offset w_in (parallel to side normal)
def scurve_plan_sk(name, z_pl, x_rear, x_front=X_FRONT, w_in=0.0):
    """Exact G1 tangent S-curve plan profile at z_pl, offset inward by w_in + T_LEAN*(z_pl - Z_CHINE), running straight to x_front."""
    off = T_LEAN * (z_pl - Z_CHINE) + w_in
    ys_ = YS - off
    yf_ = Y_FRONT - off
    r1_ = R_S - off           # convex arc shrinks by off
    r2_ = R_S + off           # concave arc grows by off
    # Inflection point stays along the exact center-to-center line between (X_ARC0, YS - R_S) and (X_S1, Y_FRONT + R_S)
    c1 = (X_ARC0, YS - R_S)
    c2 = (X_S1, Y_FRONT + R_S)
    vx, vy = c2[0] - c1[0], c2[1] - c1[1]
    L_cc = math.hypot(vx, vy)
    ux, uy = vx / L_cc, vy / L_cc
    pm = (c1[0] + r1_ * ux, c1[1] + r1_ * uy)
    # Arc1 (+Y) midpoint: from (X_ARC0, ys_) to pm about c1
    a10 = math.pi / 2.0
    a11 = math.atan2(pm[1] - c1[1], pm[0] - c1[0])
    a1m = (a10 + a11) / 2.0
    m1 = (c1[0] + r1_ * math.cos(a1m), c1[1] + r1_ * math.sin(a1m))
    # Arc2 (+Y) midpoint: from pm to (X_S1, yf_) about c2
    a20 = math.atan2(pm[1] - c2[1], pm[0] - c2[0])
    a21 = -math.pi / 2.0
    a2m = (a20 + a21) / 2.0
    m2 = (c2[0] + r2_ * math.cos(a2m), c2[1] + r2_ * math.sin(a2m))
    cmd('sketch.create', plane='XY', offset=f'{z_pl:.4f} mm', name=name)
    # Draw closed loop counter-clockwise starting at rear -Y
    cmd('sketch.line', points=[f2((x_rear, -ys_)), f2((X_ARC0, -ys_))])
    cmd('sketch.arc.three_point', start=f2((X_ARC0, -ys_)), through=f2((m1[0], -m1[1])), end=f2((pm[0], -pm[1])))
    cmd('sketch.arc.three_point', start=f2((pm[0], -pm[1])), through=f2((m2[0], -m2[1])), end=f2((X_S1, -yf_)))
    cmd('sketch.line', points=[f2((X_S1, -yf_)), f2((x_front, -yf_))])
    cmd('sketch.line', points=[f2((x_front, -yf_)), f2((x_front, yf_))])
    cmd('sketch.line', points=[f2((x_front, yf_)), f2((X_S1, yf_))])
    cmd('sketch.arc.three_point', start=f2((X_S1, yf_)), through=f2(m2), end=f2(pm))
    cmd('sketch.arc.three_point', start=f2(pm), through=f2(m1), end=f2((X_ARC0, ys_)))
    cmd('sketch.line', points=[f2((X_ARC0, ys_)), f2((x_rear, ys_))])
    cmd('sketch.line', points=[f2((x_rear, ys_)), f2((x_rear, -ys_))])
    cmd('sketch.finish')

# ======================================= side skins (low widest chine Z_CHINE=16, tucked belly, 4.2-deg inward lean) ==
def lower_skin_solid(name, w):
    """Lower belly section (-62.2 to Z_CHINE=16.0): rear bilge R14 + forward 45-deg keel up to widest crease YS=100.3"""
    ext = 5.0 if w else 0.0
    ys, zb, zt = YS - w, ZJ + w, Z_CHINE + (0.2 if not w else 2.0)
    pts = [(-ys, zb), (ys, zb), (ys, zt), (-ys, zt)]
    yz_poly(name + 'LSec', -XSK - ext, pts, [(1, R_BIL - w), (4, R_BIL - w)])
    extrude(name + 'LSec', 2 * (XSK + ext), name)
    c0 = (YS - R_BIL) + (-ZJ - R_BIL) + R_BIL * math.sqrt(2.0) + 0.5
    def ktri(kn, x_, c_):
        cc = c_ - w * math.sqrt(2.0)
        zlo, yhi = ZJ - 30.0, YS + 30.0
        for sy, tag in ((1, 'P'), (-1, 'N')):
            ps = [(sy * (zlo + cc), zlo), (sy * yhi, zlo), (sy * yhi, yhi - cc)]
            yz_poly(f'{kn}{tag}', x_, ps)
    ktri(name + 'K0', KX0, c0); ktri(name + 'K1', KX1, KC); ktri(name + 'K2', XSK + 20.0, KC)
    for tag in ('P', 'N'):
        cmd('solid.loft', sections=[{'sketch': f'{name}K0{tag}'}, {'sketch': f'{name}K1{tag}'}], operation='new', body_name=f'{name}Kl{tag}', name=f'{name}Kl{tag}L')
        cmd('solid.loft', sections=[{'sketch': f'{name}K1{tag}'}, {'sketch': f'{name}K2{tag}'}], operation='new', body_name=f'{name}Kp{tag}', name=f'{name}Kp{tag}L')
        cut(name, [f'{name}Kl{tag}', f'{name}Kp{tag}'], name=f'{name}Keel{tag}')
    # Upper skin (Z_CHINE=16.0 to ZSK=72.0): G1 tangent S-curve drafted inward at -4.2 deg
    scurve_plan_sk(name + 'UpSk', Z_CHINE, -XSK - ext - 6.0, x_front=X_FRONT + (0.0 if not w else 4.0), w_in=w / math.cos(math.radians(LEAN_DEG)))
    extrude(name + 'UpSk', (ZSK + (5.0 if w else 0.0)) - Z_CHINE, name + 'Up', taper=-LEAN_DEG)
    # Trim rear face vertical at -XSK (or -XSK-ext) and front face vertical at X_MNT (or X_MNT-w)
    box(name + 'UpRear', -XSK - ext - 20.0, -XSK - ext, -150.0, 150.0, Z_CHINE - 5.0, ZSK + 10.0)
    cut(name + 'Up', [name + 'UpRear'])
    box(name + 'UpFront', X_MNT - w, X_FRONT + 20.0, -150.0, 150.0, Z_CHINE - 5.0, ZSK + 10.0)
    cut(name + 'Up', [name + 'UpFront'])
    join(name, [name + 'Up'])
lower_skin_solid('Skin', 0.0)
lower_skin_solid('SkinIn', W)
cut('Skin', ['SkinIn'], name='SkinHollow')
box('PanSlot', -XSK - 10, X_FRONT + 10, -(JY + REV), JY + REV, ZJ - 10, ZJ + W - 0.01); cut('Skin', ['PanSlot'])
box('RearTop', -XSK - 10, PF + REV, -150, 150, ZS - H, 150); cut('Skin', ['RearTop'])
box('FrontMotorCut', XSK, X_FRONT + 20.0, -150.0, 150.0, -100.0, Z_SKIRT); cut('Skin', ['FrontMotorCut'])
LUG_X = [-95.0, 95.0]
for x_ in LUG_X:
    for sy, tag in ((1, 'P'), (-1, 'N')):
        cin = KC - PAN_T * math.sqrt(2.0)
        pts = [(sy * (-66.0 + cin), -66.0), (sy * (ZJ + W + cin + 8.0), ZJ + W), (sy * (ZJ + W + cin + 18.0), ZJ + W + 3.0),
               (sy * (-66.0 + cin + 7.0 * math.sqrt(2.0)), -66.0)]
        if sy < 0: pts = pts[::-1]
        yz_poly(f'Lug{x_:.0f}{tag}Sk', x_ - 8.0, pts)
        extrude(f'Lug{x_:.0f}{tag}Sk', 16.0, f'Lug{x_:.0f}{tag}')
        join('Skin', [f'Lug{x_:.0f}{tag}'])
# top flange on Skin at ZSK=72.0 (supports Shell screw columns at |Y|=66..69)
for sy, tag in ((1, 'P'), (-1, 'N')):
    y0, y1 = sorted((sy * 58.0, sy * (plan_y(0.0, ZSK) - 1.0)))
    box(f'TopFl{tag}', PF + REV, 82.0, y0, y1, ZSK - W, ZSK)
    join('Skin', [f'TopFl{tag}'])
    y0, y1 = sorted((sy * 84.0, sy * (plan_y(-85.0, ZS - H) - 1.0)))
    box(f'DeckFl{tag}', -XSK + 10.0, PF + REV, y0, y1, ZS - H - W, ZS - H); join('Skin', [f'DeckFl{tag}'])
DECK_SCR = [(-100.0, 90.0), (-70.0, 90.0), (-100.0, -90.0), (-70.0, -90.0)]
for k, (x_, y_) in enumerate(DECK_SCR):
    cyl(f'DkBoss{k}', x_, y_, ZS - H - W - 5.0, 'Z', 4.5, 5.0); join('Skin', [f'DkBoss{k}'])
    hole('Skin', x_, y_, ZS - H - 6.0, 'Z', 4.0, 6.1, f'DkIns{k}')

# ======================================= bottom panel (unchanged: 5052-H32 1/8 in, bent) ==============================
XP = FO + REV
tb = PAN_T * math.tan(math.radians(22.5))
pts = [(-JY, ZJ), (-TR_HW, ZF), (TR_HW, ZF), (JY, ZJ), (JY - PAN_T * math.sqrt(2.0), ZJ), (TR_HW - tb, ZF + PAN_T), (-(TR_HW - tb), ZF + PAN_T),
       (-(JY - PAN_T * math.sqrt(2.0)), ZJ)]
yz_poly('PanSec', -XP, pts, [(1, PAN_T + PAN_T), (2, PAN_T + PAN_T), (5, PAN_T), (6, PAN_T)])
extrude('PanSec', 2 * XP, 'BottomPanel')
for sx, tag in ((1, 'F'), (-1, 'R')):
    x0 = sx * XP
    box(f'Flap{tag}', min(x0, x0 - sx * PAN_T), max(x0, x0 - sx * PAN_T), -44.0, 44.0, ZF, -46.0 - REV)
    join('BottomPanel', [f'Flap{tag}'])
for x_ in LUG_X:
    for sy in (1, -1):
        zc = -66.0 + 4.0; yc = sy * (zc + KC)
        nrm = [0, -sy * math.sqrt(0.5), math.sqrt(0.5)]
        cmd('solid.cylinder', diameter='4.5 mm', height='14 mm', base=[f'{x_:.3f} mm', f'{yc + sy * 6 * math.sqrt(0.5):.3f} mm', f'{zc - 6 * math.sqrt(0.5):.3f} mm'],
            axis=nrm, operation='cut', targets=['BottomPanel'], name=f'PanH{x_:.0f}{sy}')
        cmd('solid.cylinder', diameter='5.6 mm', height='9 mm', base=[f'{x_:.3f} mm', f'{yc - sy * PAN_T * math.sqrt(0.5):.3f} mm', f'{zc + PAN_T * math.sqrt(0.5):.3f} mm'],
            axis=nrm, operation='cut', targets=['Skin'], name=f'LugIns{x_:.0f}{sy}')

# ======================================= sculpted top shell (ZSB=72.4 to ZT=95.98, 4.2-deg lean, R1=18 shoulder round)
# Extrude from exact G1 tangent S-curve at ZSB with taper -4.2 deg (flush 0.00 mm continuation of Skin!), trim rear square
# at Q0[0] and front bulkhead vertical at X_MNT, apply continuous R1=18.0 mm shoulder rounds along both G1 S-curve top edges,
# then hollow with matching offset inner cavity.
scurve_plan_sk('ShellPlanSk', ZSB, Q0[0] - 5.0, x_front=X_FRONT, w_in=0.0)
extrude('ShellPlanSk', ZT - ZSB, 'Shell', taper=-LEAN_DEG)
box('ShellRearTrim', Q0[0] - 20.0, Q0[0], -150.0, 150.0, ZSB - 5.0, ZT + 5.0); cut('Shell', ['ShellRearTrim'])
box('ShellFrontTrim', X_MNT, X_FRONT + 20.0, -150.0, 150.0, ZSB - 5.0, ZT + 5.0); cut('Shell', ['ShellFrontTrim'])
# Continuous R1=18.0 mm shoulder rounds along BOTH left and right G1 tangent S-curve top edges (Q0[0] -> X_MNT)
fillet('Shell', [(0.0, plan_y(0.0, ZT), ZT), (0.0, -plan_y(0.0, ZT), ZT)], R1, 'ShellR1')
# Hollow Shell cleanly from ZSB with an explicit offset tapered cavity (always robust across R1=18 cone-plane blends)
scurve_plan_sk('ShellCavSk', ZSB - 1.0, Q0[0] + W, x_front=X_FRONT, w_in=W / math.cos(math.radians(LEAN_DEG)))
extrude('ShellCavSk', (ZT - W) - (ZSB - 1.0), 'ShellCav', taper=-LEAN_DEG)
box('ShellCavRear', Q0[0] - 20.0, Q0[0] + W, -150.0, 150.0, ZSB - 5.0, ZT + 5.0); cut('ShellCav', ['ShellCavRear'])
box('ShellCavFront', X_MNT - W, X_FRONT + 20.0, -150.0, 150.0, ZSB - 5.0, ZT + 5.0); cut('ShellCav', ['ShellCavFront'])
fillet('ShellCav', [(0.0, plan_y(0.0, ZT - W) - W / math.cos(math.radians(LEAN_DEG)), ZT - W),
                    (0.0, -(plan_y(0.0, ZT - W) - W / math.cos(math.radians(LEAN_DEG))), ZT - W)], R1 - W, 'ShellCavR1')
cut('Shell', ['ShellCav'], name='ShellHollow')
# Internal backing bosses behind the flat vertical front mounting bulkhead at X = X_MNT (upper pair on Shell, lower pair on Skin)
box('ShellMntBoss', X_MNT - 7.5, X_MNT - W + 0.05, -34.0, 34.0, ZSB + 0.5, 89.0)
join('Shell', ['ShellMntBoss'])
# Logic-edge bulkhead under Shell
XRIB = LX(51.0)
box('ShellRib', XRIB - 0.6, XRIB + 0.6, -(plan_y(XRIB, ZSB) - W - 2.0), plan_y(XRIB, ZSB) - W - 2.0, 74.0, ZT - W + 0.01); join('Shell', ['ShellRib'])
# T-tracks (full flat top behind front C1 shoulder; floor 95.98 - 9.725 - 6.0 = 80.26 > 77.45 tallest part!)
for sy, tag in ((1, 'L'), (-1, 'R')):
    yc = sy * YT
    box(f'TTLand{tag}', TT_X0 - DADO_R - 2.4, TT_X1 + DADO_R + 2.4, yc - DADO_W / 2 - 2.4, yc + DADO_W / 2 + 2.4, ZT - DADO_D - 6.0, ZT - W + 0.01)
    join('Shell', [f'TTLand{tag}'])
    cmd('sketch.create', plane='XY', offset=f'{ZT - DADO_D:.4f} mm', name=f'Dado{tag}Sk')
    cmd('sketch.line', closed=True, points=[f2((TT_X0 - DADO_R, yc - DADO_W / 2)), f2((TT_X1 + DADO_R, yc - DADO_W / 2)),
                                            f2((TT_X1 + DADO_R, yc + DADO_W / 2)), f2((TT_X0 - DADO_R, yc + DADO_W / 2))])
    for i in (1, 2, 3, 4): cmd('sketch.fillet', point=f'l{i}.end', radius=f'{DADO_R} mm')
    cmd('sketch.finish')
    cmd('solid.extrude', sketch=f'Dado{tag}Sk', distance='12 mm', operation='cut', targets=['Shell'], name=f'Dado{tag}X')
    for k, x_ in enumerate(TT_HOLES):
        hole('Shell', x_, yc, ZT - DADO_D - 6.0, 'Z', 4.0, 6.01, f'TTIns{tag}{k}')
    pts = [(-TT_W / 2, 0), (TT_W / 2, 0), (TT_W / 2, TT_D), (4.0, TT_D), (4.0, TT_D - 1.6), (7.0, TT_D - 1.6), (7.0, 1.6),
           (-7.0, 1.6), (-7.0, TT_D - 1.6), (-4.0, TT_D - 1.6), (-4.0, TT_D), (-TT_W / 2, TT_D)]
    yz_poly(f'Track{tag}Sk', TT_X0, [(yc + p[0], ZT - TT_D + p[1]) for p in pts])
    extrude(f'Track{tag}Sk', TT_L, f'Track{tag}')
# 4 x M3 x 10 ISO 4762 counterbored screws on flat top lands (>= 4.1 mm inside R1=18 tangent line!)
SHELL_SCR = [(68.0, 66.0), (68.0, -66.0), (PF + 18.0, 69.0), (PF + 18.0, -69.0)]
for k, (x_, y_) in enumerate(SHELL_SCR):
    cyl(f'ShCol{k}', x_, y_, ZSB, 'Z', 4.5, ZT - ZSB - 0.5); join('Shell', [f'ShCol{k}'])
    hole('Shell', x_, y_, ZSB + W, 'Z', 6.5, 40, f'ShCb{k}')
    hole('Shell', x_, y_, ZSB - 1, 'Z', 3.4, 10, f'ShH{k}')
    cyl(f'SkBoss{k}', x_, y_, ZSK - W - 6.0, 'Z', 4.5, 6.0); join('Skin', [f'SkBoss{k}'])
    hole('Skin', x_, y_, ZSK - 8.0, 'Z', 4.0, 8.1, f'SkIns{k}')
# cable ports beside each track
YP = YT + DADO_W / 2 + 10.0
PORTS = [(LX(LAY['radio']['x0']) - 10.5, YP), (LX(LAY['gnss']['x0']) - 10.5, -YP)]
for k, (x_, y_) in enumerate(PORTS):
    hole('Shell', x_, y_, ZT - W - 1, 'Z', 12.7, 5, f'Port{k}')
    cyl(f'Grommet{k}', x_, y_, ZT - W - 1.0, 'Z', 8.5, W + 2.0); hole(f'Grommet{k}', x_, y_, ZT - W - 2, 'Z', 7.0, 8, f'GromBore{k}')
join('Grommet0', ['Grommet1']); cmd('body.rename', body='Grommet0', name='Grommets')

# ======================================= C1 front-right shoulder pad (grown from shoulder in C1 build; subtle flush seat)
# Seated level at ZT=95.98 on front-right shoulder (145, -42): tapered sculpted skirt blends smoothly into shoulder flank!
if CAP:
    pad_hw = 31.0
    poly('C1PadSk', 'XY', [(C1S['x'] - pad_hw, C1S['y'] - pad_hw), (C1S['x'] + pad_hw, C1S['y'] - pad_hw),
                           (C1S['x'] + pad_hw, C1S['y'] + pad_hw), (C1S['x'] - pad_hw, C1S['y'] + pad_hw)],
         [(1, 12.0), (2, 12.0), (3, 12.0), (4, 12.0)], offset=ZT)
    cmd('solid.extrude', sketch='C1PadSk', distance='18 mm', direction='negative', taper='-30 deg', operation='new', body_name='C1Pad', name='C1PadX')
    fillet('C1Pad', [(C1S['x'], C1S['y'] - pad_hw, ZT)], 3.5, 'C1PadR')
    join('Shell', ['C1Pad'])
    for i, a in enumerate((45, 135, 225, 315)):
        r_ = 43.0 / math.sqrt(2.0)
        px, py = C1S['x'] + r_ * math.cos(math.radians(a)), C1S['y'] + r_ * math.sin(math.radians(a))
        hole('Shell', px, py, ZT - 7.0, 'Z', 3.2, 8.0, f'C1Ins{i}')
    hole('Shell', C1S['x'], C1S['y'], ZT - 12.0, 'Z', 12.7, 15.0, 'PortB')
    cyl('GrommetB', C1S['x'], C1S['y'], ZT - W - 0.8, 'Z', 8.5, W + 1.1)
    hole('GrommetB', C1S['x'], C1S['y'], ZT - W - 2.0, 'Z', 7.0, 8.0, 'GromBBore')

# ======================================= front mounting interface (4 x M4 inserts + 12.7 cable pass-through at X_MNT) =
# Lower pair in Skin front bulkhead (Z=61), upper pair in Shell front bulkhead (Z=81); zero overlap across Z=72.0/72.4 split!
NECK_BOLTS = [(26.0, 61.0), (-26.0, 61.0), (26.0, 81.0), (-26.0, 81.0)]
box('SkinMntBoss', X_MNT - 7.5, X_MNT - W + 0.05, -34.0, 34.0, 54.0, ZSK - 0.5)
join('Skin', ['SkinMntBoss'])
hole('Skin', X_MNT - 9.0, 0.0, 62.0, 'X', 12.7, 14.0, 'NeckCablePort')
cyl('NeckGrommet', X_MNT - 3.2, 0.0, 62.0, 'X', 8.5, 4.0)
hole('NeckGrommet', X_MNT - 4.0, 0.0, 62.0, 'X', 7.0, 8.0, 'NeckGromBore')
for k, (by, bz) in enumerate(NECK_BOLTS):
    tgt = 'Skin' if bz < ZSK else 'Shell'
    hole(tgt, X_MNT - 8.5, by, bz, 'X', 5.6, 10.0, f'NeckIns{k}')

# ======================================= removable L2 head & sculpted lofted neck (L2 build) / flush cap (C1 build) ===
L2_ROT = math.degrees(math.atan2(ax[0], ax[1]))
def to_l2(bodies, s0=0.0):
    cmd('solid.move', bodies=bodies, axis=[0, 1, 0], angle=f'{L2_ROT:.6f} deg', origin=['0 mm', '0 mm', '0 mm'],
        translate=[f'{MX + s0 * ax[0]:.6f} mm', '0 mm', f'{MZ + s0 * ax[1]:.6f} mm'])

# Exact front body section at X = X_MNT (used as root of NeckLoft in L2 build and as profile of flush NoseCap in C1 build!)
Y_FR_BOT = plan_y(X_MNT, Z_SKIRT)            # ~51.38
Y_FR_TOP = plan_y(X_MNT, ZT)                 # ~48.13

if not CAP:
    # 1) Sculpted 4-section lofted neck sweeping 100% tangent from body shoulder (X_MNT+REV, Z=95.98) forward ahead of limbs to L2 collar
    # Root matches the exact body front cross-section (4.2-deg flanks, R1=18 upper shoulder rounds, flat top ZT=95.98) so
    # the neck reads as sculpted directly out of the body across a crisp 0.8 mm panel reveal!
    yz_poly('NeckSec0', X_MNT + REV,
            [(-Y_FR_BOT, Z_SKIRT), (Y_FR_BOT, Z_SKIRT), (Y_FR_TOP, ZT), (-Y_FR_TOP, ZT)],
            [(1, 8.0), (2, R1), (3, R1), (4, 8.0)])
    NECK_TAIL = [
        (216.0, 26.0, 56.0, 89.5, 11.0),     # gracefully waisted bridge between front hips (min D = 16+ mm)
        (266.0, 22.0, 51.0, 81.5, 10.0),     # muscular arching neck past hip axis (min D = 7.44 mm)
        (308.0, 34.0, 33.0, 78.5, 16.0),     # broad flare seamlessly embracing the L2 base collar rear dome
    ]
    sec_names = [{'sketch': 'NeckSec0'}]
    for k, (x_, hw, z0, z1, rr) in enumerate(NECK_TAIL, start=1):
        yz_poly(f'NeckSec{k}', x_, [(-hw, z0), (hw, z0), (hw, z1), (-hw, z1)], [(1, rr), (2, rr), (3, rr), (4, rr)])
        sec_names.append({'sketch': f'NeckSec{k}'})
    cmd('solid.loft', sections=sec_names, operation='new', body_name='Cowl', name='NeckLoft')
    # 2) Compact crowned L2 base collar/cup (holds ONLY matte base s=0..24 with 3 mm air gap; glossy arch head s=24..65 100% clear)
    cyl('L2Cup', 0, 0, -10.0, 'Z', R_COL, 34.0)                       # compact rear dome (-10..0) + base collar (0..24); min D = 8.0 mm
    fillet('L2Cup', [(R_COL, 0.0, -10.0)], 9.5, 'L2CupRearR')         # generous rear crown blending smoothly into neck
    fillet('L2Cup', [(R_COL, 0.0, 24.0)], 2.2, 'L2CupLipR')           # crisp crowned front lip
    # Two low-profile circular M4 guard lands blended cleanly into the collar flanks (left & right, square to Y)
    for sy, tag in ((1, 'P'), (-1, 'N')):
        cyl(f'GuardEar{tag}', 0.0, sy * (R_COL - 5.0), 12.0, [0, sy, 0], 6.0, 6.2)
        fillet(f'GuardEar{tag}', [(6.0, sy * (R_COL + 1.2), 12.0)], 1.5, f'GuardEarR{tag}')
        join('L2Cup', [f'GuardEar{tag}'])
    to_l2(['L2Cup'])
    join('Cowl', ['L2Cup'], name='NeckJoinCup')
    # Cut L2 base bore (RBORE=40.5, s=0..28, leaving 3 mm air space on all sides and mounting floor at s=0)
    b0 = axP(0.0, 0.0)
    cmd('solid.cylinder', radius=f'{RBORE} mm', height='32 mm', base=[f'{b0[0]:.4f} mm', '0 mm', f'{b0[1]:.4f} mm'],
        axis=[ax[0], 0, ax[1]], operation='cut', targets=['Cowl'], name='L2CupBore')
    # Cut two M4 guard insert holes into the flat guard lands on the collar sides
    for k, sy in enumerate((1, -1)):
        p_g = axP(12.0, 0.0)
        cmd('solid.cylinder', diameter='5.6 mm', height='8 mm',
            base=[f'{p_g[0]:.4f} mm', f'{sy * (R_COL + 2.2):.4f} mm', f'{p_g[1]:.4f} mm'],
            axis=[0, -sy, 0], operation='cut', targets=['Cowl'], name=f'GuardIns{k}')
    # Mounting bolt counterbores (4 x ISO 4762 M4) + internal cable channel at the flat root land (X_MNT + REV)
    for k, (by, bz) in enumerate(NECK_BOLTS):
        hole('Cowl', X_MNT, by, bz, 'X', 4.5, 18.0, f'NeckBoltH{k}')
        hole('Cowl', X_MNT + REV + 5.0, by, bz, 'X', 7.5, 16.0, f'NeckBoltCb{k}')
    hole('Cowl', X_MNT, 0.0, 62.0, 'X', 12.0, 22.0, 'NeckRootWire')
else:
    # C1 build: sculpted flush front nose cap continuing the EXACT body front section + Z=72.0/72.4 two-tone split line!
    yz_poly('NeckCapSk', X_MNT + REV,
            [(-Y_FR_BOT, Z_SKIRT), (Y_FR_BOT, Z_SKIRT), (Y_FR_TOP, ZT), (-Y_FR_TOP, ZT)],
            [(1, 9.0), (2, R1), (3, R1), (4, 9.0)])
    extrude('NeckCapSk', 10.0, 'NoseCapFull', taper=-8.0)
    fillet('NoseCapFull', [(X_MNT + REV + 10.0, 0.0, ZT - 1.4)], 4.5, 'NeckCapR')
    box('NoseCapSplit', X_MNT, X_MNT + 20.0, -90.0, 90.0, ZSK, ZSB)
    cut('NoseCapFull', ['NoseCapSplit'])
    extract('NoseCapLow', 'NoseCapFull', [(-100, 300, -100, 100, 0, ZSK + 0.01)], keep=True)
    extract('Cowl', 'NoseCapFull', [(-100, 300, -100, 100, ZSB - 0.01, 200)], keep=False)

# ======================================= accurate Unitree 4D LiDAR L2 model (Item 4) + standalone l2_only.json ========
def build_l2_cmds(target_list):
    """Append canonical upright L2 model (z=0..65) to target_list. Uses primitives for bought-part reference geometry."""
    def c_(n, **p): target_list.append(dict(command=n, params=p))
    # 1) Matte dark charcoal base: Dia 75 x 24 + foot ring Dia 78.4 x 2.2 + 4 locating notches (3.5 wide x 7.5 tall) + top fine groove
    c_('solid.cylinder', radius='37.5 mm', height='24 mm', base=['0 mm', '0 mm', '0 mm'], axis='Z', operation='new', body_name='L2Base', name='L2BaseCyl')
    c_('solid.cylinder', radius='39.2 mm', height='2.2 mm', base=['0 mm', '0 mm', '0 mm'], axis='Z', operation='new', body_name='L2Foot', name='L2FootCyl')
    c_('solid.fillet', edges=[[39.2, 0.0, 2.2]], radius='0.7 mm', body='L2Foot', name='L2FootR')
    c_('solid.combine', target='L2Base', tools=['L2Foot'], operation='join', name='L2BaseFootJ')
    # 4 locating notches (3.5 mm wide on PCD 60 -> r=30 outward, height 7.5 mm) at 45, 135, 225, 315 deg
    for k, ang in enumerate((45, 135, 225, 315)):
        c_('solid.box', length='14 mm', width='3.5 mm', height='8 mm', corner=['30 mm', '-1.75 mm', '-0.5 mm'],
           operation='new', body_name=f'L2Notch{k}', name=f'L2Notch{k}')
        c_('solid.move', bodies=[f'L2Notch{k}'], axis=[0, 0, 1], angle=f'{ang} deg', origin=['0 mm', '0 mm', '0 mm'])
        c_('solid.combine', target='L2Base', tools=[f'L2Notch{k}'], operation='cut', name=f'L2NotchCut{k}')
    # Fine circumferential groove near top of base (z=21.0..21.8, 0.9 mm deep)
    c_('solid.cylinder', radius='38.5 mm', height='0.8 mm', base=['0 mm', '0 mm', '21.0 mm'], axis='Z', operation='new', body_name='L2GrvOut', name='L2GrvOut')
    c_('solid.cylinder', radius='36.6 mm', height='1.6 mm', base=['0 mm', '0 mm', '20.6 mm'], axis='Z', operation='new', body_name='L2GrvIn', name='L2GrvIn')
    c_('solid.combine', target='L2GrvOut', tools=['L2GrvIn'], operation='cut', name='L2GrvRing')
    c_('solid.combine', target='L2Base', tools=['L2GrvOut'], operation='cut', name='L2BaseGrv')
    # 2) Thin glossy black deck ring (z=24..26.5) + two tiny silver front/back deck screws visible in l2_closeup.png
    c_('solid.cylinder', radius='37.5 mm', height='2.6 mm', base=['0 mm', '0 mm', '24 mm'], axis='Z', operation='new', body_name='L2Deck', name='L2DeckCyl')
    c_('solid.fillet', edges=[[37.5, 0.0, 26.6]], radius='1.0 mm', body='L2Deck', name='L2DeckR')
    # 3) Glossy jet-black arch head (z=26..65): vertical Dia 75 cylinder intersected with horizontal half-cylinder R=37.5 (axis along Y at z=27.5)
    c_('solid.cylinder', radius='37.5 mm', height='41 mm', base=['0 mm', '0 mm', '25 mm'], axis='Z', operation='new', body_name='L2Head', name='L2HeadVert')
    c_('solid.cylinder', radius='37.5 mm', height='82 mm', base=['0 mm', '-41 mm', '27.5 mm'], axis='Y', operation='new', body_name='L2ArchCyl', name='L2ArchCyl')
    c_('solid.combine', target='L2Head', tools=['L2ArchCyl'], operation='intersect', name='L2HeadArch')
    # Cut recessed 32 mm wide U-window channel (|y| <= 16.0, 2 mm deep -> r=35.5..39 around horizontal Y axis at z=27.5)
    c_('solid.cylinder', radius='39.0 mm', height='32.0 mm', base=['0 mm', '-16 mm', '27.5 mm'], axis='Y', operation='new', body_name='L2ChanOut', name='L2ChanOut')
    c_('solid.cylinder', radius='35.5 mm', height='34.0 mm', base=['0 mm', '-17 mm', '27.5 mm'], axis='Y', operation='new', body_name='L2ChanIn', name='L2ChanIn')
    c_('solid.combine', target='L2ChanOut', tools=['L2ChanIn'], operation='cut', name='L2ChanTool')
    c_('solid.combine', target='L2Head', tools=['L2ChanOut'], operation='cut', name='L2HeadChanCut')
    # Two raised narrow side ribs (3 mm wide at |y| in [16.0, 19.0], ~1 mm proud -> r=38.5 clipped to vertical r=37.8 & z>=26.5)
    for k, (y0, y1) in enumerate(((16.0, 19.0), (-19.0, -16.0))):
        c_('solid.cylinder', radius='38.5 mm', height=f'{y1 - y0:.2f} mm', base=['0 mm', f'{y0:.2f} mm', '27.5 mm'], axis='Y', operation='new', body_name=f'L2Rib{k}', name=f'L2Rib{k}C')
        c_('solid.cylinder', radius='37.9 mm', height='41 mm', base=['0 mm', '0 mm', '26.5 mm'], axis='Z', operation='new', body_name=f'L2RibClip{k}', name=f'L2RibClip{k}')
        c_('solid.combine', target=f'L2Rib{k}', tools=[f'L2RibClip{k}'], operation='intersect', name=f'L2RibInt{k}')
        c_('solid.combine', target='L2Head', tools=[f'L2Rib{k}'], operation='join', name=f'L2RibJoin{k}')
    # 4) Recessed U-shaped glossy window band (r=35.5, 32 mm wide, slightly darker glossy tint so the U-window reads cleanly)
    c_('solid.cylinder', radius='35.7 mm', height='31.6 mm', base=['0 mm', '-15.8 mm', '27.5 mm'], axis='Y', operation='new', body_name='L2Window', name='L2WinOut')
    c_('solid.cylinder', radius='34.2 mm', height='34.0 mm', base=['0 mm', '-17.0 mm', '27.5 mm'], axis='Y', operation='new', body_name='L2WinIn', name='L2WinIn')
    c_('solid.combine', target='L2Window', tools=['L2WinIn'], operation='cut', name='L2WinShell')
    c_('solid.cylinder', radius='37.2 mm', height='40 mm', base=['0 mm', '0 mm', '26.5 mm'], axis='Z', operation='new', body_name='L2WinClip', name='L2WinClip')
    c_('solid.combine', target='L2Window', tools=['L2WinClip'], operation='intersect', name='L2WinClipInt')

if not CAP:
    build_l2_cmds(C)
    # Orient L2 so arch runs vertically in side view (window spans forward-up-down), then tilt & place into L2Cup!
    to_l2(['L2Base', 'L2Deck', 'L2Head', 'L2Window'])
    cyl('L2Bracket', 0, 0, -3.175, 'Z', 36.0, 3.175)
    to_l2(['L2Bracket'])
    # Standalone L2 close-up scene (l2_only.json -> round4/l2_check.png beside ref4/l2_closeup.png)
    L2C = []
    build_l2_cmds(L2C)
    # Add light grey studio plinth matching ref4/l2_closeup.png
    L2C.append(dict(command='solid.box', params=dict(length='180 mm', width='180 mm', height='40 mm', corner=['-75 mm', '-90 mm', '-40 mm'], operation='new', body_name='Plinth', name='Plinth')))
    L2C.append(dict(command='solid.fillet', params=dict(edges=[[-75.0, -90.0, -20.0], [-75.0, 0.0, 0.0]], radius='12 mm', body='Plinth', name='PlinthR')))
    for b_, col in (('L2Base', '#2c2f34'), ('L2Deck', '#15181d'), ('L2Head', '#111419'), ('L2Window', '#040608'), ('Plinth', '#c5c9d1')):
        L2C.append(dict(command='appearance.assign', params=dict(bodies=[b_], color=col)))
    json.dump(dict(meta=dict(material='ASA'), commands=L2C), open(HERE + 'l2_only.json', 'w'), indent=1)
else:
    # Accurate C1 model (lidars.json: square base 55.6 x 55.6 x 23.1, rotor Dia 50 x 18.2, scan plane 29.8 above seat)
    hw_c1 = C1S['base'] / 2.0
    poly('C1BaseSk', 'XY', [(C1S['x'] - hw_c1, C1S['y'] - hw_c1), (C1S['x'] + hw_c1, C1S['y'] - hw_c1),
                            (C1S['x'] + hw_c1, C1S['y'] + hw_c1), (C1S['x'] - hw_c1, C1S['y'] + hw_c1)],
         [(1, 4.0), (2, 4.0), (3, 4.0), (4, 4.0)], offset=ZT)
    extrude('C1BaseSk', 23.1, 'C1Base')
    cmd('solid.cylinder', radius='25 mm', height='18.2 mm', base=[f"{C1S['x']} mm", f"{C1S['y']} mm", f"{ZT + 23.1} mm"], axis='Z', operation='new', body_name='C1Rotor', name='C1RotX')
    fillet('C1Rotor', [(C1S['x'] + 25.0, C1S['y'], ZT + 41.3)], 1.5, 'C1RotR')

# ======================================= front lower cover & belly stereo camera housing (works in both builds!) ======
FC_X0, FC_X1 = FO + REV, 190.5
box('FrontCover', FC_X0, FC_X1, -46.0, 46.0, -46.0, 50.8)
for sy, tag in ((1, 'P'), (-1, 'N')):
    cyl(f'MotCut{tag}', FC_X0 - 2.0, sy * RY, 0.0, 'X', 47.0, 22.0)
    cut('FrontCover', [f'MotCut{tag}'])
box('StopCap', 205.4, 207.2, -12.0, 12.0, -9.0, 9.0)
fillet('StopCap', [(207.2, 12.0, 0.0), (207.2, -12.0, 0.0), (207.2, 0.0, 9.0), (207.2, 0.0, -9.0)], 1.2, 'StopCapR')
CAM_HY = CAM_W / 2.0 + W
CAM_Z0, CAM_Z1 = -73.4, -46.0
cam_t_top = (CAM_Z1 - CAM_Z_C) / uF[1]
cam_t_bot = (CAM_Z0 - CAM_Z_C) / uF[1]
CP_TOP = (CAM_X_FACE + cam_t_top * uF[0], CAM_Z1)
CP_BOT = (CAM_X_FACE + cam_t_bot * uF[0], CAM_Z0)
xz_poly('CamBoxSk', [(FC_X0 - 4.0, CAM_Z0), CP_BOT, CP_TOP, (FC_X0 - 4.0, CAM_Z1)])
extrude('CamBoxSk', CAM_HY, 'CamBox', d2=CAM_HY)
fillet('CamBox', [(CP_TOP[0], 0.0, CAM_Z1), (CP_BOT[0], 0.0, CAM_Z0),
                  (CAM_X_FACE, CAM_HY, CAM_Z_C), (CAM_X_FACE, -CAM_HY, CAM_Z_C)], 3.0, 'CamBoxR')
join('FrontCover', ['CamBox'])
def cam_face_sketch(name, c_, hw, hh, rr):
    cmd('sketch.create', plane={'origin': [f'{c_[0]:.6f} mm', '0 mm', f'{c_[1]:.6f} mm'], 'x_dir': [0, 1, 0], 'y_dir': [uF[0], 0, uF[1]]}, name=name)
    cmd('sketch.line', closed=True, points=[f2((-hw, -hh)), f2((hw, -hh)), f2((hw, hh)), f2((-hw, hh))])
    for i in (1, 2, 3, 4): cmd('sketch.fillet', point=f'l{i}.end', radius=f'{rr} mm')
    cmd('sketch.finish')
WC = (CAM_X_FACE, CAM_Z_C)
cam_face_sketch('CamWinSk', WC, 38.0, 6.5, 4.5)
cmd('solid.extrude', sketch='CamWinSk', distance='6 mm', distance2='18 mm', operation='cut', targets=['FrontCover'], name='CamWinCut')
cam_face_sketch('CamPaneSk', WC, 39.5, 8.0, 5.5)
cmd('solid.extrude', sketch='CamPaneSk', distance='-1.2 mm', operation='new', body_name='CamPane', name='CamPaneX')
cut('FrontCover', ['CamPane'], keep=True, name='CamPaneSeat')
box('FlapCamCut', FO - 5.0, XP + 2.0, -42.6, 42.6, CAM_Z0 + 2.0, CAM_Z1 - 2.0); cut('BottomPanel', ['FlapCamCut'])
def cam_box(name, u0, u1, v0, v1, y0, y1):
    P = lambda u, v: (LENS[0] + u * nF[0] + v * uF[0], LENS[1] + u * nF[1] + v * uF[1])
    xz_poly(name + 'Sk', [P(u0, v0), P(u1, v0), P(u1, v1), P(u0, v1)])
    extrude(name + 'Sk', y1, name, d2=-y0)
cam_box('CamBoard', -CAM_D, 0.0, -CAM_H / 2, CAM_H / 2, -CAM_W / 2, CAM_W / 2)

# ======================================= rear cover (trimmed for >= 7.79 mm sweep clearance everywhere) ===============
RC_X0, RC_X1 = -186.0, -(FO + REV)
box('RearCover', RC_X0, RC_X1, -33.0, 33.0, -46.0, 50.5)
box('RearBelly', RC_X0 + 2.0, RC_X1, -44.0, 44.0, -73.4, -46.0 + 0.1)
box('RearPadTop', -203.0, RC_X0 + 0.5, -28.0, 28.0, 42.5, 50.5)
box('RearPadLip', -203.5, -201.5, -24.0, 24.0, 34.0, 43.0)
join('RearCover', ['RearBelly', 'RearPadTop', 'RearPadLip'])
for sy, tag in ((1, 'P'), (-1, 'N')):
    cyl(f'RMotCut{tag}', RC_X0 - 2.0, sy * RY, 0.0, 'X', 47.0, 22.0)
    cut('RearCover', [f'RMotCut{tag}'])
fillet('RearCover', [(-203.0, 0.0, 50.5), (-203.0, 28.0, 46.5), (-203.0, -28.0, 46.5)], 2.0, 'RearCoverR')
box('RearStopCap', -207.2, -205.4, -12.0, 12.0, -9.0, 9.0)
fillet('RearStopCap', [(-207.2, 12.0, 0.0), (-207.2, -12.0, 0.0), (-207.2, 0.0, 9.0), (-207.2, 0.0, -9.0)], 1.2, 'RearStopCapR')

# ======================================= radio and GNSS blocks on the tracks (each < 20 mm tall incl. knob) ===========
RAD = LAY['radio']; GN = LAY['gnss']
MODS = [('RadioBlock', 'KnobRadio', LX(RAD['x0']), LX(RAD['x1']), YT, 30.0, 12.0),     # 12 + 5 = 17 mm
        ('GnssBlock', 'KnobGnss', LX(GN['x0']), LX(GN['x1']), -YT, 25.0, 10.0)]       # 10 + 5 = 15 mm
for nm, kn, x0, x1, yc, wd, ht in MODS:
    box(nm, x0, x1, yc - wd / 2, yc + wd / 2, ZT, ZT + ht)
    fillet(nm, [((x0 + x1) / 2, yc + wd / 2, ZT + ht), ((x0 + x1) / 2, yc - wd / 2, ZT + ht), (x0, yc, ZT + ht), (x1, yc, ZT + ht)], 2.0, nm + 'R')
    xk = x0 + 8.0 if nm == 'RadioBlock' else (x0 + x1) / 2
    hole(nm, xk, yc, ZT - 1, 'Z', 6.8, ht + 2, nm + 'Bolt')
    cyl(kn, xk, yc, ZT + ht, 'Z', 7.5, 5.0)
    fillet(kn, [(xk + 7.5, yc, ZT + ht + 5.0)], 1.0, kn + 'R')

# ---- cooling vents on Skin (preserve >= 13,744 mm2 gross inlet & 9,400 mm2 gross exhaust; balanced horizontal belt!)
RIB_W = 1.2
INLET = [(-115.0, 18.0, -46.0, 36.0), (19.0, 49.0, -14.0, 36.0), (50.0, 104.0, -14.0, 14.0)]
EXHAUST = [(-116.0, -56.0, -46.0, 33.0), (-55.0, 5.0, -46.0, 33.0)]
def wall_strip_pts(sy, za, zb, din, dout):
    """Exact 2-segment YZ wall strip following vertical side below Z_CHINE=16 and 4.2-deg inward lean above Z_CHINE."""
    def yo(z): return YS - T_LEAN * max(0.0, z - Z_CHINE)
    if zb <= Z_CHINE:
        pts = [(sy * (yo(za) - din), za), (sy * (yo(za) - dout), za), (sy * (yo(zb) - dout), zb), (sy * (yo(zb) - din), zb)]
    elif za >= Z_CHINE:
        pts = [(sy * (yo(za) - din), za), (sy * (yo(za) - dout), za), (sy * (yo(zb) - dout), zb), (sy * (yo(zb) - din), zb)]
    else:
        pts = [(sy * (yo(za) - din), za), (sy * (yo(za) - dout), za),
               (sy * (YS - dout), Z_CHINE), (sy * (yo(zb) - dout), zb),
               (sy * (yo(zb) - din), zb), (sy * (YS - din), Z_CHINE)]
    return pts if sy > 0 else pts[::-1]
def vent(tag, sy, x0, x1, z0, z1):
    # Inner recess & mesh strictly follow the exact vertical + 4.2-deg wall profile (zero protruding ribs or floating mesh!)
    yz_poly(tag + 'RecSk', x0 - 3.0, wall_strip_pts(sy, z0 - 3.0, z1 + 3.0, W + 1.0, W - 0.6))
    extrude(tag + 'RecSk', (x1 - x0) + 6.0, tag + 'Rec'); cut('Skin', [tag + 'Rec'])
    cmd('sketch.create', plane={'origin': ['0 mm', f'{sy * (YS - 10.0)} mm', '0 mm'], 'x_dir': [1, 0, 0], 'y_dir': [0, 0, 1]}, name=tag + 'Sk')
    cmd('sketch.line', closed=True, points=[f2((x0, z0)), f2((x1, z0)), f2((x1, z1)), f2((x0, z1))])
    for i in (1, 2, 3, 4): cmd('sketch.fillet', point=f'l{i}.end', radius='4 mm')
    cmd('sketch.finish')
    cmd('solid.extrude', sketch=tag + 'Sk', distance='14 mm', distance2='14 mm', operation='cut', targets=['Skin'], name=tag + 'X')
    nr = round((x1 - x0) * 0.10 / RIB_W) - 1
    ribs = []
    for k in range(nr):
        x = x0 + (x1 - x0) * (k + 1) / (nr + 1)
        yz_poly(f'{tag}Rib{k}Sk', x - RIB_W / 2, wall_strip_pts(sy, z0 - 1.0, z1 + 1.0, W - 0.6, 0.1))
        extrude(f'{tag}Rib{k}Sk', RIB_W, f'{tag}Rib{k}'); ribs.append(f'{tag}Rib{k}')
    join('Skin', ribs)
    yz_poly(tag + 'MeshSk', x0 - 3.0, wall_strip_pts(sy, z0 - 3.0, z1 + 3.0, W, W - 0.6))
    extrude(tag + 'MeshSk', (x1 - x0) + 6.0, tag + 'Mesh')
    return (x1 - x0) * (z1 - z0) - (4 - math.pi) * 16.0
A_IN = sum(vent(f'In{i}', 1, *v) for i, v in enumerate(INLET))
A_EX = sum(vent(f'Ex{i}', -1, *v) for i, v in enumerate(EXHAUST))
join('In0Mesh', ['In1Mesh', 'In2Mesh']); cmd('body.rename', body='In0Mesh', name='InletMesh')
join('Ex0Mesh', ['Ex1Mesh']); cmd('body.rename', body='Ex0Mesh', name='ExhMesh')
extract('SkinR', 'Skin', [(-300, 300, -200, 0, -200, 200)], keep=True)
extract('SkinL', 'Skin', [(-300, 300, 0, 200, -200, 200)], keep=False)

# ======================================= colours, exports, parameters =================================================
COL = [('SkinL', DARK), ('SkinR', DARK), ('InletMesh', MESH), ('ExhMesh', MESH), ('BottomPanel', '#3a3d40'),
       ('FrontCover', DARK), ('StopCap', DARK), ('RearCover', DARK), ('RearStopCap', DARK),
       ('CamPane', GLASS), ('CamBoard', '#1d2a22'), ('Shell', LIGHT), ('Cowl', LIGHT),
       ('TrackL', AL), ('TrackR', AL), ('RadioBlock', DARK), ('GnssBlock', DARK),
       ('KnobRadio', '#1a1b1c'), ('KnobGnss', '#1a1b1c'), ('Grommets', '#1a1b1c'), ('NeckGrommet', '#1a1b1c')]
if not CAP:
    COL += [('L2Base', '#2c2f34'), ('L2Deck', '#15181d'), ('L2Head', '#111419'), ('L2Window', '#040608'), ('L2Bracket', AL)]
else:
    COL += [('NoseCapLow', DARK), ('GrommetB', '#1a1b1c'), ('C1Base', '#2a2c2e'), ('C1Rotor', '#151617')]
for b_, col in COL: cmd('appearance.assign', bodies=[b_], color=col)
cmd('browser.visibility', visible=False, folder='sketches')
cmd('browser.visibility', visible=False, items=['CamBoard'])
OUT = dict(DL=DL, FI=FI, FO=FO, HIP=HIP, RY=RY, XSK=XSK, CAPX=CAPX, KC=KC, JY=JY, ZF=ZF, ZSK=ZSK, ZSB=ZSB, ZT=ZT,
           ZT_REQ=dict(header=Z_HDR, top_profile=Z_TOP_PROF, pack_top=PT),
           Z_CHINE=Z_CHINE, LEAN_DEG=LEAN_DEG, R1=R1, R2=R2, R3=R3, X_ARC0=X_ARC0, X_FRONT=X_FRONT, Y_FRONT=Y_FRONT, R_S=R_S,
           L2_PITCH=L2_PITCH, M=[MX, MZ], OPT_C=OPT_C, L2_GROUND_X_NEG6=L2_GROUND_X_NEG6, L2_GROUND_X_0=L2_GROUND_X_0,
           LENS=LENS, TILT=TILT, CAM=[CAM_W, CAM_H, CAM_D], C1=C1S,
           TRACK=dict(W=TT_W, D=TT_D, yc=YT, x0=TT_X0, x1=TT_X1, L=TT_L, holes=TT_HOLES, dado_w=DADO_W, dado_d=DADO_D),
           A_IN=A_IN, A_EX=A_EX, INLET=INLET, EXHAUST=EXHAUST, PORTS=PORTS, SHELL_SCR=SHELL_SCR, DECK_SCR=DECK_SCR,
           RBORE=RBORE, R_COL=R_COL, X_MNT=X_MNT, NECK_BOLTS=NECK_BOLTS)
json.dump(dict(meta=dict(material='ASA'), commands=C), open(HERE + f'body_v10{"_cap" if CAP else ""}.json', 'w'), indent=1)
if not CAP: json.dump(OUT, open(HERE + 'body_v10_params.json', 'w'), indent=1)
print(json.dumps({k: OUT[k] for k in ('ZT', 'Z_CHINE', 'LEAN_DEG', 'R1', 'R_S', 'L2_PITCH', 'OPT_C', 'L2_GROUND_X_NEG6', 'A_IN', 'A_EX')}, default=lambda o: round(o, 2)))
