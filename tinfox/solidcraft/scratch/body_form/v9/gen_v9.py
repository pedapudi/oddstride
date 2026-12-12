"""Tinfox body v9: the lengthened two-face layout (scratch/layout_2deck/layout_belly_top.json) under one body form.
usage: gen_v9.py [cap]   -> body_v9.json (L2 build) / body_v9_cap.json (C1 build); body_v9_params.json
Pieces: two dark side skins (side, bilge or 45 deg keel, upper wall to the rail seat), a removable light top shell
(pack-front ramp -> 88 flat -> rising line), a fixed light cowl ahead of the skins (front frame, C1 seat, head with the L2
hung under its chin and the stereo camera in its face), a bent 5052 bottom panel (100 mm trough), two 2020 rails.
v9 frame: symmetric about the chassis middle; layout X - DL/2. Every value is derived from a stated requirement
(comment) or is a named look parameter (LOOK)."""
import json, math, sys
A = sys.argv[1:]
CAP = 'cap' in A
HERE = '/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form/v9/'
LAY = json.load(open('/home/sunil/git/oddstride/tinfox/solidcraft/scratch/layout_2deck/layout_belly_top.json'))
# ---------------- chassis length (parametric): the layout inserts DL at the pack front; v9 is symmetric
DL = float(A[A.index('--dl') + 1]) if '--dl' in A else 56.7
SH = DL / 2
def LX(x): return x - SH                     # layout X -> v9 X
FI = 132.45 + SH; FO = FI + 13.0            # front end-frame inner / outer face (rear mirrored)
HIP = 221.9 + SH
RY = 68.0                                     # params roll_y (current end frames: window R45.5 about Y 68)
ZS = 49.25                                    # end-frame top = rear deck underside
PF, PT = LX(-28.0), 140.8                    # pack front, pack top
W = 2.4                                       # ASA wall
R1, R2, R3 = 10.0, 4.0, 0.8                   # radius family
REV = 0.8; H = REV / 2                        # reveal at every split
YS = 100.3                                    # side: packs 97.4 + 0.5 air + 2.4 wall
ZSK = 83.6                                    # skin top = rail seat: Orange Pi header top 66.55 (plate +0.6) + 16.85 pull = 83.4, +0.2
CAPX = FI - (132.45 - 92.9)                   # RS06 roll rear cap face (old frame X 92.9)
XSK = CAPX - 2.0                              # skin ends 2 behind it; the leg leaves +X then +Y (away from the skin)
# ---------------- bottom panel and keel (owner: 100 mm trough, 13.65 deeper; one bent 5052 panel)
PAN_T = 3.175
TR_HW = 50.0
ZF = -73.45 - PAN_T                           # trough underside; inner face -73.45 (layout)
KC = TR_HW - ZF                               # keel line z = y - KC through the trough's outer corner (45 deg walls)
ZJ = -62.2                                    # wall top = skin joint (flats: wall 20.4 slant, >= 12.1 after the bend)
JY = ZJ + KC
R_BIL = 14.0                                  # rear bilge round: the fans' outer-bottom corner (97.9, -45.45) stays on the flat wall
KX0, KX1 = 8.0, 44.0                          # keel transition: box section behind the fans (X <= 5.65), full 45 deg keel from
                                              # X 44 (front feet sweep under the body: free |Y| 74-80 at Z -58 for X >= 50)
R_KN = 16.0                                   # keel-to-side knuckle round
# ---------------- upper wall taper (front thigh sweep: free |Y| 78-84 at Z 46-54 for X 110-122)
TAPER = [(50.0, YS - 2.0, 44.0), (90.0, 88.0, 46.0), (XSK + 6.0, 73.6, 52.0)]   # (X, wall half-width above the knee, knee Z)
def taper_y(x):
    if x <= TAPER[0][0]: return YS
    for (xa, ya, _), (xb, yb, _) in zip(TAPER, TAPER[1:]):
        if x <= xb: return ya + (yb - ya) * (x - xa) / (xb - xa)
    return TAPER[-1][1]
# ---------------- rails: 2020 aluminium extrusion, 6 mm slot, M5 drop-in T-nuts (the most common US-stocked T-slot)
RAIL = dict(y0=YS - 20.0, y1=YS, z0=ZSK, z1=ZSK + 20.0, x0=-10.0, x1=100.0)
# ---------------- head: L2 hung under the chin (pitch BETA below forward), camera in the face above it
BETA = float(A[A.index('--beta') + 1]) if '--beta' in A else 70.0
ca, sa = math.cos(math.radians(BETA)), math.sin(math.radians(BETA))
ax, nx_ = (ca, -sa), (sa, ca)                 # L2 axis (forward-down) and the in-plane normal (forward-up)
MX, MZ = 218.0, 109.7                         # L2 mounting-face centre: dome centre (MX + 27.35 ax) at Z 80 keeps the dome
                                              # >= 5.25 off the front legs (free |Y| 20-48 at Z 46-70, X 224-260); X: the dome
                                              # clears the frame pad (dome Z < 47 only at X > 209)
