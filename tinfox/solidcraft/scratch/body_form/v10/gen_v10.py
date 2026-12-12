"""Tinfox body v10 (from v9/gen_v9.py): one flat top plane from the pack front to the nose, flat vertical sides, a box
nose with the L2 at its chin facet, two flush aluminium T-tracks in straight dados on the removable top shell.
usage: gen_v10.py [cap]  -> body_v10.json (L2 build) / body_v10_cap.json (C1 build); body_v10_params.json
Pieces: two side skins and the bent 5052 bottom panel (unchanged from v9), a removable flat-topped top shell (pack front to
the skin end), a fixed box nose (cowl) ahead of the skins with the L2, camera and the C1 seat on its flat top,
two cut-to-length T-tracks, radio and GNSS blocks on the tracks.
v9 frame: symmetric about the chassis middle; layout X - DL/2. Every value is derived from a stated requirement
(comment) or is a named look parameter (LOOK)."""
import json, math, sys
A = sys.argv[1:]
CAP = 'cap' in A
HERE = '/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form/v10/'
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
R1, R2, R3 = 10.0, 4.0, 0.8                   # radius family (v9 skins and panel keep these)
R_E = 4.0                                     # v10 edge round: the one treatment on the flat top's long edges and the nose front
                                              # (flat-faced character; leaves >= 2 mm land beside every top counterbore and port)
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
def side_y(x):
    """v10 upper-box half-width: YS behind the facet, the skin taper facet line, then the nose straight NHW"""
    xa = TAPER[1][0] - (TAPER[1][1] - YS) / ((TAPER[1][1] - TAPER[0][1]) / (TAPER[1][0] - TAPER[0][0]))
    if x <= xa: return YS
    if x <= TAPER[1][0]: return YS + (TAPER[1][1] - YS) * (x - xa) / (TAPER[1][0] - xa)
    k = (TAPER[2][1] - TAPER[1][1]) / (TAPER[2][0] - TAPER[1][0])
    return max(NHW, TAPER[1][1] + k * (x - TAPER[1][0]))
NHW = 56.0                                    # nose half-width: front-leg sweep (5.25 free map free9.npz) leaves 58-62 between the
                                              # throat and the chin front for Z >= the chin; 58 less the map's 2 mm Y step
def taper_y(x):
    if x <= TAPER[0][0]: return YS
    for (xa, ya, _), (xb, yb, _) in zip(TAPER, TAPER[1:]):
        if x <= xb: return ya + (yb - ya) * (x - xa) / (xb - xa)
    return TAPER[-1][1]
# ---------------- T-track: flush-mount aluminium woodworking T-track, 3/4 in wide x 3/8 in deep (Rockler Universal T-Track
# listing: 3/4 W x 3/8 D, base holes 4 in on centre 2 in from the ends, takes 1/4 and 5/16 T-bolts and 1/4 hex bolts).
# The inner T profile below is reference geometry only (UNVERIFIED: slot 8.0 open, 14.0 x 4.5 chamber, 1.6 web).
TT_W, TT_D = 19.05, 9.525
DADO_W, DADO_D, DADO_R = TT_W + 0.4, TT_D + 0.2, 3.2   # 0.2 side clearance; floor 0.2 below flush; R3.2 = 6 mm end-mill corners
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
# ---------------- flat top: one plane from the pack front to the nose (no ramp, no rising line)
Z_HDR = ZSK + W                               # Orange Pi header pull: shell inner >= skin top 83.6 (pull 83.4) -> 86.0
Z_CAMR = CAM_TOP[1] + 1.0 + W                 # nose: stereo board's top-rear corner + 1 air + wall = 139.49 (v9 crest)
Z_L2R = MZ + 3.175 * sa + 44.0 * ca + 1.0 + W   # nose: L2 bracket disc (r 44) top edge + 1 air + wall
ZT_REQ = max(Z_HDR, Z_CAMR, Z_L2R)
ZT = PT if PT - ZT_REQ < W + REV else ZT_REQ  # within a wall + reveal (3.2) of the pack top 140.8: set flush with it, so the
                                              # top continues the pack-top plane instead of leaving a 1.3 mm sliver step
