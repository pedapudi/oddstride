"""Tinfox body v7: refined concept B (keel band), a low peripheral bay ahead of the packs, a side lidar pod over the FR
roll actuator, and the slim stereo-camera fascia on a neck at hip height.
Every value below is derived from a stated requirement (comment) or is a named look parameter (LOOK).
usage: gen_v7.py [--ry 78] [--stage outer|full]  -> v7/body_v7.json (or body_v7_ry68.json)

Construction (elegant-part-design): one master YZ section for the torso (belly, keel, barrel, waist groove, side, large
shoulder, crowned top); the front is one loft of the same section language (crowned top, large shoulder, leaning flank)
through five stations from the torso end to the fascia back; two arches revolved about the front roll axes carve the
drum clearance; one constant-depth split surface separates the light crown/neck from the dark band/keel. Walls are the
same construction offset inward by the wall (inner solid subtracted), so the perimeter rounds carry through."""
import json, math, sys
A = sys.argv[1:]
RY = float(A[A.index('--ry') + 1]) if '--ry' in A else 78.0          # roll axes |Y| (owner)
STAGE = A[A.index('--stage') + 1] if '--stage' in A else 'full'
T28, T20 = math.tan(math.radians(28)), math.tan(math.radians(20))
W = 2.4                       # ASA wall (v4 skins)
# ---- torso master section (v4/v6 lower body, derived there from the -45/+60 roll stops)
RB, KAP, ZB, RBEL = 36.5, 42.0, -62.2, 62.3   # barrel R about each roll axis, keel slope, belly flat, belly round
RC = 15.0                     # waist groove (concave = 1.5 R1)
YS = 100.3                    # torso side: packs 97.4 + 0.5 air + 2.4 wall (the band lip runs just outside the packs)
XT = 100.0                    # torso ends: roll-motor can rear faces; also the crown front/rear split (one plane)
ZDECK = 49.25                 # deck: end-frame top; every board sits below it (layout study, 2026-12-06)
HRADIO = 10.0                 # radio + antenna reserve 50 x 30 x 10 on the deck (height from the layout study: used 10)
ZT0 = 63.0                    # bay lid top: deck 49.25 + radio 10 + 1 air + 2.4 wall = 62.65, rounded up
RCR = 1500.0                  # LOOK crown radius of the top (gentle crown, 2.1 mm rise over the half-width)
RSH = 16.0                    # LOOK shoulder (1.6 R1): keeps a side flat Z 34-47 between the waist groove and the shoulder
ZS = ZDECK                    # split = lid joint = band top at the deck
D = ZT0 - ZS                  # constant crown depth, kept along the neck
R1, R2, R3 = 10.0, 4.0, 0.8   # radius family: perimeter round, feature blends, edge breaks
# ---- pack bay (M18 envelopes, group_v5q)
PACK = dict(x0=-162.65, x1=-28.05, yi=11.0, yo=97.4, z0=51.89, z1=140.79)
# ---- front envelope (freemap_v7.py, union RS02+RS06, guard 5.25 included); 1 mm reveal kept inside
def env_y(x, z):              # leaning flank limit: tucked thigh at +60 (28 deg lean), yawed 20 deg to X 192
    return max(50.0, 83.4 - T20 * (x - 100)) + T28 * (z - 60) - 1.0
# drum scoop (both sides): the folded front thigh sweeps, over the roll range, every point outboard of a ray from the
# roll axis at 82 deg above outboard-horizontal at X 100 (fm2.py: union RS02+RS06 sweep, guard included; 52 deg at X 40,
# where the full torso already clears). The torso's upper corner ahead of SC_X gives way to one sector revolved about
# the roll axis: the barrel radius RB carried up to SC_PSI (the drum continues into the lid), a radial face there, and a
# rear face at SC_X 46 (free width >= the torso side 100.3 behind X 50; the RC root round reaches full depth 15 later)
SC_X, SC_PSI0, SC_PSI1 = 46.0, 30.0, 87.0   # 87: free |Y| 82 at Z 48, X 100 is a ray at 85.2 deg; 1.5 mm kept
def scoop_cut(target, sy, w, tag):
    pm = math.radians((SC_PSI0 + SC_PSI1) / 2); dw = math.degrees(w / RB) * 2 if w else 0.0
    cmd('sketch.create', plane={'origin': ['0 mm', f'{sy * RY} mm', '0 mm'], 'x_dir': [1, 0, 0], 'y_dir': [0, sy * math.cos(pm), math.sin(pm)]}, name=f'{tag}Sk')
    pts = [(SC_X - w, RB - w), (130.0, RB - w), (130.0, 160.0), (SC_X - w, 160.0)]
    cmd('sketch.line', closed=True, points=[f2(p) for p in pts])
    cmd('sketch.fillet', point='l4.end', radius=f'{RC + (-w if w else 0)} mm')
    cmd('sketch.finish')
    cmd('solid.revolve', sketch=f'{tag}Sk', axis={'origin': ['0 mm', f'{sy * RY} mm', '0 mm'], 'dir': [1, 0, 0]},
        angle=f'{SC_PSI1 - SC_PSI0 + dw} deg', direction='symmetric', operation='cut', targets=[target], name=f'{tag}Cut')
# arch about each front roll axis (profile R(X), ψ>=120 sector of derive_v7.json + 1 reveal)
ARCH = [(146, 0), (146, 57.9), (184, 57.9), (196, 67.6), (254, 67.6), (277, 46.0), (277, 0)]   # 57.9: X 184-188 needs 56.9
# ---- camera (Waveshare IMX219-83, owner): board 85 x 24, 60 baseline, 73 x 50 deg; 20 deep + 8 FPC bend zone
CAM_W, CAM_H, CAM_D, CAM_F = 85.0, 24.0, 20.0, 8.0
XFB = 277.0                   # fascia back = neck front reveal: first X where the union sweep frees |Y| 76 at Z -16..20
ZL = -3.0                     # lens height: set below so the tilted stack's back-top corner stays inside the visor
FOOT_X, GROUND = 210.9, -297.4  # front feet at the nominal stand (0/30/-60), ground plane
AHEAD = 350.0                 # depth view meets the ground 0.35 m ahead of the front feet (owner: 0.3-0.4)
VFOV = 50.0
CAM_REV = 3.0                 # air + flange between fascia back and the camera tab face
TP = 3.175                    # sensor plate 5052 1/8 in
def tilt_for(xl): return math.degrees(math.atan((ZL - GROUND) / (FOOT_X + AHEAD - xl))) - VFOV / 2
# lens X: tab face just ahead of the fascia back, FPC zone, board, lens holders
XL = XFB + CAM_REV + TP + CAM_F + CAM_D                      # ~311 before tilt; refined below
TILT = tilt_for(XL)
VIS_Z0, VIS_Z1 = -22.0, 28.0  # camera band bottom/top (50: the 40-50 asked); its top meets the L2 eye's underside
for _ in range(4):
    c, s = math.cos(math.radians(TILT)), math.sin(math.radians(TILT))
    XL = XFB + CAM_REV + (TP + CAM_F + CAM_D) * c + (CAM_H / 2) * s   # bottom-back corner of the stack clears the reveal
    ZL = VIS_Z1 - 2.4 - 0.5 - ((TP + CAM_F + CAM_D) * s + (CAM_H / 2) * c)   # top-back corner under the visor inner top
    TILT = tilt_for(XL)