def axP(s_, r_): return (MX + s_ * ax[0] + r_ * nx_[0], MZ + s_ * ax[1] + r_ * nx_[1])
S_FACE = 20.0                                 # chin face: the base sits 20 deep in its bore, 4 of it and the dome proud
RBORE = 37.5 + 3.0                            # 3 mm air round the base (maker: air on all sides); the annulus vents the head
R_CHIN = 46.0                                 # chin face to r = +-46 (bore 40.5 + 5.5 land)
P_LO, P_HI = axP(S_FACE, -R_CHIN), axP(S_FACE, R_CHIN)
CAM_W, CAM_H, CAM_D = 85.0, 24.0, 18.0        # IMX219-83 stereo board reserve (layout box 85 x 24 x 18)
FOOT_X, GROUND = HIP - 11.0, -297.4           # stand foot X, ground Z (v8 basis)
AHEAD, VFOV = 350.0, 50.0
LENS0 = (P_HI[0] + 6.0, P_HI[1] + 12.0)
TILT = math.degrees(math.atan((LENS0[1] - GROUND) / (FOOT_X + AHEAD - LENS0[0]))) - VFOV / 2
uF = (math.sin(math.radians(TILT)), math.cos(math.radians(TILT)))   # up the camera face (square to the camera axis)
nF = (math.cos(math.radians(TILT)), -math.sin(math.radians(TILT)))  # camera axis
A_LENS = 10.0                                 # lens up the face from the chin edge: window 14 tall clears the R6 chin round
LENS = (P_HI[0] + A_LENS * uF[0] - 3.4 * nF[0], P_HI[1] + A_LENS * uF[1] - 3.4 * nF[1])
CAM_TOP = (LENS[0] + CAM_H / 2 * uF[0] - CAM_D * nF[0], LENS[1] + CAM_H / 2 * uF[1] - CAM_D * nF[1])   # board's top-rear corner
# ---------------- top line (side silhouette): pack top -> 35 deg ramp -> 88 flat -> one rising line to the head
ZTF = 88.0                                    # flat: shell inner 85.6 over the Pi header strip (needs >= 83.4)
RAMP = 35.0                                   # LOOK
Q0 = (PF + REV, PT)
Q1 = (Q0[0] + (PT - ZTF) / math.tan(math.radians(RAMP)), ZTF)
Q2 = (80.0, ZTF)                              # LOOK: rise starts over the logic's front half
RQ1, RQ2 = 72.0, 260.0                        # LOOK: concave blends
# the rising line is set by the camera: it passes the board's top-rear corner with wall + 1 mm air
K_RISE = (CAM_TOP[1] + W + 1.0 - ZTF) / (CAM_TOP[0] - Q2[0])
QC = (CAM_TOP[0], CAM_TOP[1] + W + 1.0)                                # crest: the line levels off over the camera board
Q3 = (P_HI[0] + (QC[1] - P_HI[1]) / uF[1] * uF[0], QC[1])               # head front-top corner: camera face meets the crest
RQC = 80.0                                    # LOOK: convex crest round
def ztop(x):
    if x >= QC[0]: return QC[1]
    if x >= Q2[0]: return ZTF + K_RISE * (x - Q2[0])
    if x >= Q1[0]: return ZTF
    return ZTF + (Q1[0] - x) * math.tan(math.radians(RAMP))
GUARD_LAND = [(40.0, 32.0), (40.0, -32.0)]    # (r, Y) on the chin face ahead of the bore: M4 heat-set inserts for the later guard
# ---------------- cowl stations: (x, base z, half-width at base, lean deg, shoulder r)
C1S = dict(x=LX(LAY['c1']['x']), y=LAY['c1']['y'], base=55.6, h=41.3, z=112.98)   # layout_belly_top C1 box base (the brief's 104 is an older value)
ZPAD, PAD_X = 42.8, (FO, FO + 30.05)          # end-frame cradle pad top and X (current part)
ROOT_TAPS = [(FO + 14.55, 28.0), (FO + 14.55, -28.0)]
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
def extrude(sk, d, name, d2=None, op='new', targets=None):
    kw = dict(sketch=sk, distance=f'{d} mm', operation=op, name=name + 'X')
    if d2 is not None: kw['distance2'] = f'{d2} mm'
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
def mirror_y(pts): return [(-y, z) for y, z in pts[::-1]]

# ======================================= side skins =======================================
def rear_section(w):
    """outer (w=0) or inner (w=W) full section of the box part: bottom flat at ZJ, bilge round, side, top at ZSK."""
    ys, zb, zt = YS - w, ZJ + w, ZSK + (5.0 if w else 0.0)
    half = [(0.0, zb), (ys, zb), (ys, zt), (0.0, zt)]
    return half
def section_sk(name, x, w):
    ys, zb, zt = YS - w, ZJ + w, ZSK + (5.0 if w else 0.0)
    pts = [(-ys, zb), (ys, zb), (ys, zt), (-ys, zt)]
    yz_poly(name, x, pts, [(1, R_BIL - w), (4, R_BIL - w)])
def keel_tri(name, x, c, w):
    """cutter triangle outside the keel line z = y - c (+ the inner offset), one side (+Y); mirrored by a second sketch"""
    cc = c - w * math.sqrt(2.0)
    zlo, yhi = ZJ - 30.0, YS + 30.0
    for sy, tag in ((1, 'P'), (-1, 'N')):
        pts = [(sy * (zlo + cc), zlo), (sy * yhi, zlo), (sy * yhi, yhi - cc)]
        yz_poly(f'{name}{tag}', x, pts)