Q0 = (PF + REV, PT)
QC = (CAM_TOP[0], ZT)
Q3 = (P_HI[0] + (ZT - P_HI[1]) / uF[1] * uF[0], ZT)   # nose front-top edge: the camera face (square to the camera axis) meets the top
def ztop(x): return ZT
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

# ======================================= top shell (removable, lifts straight up) =======================================
# plan: the skins' side planes carried up (YS, the taper facet line through the skin vertices, to the skin end); side: one
# flat top at ZT from the pack front to the skin end; open bottom on the skin top flange at ZSK + reveal
ZSB = ZSK + H
XA = 90.0 - (88.0 - YS) / ((88.0 - 98.3) / 40.0)          # 41.46: where the facet line through (50, 98.3), (90, 88) leaves YS
plan = [(Q0[0], -YS), (XA, -YS), (90.0, -88.0), (XSK, -side_y(XSK)), (XSK, side_y(XSK)), (90.0, 88.0), (XA, YS), (Q0[0], YS)]
poly('ShellPlanSk', 'XY', plan, offset=ZSB)
extrude('ShellPlanSk', ZT - ZSB, 'Shell')
# one R_E round on the long top edges (pick each straight segment)
def mid(a, b): return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
SHELL_EDGES = []
for sy in (1, -1):
    for a, b in (((Q0[0], YS), (XA, YS)), ((XA, YS), (90.0, 88.0)), ((90.0, 88.0), (XSK, side_y(XSK)))):
        m = mid(a, b); SHELL_EDGES.append((m[0], sy * m[1], ZT))
fillet('Shell', SHELL_EDGES, R_E, 'ShellEdge')
cmd('solid.shell', faces=[[30.0, 0.0, ZSB]], thickness=f'{W} mm', body='Shell', name='ShellHollow')
# logic-edge bulkhead under the shell (steers the top-band air over the logic and the Pi; layout cooling2 'T top band')
XRIB = LX(51.0)
box('ShellRib', XRIB - 0.6, XRIB + 0.6, -(YS - W) + 0.01, YS - W - 0.01, 74.0, ZT - W + 0.01); join('Shell', ['ShellRib'])
# T-track: two runs in straight dados, flush with the top; length set by the shell's flat top less 3 mm end lands and the
# R3.2 dado-end corners; centre line YT keeps the dado's outer edge 4.4 inside the round's tangent line at the skin end
YT = side_y(XSK) - R_E - 4.4 - DADO_W / 2
TT_X0, TT_X1 = Q0[0] + 3.0 + DADO_R, XSK - 3.0 - DADO_R
TT_L = TT_X1 - TT_X0
TT_HOLES = [TT_X0 + 50.8, TT_X0 + 50.8 + 101.6]            # the stock's own countersunk holes: 2 in from the rear end, 4 in on centre
for sy, tag in ((1, 'L'), (-1, 'R')):
    yc = sy * YT
    box(f'TTLand{tag}', TT_X0 - DADO_R - 2.4, TT_X1 + DADO_R + 2.4, yc - DADO_W / 2 - 2.4, yc + DADO_W / 2 + 2.4, ZT - DADO_D - 6.0, ZT - W + 0.01)
    join('Shell', [f'TTLand{tag}'])
    cmd('sketch.create', plane='XY', offset=f'{ZT - DADO_D:.4f} mm', name=f'Dado{tag}Sk')
    cmd('sketch.line', closed=True, points=[f2((TT_X0 - DADO_R, yc - DADO_W / 2)), f2((TT_X1 + DADO_R, yc - DADO_W / 2)),
                                            f2((TT_X1 + DADO_R, yc + DADO_W / 2)), f2((TT_X0 - DADO_R, yc + DADO_W / 2))])
    for i in (1, 2, 3, 4): cmd('sketch.fillet', point=f'l{i}.end', radius=f'{DADO_R} mm')
    cmd('sketch.finish')
    cmd('solid.extrude', sketch=f'Dado{tag}Sk', distance='5 mm', operation='cut', targets=['Shell'], name=f'Dado{tag}X')
    for k, x_ in enumerate(TT_HOLES):                       # M3 x 8 ISO 10642 through the track's holes into M3 heat-set inserts
        hole('Shell', x_, yc, ZT - DADO_D - 6.0, 'Z', 4.0, 6.01, f'TTIns{tag}{k}')
    # bought reference geometry: the track (outer 19.05 x 9.525; T slot unverified)
    pts = [(-TT_W / 2, 0), (TT_W / 2, 0), (TT_W / 2, TT_D), (4.0, TT_D), (4.0, TT_D - 1.6), (7.0, TT_D - 1.6), (7.0, 1.6 + 0.0),
           (-7.0, 1.6), (-7.0, TT_D - 1.6), (-4.0, TT_D - 1.6), (-4.0, TT_D), (-TT_W / 2, TT_D)]
    yz_poly(f'Track{tag}Sk', TT_X0, [(yc + p[0], ZT - TT_D + p[1]) for p in pts])
    extrude(f'Track{tag}Sk', TT_L, f'Track{tag}')