VIS_T = 2.4                   # fascia wall
XF = XL + 1.0 + VIS_T         # fascia front: lens front + 1 air + wall (at the lens)
VIS_HW = 62.0                 # LOOK visor half-width (board 42.5 + 1 air + 2.4 wall + 16 land; old fascia ratio)
# ---- head L2 (3D lidar, lidars.json): optical centre O, pitch BETA (axis forward and down) from head_derive.py:
# the largest pitch that keeps the standing front legs 2 deg outside the 96 deg view cone (hemisphere + 6 deg negative mode)
XO, ZO = 340.0, 64.0          # O: ahead of the camera band so its top-front edge (326.7, 15.7) lies 2 deg outside the 96 deg cone, and high
                              # enough that the eye's underside clears the camera band top
BETA = 7.0                    # the smaller of: legs 2 deg out of the cone (head_derive.py at O: beta_max 8.5+) and the camera
                              # band's top edge 2 deg out (beta <= 7.4); rounded down
EYE_AIR, EYE_R = 1.0, 43.0   # L2 75 round + 1 air + 4.5 lip ring (the bumper; 2.4 wall behind it)
EYE_LIP = 24.0                # lip face at the window's lower edge (axial 24): the window stays fully uncovered, and the
                              # lip lies behind the view boundary (44.5 - r tan 6 = 40 at the lip)
FLOOR = 3.0
# ---- lidar seat (lidars.json: C1 default, L2 interchangeable): one pod over the FR roll actuator (right = -Y)
LID = json.load(open('/home/sunil/git/oddstride/tinfox/solidcraft/lidars.json'))['models']
PX, PY = 125.0, -30.0         # pod axis: lidar_seat2.py, column R 41 from the roof to Z 163 clears the union FR roll sweep
                              # by 10.2 (guard 5.25); 15 further outboard (Y -40) leaves 2.3 at X 125, so this is the edge
RPOD = 41.0                   # collar: L2 75 round + 2 x 1.5 reveal + 0.5 land; the C1 square (corner r 39.3) sits inside
HCOL = 10.0                   # LOOK collar height above the roof: R2 blend + 2 straight + 3.5 cable notch through the land
ZSEAT = ZT0 + HCOL           # seat land (mounting face of either lidar)
SEAT_T = 3.0                  # land thickness (C1 screws engage <= 4: M2.5 x 6 through 3 + washer)
XJ = 70.0                     # lid | neck joint: the pod (r 41 + R2 blend = 45 about X 125) lies wholly on the neck piece
LIGHT, DARK, GLASS, VENT, AL, FAN = '#e8e3d9', '#2f3336', '#0b0e11', '#55595c', '#9a9b98', '#26282a'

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

# ================= torso section (YZ), as a chain of lines and arcs; inner = same chain offset by w
def torso_chain(w):
    """Half section Y>=0 from the belly centre to the crown centre; tangent everywhere. Offsetting by w moves every
    point along its normal (radius -w on convex arcs, +w on the concave groove)."""
    a1 = math.radians(-90 + KAP)
    rb = RB - w
    t1 = (RY + rb * math.cos(a1), rb * math.sin(a1))
    zb = ZB + w
    # keel line tangent to the barrel at angle a1, direction along (cos(KAP), sin(KAP)) up-outward
    yb = t1[0] - (t1[1] - zb) / math.tan(math.radians(KAP))
    rbel = RBEL - w
    bw = yb - rbel * math.tan(math.radians(KAP / 2))
    cb = (bw, zb + rbel); kb = (cb[0] + rbel * math.cos(a1), cb[1] + rbel * math.sin(a1))
    ys = YS - w; rc = RC + w
    # waist groove: concave, so its centre lies outside the side face, tangent externally to the barrel
    cc = (ys + rc, math.sqrt((rb + rc) ** 2 - (ys + rc - RY) ** 2))
    a2 = math.atan2(cc[1], cc[0] - RY); t2 = (RY + rb * math.cos(a2), rb * math.sin(a2))
    at = math.atan2(t2[1] - cc[1], t2[0] - cc[0]); gm = (at - math.pi) / 2      # clockwise from t2 to the side point
    gmid = (cc[0] + rc * math.cos(gm), cc[1] + rc * math.sin(gm))
    rsh = RSH - w; rcr = RCR - w; ztc = ZT0 - RCR             # crown arc centre (same centre, radius - w)
    sc = (ys - rsh, ztc + math.sqrt((rcr - rsh) ** 2 - (ys - rsh) ** 2))
    u = ((sc[0]) / (rcr - rsh), (sc[1] - ztc) / (rcr - rsh)); tt = (u[0] * rcr, ztc + u[1] * rcr)
    mid = lambda c_, r, p, q: (lambda a: (c_[0] + r * math.cos(a), c_[1] + r * math.sin(a)))(
        (math.atan2(p[1] - c_[1], p[0] - c_[0]) + math.atan2(q[1] - c_[1], q[0] - c_[0])) / 2)
    g0 = (cc[0] - rc * math.cos(a2), cc[1] - rc * math.sin(a2))
    segs = [('L', (bw, zb)), ('A', mid(cb, rbel, (bw, zb), kb), kb), ('L', t1),
            ('A', mid((RY, 0), rb, t1, t2), t2), ('A', gmid, (ys, cc[1])),
            ('L', (ys, sc[1])), ('A', mid(sc, rsh, (ys, sc[1]), tt), tt), ('A', mid((0, ztc), rcr, tt, (0, ZT0 - w)), (0, ZT0 - w))]
    return (0, zb), segs, dict(t2=t2, zw=cc[1], zshoulder=sc[1], ytop=tt[0])