def skin_solid(name, w):
    ext = 5.0 if w else 0.0
    section_sk(name + 'Sec', -XSK - ext, w)
    extrude(name + 'Sec', 2 * (XSK + ext), name)
    c0 = (YS - R_BIL) + (-ZJ - R_BIL) + R_BIL * math.sqrt(2.0) + 0.5      # line just outside the bilge round (cuts nothing)
    keel_tri(name + 'K0', KX0, c0, w); keel_tri(name + 'K1', KX1, KC, w); keel_tri(name + 'K2', XSK + 20, KC, w)
    for tag in ('P', 'N'):
        cmd('solid.loft', sections=[{'sketch': f'{name}K0{tag}'}, {'sketch': f'{name}K1{tag}'}], operation='new', body_name=f'{name}Kl{tag}', name=f'{name}Kl{tag}L')
        cmd('solid.loft', sections=[{'sketch': f'{name}K1{tag}'}, {'sketch': f'{name}K2{tag}'}], operation='new', body_name=f'{name}Kp{tag}', name=f'{name}Kp{tag}L')
        cut(name, [f'{name}Kl{tag}', f'{name}Kp{tag}'], name=f'{name}Keel{tag}')
    # upper-wall taper (front thigh sweep): sections outside (half-width above the knee, 45 deg chamfer below it)
    for sy, tag in ((1, 'P'), (-1, 'N')):
        names = []
        for k, (x_, yt, zk) in enumerate(TAPER):
            yt_ = yt - w; zk_ = zk - w * (math.sqrt(2.0) - 1.0)
            ys_ = YS - w + 0.3
            z0 = zk_ - (ys_ - yt_)
            rr = 1.5 if k == 0 else 12.0
            pts = [(ys_, z0 - 40), (ys_, z0), (yt_, zk_), (yt_, 140.0), (YS + 40, 140.0), (YS + 40, z0 - 40)]
            pts = [(sy * a_, b_) for a_, b_ in pts]
            fil = [(1, rr), (2, rr)]
            if sy < 0: pts = pts[::-1]; fil = [(4, rr), (5, rr)]
            yz_poly(f'{name}Tp{k}{tag}', x_ + (8.0 if (w and k == len(TAPER) - 1) else 0.0), pts, fil)
            names.append(f'{name}Tp{k}{tag}')
        cmd('solid.loft', sections=[{'sketch': n_} for n_ in names], operation='new', body_name=f'{name}Tap{tag}', name=f'{name}Tap{tag}L')
        cut(name, [f'{name}Tap{tag}'], name=f'{name}Taper{tag}')
skin_solid('Skin', 0.0)
skin_solid('SkinIn', W)
cut('Skin', ['SkinIn'], name='SkinHollow')
# open the bottom inboard of the panel joint (the panel closes it), the rear above the deck line behind the pack front
box('PanSlot', -XSK - 10, XSK + 10, -(JY + REV), JY + REV, ZJ - 10, ZJ + W - 0.01); cut('Skin', ['PanSlot'])
box('RearTop', -XSK - 10, PF + REV, -150, 150, ZS - H, 150); cut('Skin', ['RearTop'])
# panel lugs: the skin carries an inner land along the panel wall (lap behind the joint), M4 heat-set inserts square to the wall
LUG_X = [-95.0, 95.0]
for x_ in LUG_X:
    for sy, tag in ((1, 'P'), (-1, 'N')):
        cin = KC - PAN_T * math.sqrt(2.0)        # the panel wall's inner face line z = y - cin
        p_top = (JY + 6.0, ZJ + 6.0 - 6.0)       # up on the skin
        pts = [(sy * (-66.0 + cin), -66.0), (sy * (ZJ + W + cin + 8.0), ZJ + W), (sy * (ZJ + W + cin + 18.0), ZJ + W + 3.0),
               (sy * (-66.0 + cin + 7.0 * math.sqrt(2.0)), -66.0 + 0.0)]
        if sy < 0: pts = pts[::-1]
        yz_poly(f'Lug{x_:.0f}{tag}Sk', x_ - 8.0, pts)
        extrude(f'Lug{x_:.0f}{tag}Sk', 16.0, f'Lug{x_:.0f}{tag}')
        join('Skin', [f'Lug{x_:.0f}{tag}'])
# top flange: the shell edge and the rail sit on it (X from the pack front to the skin end), deck flange at the rear
for sy, tag in ((1, 'P'), (-1, 'N')):
    y0, y1 = sorted((sy * 68.0, sy * (YS - 1.0)))
    box(f'TopFl{tag}', PF + REV, XSK, y0, y1, ZSK - W, ZSK)
    cut(f'TopFl{tag}', ['SkinTapP' if False else f'SkinIn'], keep=True) if False else None
    join('Skin', [f'TopFl{tag}'])
    y0, y1 = sorted((sy * 86.0, sy * (YS - 1.0)))
    box(f'DeckFl{tag}', -XSK + R1, PF + REV, y0, y1, ZS - H - W, ZS - H)
    join('Skin', [f'DeckFl{tag}'])
DECK_SCR = [(-100.0, 92.0), (-70.0, 92.0), (-100.0, -92.0), (-70.0, -92.0)]   # deck corners |Y| 46-97: flush M3 x 8 (ISO 10642) into inserts
for k, (x_, y_) in enumerate(DECK_SCR):
    cyl(f'DkBoss{k}', x_, y_, ZS - H - W - 5.0, 'Z', 4.5, 5.0); join('Skin', [f'DkBoss{k}'])
    hole('Skin', x_, y_, ZS - H - 6.0, 'Z', 4.0, 6.1, f'DkIns{k}')
# trim the top flange to the taper (outside the tapered wall) and the Orange Pi header pull strip under the rail
skin_taper_trim = []
for sy, tag in ((1, 'P'), (-1, 'N')):
    pts = [(TAPER[0][0], sy * (YS - 1.0)), (TAPER[1][0], sy * (TAPER[1][1] - 1.0)), (XSK + 10, sy * (TAPER[2][1] - 1.0 - 2.4)), (XSK + 10, sy * 200.0), (TAPER[0][0], sy * 200.0)]
    if sy < 0: pts = pts[::-1]
    poly(f'FlTrim{tag}Sk', 'XY', pts, offset=ZSK - 10)
    extrude(f'FlTrim{tag}Sk', 20.0, f'FlTrim{tag}')
    cut('Skin', [f'FlTrim{tag}'])
box('PiPull', LX(67.3) - 1, LX(118.3) + 1, 84.0, 91.0, ZSK - W - 1, ZSK + 1); cut('Skin', ['PiPull'])

# ======================================= bottom panel (5052-H32 1/8 in, bent) =======================================
XP = FO + REV                                  # runs under both end frames to their outer faces
tb = PAN_T * math.tan(math.radians(22.5))
pts_o = [(-JY, ZJ), (-TR_HW, ZF), (TR_HW, ZF), (JY, ZJ)]
pts = [(-JY, ZJ), (-TR_HW, ZF), (TR_HW, ZF), (JY, ZJ), (JY - PAN_T * math.sqrt(2.0), ZJ), (TR_HW - tb, ZF + PAN_T), (-(TR_HW - tb), ZF + PAN_T),
       (-(JY - PAN_T * math.sqrt(2.0)), ZJ)]