# 4 x M3 x 10 ISO 4762 down screw columns into the skin's flange inserts (2.5 mm long-arm key from the top); counterbores on
# flat land outside the tracks, >= 2 mm inside the round's tangent line
SHELL_SCR = [(100.0, 74.0), (100.0, -74.0), (PF + 18.0, 88.0), (PF + 18.0, -88.0)]
for k, (x_, y_) in enumerate(SHELL_SCR):
    cyl(f'ShCol{k}', x_, y_, ZSB, 'Z', 4.5, ZT - ZSB - 0.5); join('Shell', [f'ShCol{k}'])
    hole('Shell', x_, y_, ZSB + W, 'Z', 6.5, 80, f'ShCb{k}')
    hole('Shell', x_, y_, ZSB - 1, 'Z', 3.4, 10, f'ShH{k}')
    cyl(f'SkBoss{k}', x_, y_, ZSK - W - 6.0, 'Z', 4.5, 6.0); join('Skin', [f'SkBoss{k}'])
    hole('Skin', x_, y_, ZSK - 8.0, 'Z', 4.0, 8.1, f'SkIns{k}')
# cable ports: one grommeted 12.7 (1/2 in) hole beside each track at the module, for the module leads (as v9)
YP = YT + DADO_W / 2 + 10.0                                 # outboard of the dado by the grommet flange + 1.5
PORTS = [(LX(LAY['radio']['x0']) - 10.5, YP), (LX(LAY['gnss']['x0']) - 10.5, -YP)]   # just behind each module, beside its track
for k, (x_, y_) in enumerate(PORTS):
    hole('Shell', x_, y_, ZT - W - 1, 'Z', 12.7, 5, f'Port{k}')
    cyl(f'Grommet{k}', x_, y_, ZT - W - 1.0, 'Z', 8.5, W + 2.0); hole(f'Grommet{k}', x_, y_, ZT - W - 2, 'Z', 7.0, 8, f'GromBore{k}')
join('Grommet0', ['Grommet1']); cmd('body.rename', body='Grommet0', name='Grommets')

# ======================================= nose (cowl, fixed): the same box section ending in the L2 chin and camera face ===
XC0 = XSK + REV
XTH = FO + 2.2
def chin_z(x): return P_LO[1] + (x - P_LO[0]) * math.tan(math.radians(90 - BETA))
XN = TAPER[1][0] + (NHW - TAPER[1][1]) / ((TAPER[2][1] - TAPER[1][1]) / (TAPER[2][0] - TAPER[1][0]))   # facet meets NHW
cplan = [(XC0, -side_y(XC0)), (XN, -NHW), (Q3[0] + 20.0, -NHW), (Q3[0] + 20.0, NHW), (XN, NHW), (XC0, side_y(XC0))]
poly('CowlPlanSk', 'XY', cplan, offset=40.0)
extrude('CowlPlanSk', ZT - 40.0, 'Cowl')
CPROF = [(XC0 - 5, 51.65), (XTH, 51.65), (XTH, chin_z(XTH)), P_HI, Q3, (XC0 - 5, ZT)]
xz_poly('CowlSideSk', CPROF, [(2, 1.5 * R_E), (3, R_E), (4, R_E)])
extrude('CowlSideSk', 100.0, 'CowlSide', d2=100.0)
inter('Cowl', ['CowlSide'])
COWL_EDGES = []
for sy in (1, -1):
    for a, b in (((XC0, side_y(XC0)), (XN, NHW)), ((XN, NHW), (Q3[0] - 10.0, NHW))):
        m = mid(a, b); COWL_EDGES.append((m[0], sy * m[1], ZT))