def section_sketch(name, w, x):
    """One closed loop: the belly is one line across and the crown one arc across (no seams on the centreline)."""
    start, segs, info = torso_chain(w)
    cmd('sketch.create', plane='YZ', offset=f'{x:.3f} mm', name=name)
    def run(cur, sg):
        for g in sg:
            if g[0] == 'L': cmd('sketch.line', points=[f2(cur), f2(g[1])]); cur = g[1]
            else: cmd('sketch.arc.three_point', start=f2(cur), through=f2(g[1]), end=f2(g[2])); cur = g[2]
        return cur
    mir = lambda p: (-p[0], p[1])
    right = segs[1:-1]                                   # belly round ... shoulder (Y > 0)
    p_b = segs[0][1]                                     # belly line end (bw, zb)
    p_t = segs[-2][-1]                                   # shoulder end = crown tangent point
    pts = [p_b] + [g[-1] for g in right]
    cmd('sketch.line', points=[f2(mir(p_b)), f2(p_b)])  # belly across
    run(p_b, right)
    cmd('sketch.arc.three_point', start=f2(p_t), through=f2(segs[-1][-1]), end=f2(mir(p_t)))   # crown across
    back = []
    for i in range(len(right) - 1, -1, -1):
        g = right[i]; back.append(('L', mir(pts[i])) if g[0] == 'L' else ('A', mir(g[1]), mir(pts[i])))
    run(mir(p_t), back)
    cmd('sketch.finish')
    return info

# ================= front stations: crowned top, large shoulder, leaning flank, flat bottom (5 corners, filleted)
# (X, peak Z, bottom Z, flank half-width at the bottom, flank lean deg, shoulder R, bottom R)
def flank(x, zb):
    return env_y(x, zb), 28.0
ST = []
# Neck piece = (loft of tall sections: crowned top + shoulder + leaning flank, all to Z -30) cut by its side profile
# (NECK_SIDE below), then the arches. The sections change only in top height (one low line from the bay roof to the
# head) and width, so the loft stays fair; the side profile sets the roof bottom over the end frame and the keel.
ZB_ST = -30.0
for x, zp, ybot in ((XT, ZT0, YS),            # first station (moved to the lid joint): the torso section above Z 40
                    (150.0, ZT0, 40.0),       # roof over the end frame and pad
                    (184.0, 62.0, 34.0),      # keel front of the end frame (pad ends X 175.5, frame 176.9)
                    (215.0, 61.0, 30.0),      # over the drums
                    (250.0, 74.0, 26.0),      # between the drums the top starts to rise into the head
                    (XFB, 98.0, 28.0)):       # neck front: inside the head's back (camera band + L2 eye, top 114)
    if x == XT: lean, zb, rs, rbt = 0.0, 40.0, RSH, 2.0
    elif x == XFB: lean, zb, rs, rbt = 6.0, ZB_ST, 14.0, 8.0
    else:                     # flank through the leg envelope at Z 60; below it the arches carry the clearance, and the
                              # bottom widths fall monotonically so the loft stays fair (100.3 -> 40 -> 34 -> 30 -> 26 -> 28)
        zb, rs, rbt = ZB_ST, 60.0, R1
        lean = math.degrees(math.atan((env_y(x, 60) - ybot) / (60 - zb)))
    ST.append(dict(x=x, zp=zp, zb=zb, yb=ybot, lean=lean, rs=rs, rb=rbt))
# neck side profile (X, Z): roof bottom 1.25 above the deck over the end frame, a large arc down to the keel line
NECK_SIDE = [(XJ - 10, ZS + 0.4), (178.0, ZS + 0.4), (204.0, VIS_Z0), (XFB + 5, VIS_Z0), (XFB + 5, 200.0), (XJ - 10, 200.0)]
RPK = 450.0                  # (unused: the top is one arc of the crown radius)
ALPHA = math.radians(1.2)
def station_pts(s, w, zcut=None):
    """Corners offset inward by w: BL, BR, TR, peak, TL. The top is the crown arc (radius RCR about (0, zp - RCR)), so the
    first station is the torso section itself. zcut moves only the bottom line (inner solid: open bottom)."""
    lean = math.radians(s['lean'])
    nx, nz = -math.cos(lean), math.sin(lean)
    p0 = (s['yb'] + w * nx, s['zb'] + w * nz); d = (math.sin(lean), math.cos(lean))
    zb = (s['zb'] + w) if zcut is None else zcut
    br = (p0[0] + d[0] * (zb - p0[1]) / d[1], zb)
    zc, r = s['zp'] - RCR, RCR - w                     # crown circle; flank line p0 + t d meets it
    px, pz = p0[0], p0[1] - zc
    b = px * d[0] + pz * d[1]; c = px * px + pz * pz - r * r
    t = -b + math.sqrt(b * b - c); tr = (p0[0] + t * d[0], p0[1] + t * d[1])
    pk = (0.0, zc + r)
    th = math.pi / 2 - lean + math.atan2(tr[0], tr[1] - zc)    # interior angle flank/top tangent
    Lf = math.hypot(tr[0] - br[0], tr[1] - br[1]) - (s['rb'] - w) / math.tan((math.pi / 2 + lean) / 2)
    rs_fit = 0.85 * min(Lf, tr[0]) * math.tan(th / 2)
    rs = max(min(s['rs'] - w, rs_fit), 0.5)
    return [(-br[0], zb), br, tr, pk, (-tr[0], tr[1])], [max(s['rb'] - w, 0.5), rs, 0, rs, max(s['rb'] - w, 0.5)]
def station_sketch(name, s, w, zcut=None):
    """8 edges at every station (same topology, so the loft pairs them): bottom, 2 bottom rounds, 2 flanks,
    2 shoulders, one crowned top arc through the peak."""
    pts, rr = station_pts(s, w, zcut)
    bl, br, tr, pk, tl = pts
    cmd('sketch.create', plane='YZ', offset=f"{s['x']:.4f} mm", name=name)
    cmd('sketch.line', points=[f2(bl), f2(br)]); cmd('sketch.line', points=[f2(br), f2(tr)])
    cmd('sketch.arc.three_point', start=f2(tr), through=f2(pk), end=f2(tl))
    cmd('sketch.line', points=[f2(tl), f2(bl)])
    for p, r in (('l1.end', rr[0]), ('l2.end', rr[1]), ('a1.end', rr[1]), ('l3.end', rr[0])):
        cmd('sketch.fillet', point=p, radius=f'{r:.4f} mm')
    cmd('sketch.finish')