yz_poly('PanSec', -XP, pts, [(1, PAN_T + PAN_T), (2, PAN_T + PAN_T), (5, PAN_T), (6, PAN_T)])
extrude('PanSec', 2 * XP, 'BottomPanel')
# end flaps on the trough floor up to 0.8 under the frames (ski ends): |Y| <= 44, flat 26.6 tall
for sx, tag in ((1, 'F'), (-1, 'R')):
    x0 = sx * XP
    pts = [(x0, ZF), (x0 + sx * 0.001, ZF), (x0, ZF)]
    box(f'Flap{tag}', min(x0, x0 - sx * PAN_T), max(x0, x0 - sx * PAN_T), -44.0, 44.0, ZF, -46.0 - REV)
    join('BottomPanel', [f'Flap{tag}'])
for x_ in LUG_X:
    for sy in (1, -1):
        # through the wall, square to it, at the lug centre (wall mid-height)
        zc = -66.0 + 4.0; yc = sy * (zc + KC)
        nrm = [0, -sy * math.sqrt(0.5), math.sqrt(0.5)]
        cmd('solid.cylinder', diameter='4.5 mm', height='14 mm', base=[f'{x_:.3f} mm', f'{yc + sy * 6 * math.sqrt(0.5):.3f} mm', f'{zc - 6 * math.sqrt(0.5):.3f} mm'],
            axis=nrm, operation='cut', targets=['BottomPanel'], name=f'PanH{x_:.0f}{sy}')
        cmd('solid.cylinder', diameter='5.6 mm', height='9 mm', base=[f'{x_:.3f} mm', f'{yc - sy * PAN_T * math.sqrt(0.5):.3f} mm', f'{zc + PAN_T * math.sqrt(0.5):.3f} mm'],
            axis=nrm, operation='cut', targets=['Skin'], name=f'LugIns{x_:.0f}{sy}')

# ======================================= rails (2020, 6 mm slot) =======================================
for sy, tag in ((1, 'L'), (-1, 'R')):
    y0, y1 = sorted((sy * RAIL['y0'], sy * RAIL['y1']))
    box(f'Rail{tag}', RAIL['x0'], RAIL['x1'], y0, y1, RAIL['z0'], RAIL['z1'])
    yc = sy * (RAIL['y0'] + RAIL['y1']) / 2
    for k, (axis_, base_) in enumerate((('Z', (yc, RAIL['z1'] - 6.0)), ('Z', (yc, RAIL['z0'] - 0.01)))):
        pass
    # slot openings (6.2 wide, 6 deep) on the top and the outer face; the T-groove behind is the extrusion's own
    box(f'RailST{tag}', RAIL['x0'] - 1, RAIL['x1'] + 1, yc - 3.1, yc + 3.1, RAIL['z1'] - 6.0, RAIL['z1'] + 1); cut(f'Rail{tag}', [f'RailST{tag}'])
    yo = sy * RAIL['y1']; y0_, y1_ = sorted((yo, yo - sy * 6.0))
    zc = (RAIL['z0'] + RAIL['z1']) / 2
    box(f'RailSO{tag}', RAIL['x0'] - 1, RAIL['x1'] + 1, y0_, y1_ + (0.01 if sy > 0 else -0.01), zc - 3.1, zc + 3.1); cut(f'Rail{tag}', [f'RailSO{tag}'])
    hole(f'Rail{tag}', RAIL['x0'] - 1, yc, zc, 'X', 4.2, RAIL['x1'] - RAIL['x0'] + 2, f'RailCore{tag}')

# ======================================= top shell =======================================
# side profile: ramp from the pack top, flat 88, the rising line to the skin end; one piece, flat open bottom at ZSK + H
ZSB = ZSK + H
prof = [(Q0[0], ZSB), (XSK, ZSB), (XSK, ztop(XSK)), Q2, Q1, Q0]
xz_poly('ShellSideSk', prof, [(3, RQ2), (4, RQ1)])
extrude('ShellSideSk', 120.0, 'Shell', d2=120.0)
# plan: full width at the ramp (shoulders flat at the rail top: the rail line runs on to the packs), between the rails
# (reveal 0.8 to their inner faces) from the rail rear end, then the skin taper at the front
yr = RAIL['y0'] - REV
plan = [(Q0[0], -YS), (RAIL['x0'] - REV, -YS), (RAIL['x0'] - REV, -yr), (110.7, -yr), (XSK, -taper_y(XSK)),
        (XSK, taper_y(XSK)), (110.7, yr), (RAIL['x0'] - REV, yr), (RAIL['x0'] - REV, YS), (Q0[0], YS)]