fillet('Cowl', COWL_EDGES, R_E, 'CowlEdge')
# hollow: inner offset body (plan and side profile offset by W), open at the rear (shell joint) and over the stepped plate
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
cpi = [(XC0 - 5.0, -(side_y(XC0) - W) - 5.0 * 0.4085), (XN, -(NHW - W)), (Q3[0] + 20.0, -(NHW - W)), (Q3[0] + 20.0, NHW - W), (XN, NHW - W), (XC0 - 5.0, side_y(XC0) - W + 5.0 * 0.4085)]
poly('CowlPlanInSk', 'XY', cpi, offset=30.0)
extrude('CowlPlanInSk', ZT - 30.0, 'CowlIn')
CPI = offset_poly(CPROF, W)
CPI[0] = (CPI[0][0] - 10, CPI[0][1] - 20); CPI[1] = (CPI[1][0], CPI[1][1] - 20); CPI[-1] = (CPI[-1][0] - 10, CPI[-1][1])
xz_poly('CowlSideInSk', CPI)
extrude('CowlSideInSk', 100.0, 'CowlSideIn', d2=100.0)
inter('CowlIn', ['CowlSideIn'])
cut('Cowl', ['CowlIn'], name='CowlHollow')
FOOT = dict(x0=PAD_X[0] + REV, x1=PAD_X[1] - 3.0, hy=33.5, z1=58.0)
box('CowlFoot', FOOT['x0'], FOOT['x1'], -FOOT['hy'], FOOT['hy'], ZPAD, chin_z(FOOT['x1']) + 1.0)
box('FootTop', FOOT['x0'] - 1, FOOT['x1'] + 1, -FOOT['hy'] + W, FOOT['hy'] - W, FOOT['z1'], 150); cut('CowlFoot', ['FootTop'])
xz_poly('FootChinSk', [(FOOT['x0'] - 5, 200), (FOOT['x0'] - 5, chin_z(FOOT['x0'] - 5)), (FOOT['x1'] + 5, chin_z(FOOT['x1'] + 5)), (FOOT['x1'] + 5, 200)])
extrude('FootChinSk', 60.0, 'FootChin', d2=60.0); cut('CowlFoot', ['FootChin'])
for sy, tag in ((1, 'P'), (-1, 'N')):          # outer strip raised to Z 46.5 from X 189, land |Y| <= 29 from X 192 (v9)
    y0, y1 = sorted((sy * 30.5, sy * 45.0)); box(f'FootRelA{tag}', 189.0, 215.0, y0, y1, ZPAD - 1, ZPAD + 3.7)
    y0, y1 = sorted((sy * 29.0, sy * 45.0)); box(f'FootRelB{tag}', 190.8, 215.0, y0, y1, ZPAD - 1, ZPAD + 3.7)
    cut('CowlFoot', [f'FootRelA{tag}', f'FootRelB{tag}'])
join('Cowl', ['CowlFoot'])
for k, (x_, y_) in enumerate(ROOT_TAPS):       # M4 x 12 into the pad's root taps; heads on a 4.2 seat (3 mm L-key from the open rear)
    hole('Cowl', x_, y_, ZPAD - 1, 'Z', 4.5, 30, f'RootH{k}')
    hole('Cowl', x_, y_, ZPAD + 5.0, 'Z', 7.5, 30, f'RootCb{k}')
# L2 bore (chin facet), guard lands ahead of the bore (two M4 inserts square to the chin facet)
b0 = axP(-8.0, 0)
cmd('solid.cylinder', radius=f'{RBORE} mm', height=f'{S_FACE + 18.0} mm', base=[f'{b0[0]:.4f} mm', '0 mm', f'{b0[1]:.4f} mm'],
    axis=[ax[0], 0, ax[1]], operation='cut', targets=['Cowl'], name='L2Bore')