def solid_set(tag, w):
    """Outer (w=0) or inner (w>0) solid: torso extrude + front loft, arches cut. Body name f'{tag}'.
    Outer: the torso's two end loops take the R1 round on the bare extrude (closed tangent loops), and the front loft starts
    R1 behind the torso end with the torso section, so it refills the top of the front round where the neck continues.
    Inner: the torso runs out through the rear end and to the X 100 reveal (open band ends); the neck bottom is open."""
    x0, x1 = (-XT, XT) if not w else (-XT - 5, XT + 0.3)
    section_sketch(f'{tag}TorsoSec', w, x0)
    cmd('solid.extrude', sketch=f'{tag}TorsoSec', distance=f'{x1 - x0} mm', operation='new', body_name=tag, name=f'{tag}TorsoX')
    if not w:
        cmd('solid.fillet', edges=[[-XT, YS, 64.0]], radius=f'{R1} mm', body=tag, name='R1Rear')
        cmd('solid.fillet', edges=[[XT, YS, 64.0]], radius=f'{R1} mm', body=tag, name='R1Front')
    for sy in (1, -1): scoop_cut(tag, sy, w, f'{tag}Scoop{"L" if sy > 0 else "R"}')
    names = []
    for i, s in enumerate(ST):
        if i == 0: s = dict(s, x=XJ - (5 if w else 0))     # the neck piece starts at the lid joint
        if w and i == len(ST) - 1: s = dict(s, x=s['x'] + 3)   # open neck front
        ww = w
        station_sketch(f'{tag}St{i}', s, ww, None if not w else (s['zb'] - 40 if i else 20.0)); names.append(f'{tag}St{i}')
    if not w:
        cmd('solid.loft', sections=[{'sketch': n} for n in names], operation='new', body_name=tag + 'Front', name=f'{tag}FrontLoft')
        poly('NeckSideSk', 'XZ', [(x_, -z_) for x_, z_ in NECK_SIDE], [(1, 40.0), (2, 20.0)])
        cmd('solid.extrude', sketch='NeckSideSk', distance='130 mm', distance2='130 mm', operation='new', body_name='NeckSide', name='NeckSideX')
        cmd('solid.combine', target=tag + 'Front', tools=['NeckSide'], operation='intersect', name='NeckSideInt')
    else:                     # inner surface: the same six-section loft, offset by the wall (bottom open)
        cmd('solid.loft', sections=[{'sketch': n} for n in names], operation='new', body_name=tag + 'Front', name=f'{tag}FrontLoft')
    for sy, n in ((1, 'L'), (-1, 'R')):
        cmd('sketch.create', plane=dict(origin=['0 mm', f'{sy * RY} mm', '0 mm'], x_dir=[1, 0, 0], y_dir=[0, 0, 1]), name=f'{tag}Arch{n}')
        P = [(x, (r + w) if r else 0) for x, r in ARCH]
        cmd('sketch.line', closed=True, points=[[f'{a} mm', f'{b} mm'] for a, b in P])
        cmd('sketch.fillet', point='l2.end', radius=f'{RC} mm'); cmd('sketch.fillet', point='l3.end', radius=f'{R1} mm')
        cmd('sketch.fillet', point='l4.end', radius=f'{R1} mm')
        cmd('sketch.finish')
        cmd('solid.revolve', sketch=f'{tag}Arch{n}', axis={'origin': ['0 mm', f'{sy * RY} mm', '0 mm'], 'dir': [1, 0, 0]},
            operation='cut', targets=[tag + 'Front'], name=f'{tag}Arch{n}Cut')
    for sy in (1, -1): scoop_cut(tag + 'Front', sy, w, f'{tag}FrontScoop{"L" if sy > 0 else "R"}')
    # torso (band + lid) and front (neck piece) stay separate solids: they meet only at the reveal joints

solid_set('Skin', 0.0)
OUT = dict(RY=RY, XL=round(XL, 3), ZL=round(ZL, 3), XF=round(XF, 1), TILT=round(TILT, 3), O=[XO, 0.0, ZO], BETA=BETA, POD=[PX, PY, ZSEAT], EYE_R=EYE_R, EYE_LIP=EYE_LIP, stations=[{k: (round(v, 2) if isinstance(v, float) else v) for k, v in s.items()} for s in ST])
if STAGE == 'outer':
    cmd('appearance.assign', bodies=['Skin'], color=LIGHT)
    cmd('browser.visibility', visible=False, folder='sketches')
    json.dump(dict(meta=dict(material='ASA'), commands=C), open('body_v7_outer.json', 'w'), indent=1)
    print(json.dumps(OUT)); sys.exit()

# ======================= full body =======================
def box(name, x0, x1, y0, y1, z0, z1, op='new', targets=None):
    kw = dict(length=f'{x1 - x0:.4f} mm', width=f'{y1 - y0:.4f} mm', height=f'{z1 - z0:.4f} mm',
              corner=[f'{x0:.4f} mm', f'{y0:.4f} mm', f'{z0:.4f} mm'], operation=op, body_name=name, name=name)
    if targets: kw['targets'] = targets
    cmd('solid.box', **kw)
def cut(target, tools, keep=False, name=None):
    cmd('solid.combine', target=target, tools=tools, operation='cut', keep_tools=keep, **({'name': name} if name else {}))
def hole(target, x, y, z, axis, d, depth, name):     # cutting cylinder (primitive used only as a cutting tool)
    cmd('solid.cylinder', diameter=f'{d} mm', height=f'{depth} mm', base=[f'{x:.3f} mm', f'{y:.3f} mm', f'{z:.3f} mm'],
        axis=axis, operation='cut', targets=[target], name=name)
REV = 0.8                     # constant reveal at every split joint (R3 family)

# R1 perimeter rounds on the torso end loops, before any cut (one tangent-chain pick each)
_, _, TI = torso_chain(0.0)
ZSIDE = (TI['zw'] + 76.0) / 2 if False else 64.0
# wear strips (v4): ridges |Y| 29-37, X +-88, contact plane Z -63.2; part of the belly pan print
for sy in (1, -1):
    cmd('sketch.create', plane='XY', offset=f'{ZB + 0.5} mm', name=f'Wear{sy}')
    cmd('sketch.line', closed=True, points=[f2((-88, sy * 29)), f2((88, sy * 29)), f2((88, sy * 37)), f2((-88, sy * 37))])
    for i in (1, 2, 3, 4): cmd('sketch.fillet', point=f'l{i}.end', radius='3.9 mm')
    cmd('sketch.finish')
    cmd('solid.extrude', sketch=f'Wear{sy}', distance=f'{-(1.0 + 0.5)} mm', operation='join', targets=['Skin'], name=f'WearX{sy}')

# inner solid (same construction, offset by the wall; neck bottom open) and the hollow
# lidar pod: a low drum growing out of the bay roof over the FR roll actuator, blended R2 into the roof
cmd('solid.cylinder', radius=f'{RPOD} mm', height=f'{ZSEAT - 56.0} mm', base=[f'{PX} mm', f'{PY} mm', '56 mm'], axis='Z',
    operation='new', body_name='Pod', name='PodX')