poly('ShellPlanSk', 'XY', plan, offset=ZSB)
extrude('ShellPlanSk', 80.0, 'ShellPlan')
inter('Shell', ['ShellPlan'])
# shoulders: the ramp only rises between the rail lines; outside |Y| 80 the shell stays at the rail top
box('ShoulderCutP', Q0[0] - 1, RAIL['x0'] - REV + 0.01, RAIL['y0'], YS + 1, RAIL['z1'], 200); cut('Shell', ['ShoulderCutP'])
box('ShoulderCutN', Q0[0] - 1, RAIL['x0'] - REV + 0.01, -YS - 1, -RAIL['y0'], RAIL['z1'], 200); cut('Shell', ['ShoulderCutN'])
cmd('solid.shell', faces=[[30.0, 0.0, ZSB]], thickness=f'{W} mm', body='Shell', name='ShellHollow')
# logic-edge rib under the shell (steers the top-band air over the logic and the Pi; layout cooling2 'T top band')
XRIB = LX(51.0)
box('ShellRib', XRIB - 0.6, XRIB + 0.6, -yr + W, yr - W, 74.0, ZTF - W + 0.01); join('Shell', ['ShellRib'])
# 4 x M3 x 10 from outside: two on the front crown, two on the rear shoulders (deep counterbores), into skin inserts
SHELL_SCR = [(108.0, 74.0), (108.0, -74.0), (PF + 18.0, 90.3), (PF + 18.0, -90.3)]
for k, (x_, y_) in enumerate(SHELL_SCR):
    zt_ = ztop(x_) if abs(y_) < 80 else RAIL['z1']
    cyl(f'ShCol{k}', x_, y_, ZSB, 'Z', 4.5, zt_ - ZSB - 0.5); join('Shell', [f'ShCol{k}'])
    hole('Shell', x_, y_, ZSB + W, 'Z', 6.5, 60, f'ShCb{k}')
    hole('Shell', x_, y_, ZSB - 1, 'Z', 3.4, 10, f'ShH{k}')
    cyl(f'SkBoss{k}', x_, y_, ZSK - W - 6.0, 'Z', 4.5, 6.0); join('Skin', [f'SkBoss{k}'])
    hole('Skin', x_, y_, ZSK - 8.0, 'Z', 4.0, 8.1, f'SkIns{k}')

# cable ports: one grommeted 12.7 (1/2 in) panel hole beside each rail, on the 88 flat, for the rail modules' leads
PORTS = [(72.0, 70.0), (72.0, -70.0)]
for k, (x_, y_) in enumerate(PORTS):
    hole('Shell', x_, y_, ZTF - W - 1, 'Z', 12.7, 5, f'Port{k}')
    cyl(f'Grommet{k}', x_, y_, ZTF - W - 1.0, 'Z', 8.5, W + 2.0); hole(f'Grommet{k}', x_, y_, ZTF - W - 2, 'Z', 7.0, 8, f'GromBore{k}')
join('Grommet0', ['Grommet1']); cmd('body.rename', body='Grommet0', name='Grommets')
# ======================================= cowl: nose and head (fixed) =======================================
def station_pts(x, zb, yb, lean, zp, w=0.0):
    ln = math.radians(lean); d = (math.sin(ln), math.cos(ln))
    p0 = (yb - w * math.cos(ln), zb + w)
    t = (zp - w - p0[1]) / d[1]; tr = (p0[0] + t * d[0], zp - w)
    return [(-p0[0], p0[1]), p0, tr, (-tr[0], tr[1])]
CST = [(120.0 + REV, 51.65, taper_y(XSK), 0.0, 6.0),
       (150.0, 51.65, 66.0, 3.0, 8.0),
       (FO + 2.2, 51.65, 56.0, 6.0, R1),
       (215.0, 66.0, 51.0, 8.0, R1),
       (QC[0], 84.0, 49.0, 7.0, R1),
       (Q3[0] + 6.0, 92.0, 47.0, 6.0, R1)]
def cowl_loft(name, w):
    for i, (x_, zb, yb, ln, rs) in enumerate(CST):
        zp = ztop(x_)
        pts = station_pts(x_, zb, yb, ln, zp, w)
        xx = x_ + ((-3.0 if i == 0 else 4.0 if i == len(CST) - 1 else 0.0) if w else 0.0)
        yz_poly(f'{name}St{i}', xx, pts, [(1, max(rs - w, 0.6)), (2, max(rs - w, 0.6)), (3, max(4.0 - w, 0.6)), (4, max(4.0 - w, 0.6))])
    cmd('solid.loft', sections=[{'sketch': f'{name}St{i}'} for i in range(len(CST))], operation='new', body_name=name, name=name + 'L')
cowl_loft('Cowl', 0.0)
# side profile: underside over the frame, the throat at the frame face, the chin face (L2 mount) and the camera face
def chin_z(x): return P_LO[1] + (x - P_LO[0]) * math.tan(math.radians(90 - BETA))
XTH = FO + 2.2
CPROF = [(120.0 + REV - 5, 51.65), (XTH, 51.65), (XTH, chin_z(XTH)), P_HI, (Q3[0], Q3[1] + 1.0), (QC[0] - 20.0, Q3[1] + 1.0), (120.0 + REV - 5, ztop(120.8) + 1.0)]
xz_poly('CowlSideSk', CPROF, [(2, 3.0), (3, 6.0), (4, R1)])
extrude('CowlSideSk', 100.0, 'CowlSide', d2=100.0)
inter('Cowl', ['CowlSide'])
cowl_loft('CowlIn', W)
def offset_poly(pts, d):
    n = len(pts); area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n)) / 2
    sg = 1 if area > 0 else -1; L = []
    for i in range(n):
        a_, b_ = pts[i], pts[(i + 1) % n]; tx, tz = b_[0] - a_[0], b_[1] - a_[1]; l_ = math.hypot(tx, tz)
        nin = (-tz / l_ * sg, tx / l_ * sg); L.append(((a_[0] + d * nin[0], a_[1] + d * nin[1]), (tx, tz)))
    out = []
    for i in range(n):
        (p1, d1), (p2, d2) = L[i - 1], L[i]
        den = d1[0] * d2[1] - d1[1] * d2[0]
        t = ((p2[0] - p1[0]) * d2[1] - (p2[1] - p1[1]) * d2[0]) / den
        out.append((p1[0] + t * d1[0], p1[1] + t * d1[1]))
    return out