for k, (r_, y_) in enumerate(GUARD_LAND):
    p_ = axP(S_FACE, r_)
    cmd('solid.cylinder', diameter='5.6 mm', height='8 mm', base=[f'{p_[0]:.4f} mm', f'{y_:.4f} mm', f'{p_[1]:.4f} mm'],
        axis=[-ax[0], 0, -ax[1]], operation='cut', targets=['Cowl'], name=f'GuardIns{k}')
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
# C1 seat on the flat top (layout C1 X, Y): 4 M2.5 heat-set inserts (the C1's own thread) in bosses under the top wall, and
# one 12.7 cable port with the same grommet as the module ports (a blanking plug of that series in the L2 build)
C1S = dict(x=LX(LAY['c1']['x']), y=LAY['c1']['y'], base=LAY['c1']['base'], h=LAY['c1']['h'], z=ZT)
for i, a in enumerate((45, 135, 225, 315)):
    r_ = 43.0 / math.sqrt(2.0)
    px, py = C1S['x'] + r_ * math.cos(math.radians(a)), C1S['y'] + r_ * math.sin(math.radians(a))
    cyl(f'C1Boss{i}', px, py, ZT - W - 6.0, 'Z', 3.0, 6.01); join('Cowl', [f'C1Boss{i}'])
    hole('Cowl', px, py, ZT - 7.0, 'Z', 3.2, 8, f'C1Ins{i}')
hole('Cowl', C1S['x'], C1S['y'], ZT - 5, 'Z', 12.7, 10, 'PortB')
cyl('GrommetB', C1S['x'], C1S['y'], ZT - W - 1.0, 'Z', 8.5, W + 2.0)
if CAP: hole('GrommetB', C1S['x'], C1S['y'], ZT - W - 2, 'Z', 7.0, 8, 'GromBBore')

# ======================================= lidar, camera =======================================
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
    cyl('L2Bracket', 0, 0, -3.175, 'Z', 44.0, 3.175)
    to_l2(['L2Bracket'])
else:
    cyl('BlankCap', 0, 0, S_FACE - 4.0, 'Z', RBORE - 0.4, 4.0)
    cyl('BlankCapLip', 0, 0, S_FACE - 0.01, 'Z', RBORE + 2.0, 1.6)
    join('BlankCap', ['BlankCapLip'])
    to_l2(['BlankCap'])
def cam_box(name, u0, u1, v0, v1, y0, y1):
    P = lambda u, v: (LENS[0] + u * nF[0] + v * uF[0], LENS[1] + u * nF[1] + v * uF[1])
    xz_poly(name + 'Sk', [P(u0, v0), P(u1, v0), P(u1, v1), P(u0, v1)])
    extrude(name + 'Sk', y1, name, d2=-y0)
cam_box('CamBoard', -CAM_D, 0.0, -CAM_H / 2, CAM_H / 2, -CAM_W / 2, CAM_W / 2)
if CAP:
    box('C1Base', C1S['x'] - C1S['base'] / 2, C1S['x'] + C1S['base'] / 2, C1S['y'] - C1S['base'] / 2, C1S['y'] + C1S['base'] / 2, ZT, ZT + 23.1)
    cmd('solid.cylinder', radius='25 mm', height='18.2 mm', base=[f"{C1S['x']} mm", f"{C1S['y']} mm", f"{ZT + 23.1} mm"], axis='Z', operation='new', body_name='C1Rotor', name='C1RotX')

# ======================================= radio and GNSS blocks on the tracks =======================================
# plain flat-bottomed printed blocks resting on the track top, each held by one 1/4-20 T-bolt (head in the track) and a knob
RAD = LAY['radio']; GN = LAY['gnss']
MODS = [('RadioBlock', 'KnobRadio', LX(RAD['x0']), LX(RAD['x1']), YT, 30.0, 14.0),     # 50 x 30 x 10 module + helical antenna
        ('GnssBlock', 'KnobGnss', LX(GN['x0']), LX(GN['x1']), -YT, 25.0, 12.0)]       # 25 x 25 x 8 module