cmd('solid.combine', target='SkinFront', tools=['Pod'], operation='join', name='PodJoin')
solid_set('Inner', W)
cmd('solid.cylinder', radius=f'{RPOD - W} mm', height=f'{ZSEAT - SEAT_T - 30.0} mm', base=[f'{PX} mm', f'{PY} mm', '30 mm'], axis='Z',
    operation='new', body_name='PodIn', name='PodInX')
cmd('solid.combine', target='InnerFront', tools=['PodIn'], operation='join', name='PodInJoin')
box('CoverEndWall', -26.0, -26.0 + W, -130, 130, ZS, 260)            # the lid closes the bay ahead of the packs
cut('Inner', ['CoverEndWall'])
cut('Skin', ['Inner'], name='Hollow')
cut('SkinFront', ['InnerFront'], name='HollowFront')
# bay openings: no crown behind the cover (packs exposed, slide off rearward); pack pockets down to the pack bottoms
box('RearOpen', -110, -26.0, -130, 130, ZS - REV / 2, 260); cut('Skin', ['RearOpen'])
for sy in (1, -1):            # strap: 25 x 4 slot in the side flat; the strap wraps the band's top rail (Z 44-49.25),
    ys0, ys1 = sorted((sy * (YS - 6), sy * (YS + 5)))  # outboard of the packs (|Y| 97.4) and the pack bridge (+-80)
    box(f'StrapSlot{sy}', -84.5, -59.5, ys0, ys1, 40.0, 44.0); cut('Skin', [f'StrapSlot{sy}'])
# reveals at the piece joints: X 100 (cover | neck), Z 76 (band | cover), Z 0 (band | belly pan, barrel equator)