CPI = offset_poly(CPROF, W)
CPI[0] = (CPI[0][0] - 10, CPI[0][1] - 20); CPI[1] = (CPI[1][0], CPI[1][1] - 20); CPI[-1] = (CPI[-1][0] - 10, CPI[-1][1])
xz_poly('CowlSideInSk', CPI, [(3, 4.0)])
extrude('CowlSideInSk', 100.0, 'CowlSideIn', d2=100.0)
inter('CowlIn', ['CowlSideIn'])
cut('Cowl', ['CowlIn'], name='CowlHollow')
# floor over the stepped plate is open (the cowl's underside there is the plate); foot on the frame's cradle pad
box('CowlFloorOpen', 115.0, XTH - W, -90, 90, 40.0, 51.65 + W + 0.01); cut('Cowl', ['CowlFloorOpen'])
FOOT = dict(x0=PAD_X[0] + REV, x1=PAD_X[1] - 3.0, hy=33.5, z1=58.0)
box('CowlFoot', FOOT['x0'], FOOT['x1'], -FOOT['hy'], FOOT['hy'], ZPAD, chin_z(FOOT['x1']) + 1.0)
box('FootTop', FOOT['x0'] - 1, FOOT['x1'] + 1, -FOOT['hy'] + W, FOOT['hy'] - W, FOOT['z1'], 150); cut('CowlFoot', ['FootTop'])
xz_poly('FootChinSk', [(FOOT['x0'] - 5, 200), (FOOT['x0'] - 5, chin_z(FOOT['x0'] - 5)), (FOOT['x1'] + 5, chin_z(FOOT['x1'] + 5)), (FOOT['x1'] + 5, 200)])
extrude('FootChinSk', 60.0, 'FootChin', d2=60.0); cut('CowlFoot', ['FootChin'])
for sy, tag in ((1, 'P'), (-1, 'N')):          # outer strip raised to Z 46.5 from X 189, land |Y| <= 29 from X 192
    y0, y1 = sorted((sy * 30.5, sy * 45.0)); box(f'FootRelA{tag}', 189.0, 215.0, y0, y1, ZPAD - 1, ZPAD + 3.7)
    y0, y1 = sorted((sy * 29.0, sy * 45.0)); box(f'FootRelB{tag}', 190.8, 215.0, y0, y1, ZPAD - 1, ZPAD + 3.7)
    cut('CowlFoot', [f'FootRelA{tag}', f'FootRelB{tag}'])
join('Cowl', ['CowlFoot'])
for k, (x_, y_) in enumerate(ROOT_TAPS):       # M4 x 12 into the pad's root taps; heads on a 4.2 seat (3 mm L-key from the open rear)
    hole('Cowl', x_, y_, ZPAD - 1, 'Z', 4.5, 30, f'RootH{k}')
    hole('Cowl', x_, y_, ZPAD + 5.0, 'Z', 7.5, 30, f'RootCb{k}')
# L2 bore (chin face), bracket bosses; guard lands ahead of the bore
b0 = axP(-8.0, 0)
cmd('solid.cylinder', radius=f'{RBORE} mm', height=f'{S_FACE + 18.0} mm', base=[f'{b0[0]:.4f} mm', '0 mm', f'{b0[1]:.4f} mm'],
    axis=[ax[0], 0, ax[1]], operation='cut', targets=['Cowl'], name='L2Bore')
for k, (r_, y_) in enumerate(GUARD_LAND):
    p_ = axP(S_FACE, r_)
    cmd('solid.cylinder', diameter='5.6 mm', height='8 mm', base=[f'{p_[0]:.4f} mm', f'{y_:.4f} mm', f'{p_[1]:.4f} mm'],
        axis=[-ax[0], 0, -ax[1]], operation='cut', targets=['Cowl'], name=f'GuardIns{k}')
# camera window (lens pair at Y +-30, the board behind) and its dark pane
def face_sketch(name, c_, hw, hh, rr):
    cmd('sketch.create', plane={'origin': [f'{c_[0]:.6f} mm', '0 mm', f'{c_[1]:.6f} mm'], 'x_dir': [0, 1, 0], 'y_dir': [uF[0], 0, uF[1]]}, name=name)
    cmd('sketch.line', closed=True, points=[f2((-hw, -hh)), f2((hw, -hh)), f2((hw, hh)), f2((-hw, hh))])
    for i in (1, 2, 3, 4): cmd('sketch.fillet', point=f'l{i}.end', radius=f'{rr} mm')
    cmd('sketch.finish')
WC = (LENS[0] + 3.4 * nF[0], LENS[1] + 3.4 * nF[1])
face_sketch('CamWinSk', WC, 38.0, 7.0, 5.0)
cmd('solid.extrude', sketch='CamWinSk', distance='8 mm', distance2='8 mm', operation='cut', targets=['Cowl'], name='CamWinCut')
face_sketch('CamPaneSk', WC, 40.0, 9.0, 6.0)
cmd('solid.extrude', sketch='CamPaneSk', distance='-1.2 mm', operation='new', body_name='CamPane', name='CamPaneX')
cut('Cowl', ['CamPane'], keep=True, name='CamPaneSeat')
# C1 seat: flat land at Z 104 (layout X 203-258, Y -52..4); 4 M2.5 (the C1's own thread) + cable port B
box('C1SeatPocket', C1S['x'] - C1S['base'] / 2 - 0.5, C1S['x'] + C1S['base'] / 2 + 0.5, C1S['y'] - C1S['base'] / 2 - 0.5,
    C1S['y'] + C1S['base'] / 2 + 0.5, C1S['z'], 200)
cut('Cowl', ['C1SeatPocket'])
box('C1SeatFloor', C1S['x'] - C1S['base'] / 2 - 0.5, C1S['x'] + C1S['base'] / 2 + 0.5, C1S['y'] - C1S['base'] / 2 - 0.5,
    C1S['y'] + C1S['base'] / 2 + 0.5, C1S['z'] - W, C1S['z'])
join('Cowl', ['C1SeatFloor'])
for i, a in enumerate((45, 135, 225, 315)):
    r_ = 43.0 / math.sqrt(2.0)
    hole('Cowl', C1S['x'] + r_ * math.cos(math.radians(a)), C1S['y'] + r_ * math.sin(math.radians(a)), C1S['z'] - 8, 'Z', 3.2, 9, f'C1Ins{i}')