for nm, kn, x0, x1, yc, wd, ht in MODS:
    box(nm, x0, x1, yc - wd / 2, yc + wd / 2, ZT, ZT + ht)
    fillet(nm, [((x0 + x1) / 2, yc + wd / 2, ZT + ht), ((x0 + x1) / 2, yc - wd / 2, ZT + ht), (x0, yc, ZT + ht), (x1, yc, ZT + ht)], 2.0, nm + 'R')
    xk = x0 + 8.0 if nm == 'RadioBlock' else (x0 + x1) / 2
    hole(nm, xk, yc, ZT - 1, 'Z', 6.8, ht + 2, nm + 'Bolt')
    cyl(kn, xk, yc, ZT + ht, 'Z', 9.0, 8.0)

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
COL = [('SkinL', DARK), ('SkinR', DARK), ('InletMesh', MESH), ('ExhMesh', MESH), ('BottomPanel', '#3a3d40'), ('Shell', LIGHT), ('Cowl', LIGHT),
       ('TrackL', AL), ('TrackR', AL), ('CamPane', GLASS), ('CamBoard', '#1d2a22'), ('RadioBlock', DARK), ('GnssBlock', DARK),
       ('KnobRadio', '#1a1b1c'), ('KnobGnss', '#1a1b1c'), ('Grommets', '#1a1b1c'), ('GrommetB', '#1a1b1c')]
COL += [('L2Base', '#3b3e42'), ('L2Head', '#d4d5d2'), ('L2Window', '#0d0f11'), ('L2Bracket', AL)] if not CAP else [('BlankCap', LIGHT), ('C1Base', '#2a2c2e'), ('C1Rotor', '#151617')]
for b_, col in COL: cmd('appearance.assign', bodies=[b_], color=col)
cmd('browser.visibility', visible=False, folder='sketches')
cmd('browser.visibility', visible=False, items=['CamBoard'])
if 'export' in A:
    EXP = ['SkinL', 'SkinR', 'InletMesh', 'ExhMesh', 'BottomPanel', 'Shell', 'Cowl', 'TrackL', 'TrackR', 'RadioBlock', 'GnssBlock',
           'KnobRadio', 'KnobGnss', 'Grommets', 'GrommetB', 'CamPane', 'CamBoard']
    EXP += ['L2Base', 'L2Head', 'L2Window', 'L2Bracket'] if not CAP else ['BlankCap', 'C1Base', 'C1Rotor']
    for b_ in EXP: cmd('file.export', path=HERE + f'out{"_cap" if CAP else ""}/{b_}.stl', bodies=[b_], chord=0.1)
OUT = dict(DL=DL, FI=FI, FO=FO, HIP=HIP, RY=RY, XSK=XSK, CAPX=CAPX, KC=KC, JY=JY, ZF=ZF, ZSK=ZSK, ZT=ZT, ZT_REQ=dict(header=Z_HDR, camera=Z_CAMR, l2_bracket=Z_L2R, pack_top=PT),
           Q=[Q0, Q3], NHW=NHW, XN=XN, BETA=BETA, M=[MX, MZ], P_LO=P_LO, P_HI=P_HI, LENS=LENS, TILT=TILT, C1=C1S, TAPER=TAPER, LUG_X=LUG_X,
           TRACK=dict(W=TT_W, D=TT_D, yc=YT, x0=TT_X0, x1=TT_X1, L=TT_L, holes=TT_HOLES, dado_w=DADO_W, dado_d=DADO_D),
           A_IN=A_IN, A_EX=A_EX, INLET=INLET, EXHAUST=EXHAUST, PORTS=PORTS, SHELL_SCR=SHELL_SCR, DECK_SCR=DECK_SCR, QC=QC, CAM_TOP=CAM_TOP, A_LENS=A_LENS,
           CAM=[CAM_W, CAM_H, CAM_D], S_FACE=S_FACE, RBORE=RBORE, ZPAD=ZPAD, ROOT_TAPS=ROOT_TAPS, GUARD_LAND=GUARD_LAND, L2_ROT=L2_ROT, R_E=R_E)
json.dump(dict(meta=dict(material='ASA'), commands=C), open(HERE + f'body_v10{"_cap" if CAP else ""}.json', 'w'), indent=1)
if not CAP: json.dump(OUT, open(HERE + 'body_v10_params.json', 'w'), indent=1)
print(json.dumps({k: OUT[k] for k in ('ZT', 'ZT_REQ', 'Q', 'NHW', 'XN', 'TRACK', 'PORTS')}, default=lambda o: round(o, 2)))