# ---- windows (positions provisional: the duct is re-derived by the layout study)
def grille(tag, plane, x0, x1, v0, v1, depth0, depth1, axis_sign, pitch=12.0, rib=1.6, rr=R2):
    """Flush ribbed window: rounded-rect prism minus rib slabs, cut through the wall along the sketch normal."""
    cmd('sketch.create', plane=plane, name=tag + 'Sk', **({'offset': f'{depth0} mm'} if not isinstance(plane, dict) else {}))
    cmd('sketch.line', closed=True, points=[f2((x0, v0)), f2((x1, v0)), f2((x1, v1)), f2((x0, v1))])
    for i in (1, 2, 3, 4): cmd('sketch.fillet', point=f'l{i}.end', radius=f'{rr} mm')
    cmd('sketch.finish')
    cmd('solid.extrude', sketch=tag + 'Sk', distance=f'{depth1 - depth0} mm', operation='new', body_name=tag, name=tag + 'X')
    n = int((x1 - x0) // pitch)
    xs = [x0 + (x1 - x0) * (k + 1) / (n + 1) for k in range(n)]
    return xs
def grille_y(tag, sy, x0, x1, z0, z1, nr=10):
    """Flush ribbed window through the band barrel on one side: rounded-rect opening (R2 corners) cut along Y, with
    1.6 ribs at even pitch left standing (the opening reads as one framed panel, not a slot array)."""
    cmd('sketch.create', plane={'origin': ['0 mm', f'{sy * 70} mm', '0 mm'], 'x_dir': [1, 0, 0], 'y_dir': [0, 0, 1]}, name=tag + 'Sk')
    cmd('sketch.line', closed=True, points=[f2((x0, z0)), f2((x1, z0)), f2((x1, z1)), f2((x0, z1))])
    for i in (1, 2, 3, 4): cmd('sketch.fillet', point=f'l{i}.end', radius=f'{R2} mm')
    cmd('sketch.finish')
    cmd('solid.extrude', sketch=tag + 'Sk', distance=f'{sy * 60} mm', operation='new', body_name=tag, name=tag + 'X')
    for k in range(nr):
        x = x0 + (x1 - x0) * (k + 1) / (nr + 1)
        y0, y1 = sorted((sy * 60, sy * 140))
        box(f'{tag}Rib{k}', x - 0.8, x + 0.8, y0, y1, z0 - 10, z1 + 10)
    cut(tag, [f'{tag}Rib{k}' for k in range(nr)])
    cut('Skin', [tag])
# windows (positions provisional: the layout study re-derives the duct for the boards below the deck). Areas from
# scratch/cooling/REPORT.md: inlet 6,463 mm2 required, exhaust 4,420; developed on the barrel (Z 4..40 spans ~40 of arc)
INLET = dict(x0=-52.0, x1=84.0, z0=4.0, z1=40.0)     # +Y barrel, 136 x ~40 developed = 5,400 open after ribs ~ 6,100 gross
EXH = dict(x0=-58.0, x1=60.0, z0=4.0, z1=40.0)       # -Y barrel (cross flow), 118 x ~40 = 4,700 gross
grille_y('InletCut', 1, **INLET); grille_y('ExhCut', -1, **EXH)

# ---- fasteners on flat lands (ISO 4762; counterbore 6.5 x 3.4 for M3)
BW = 40.0                     # belly flat half-width is wider than |Y| 20 (screws sit inside the wear strips)
for sx in (1, -1):
    for sy in (1, -1):
        hole('Skin', sx * 80, sy * 20, ZB - 1, 'Z', 6.5, 3.4 + 1, f'BellyCb{sx}{sy}')
        hole('Skin', sx * 80, sy * 20, ZB - 1, 'Z', 3.4, 12, f'BellyH{sx}{sy}')
for sy in (1, -1):            # bay lid rear edge: 2 M3 down into deck posts (layout study); crown sag < 0.1 over 6.5
    hole('Skin', -18.0, sy * 40, ZT0 - 3.4, 'Z', 6.5, 10, f'CoverCb{sy}')
    hole('Skin', -18.0, sy * 40, ZT0 - 20, 'Z', 3.4, 20, f'CoverH{sy}')
for (x_, y_) in ((150.0, 16.0), (168.0, 12.0)):    # neck roof: 2 M3 into the camera plate's top tabs (clear of the pod)
    hole('SkinFront', x_, y_, ZT0 - 3.4, 'Z', 6.5, 10, f'NeckCb{x_:.0f}')
    hole('SkinFront', x_, y_, ZT0 - 20, 'Z', 3.4, 20, f'NeckH{x_:.0f}')

# seat: both hole patterns through the land (screws from below, straight access with the neck piece off), seat +x = +Y
# (inboard, toward the radio space and the bay), cable notch on +x for the C1 lead and the L2 rear outlet
def seat_xy(r, a_deg):        # seat frame (x = world +Y, y = world -X) -> world X, Y
    a = math.radians(a_deg); sx_, sy_ = r * math.cos(a), r * math.sin(a)
    return PX - sy_, PY + sx_
for k, a in enumerate(LID['C1']['holes']['angles_deg']):
    x_, y_ = seat_xy(LID['C1']['holes']['pitch'] / math.sqrt(2), a); hole('SkinFront', x_, y_, ZSEAT - 10, 'Z', 2.7, 12, f'C1H{k}')
for k, a in enumerate(LID['L2']['holes']['angles_deg']):
    x_, y_ = seat_xy(LID['L2']['holes']['pcd'] / 2, a); hole('SkinFront', x_, y_, ZSEAT - 10, 'Z', 3.4, 12, f'L2H{k}')
box('CableNotch', PX - 12, PX + 12, PY + 28, PY + RPOD + 6, ZSEAT - SEAT_T - 0.5, ZSEAT + 1); cut('SkinFront', ['CableNotch'])
cmd('solid.fillet', edges=[[PX + 20, PY, ZSEAT]], radius=f'{R3} mm', body='Skin', name='SeatEdge') if False else None

# ---- split into pieces (each split plane lies in a reveal gap)
# (pieces separate at the reveal cuts; extracted by intersection below)
SUFFIX = '' if RY == 78.0 else f'_ry{int(RY)}'
def dump():
    json.dump(dict(meta=dict(material='ASA'), commands=C), open(f'body_v7{SUFFIX}.json', 'w'), indent=1)
    json.dump(OUT, open(f'body_v7{SUFFIX}_params.json', 'w'), indent=1)
if STAGE == 'probe': dump(); sys.exit()

def extract(name, boxes):
    for i, bx in enumerate(boxes): box(f'{name}T{i}', *bx[:2], -140, 140, *bx[2:])
    if len(boxes) > 1: cmd('solid.combine', target=f'{name}T0', tools=[f'{name}T{i}' for i in range(1, len(boxes))], operation='join')
    cmd('solid.combine', target=f'{name}T0', tools=['Skin'], operation='intersect', keep_tools=True, name=name + 'Int')
    cmd('body.rename', body=f'{name}T0', name=name)
# pieces by joint boxes whose faces sit REV/2 off each joint plane, so every joint shows the same 0.8 reveal
h = REV / 2
extract('BayLid', [(-40, XJ - h, ZS + h, 300)])                                   # peripheral-bay lid = service cover
extract('BellyPan', [(-120, XT + 1, -100, ZS - h)])                               # keel band = full-width service pan
cmd('solid.remove', bodies=['Skin'])
box('NeckTrimA', XJ - 10, XJ + h, -140, 140, -100, 300); box('NeckTrimB', XJ - 10, XT + h, -140, 140, -100, ZS + h)
cut('SkinFront', ['NeckTrimA', 'NeckTrimB'])
cmd('body.rename', body='SkinFront', name='CrownFront')                          # roof, pod, neck, keel: one print
# constant-depth colour line on the neck: light above zp(x) - D (two-filament boundary inside one print)
# colour line on the neck: one plane through the lid joint line (X 70, Z 49.25) and 13.75 under the head-end top (58):
# the neck top falls only 5 mm, so the depth stays 13.75 +- 1.9 along the neck
zc0, zc1 = ZS, ZS - 5.0
th = math.atan2(zc0 - zc1, XFB - XJ)
cmd('solid.split_body', body='CrownFront', plane={'origin': [f'{XJ} mm', '0 mm', f'{zc0} mm'], 'normal': [math.sin(th), 0, math.cos(th)]}, name='ColourSplit')
if STAGE == 'probe2': dump(); sys.exit()
# pod blend last (the kernel's later booleans refuse the blended face): R2 concave round where the drum leaves the roof
cmd('solid.fillet', edges=[[PX - RPOD, PY, ZT0 - (RCR - math.sqrt(RCR ** 2 - PY ** 2))]], radius=f'{R2} mm', body='CrownFront', name='PodBlend')
cmd('body.rename', body='CrownFront', name='CrownFrontLight')

# ======================= sensor module (removed as a unit) =======================
ct, st_ = math.cos(math.radians(TILT)), math.sin(math.radians(TILT))
nF, uP = (ct, -st_), (st_, ct)                         # camera forward and board-up in (X, Z)
def camP(u, v):                                       # u along forward from the lens front plane, v along board-up
    return (XL + u * nF[0] + v * uP[0], ZL + u * nF[1] + v * uP[1])
# stack: tab plate u -31.175..-28, FPC zone -28..-20, board + lenses -20..0 (Waveshare IMX219-83 reserve 85 x 24 x 20)
def xz_poly(name, pts):
    poly(name, 'XZ', [(x, -z) for x, z in pts])       # XZ sketch: y -> -Z
def tilted_box(name, u0, u1, v0, v1, y0, y1):
    xz_poly(name + 'Sk', [camP(u0, v0), camP(u1, v0), camP(u1, v1), camP(u0, v1)])
    cmd('solid.extrude', sketch=name + 'Sk', distance=f'{y1 - y0} mm', operation='new', body_name=name, name=name + 'X',
        start_offset=f'{-y1} mm') if False else None
    cmd('solid.extrude', sketch=name + 'Sk', distance=f'{y1} mm', distance2=f'{-y0} mm', operation='new', body_name=name, name=name + 'X')
tilted_box('CamReserve', -CAM_D, 0.0, -CAM_H / 2, CAM_H / 2, -CAM_W / 2, CAM_W / 2)
tilted_box('FpcZone', -CAM_D - CAM_F, -CAM_D, -CAM_H / 2, CAM_H / 2, -CAM_W / 2, CAM_W / 2)
# camera tabs: bent from the plate's front edge on vertical bend lines, upper tab to +Y, lower to -Y (diagonal pair of
# board corner holes, M2.5 class, unverified), each on a standoff through the FPC zone
tilted_box('CamTabU', -CAM_D - CAM_F - TP, -CAM_D - CAM_F, 1.0, CAM_H / 2, 0.0, CAM_W / 2)
tilted_box('CamTabL', -CAM_D - CAM_F - TP, -CAM_D - CAM_F, -CAM_H / 2, -1.0, -CAM_W / 2, 0.0)
# visor (fascia cover): YZ section (the neck's front section widened to the board) extruded forward, trimmed by a raked
# front: a cylinder of radius RVF whose axis is the board-up direction, so the face is parallel to the board in side
# view (it looks where the camera looks) and crowned in plan
RVF = 400.0                   # LOOK plan crown of the visor face
PANE = 2.0
XFACE = 0.0 + 1.0 + PANE + 0.6 + VIS_T                # face ahead of the lens front plane along u: air, pane, recess, wall
def visor_solid(tag, w):
    hw, z0, z1 = VIS_HW - w, VIS_Z0 + w, VIS_Z1 - w
    poly(tag + 'Sec', 'YZ', [(-hw, z0), (hw, z0), (hw, z1), (-hw, z1)], [(1, R1 - w), (2, R1 - w), (3, R1 - w), (4, R1 - w)],
         offset=XFB + 1.0 + (w if w else 0))
    cmd('solid.extrude', sketch=tag + 'Sec', distance='80 mm', operation='new', body_name=tag, name=tag + 'X')
    # plan crown in the tilted frame: sketch plane through the face centre spanned by forward (x) and Y (y)
    fc = camP(XFACE - w, 0.0)
    cmd('sketch.create', plane={'origin': [f'{fc[0]:.6f} mm', '0 mm', f'{fc[1]:.6f} mm'], 'x_dir': [nF[0], 0, nF[1]], 'y_dir': [0, 1, 0]}, name=tag + 'Plan')
    r = RVF - w; sag = r - math.sqrt(r * r - 80.0 ** 2)
    cmd('sketch.line', points=[f2((-sag, 80)), f2((-90, 80))]); cmd('sketch.line', points=[f2((-90, 80)), f2((-90, -80))])
    cmd('sketch.line', points=[f2((-90, -80)), f2((-sag, -80))])
    cmd('sketch.arc.three_point', start=f2((-sag, -80)), through=f2((0, 0)), end=f2((-sag, 80)))
    cmd('sketch.finish')
    cmd('solid.extrude', sketch=tag + 'Plan', distance='60 mm', distance2='60 mm', operation='new', body_name=tag + 'P', name=tag + 'PX')
    cmd('solid.combine', target=tag, tools=[tag + 'P'], operation='intersect', name=tag + 'Int')
visor_solid('Visor', 0.0)
fc = camP(XFACE, 0.0)
cmd('solid.fillet', edges=[[fc[0] - 0.05, VIS_HW - 0.5, fc[1] + (VIS_HW - 0.5) * 0]], radius=f'{R1} mm', body='Visor', name='VisorR1') if False else None
cmd('solid.fillet', faces=[[fc[0], 0.0, fc[1]]], radius=f'{R1} mm', body='Visor', name='VisorR1')
visor_solid('VisorIn', VIS_T)
box('VisorBackOpen', XFB - 5, XFB + 1.0 + VIS_T + 0.01, -VIS_HW + VIS_T, VIS_HW - VIS_T, VIS_Z0 + VIS_T, VIS_Z1 - VIS_T)
cmd('solid.combine', target='VisorIn', tools=['VisorBackOpen'], operation='join', name='VisorInJoin')
cut('Visor', ['VisorIn'], name='VisorHollow')
# window: one rounded opening around both lenses (board 85 wide; 24 high along board-up), cut along the camera axis
wc = camP(XFACE + 5, 0.0)
def win_sketch(name, hw, hh, rr, at_u):
    c_ = camP(at_u, 0.0)
    cmd('sketch.create', plane={'origin': [f'{c_[0]:.6f} mm', '0 mm', f'{c_[1]:.6f} mm'], 'x_dir': [0, 1, 0], 'y_dir': [uP[0], 0, uP[1]]}, name=name)
    cmd('sketch.line', closed=True, points=[f2((-hw, -hh)), f2((hw, -hh)), f2((hw, hh)), f2((-hw, hh))])
    for i in (1, 2, 3, 4): cmd('sketch.fillet', point=f'l{i}.end', radius=f'{rr} mm')
    cmd('sketch.finish')
WIN_HW, WIN_HH = 44.0, 11.0   # board 85 + 3 air; 22 high: lens holders and the 73 x 50 deg cones at the pane (checked)
win_sketch('WinSk', WIN_HW, WIN_HH, R2, XFACE + 5)
cmd('solid.extrude', sketch='WinSk', distance='-14 mm', operation='cut', targets=['Visor'], name='WindowCut')
win_sketch('PaneSk', WIN_HW + 1.5, WIN_HH + 1.5, R2 + 1.5, 1.0 + PANE)
cmd('solid.extrude', sketch='PaneSk', distance=f'{-PANE} mm', operation='new', body_name='VisorPane', name='PaneX')

# L2 eye: one revolved cup about the pitched L2 axis, cut flat at the head's back plane, joined to the camera band; the
# L2 mounting face lies on the cup floor, the lip ring stops at the window's lower edge
ca, sa = math.cos(math.radians(BETA)), math.sin(math.radians(BETA))
ax, nx_ = (ca, -sa), (sa, ca)                               # L2 axis and its upward normal in (X, Z)
MX, MZ = XO - 44.5 * ax[0], ZO - 44.5 * ax[1]                # mounting face centre
def eyeP(s_, r_): return (MX + s_ * ax[0] + r_ * nx_[0], MZ + s_ * ax[1] + r_ * nx_[1])
def revolve_profile(name, pts, op, targets=None, body=None, fil=()):
    xz_poly(name + 'Sk', [eyeP(*p) for p in pts]) if not fil else poly(name + 'Sk', 'XZ', [(eyeP(*p)[0], -eyeP(*p)[1]) for p in pts], fil)
    kw = dict(sketch=name + 'Sk', axis={'origin': [f'{MX:.6f} mm', '0 mm', f'{MZ:.6f} mm'], 'dir': [ax[0], 0, ax[1]]}, operation=op, name=name)
    if targets: kw['targets'] = targets
    if body: kw['body_name'] = body
    cmd('solid.revolve', **kw)
revolve_profile('EyeRev', [(-40, 0), (-40, EYE_R), (EYE_LIP, EYE_R), (EYE_LIP, 37.5 + EYE_AIR), (0, 37.5 + EYE_AIR), (0, 0)], 'new',
                body='Eye', fil=((2, 3.5), (3, R3)))
revolve_profile('EyeBack', [(-42, 0), (-42, EYE_R - W), (-FLOOR, EYE_R - W), (-FLOOR, 0)], 'cut', targets=['Eye'])
box('EyeBackCut', XFB - 80, XFB + 1.0, -100, 100, -50, 200); cut('Eye', ['EyeBackCut'])
cmd('solid.combine', target='Visor', tools=['Eye'], operation='join', name='HeadJoin')
cmd('body.rename', body='Visor', name='HeadShell')
for k, a_ in enumerate(LID['L2']['holes']['angles_deg']):     # L2 4 x M3 on PCD 51 through the floor (from behind)
    r_ = LID['L2']['holes']['pcd'] / 2; yy, rr = r_ * math.cos(math.radians(a_)), r_ * math.sin(math.radians(a_))
    p_ = eyeP(-FLOOR - 1, rr)
    cmd('solid.cylinder', diameter='3.4 mm', height=f'{FLOOR + 2} mm', base=[f'{p_[0]:.4f} mm', f'{yy:.4f} mm', f'{p_[1]:.4f} mm'],
        axis=[ax[0], 0, ax[1]], operation='cut', targets=['HeadShell'], name=f'L2HeadH{k}')
# L2 envelope in the head (purchased part; base 24 dark, window to 65)
for nm, s0, s1, r_ in (('L2HeadBase', 0.0, 24.0, 37.5), ('L2HeadWindow', 24.0, 65.0, 37.5)):
    p_ = eyeP(s0, 0)
    cmd('solid.cylinder', radius=f'{r_} mm', height=f'{s1 - s0} mm', base=[f'{p_[0]:.4f} mm', '0 mm', f'{p_[1]:.4f} mm'],
        axis=[ax[0], 0, ax[1]], operation='new', body_name=nm, name=nm + 'X')
# C1 envelope on the side seat (default fit; seat +x = world +Y): base 55.6 square x 23.1, rotor 50 x 18.2
box('C1SideBase', PX - 27.8, PX + 27.8, PY - 27.8, PY + 27.8, ZSEAT, ZSEAT + 23.1)
cmd('solid.cylinder', radius='25 mm', height='18.2 mm', base=[f'{PX} mm', f'{PY} mm', f'{ZSEAT + 23.1} mm'], axis='Z', operation='new', body_name='C1SideRotor', name='C1RotX')

# sensor plate: 5052 t 3.175 on the centreline, one flat blank (deep beam) from the cradle pad to the head: its front edge
# carries the camera tabs (diagonal pair) and, above them, the L2 tabs in the eye's floor plane (diagonal pair of the
# PCD 51 holes); top tabs under the neck roof take the neck's 2 M3. Harness cutout X 181-218 below Z 25.
fe = [camP(-CAM_D - CAM_F - TP, CAM_H / 2), camP(-CAM_D - CAM_F - TP, -CAM_H / 2)]     # camera tab bend line
le = [eyeP(-FLOOR - TP, -34.0), eyeP(-FLOOR - TP, 34.0)]                                 # L2 tab bend line
PL_TOP = 56.5
PLATE = [(146.0, PL_TOP), (146.0, 46.0), (148.0, 42.8), (176.0, 42.8), (181.0, 25.0), (218.0, 25.0), (240.0, -12.0),
         (fe[1][0], fe[1][1]), (fe[0][0], fe[0][1]), le[0], le[1], (XFB + 1.5, le[1][1] - 4), (XFB + 1.5, 54.0),
         (250.0, 54.0), (205.0, PL_TOP)]
xz_poly('PlateSk', PLATE)
cmd('solid.extrude', sketch='PlateSk', distance=f'{TP / 2} mm', distance2=f'{TP / 2} mm', operation='new', body_name='SensorPlate', name='PlateX')
def l2tab(name, r0, r1, y0, y1):
    xz_poly(name + 'Sk', [eyeP(-FLOOR - TP, r0), eyeP(-FLOOR, r0), eyeP(-FLOOR, r1), eyeP(-FLOOR - TP, r1)])
    cmd('solid.extrude', sketch=name + 'Sk', distance=f'{y1} mm', distance2=f'{-y0} mm', operation='new', body_name=name, name=name + 'X')
l2tab('L2TabU', 1.0, 34.0, 0.0, 34.0); l2tab('L2TabL', -34.0, -1.0, -34.0, 0.0)
for nm, x0, x1, y0, y1, z0, z1 in (('FootTabP', 148, 160, TP / 2, 22, 42.8, 42.8 + TP), ('FootTabN', 163, 175, -22, -TP / 2, 42.8, 42.8 + TP),
                                    ('NeckTabA', 145, 155, TP / 2, 22, PL_TOP - TP, PL_TOP), ('NeckTabB', 163, 173, TP / 2, 18, PL_TOP - TP, PL_TOP)):
    box(nm, x0, x1, y0, y1, z0, z1)
cmd('solid.combine', target='SensorPlate', tools=['FootTabP', 'FootTabN', 'NeckTabA', 'NeckTabB', 'CamTabU', 'CamTabL', 'L2TabU', 'L2TabL'],
    operation='join', name='PlateTabs')

# reserves (layout study places the boards): GNSS patch with open sky, one sub-GHz antenna (HaLow or LoRa), Wi-Fi (IPEX)
# radio 50 x 30 x 10 on the deck beside the side lidar pod (under the neck roof, +Y of the pod)
box('RadioReserve', 92.0, 142.0, 14.0, 44.0, ZDECK, ZDECK + HRADIO)
XG = 190.0                    # GNSS patch under the neck roof ahead of the pod, left of the plate: pack mask 22 deg rearward
box('GnssReserve', XG - 12.5, XG + 12.5, 15.0, 40.0, 53.0, 57.0)
box('SubGhzReserve', -24.0, 56.0 - 14.0, 84.0, 90.0, 51.0, 57.0)    # one sub-GHz (HaLow or LoRa) ~66 of 80 mm straight + 14 bent along the lid end wall; lid +Y shoulder behind the drum scoop (X 46)
box('WifiReserve', -20.0, 20.0, -92.0, -86.0, 51.0, 57.0)            # Wi-Fi (IPEX lead from the computer), lid -Y shoulder
box('InteriorReserve', -96.0, 96.0, -97.0, 97.0, -58.0, ZDECK)       # boards below the deck: owned by the layout study

# appearance
for b_, col in (('CrownFrontLight', LIGHT), ('BayLid', LIGHT), ('HeadShell', LIGHT), ('CrownFront (1)', DARK), ('CrownFront (2)', DARK),
                ('BellyPan', DARK), ('L2HeadBase', '#3b3e42'), ('L2HeadWindow', '#101214'), ('C1SideBase', '#2a2c2e'), ('C1SideRotor', '#151617'),
                ('RadioReserve', '#3a6ea5'), ('VisorPane', GLASS), ('SensorPlate', AL), ('CamReserve', '#1d2a22'), ('FpcZone', '#b07a2a'),
                ('GnssReserve', '#3a6ea5'), ('SubGhzReserve', '#3a6ea5'), ('WifiReserve', '#3a6ea5'), ('InteriorReserve', '#8fa3b8')):
    cmd('appearance.assign', bodies=[b_], color=col)
cmd('browser.visibility', visible=False, folder='sketches')
cmd('browser.visibility', visible=False, items=['InteriorReserve', 'GnssReserve', 'SubGhzReserve', 'WifiReserve', 'FpcZone', 'RadioReserve'])
OUT.update(O=[XO, ZO], BETA=BETA, M=[round(MX, 2), round(MZ, 2)], pod=[PX, PY, ZSEAT], XJ=XJ, XFACE=XFACE, face_centre=[round(v, 2) for v in camP(XFACE, 0)], lens=[round(XL, 2), ZL], plate=PLATE, XG=XG, D=D, ZT0=ZT0)
dump()