hole('Cowl', C1S['x'], C1S['y'], C1S['z'] - 5, 'Z', 14.0, 10, 'PortB')

# ======================================= lidar, camera, covers =======================================
L2_ROT = math.degrees(math.atan2(ax[0], ax[1]))
def to_l2(bodies, s0=0.0):
    cmd('solid.move', bodies=bodies, axis=[0, 1, 0], angle=f'{L2_ROT:.6f} deg', origin=['0 mm', '0 mm', '0 mm'],
        translate=[f'{MX + s0 * ax[0]:.6f} mm', '0 mm', f'{MZ + s0 * ax[1]:.6f} mm'])
if not CAP:
    cyl('L2Base', 0, 0, 0, 'Z', 37.5, 24.0)
    cmd('solid.cylinder', radius='37.6 mm', height='41 mm', base=['0 mm', '0 mm', '24 mm'], axis='Z', operation='new', body_name='L2Head', name='L2HeadX')
    cmd('solid.fillet', edges=[[37.6, 0, 65.0]], radius='30 mm', body='L2Head', name='L2HeadTop')
    cyl('L2Window', 0, 0, 36.5, 'Z', 37.7, 16.0); cyl('L2Keep', 0, 0, 36.0, 'Z', 35.5, 17.0); cut('L2Window', ['L2Keep'])
    to_l2(['L2Base', 'L2Head', 'L2Window'])
    # bracket: 5052 1/8 in disc-plate at s -3.175..0 on 4 cowl bosses (M3 inserts); 4 M3 into the L2 (PCD 51)
    cyl('L2Bracket', 0, 0, -3.175, 'Z', 44.0, 3.175)
    to_l2(['L2Bracket'])
else:
    cyl('BlankCap', 0, 0, S_FACE - 4.0, 'Z', RBORE - 0.4, 4.0)
    cyl('BlankCapLip', 0, 0, S_FACE - 0.01, 'Z', RBORE + 2.0, 1.6)
    join('BlankCap', ['BlankCapLip'])
    to_l2(['BlankCap'])
# camera board (reserve) behind the window
def cam_box(name, u0, u1, v0, v1, y0, y1):
    P = lambda u, v: (LENS[0] + u * nF[0] + v * uF[0], LENS[1] + u * nF[1] + v * uF[1])
    xz_poly(name + 'Sk', [P(u0, v0), P(u1, v0), P(u1, v1), P(u0, v1)])
    extrude(name + 'Sk', y1, name, d2=-y0)
cam_box('CamBoard', -CAM_D, 0.0, -CAM_H / 2, CAM_H / 2, -CAM_W / 2, CAM_W / 2)
if CAP:
    box('C1Base', C1S['x'] - C1S['base'] / 2, C1S['x'] + C1S['base'] / 2, C1S['y'] - C1S['base'] / 2, C1S['y'] + C1S['base'] / 2, C1S['z'], C1S['z'] + 23.1)
    cmd('solid.cylinder', radius='25 mm', height='18.2 mm', base=[f"{C1S['x']} mm", f"{C1S['y']} mm", f"{C1S['z'] + 23.1} mm"], axis='Z', operation='new', body_name='C1Rotor', name='C1RotX')
else:
    # flush cover over the C1 seat: fills the pocket to the cowl's top line, 2 M2.5 into the seat's C1 inserts
    box('C1Cover', C1S['x'] - C1S['base'] / 2, C1S['x'] + C1S['base'] / 2, C1S['y'] - C1S['base'] / 2, C1S['y'] + C1S['base'] / 2, C1S['z'], 160)
    cmd('body.copy', body='Cowl', name='CowlRef') if False else None
    xz_poly('C1CovTopSk', [(C1S['x'] - 40, ztop(C1S['x'] - 40) + 0.0), (C1S['x'] + 40, ztop(C1S['x'] + 40)), (C1S['x'] + 40, 200), (C1S['x'] - 40, 200)])
    extrude('C1CovTopSk', 100.0, 'C1CovTop', d2=100.0); cut('C1Cover', ['C1CovTop'])
    fillet('C1Cover', [(C1S['x'], C1S['y'] - C1S['base'] / 2, ztop(C1S['x']) - 0.3)], 1.5, 'C1CovEdge') if False else None

# ======================================= radio and GNSS rail modules; antenna =======================================
RAD = LAY['radio']; GN = LAY['gnss']
yr0, yr1 = RAIL['y0'], RAIL['y1']
# radio pod: 50 x 30 x 10 module + a 915 MHz helical (spring) antenna lying along X inside the same plastic cover
box('RadioPod', LX(RAD['x0']), LX(RAD['x1']), yr0, yr1 + 4.0, RAIL['z1'], RAIL['z1'] + 14.0)
fillet('RadioPod', [(LX(RAD['x0']) + 20, yr1 + 4.0, RAIL['z1'] + 14.0)], 4.0, 'RadioPodR') if False else None
box('GnssPod', LX(GN['x0']), LX(GN['x1']), yr0, yr0 + 20.0 + 3.0, RAIL['z1'], RAIL['z1'] + 10.0)

# ---- cooling: +Y inlet (layout cooling2: 13,744.6 mm2 gross over the box and bottom bands and the top band over the logic
# and the Pi, closed over pdn2) and the two -Y fan exhausts (9,400.5 mm2 gross); flush vertical ribs 1.2 at a 0.10 rib
# fraction, a 0.6 dark mesh sheet in a 0.6 recess of the inner face behind each window (adhesive-backed)
RIB_W = 1.2
INLET = [(-115.0, 18.0, -46.0, 24.0), (22.0, 48.0, -14.0, 80.0), (50.0, 104.0, -14.0, 24.0)]
EXHAUST = [(-116.0, -56.0, -46.0, 33.0), (-55.0, 5.0, -46.0, 33.0)]
def vent(tag, sy, x0, x1, z0, z1):
    yi = sy * (YS - W)
    m0, m1 = sorted((yi, yi + sy * 0.6))
    box(tag + 'Rec', x0 - 3, x1 + 3, m0, m1, z0 - 3, z1 + 3); cut('Skin', [tag + 'Rec'])
    cmd('sketch.create', plane={'origin': ['0 mm', f'{sy * (YS - W - 1.0)} mm', '0 mm'], 'x_dir': [1, 0, 0], 'y_dir': [0, 0, 1]}, name=tag + 'Sk')
    cmd('sketch.line', closed=True, points=[f2((x0, z0)), f2((x1, z0)), f2((x1, z1)), f2((x0, z1))])
    for i in (1, 2, 3, 4): cmd('sketch.fillet', point=f'l{i}.end', radius=f'{R2} mm')
    cmd('sketch.finish')
    cmd('solid.extrude', sketch=tag + 'Sk', distance='4 mm', distance2='4 mm', operation='cut', targets=['Skin'], name=tag + 'X')
    nr = round((x1 - x0) * 0.10 / RIB_W) - 1
    r0, r1 = sorted((sy * (YS - W + 0.6), sy * YS))
    ribs = []
    for k in range(nr):
        x = x0 + (x1 - x0) * (k + 1) / (nr + 1)
        box(f'{tag}Rib{k}', x - RIB_W / 2, x + RIB_W / 2, r0, r1, z0 - 1.0, z1 + 1.0); ribs.append(f'{tag}Rib{k}')
    join('Skin', ribs)
    box(tag + 'Mesh', x0 - 3, x1 + 3, m0, m1, z0 - 3, z1 + 3)
    return (x1 - x0) * (z1 - z0) - (4 - math.pi) * R2 ** 2
A_IN = sum(vent(f'In{i}', 1, *v) for i, v in enumerate(INLET))
A_EX = sum(vent(f'Ex{i}', -1, *v) for i, v in enumerate(EXHAUST))
join('In0Mesh', ['In1Mesh', 'In2Mesh']); cmd('body.rename', body='In0Mesh', name='InletMesh')
join('Ex0Mesh', ['Ex1Mesh']); cmd('body.rename', body='Ex0Mesh', name='ExhMesh')
extract('SkinR', 'Skin', [(-300, 300, -200, 0, -200, 200)], keep=True)
extract('SkinL', 'Skin', [(-300, 300, 0, 200, -200, 200)], keep=False)
# ======================================= colours, exports, parameters =======================================
COL = [('SkinL', DARK), ('SkinR', DARK), ('InletMesh', MESH), ('ExhMesh', MESH), ('BottomPanel', '#3a3d40'), ('Shell', LIGHT), ('Cowl', LIGHT), ('RailL', AL), ('RailR', AL), ('CamPane', GLASS),
       ('CamBoard', '#1d2a22'), ('RadioPod', LIGHT), ('Grommets', '#1a1b1c'), ('GnssPod', LIGHT)]
COL += [('L2Base', '#3b3e42'), ('L2Head', '#d4d5d2'), ('L2Window', '#0d0f11'), ('L2Bracket', AL), ('C1Cover', LIGHT)] if not CAP else [('BlankCap', LIGHT), ('C1Base', '#2a2c2e'), ('C1Rotor', '#151617')]
for b_, col in COL: cmd('appearance.assign', bodies=[b_], color=col)
cmd('browser.visibility', visible=False, folder='sketches')
cmd('browser.visibility', visible=False, items=['CamBoard'])
if 'export' in A:
    EXP = ['SkinL', 'SkinR', 'InletMesh', 'ExhMesh', 'BottomPanel', 'Shell', 'Cowl', 'RailL', 'RailR', 'RadioPod', 'GnssPod', 'CamPane', 'CamBoard']
    EXP += ['L2Base', 'L2Head', 'L2Window', 'L2Bracket', 'C1Cover'] if not CAP else ['BlankCap', 'C1Base', 'C1Rotor']
    for b_ in EXP: cmd('file.export', path=HERE + f'out{"_cap" if CAP else ""}/{b_}.stl', bodies=[b_], chord=0.1)
OUT = dict(DL=DL, FI=FI, FO=FO, HIP=HIP, RY=RY, XSK=XSK, CAPX=CAPX, KC=KC, JY=JY, ZF=ZF, ZSK=ZSK, Q=[Q0, Q1, Q2, Q3], K_RISE=K_RISE,
           BETA=BETA, M=[MX, MZ], P_LO=P_LO, P_HI=P_HI, LENS=LENS, TILT=TILT, C1=C1S, RAIL=RAIL, TAPER=TAPER, LUG_X=LUG_X,
           A_IN=A_IN, A_EX=A_EX, INLET=INLET, EXHAUST=EXHAUST, PORTS=PORTS, SHELL_SCR=SHELL_SCR, DECK_SCR=DECK_SCR, QC=QC, CAM_TOP=CAM_TOP, A_LENS=A_LENS, CAM=[CAM_W, CAM_H, CAM_D], S_FACE=S_FACE, RBORE=RBORE, ZPAD=ZPAD, ROOT_TAPS=ROOT_TAPS, GUARD_LAND=GUARD_LAND, L2_ROT=L2_ROT)
json.dump(dict(meta=dict(material='ASA'), commands=C), open(HERE + f'body_v9{"_cap" if CAP else ""}.json', 'w'), indent=1)
if not CAP: json.dump(OUT, open(HERE + 'body_v9_params.json', 'w'), indent=1)
print(json.dumps({k: (OUT[k] if not isinstance(OUT[k], float) else round(OUT[k], 3)) for k in ('XSK', 'KC', 'JY', 'P_LO', 'P_HI', 'LENS', 'TILT', 'K_RISE', 'QC', 'Q', 'A_IN', 'A_EX')}))
