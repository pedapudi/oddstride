"""Tinfox interior layout, round 4 (owner re-pack): every board below the deck, a flat top cover, no hat.

Two access faces only: the top face (boards face up on the upper plate, reached through the deck opening with the plain
top cover off) and the bottom face (boards face down under the lower plate, reached with the belly pan off). The packs
stay on. The body grows from the packing: DL between the end frames, inserted at the pack front, and a side-skin swell
over that inserted section, both derived in growth() below. Every placement carries its reason (WHY).

Run with the study wrapper:  bash scratch/sensor_bay/study_python.sh scratch/layout_2deck/layout.py
Writes layout.json and blockout.stl and prints the tables used in the report.
"""
import json, math, os, re, struct, sys
# Comparison variants (coordinator, 2026-12-06): '' = lengthen only (current layout); 'belly' = breakouts hung 20 mm lower
# so they tuck under the RS06 cans, belly trough dropped; 'belly_top' = that plus the upper plate stepped up ahead of
# pdn2 so the logic and Orange Pi pass over the front cans. Variants write layout_<variant>.json and blockout_<variant>.stl.
# 'compact' (packing study, 2026-12-06) = belly_top under the owner's D40 clearance ruling of 2026-12-06 (power-board plugs
# undone with pliers, leg plugs infrequent): plier gaps in the bottom chain, the removable top shell run over the front
# frame, and DL taken from every bound, including the front-leg sweep on the raised top boards (growth block).
VARIANT = os.environ.get('VARIANT', '')
COMPACT = VARIANT == 'compact'
BELLY, TOP = VARIANT.startswith('belly') or COMPACT, VARIANT in ('belly_top', 'compact')
SUFFIX = f'_{VARIANT}' if VARIANT else ''
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import world as Wd
from world import B, FREE, RY, MOTOR_R, FRAME_X, FOOT_X0, DECK_Z0, DECK_Z1, PAN_IN, PCB_T, box, motor_gap
from maps import box as part_box, is_user

# ======================================================================= fixed envelope
PAN_OUT = -62.2
G = 3.0                           # air to static parts (motor cans, frames, feet, skin)
RECV = dict(x0=-127.8, x1=-62.8, y=77.7, z0=47.2, z1=51.9)
PACK_FRONT = -28.0

# ======================================================================= mount and stack (screw-in hex standoffs)
# Construction (a), chosen for every board: M3 female-female hex standoff (5.5 A/F, 6.35 across corners), an ISO 4762
# screw from the plate's far face through a 3.4 laser-cut clearance hole, the board screwed to the other end.
# Construction (b), an M-F standoff threaded into the 1.6 mm 5052 plate, fails at installation: the thread in 1.6 mm
# shears at about 8.9 mm2 x 129 MPa = 1.15 kN (3.2 threads, M3 6g/6H minimum-material diameters), while 0.4-0.5 N m on
# the standoff hex gives 0.67-1.0 kN of clamp (K 0.15-0.20): a factor of 1.1-1.7, too little for a hand-tightened
# part. It works only with an extruded (flow-formed) tapped hole, a press step at the sheet shop.
STANDOFF = 6.0          # one length for the whole interior (stocked); also the ventilated back channel of each board
PLATE_T = 1.6           # 0.063 in 5052-H32
GAP_BB = 1.5            # plain minimum board-edge gap (copper is pulled back from the edge; touching is harmless)
HEAD = dict(iso4762=(5.5, 3.0), iso7380=(5.7, 1.65), iso10642=(6.72, 1.86))   # head dia, height (M3)
HEX_AC = 6.35

# ======================================================================= heights (derived)
# pdn2 sets the top band: its tallest part (C_RAW 20.5) stays 1.5 under the deck underside, its board rides on its own
# finned 6061 plate (3 base + 16 fins) whose four corner ears stand on the same 6 mm standoffs as every other board.
CLR_DECK = 1.5
Z_P2_FACE = DECK_Z0 - CLR_DECK - 20.5                      # 27.25
P2_BASE = (Z_P2_FACE - PCB_T - 3.0, Z_P2_FACE - PCB_T)     # 22.65 .. 25.65
Z_UP_PLATE1 = P2_BASE[0] - STANDOFF                        # 16.65 upper plate top
Z_UP_PLATE0 = Z_UP_PLATE1 - PLATE_T                        # 15.05
Z_TOP_FACE = Z_UP_PLATE1 + STANDOFF + PCB_T                # 24.25 logic face (tallest part 19 -> 43.25)
# Bottom face: the boards' face 0.05 over the floor foot top (Z -37) as before; tallest part 20.5 -> -57.45 (pan -59.8).
Z_CORE_FACE = -36.95
Z_LO_PLATE0 = Z_CORE_FACE + PCB_T + STANDOFF               # -29.35
# belly variant: breakout back 5.35 under the can's lowest point (Z -44) and 3.35 under the floor foot (Z -46) on the
# next stocked standoff length (20 mm; 15 mm would leave the back at -44.35, over the foot's underside)
BRK_STANDOFF = 20.0 if BELLY else STANDOFF
Z_BRK_FACE = Z_LO_PLATE0 - BRK_STANDOFF - PCB_T             # -36.95, or -50.95 in the belly variants
PAN_IN_V = min(PAN_IN, Z_BRK_FACE - 20.5 - 2.0)             # breakout's deepest part (C_BRK_BULK 20.5) + 2
TROUGH_Y = 50.0          # front-leg sweep at Z -62..-76 leaves |Y| <= 50 (freebay, guard included): trough half-width
Z_LO_PLATE1 = Z_LO_PLATE0 + PLATE_T                        # -27.75
WEB_POS_Y, WEB_NEG_Y = 95.0, -70.0
PDN2_FINS = 16.0

# ======================================================================= growth (derived from the packing)
# RS06 roll cans (r 44, inner end 92.8) leave only |Y| < ~51 at the bottom face's plug height in the end zones, less than
# the breakouts' XT30 hand columns need (|Y| to 64.7). So every XT30 row stays inside the full-width zone
# (|X| <= 92.8 - 3) and each breakout puts its posts (vertical, no aisle) outward into the end zone.
# Bottom face, one line along X (each breakout beside its own legs, D77; the core between them):
#   rear breakout (posts rear) | G_RC | core | G_CF | front breakout (posts front)
# The breakouts' core-side ends carry an XT30 flush with the edge. The core's rear border has the tall brake-bulk
# capacitors, so that XT30 needs its full 10 mm finger pad: G_RC = 10 + 0.3. The core's +X edge (slide switches, screw terminals, 12 mm aisles) faces
# the front breakout's flush XT30: G_CF = 12 + 0.3. The front breakout sits 2.5 mm toward +Y so the core's J_LINK finger
# pads (to Y -32.5) clear its -Y XT30 receptacles.
GUARD_X = Wd.MOTOR_X0 - G                     # full-width zone half-length at the rear (89.8)
BRK_L, CORE_L = B['breakout6']['size'][0], B['pdn']['size'][1]
XT30_IN = 20.2 - 5.0                          # first XT30 hand column from the posts end (local x)
R_X0 = -(FRAME_X - GAP_BB) if BELLY else -GUARD_X - XT30_IN   # belly: under the can, out to the end frame
G_RC = 10.0 + 0.3
CORE_X0 = R_X0 + BRK_L + G_RC
CORE_X1 = CORE_X0 + CORE_L
G_CF = 10.0 + 0.3  # D40 (2026-12-06): the core's +X edge screw terminals are internal harness (infrequent) and need no
#                    aisle now, but the front breakout's flush leg XT30 facing the core is frequent and needs its 10 mm
#                    finger pad beside the core's tall edge parts, as the rear one does (was 12 + 0.3)
# compact (D40, owner 2026-12-06): plugs on the power boards (core, pdn2, breakouts) are undone with long-nose pliers, so
# the finger pad beside each flush core-side XT30 becomes a plier-jaw pad: PLIER 4 mm per side (a common 6 in long-nose
# plier's jaw thickness near the tip; assumed, not measured). G_RC and G_CF fall to PLIER + 0.3.
PLIER = 4.0
POWER_BOARDS = ('pdn', 'pdn2', 'breakout6', 'breakout6_front')
F_OY = -31.0
if COMPACT:
    G_RC = G_CF = PLIER + 0.3
    CORE_X0 = R_X0 + BRK_L + G_RC; CORE_X1 = CORE_X0 + CORE_L
F_X0 = CORE_X1 + G_CF
F_X1 = F_X0 + BRK_L
DL_BOTTOM = F_X1 - (FRAME_X - GAP_BB) if BELLY else (F_X1 - XT30_IN) - GUARD_X
# Top face, one line along X from the deck opening's rear edge: pdn2 across the body (its fan/QWIIC edge at the rear),
# then the logic (112 along X, XT60 edge forward). pdn2 across needs its full plug run (25 J_LINK aisle + 146 + 32 XT60
# aisle = 203) inside the side skins, 7.2 more than 195.8: the skins swell by half that + 0.5 over the inserted section.
WIN_X0 = -26.0
P2_RUN = 25.0 + B['pdn2']['size'][0] + 32.0
SWELL = 0.0     # D40 (2026-12-06): pdn2's J_LINK and XT60 are board-to-board (infrequent) and their receptacles mate
#                 vertically inside the board outline, so the hand aisles that needed 203 > 195.8 are gone: no skin swell
EAR = 10.0                                    # pdn2 ear depth beyond its front long edge
P2_X1 = WIN_X0 - 0.5 + B['pdn2']['size'][1]   # fan headers (local y 75.4) just inside the opening -> front edge 49.5
LOGIC_X0 = P2_X1 + EAR + 0.6
if TOP: LOGIC_X0 = P2_X1 + GAP_BB   # raised over pdn2's ears (Z 22.65..28.65); pdn2's own parts stay inside its PCB
# top variant: the upper plate ahead of pdn2's ears steps up until its underside clears the can tops (Z 44) by G, so it
# can run over the front cans to the end frame and carry every logic hole (raising only the board left 4 usable holes,
# 50 Hz); the logic and Orange Pi stay on 6 mm standoffs and their sinks still reach the duct through plate windows
# (plus an ISO 7380 button head, 1.65, on the plate-side screws of the logic mounts that sit over a can)
RAISE = (44.0 + G + 1.65) - Z_UP_PLATE0 if TOP else 0.0
X_STEP = P2_X1 + EAR + 0.3
DL_TOP = LOGIC_X0 + B['logic']['size'][1] - ((FRAME_X - GAP_BB) if TOP else GUARD_X)
FRAME_T = 13.0
# compact: the raised logic PCB (Z 56.25) clears the frame top (49.25), so its PCB is not the limit; its forward XT60
# grip is. The grip column (plug body 16 + hand 5 ahead of the front edge, BODY and the 5 mm hand margin in envelopes())
# rises through the deck plane, so it must end where fixed structure above the deck starts: the camera in the nose base
# at the frame's outer face. The removable top shell therefore runs over the front frame to that face.
if COMPACT: DL_TOP = LOGIC_X0 + B['logic']['size'][1] + 16.0 + 5.0 - (FRAME_X + FRAME_T)


def leg_dl(x1, ymax, z0, z1):
    """Least DL at which a box ending at grown X x1, reaching |Y| ymax over Z z0..z1, clears the front-leg sweep under
    the leg_ok() rule (window old X + 3, Z +- 2): the first freebay column whose free width is below ymax sets it."""
    X, Z, w = FREE['X'], FREE['Z'], FREE['w78']; iz = (Z >= z0 - 2) & (Z <= z1 + 2)
    bad = [x for i, x in enumerate(X) if x > 0 and w[i, iz].min() < ymax]
    return (x1 + 3.0 - min(bad) + 0.05) if bad else 0.0


# The raised top boards are fixed in grown X, so the front legs (which move with DL) bound DL from the sweep: the logic
# PCB's -Y corner (|Y| 76.5) and the Orange Pi PCB and cooler at the +Y side. belly_top's larger DL hides this bound.
DL_LEG = 0.0
if COMPACT:
    _zl = Z_TOP_FACE + RAISE; _zo = Z_UP_PLATE1 + RAISE + STANDOFF; _x0 = X_STEP + 0.5
    DL_LEG = max(leg_dl(LOGIC_X0 + B['logic']['size'][1], B['logic']['size'][0] - 33.5, _zl - PCB_T, _zl),
                 leg_dl(_x0 + 65.0, 90.5, _zo, _zo + 1.2), leg_dl(_x0 + 65.0 - 8.0, 88.5, _zo - 15.0, _zo))
# the raised deck strips, rails and top: 2 over the raised logic's tallest part (F_ORIN 19), and the Orange Pi header
# (8.5 over its PCB) keeps the 16.85 mm to the deck strip it has in the lengthen-only layout (its pull stroke)
DECK_RISE = max(Z_TOP_FACE + RAISE + 19.0 + 2.0, Z_UP_PLATE1 + RAISE + STANDOFF + 1.2 + 8.5 + 16.85) - DECK_Z0 if TOP else 0.0
TZ0, TZ1 = DECK_Z0 + DECK_RISE, DECK_Z1 + DECK_RISE
DL = max(DL_BOTTOM, DL_TOP, DL_LEG)
if COMPACT:   # the chain has slack when another bound sets DL: place it from the front frame, which keeps the core near its
    #           belly_top X (its J_LINK pad clear of Fan 2, X <= 34); the slack goes to the rear end
    F_X1 = FRAME_X + DL - GAP_BB; F_X0 = F_X1 - BRK_L
    CORE_X1 = F_X0 - G_CF; CORE_X0 = CORE_X1 - CORE_L; R_X0 = CORE_X0 - G_RC - BRK_L
Wd.set_growth(DL, SWELL)
FX = Wd.frame_x(1)                            # front end-frame inner face
FRONT_GUARD = Wd.motor_x(1)[0] - G            # full-width zone ends here (front roll motors)


def side_in(x0, x1): return Wd.side_in(x0, x1)


# ======================================================================= placements
# M maps board-local (x, y) to world (X, Y); O is the world position of the local origin. Face up: det(M) = +1.
PLACE = {
    # WHY rear breakout: posts toward the rear (end zone), XT30 row inside the full-width zone (growth block).
    'breakout6': dict(face='down', z=Z_BRK_FACE, M=[[1, 0], [0, -1]], O=(R_X0, 33.5)),
    # WHY core: orientation unchanged (switch/terminal edge forward); X from the chain.
    'pdn': dict(face='down', z=Z_CORE_FACE, M=[[0, -1], [-1, 0]], O=(CORE_X1, 65.0)),
    # WHY front breakout: D77 beside the front legs; mirror of the rear one (posts forward into the end zone).
    'breakout6_front': dict(src='breakout6', face='down', z=Z_BRK_FACE, M=[[-1, 0], [0, 1]], O=(F_X1, F_OY)),
    # WHY pdn2: across the body (long axis along Y) at the front of the deck opening: the fins in the box duct lie along
    # the transverse flow; J_LINK at -Y over the core's J_LINK (short link), XT60/XT30 at +Y. Fan/QWIIC edge at the rear.
    'pdn2': dict(face='up', z=Z_P2_FACE, M=[[0, -1], [1, 0]], O=(P2_X1, -B['pdn2']['size'][0] / 2)),
    # WHY logic: ahead of pdn2 (112 along X), XT60 edge forward: the two XT60 aisles run into the strip between the front
    # roll motors (|Y| < 44 at the plug height), and their hand columns (Y -12.1..39.2) clear the C1 seat (Y <= -14.4,
    # lidar.py), which a forward USB-C edge could not (its three ports span 47 mm). O_y: the XT60 finger pads (local
    # x -9.7..51.6) clear of the RS06 can where the aisle tip enters the end zone: O_y = 33.5. USB-C edge then at +Y (aisle to 59.5),
    # the CAN/XIAO edge at -Y (vertical items), the GH/header edge at the rear facing pdn2 (vertical, pads 10 to X 50).
    'logic': dict(face='up', z=Z_TOP_FACE + RAISE, M=[[0, 1], [-1, 0]], O=(LOGIC_X0, 33.5)),
}
HAT_BOARDS = set()

# Orange Pi Zero 3W, inverted (CSI and header side up to the hand, SoC/cooler down through a plate window into the duct)
# WHY: the +Y strip beyond the logic's USB-C aisle (the mated logic plugs end at Y 51.5), its own USB-C edge toward
# the logic with an 8 mm right-angle aisle (Y 51.5..59.5), CSI and header toward the +Y skin. X: as far forward as the
# front-left leg sweep allows at |Y| 91.5 (CSI ribbons to the camera ahead of the front frame), behind the GNSS.
OPI = dict(x0=87.0, x1=152.0, y0=58.5, y1=90.5, cooler=15.0, flip=True)
if TOP:   # raised: aft, where the front leg sweep leaves |Y| >= 98 at Z 50; same Y and the same header-to-deck gap as in
    # the lengthen-only layout (the raised deck strip follows it, below)
    OPI.update(x0=X_STEP + 0.5, x1=X_STEP + 65.5)
OPI['pcb'] = (Z_UP_PLATE1 + RAISE + STANDOFF, Z_UP_PLATE1 + RAISE + STANDOFF + 1.2)

# Fans: two NF-A6x25 pulling from the -Y plenum (rear one as before; front one inside the swollen section so pdn2's fins
# (to Y -74.5) clear it); Z lowered under the upper plate.
FANS = [(-87.0, -27.0, -97.9), (-26.0, 34.0, -(97.9 + SWELL))]
FAN_Z = (Z_UP_PLATE0 - 0.5 - 60.0, Z_UP_PLATE0 - 0.5)
# Brake resistor turned 75 along X (RS06 cans leave |Y| < 37 at its height in the rear end zone): under the receiver.
BRAKE_R = dict(x0=-FRAME_X + 0.5, x1=-FRAME_X + 75.5, y0=-16.0, y1=16.0, z0=Z_UP_PLATE1, z1=Z_UP_PLATE1 + 18.0)

# Deck opening under the flat top cover: from the pack front to the front frame strip, notched round the C1 seat.
C1 = dict(x=114.65 + DL, y=-42.2, base=55.6, h=41.3)     # lidar.py seat at deck level, moved with the front frame
if TOP:   # the shell now runs to the front frame over the logic's XIAOs: the C1 seat moves onto the nose root, inboard
    C1.update(x=FX + 13.0 + 27.8 + 0.5, y=-24.0)              # to |Y| <= 51.8, where the front leg sweep leaves 56+ at Z >= 72
# Owner construction (2026-12-06): removable top shell + bottom access panel; fixed side walls carry an accessory rail
# (assumed 20 wide x 10 tall) centred on each top edge, |Y| 88..108. The top shell fills the opening between the rails
# from the pack front to the front full-width guard; ahead of that the fixed front deck carries the C1 seat, the camera
# and the nose root (the nose is structure, not a panel).
RAIL = dict(y0=88.0, y1=108.0, w=20.0, h=10.0)
DECK_WIN = dict(x0=WIN_X0, x1=(FX + FRAME_T) if COMPACT else (FX - 1.0) if TOP else FRONT_GUARD, y0=-RAIL['y0'], y1=RAIL['y0'])
# Peripherals on the +Y accessory rail (one fastener type, keyed positions), aft to fore: the radio's 80 mm quarter-wave
# element along the rail top behind plastic (its axis points at the packs, the null direction; broadside is polymer and
# open air), the sub-GHz radio 50 x 30 x 10 and the GNSS 25 x 25 module at the front end (sky view clear of the packs,
# which rise to Z 141 aft of X -28), both under plastic caps. One grommeted port through the rail base, just inboard of the
# side wall beside the Orange Pi, carries both cables to the Orange Pi header (GNSS UART) and the logic USB
# hub / Orange Pi SPI (radio); the second port is the C1 seat's cable hole in the fixed front deck (nose root in the L2
# build). The rail ends where the front leg sweep reaches its outer edge (from freebay); it starts at the pack front.
RADIO = dict(x0=55.0, x1=105.0, y0=RAIL['y0'], y1=RAIL['y0'] + 30.0, z0=TZ1 + RAIL['h'], h=10.0)
GNSS = dict(x0=107.0, x1=132.0, y0=RAIL['y0'], y1=RAIL['y0'] + 25.0, z0=TZ1 + RAIL['h'], h=8.0)
PORTS = [dict(n='port A (+Y rail base into the body beside the Orange Pi)', x=80.0, y=93.0, d=14.0),
         dict(n='port B (C1 seat / nose root, front deck)', x=114.65 + DL, y=-42.2, d=14.0)]
# Stereo camera (85 x 24 board): at Z 8..32 the front leg sweep comes to |Y| 28..32 within 17 mm of the frame face, and a
# pocket in the frame would break into the R45.5 roll-motor windows. It goes in the nose base on the front deck, where
# the sweep leaves |Y| >= 66 (nose.npz); CSI flat cables (<= 300 mm) to the Orange Pi.
CAMERA = dict(x0=FX + 13.0, x1=FX + 13.0 + 18.0, y0=-42.5, y1=42.5, z0=TZ1 + 2.0, z1=TZ1 + 26.0)


# ======================================================================= board geometry
def xyf(pl):
    M = np.array(pl['M'], float); O = np.array(pl['O'], float)
    return lambda x, y: O + M @ np.array([x, y])


def world_parts(name, pl):
    b = B[pl.get('src', name)]; W, H = b['size']; xy = xyf(pl)
    M = np.array(pl['M'], float)
    up = pl['face'] == 'up'; z = pl['z']
    c = np.array([xy(0, 0), xy(W, H)])
    out = [box(f'{name}:PCB', (c[:, 0].min(), c[:, 1].min(), z - PCB_T if up else z),
               (c[:, 0].max(), c[:, 1].max(), z if up else z + PCB_T), 'pcb', board=name)]
    if name == 'pdn2':     # finned plate: base 142 x 75 under the board, fins below it
        cc = np.array([xy(2, 0.5), xy(144, 75.5)])
        out.append(box('pdn2:plate base', (cc[:, 0].min(), cc[:, 1].min(), P2_BASE[0]), (cc[:, 0].max(), cc[:, 1].max(), P2_BASE[1]),
                       'part', board=name, ref='plate', h=3.0, user=False))
        out.append(box('pdn2:fins', (cc[:, 0].min(), cc[:, 1].min(), P2_BASE[0] - PDN2_FINS), (cc[:, 0].max(), cc[:, 1].max(), P2_BASE[0]),
                       'part', board=name, ref='fins', h=PDN2_FINS, user=False))
        for e in P2_EARS:
            cc = np.array([xy(e[0], e[1]), xy(e[2], e[3])])
            out.append(box(f"pdn2:ear {e[4]}", (cc[:, 0].min(), cc[:, 1].min(), P2_BASE[0]), (cc[:, 0].max(), cc[:, 1].max(), P2_BASE[1]),
                           'part', board=name, ref='ear', h=3.0, user=False))
    for p in b['parts']:
        if p['ref'].startswith('H_'): continue          # mounting holes: hardware is modelled separately
        x0, y0, x1, y1 = part_box(p); h = p['h']
        if p['ref'].startswith('TP_'): h = 0.2
        cc = np.array([xy(x0, y0), xy(x1, y1)])
        zz = (z, z + h) if up else (z - h, z)
        q = box(f"{name}:{p['ref']}", (cc[:, 0].min(), cc[:, 1].min(), zz[0]), (cc[:, 0].max(), cc[:, 1].max(), zz[1]),
                'part', board=name, ref=p['ref'], fp=p['fp'], h=h, user=is_user(p))
        mh = p.get('mate_hint')
        if mh: q['mate'] = (M @ np.array(mh, float)).round(3).tolist()
        out.append(q)
    return out


# pdn2 plate ears (local x0, y0, x1, y1, name): two on the front long edge, clear of the logic's rear-edge GH pads
# (logic Y -54.1..20.9), one beside each end's plugs (J_LINK end below its pads y 22..78; XT end above its pads y <= 66.8)
P2_EARS = [(8.0, -EAR, 20.0, 0.0, 'front-J'), (101.0, -EAR, 113.0, 0.0, 'front-XT'),
           (-12.0, 2.0, 0.0, 14.0, 'end-J'), (146.0, 68.0, 158.0, 76.0, 'end-XT')]


def edge_mate(q, pcb):
    fp = q['fp']
    if 'mate' in q: return np.array(q['mate'][:2] + [0.0])
    if not re.search(r'USB_C|MiniFit|Molex|KF128|KF950|SK12D07|SW_SPDT|SLIDE|J_LINK', fp + q['ref']): return None
    a, b = q['a'], q['b']; d = {(-1, 0): a[0] - pcb['a'][0], (1, 0): pcb['b'][0] - b[0], (0, -1): a[1] - pcb['a'][1],
                                (0, 1): pcb['b'][1] - b[1]}
    k = min(d, key=d.get); return np.array([k[0], k[1], 0.0])


# ======================================================================= mount selection (DFMA: count from loads)
# Rules, applied in order (constructive, not a search):
#  1. every high-force connector (XT60/XT30 50-80 N, Mini-Fit J_LINK up to 16 x 8.9 N, M5 posts with lug torque, USB-C
#     20 N) gets the nearest existing hole within 25 mm of it, so its force goes straight into a standoff;
#  2. first plate mode >= F_MIN: while the estimate is low, add the hole nearest to the board point farthest from the
#     supports chosen so far. Estimate: point-supported plate, f = 7.11 / (2 pi s^2) sqrt(D / m''), s = sqrt(2) d_max,
#     d_max the largest distance from any board point to its nearest support (s = side of the equivalent
#     corner-supported square). FR4 1.6 mm: E 18.6 GPa, nu 0.13 -> D 6.46 N m.
#  3. 3 g of the board's own mass is checked, not used to add mounts (it is two orders below rule 1).
# F_MIN 100 Hz: about 30x a 3 Hz trot stride and above the 20-60 Hz band where foot-strike energy sits, so the board does
# not ring with the gait; the board rides on aluminium plates bolted to the frames.
F_MIN = 100.0
D_FR4 = 18.6e9 * (1.6e-3) ** 3 / (12 * (1 - 0.13 ** 2))
MASS = {'logic': 0.18, 'pdn': 0.45, 'breakout6': 0.15}      # kg, estimates: board + parts + own sink (logic land sink, core half-brick)
FORCE = {'XT60': 80.0, 'XT30': 50.0, 'J_LINK': 142.0, 'post': 60.0, 'USB_C': 20.0}


def hi_force(p):
    f, r = p['fp'], p['ref']
    if 'XT60' in f: return 'XT60'
    if 'XT30' in f: return 'XT30'
    if r == 'J_LINK': return 'J_LINK'
    if 'M5_STANDOFF' in f or r.startswith('P_'): return 'post'
    if 'USB_C' in f: return 'USB_C'
    return None


def f_first(board, sup):
    W, H = B[board]['size']
    gx, gy = np.meshgrid(np.linspace(0, W, 45), np.linspace(0, H, 45))
    P = np.c_[gx.ravel(), gy.ravel()]
    S = np.array(sup)
    d = np.min(np.linalg.norm(P[:, None, :] - S[None, :, :], axis=2), axis=1)
    i = int(np.argmax(d)); s = math.sqrt(2) * d[i] * 1e-3
    m2 = MASS[board] / (W * H * 1e-6)
    return 7.11 / (2 * math.pi * s * s) * math.sqrt(D_FR4 / m2), P[i]


def choose_mounts(board):
    b = B[board]
    holes = {p['ref']: tuple(p['c']) for p in b['parts'] if p['ref'].startswith('H_') and 'HEATSINK' not in p['ref']
             and not p['ref'].startswith('H_THERM')}
    if TOP and board == 'logic':   # holes over pdn2 (behind the plate step) are not usable
        xy = xyf(PLACE['logic'])
        holes = {k: v for k, v in holes.items() if (lambda X, Y: X >= X_STEP + 3.2)(*xy(*v))}
    chosen, why = [], {}
    for p in b['parts']:
        k = hi_force(p)
        if not k: continue
        x0, y0, x1, y1 = part_box(p)
        def dist(h): return math.hypot(max(x0 - h[0], 0, h[0] - x1), max(y0 - h[1], 0, h[1] - y1))
        best = min(holes, key=lambda r: dist(holes[r]))
        if dist(holes[best]) <= 25.0:
            if best not in chosen: chosen.append(best)
            why.setdefault(best, []).append(f"{p['ref']} ({k}, {dist(holes[best]):.0f} mm)")
    W, H = b['size']
    while True:
        f, far = f_first(board, [holes[h] for h in chosen]) if len(chosen) >= 2 else (0.0, np.array([W / 2, H / 2]))
        if f >= F_MIN or len(chosen) == len(holes): break
        nxt = min((h for h in holes if h not in chosen), key=lambda r: math.dist(holes[r], far))
        chosen.append(nxt); why.setdefault(nxt, []).append(f'plate mode (farthest point {far.round(0).tolist()})')
    f, _ = f_first(board, [holes[h] for h in chosen])
    g3 = 3 * 9.81 * MASS[board] / len(chosen)
    return dict(board=board, holes=chosen, available=len(holes), f1_Hz=round(f, 0), n=len(chosen), why=why,
                weight_3g_N_per_mount=round(g3, 2), pos={h: holes[h] for h in chosen})


MOUNTS = {k: choose_mounts(k) for k in ('logic', 'pdn', 'breakout6')}
MOUNTS['breakout6_front'] = dict(MOUNTS['breakout6'], board='breakout6_front')
MOUNTS['pdn2'] = dict(board='pdn2', holes=[e[4] for e in P2_EARS], n=4, available=4,
                      why={'ears': 'board + 3 mm 6061 finned plate are one rigid unit (6 M3 into the tapped base, 4 M2 thermal '
                                    'screws, unchanged); four ears carry it: one beside each end plug group (J_LINK 142 N, XT60 '
                                    '80 N), two on the front edge for a stable, stiff support'},
                      pos={e[4]: ((e[0] + e[2]) / 2, (e[1] + e[3]) / 2) for e in P2_EARS})


def hardware(name, pl):
    """Standoffs and both screw heads of every mount of a placed board."""
    out = []; xy = xyf(pl); up = pl['face'] == 'up'; z = pl['z']
    m = MOUNTS[name]; hd, hh = HEAD['iso4762']
    for h, (cx, cy) in m['pos'].items():
        X, Y = xy(cx, cy)
        if name == 'pdn2':
            s0, s1 = Z_UP_PLATE1, P2_BASE[0]; bh = (P2_BASE[1], P2_BASE[1] + hh); ph = (Z_UP_PLATE0 - hh, Z_UP_PLATE0)
        elif up:
            hp = HEAD['iso7380'][1] if (TOP and X > FRONT_GUARD - 3.0) else hh     # over a can: button head
            s0, s1 = Z_UP_PLATE1 + RAISE, z - PCB_T; bh = (z, z + hh); ph = (Z_UP_PLATE0 + RAISE - hp, Z_UP_PLATE0 + RAISE)
        else:
            s0, s1 = z + PCB_T, Z_LO_PLATE0; bh = (z - hh, z); ph = (Z_LO_PLATE1, Z_LO_PLATE1 + hh)   # 6 or 20 mm
        r = HEX_AC / 2
        out.append(box(f'{name}:standoff {h}', (X - r, Y - r, s0), (X + r, Y + r, s1), 'hw', board=name, hw='standoff'))
        out.append(box(f'{name}:head(board) {h}', (X - hd / 2, Y - hd / 2, bh[0]), (X + hd / 2, Y + hd / 2, bh[1]), 'hw', board=name,
                       hw='head_board', side='top' if up else 'bottom'))
        out.append(box(f'{name}:head(plate) {h}', (X - hd / 2, Y - hd / 2, ph[0]), (X + hd / 2, Y + hd / 2, ph[1]), 'hw', board=name,
                       hw='head_plate', side='duct'))
    return out


def opi_parts():
    o = OPI; W = []
    z0, z1 = o['pcb']
    W.append(box('opi:PCB', (o['x0'], o['y0'], z0), (o['x1'], o['y1'], z1), 'pcb', board='opi'))
    W.append(box('opi:cooler', (o['x0'] + 8, o['y0'] + 2, z0 - o['cooler']), (o['x1'] - 8, o['y1'] - 2, z0), 'part', board='opi',
                 ref='cooler', h=o['cooler'], user=False))
    # inverted: the USB-C edge (y1 in the board's own frame) faces -Y; CSI and the 40-pin header face up
    for ref, xa, xb, ya, yb, h, mate in (
            ('J_CSI0', o['x0'] + 4, o['x0'] + 26, o['y1'] - 11, o['y1'] - 6, 2.5, None),
            ('J_CSI1', o['x1'] - 26, o['x1'] - 4, o['y1'] - 11, o['y1'] - 6, 2.5, None),
            ('J_GPIO40', o['x0'] + 7, o['x1'] - 7, o['y1'] - 5.6, o['y1'] - 0.5, 8.5, None),
            ('J_USBC_PWR', o['x0'] + 30, o['x0'] + 39, o['y0'], o['y0'] + 7, 3.3, [0, -1, 0]),
            ('J_USBC_USB3', o['x0'] + 44, o['x0'] + 53, o['y0'], o['y0'] + 7, 3.3, [0, -1, 0])):
        if o.get('flipY'):
            ya, yb = o['y0'] + o['y1'] - yb, o['y0'] + o['y1'] - ya
            mate = [0, 1, 0] if mate else None
        q = box(f'opi:{ref}', (xa, ya, z1), (xb, yb, z1 + h), 'part', board='opi', ref=ref, fp='OPI', h=h, user=True)
        if mate: q['mate'] = mate
        W.append(q)
    # four M2.5 F-F 6 mm standoffs on the Pi Zero hole pattern (58 x 23 at 3.5 from the corners): the board's 2.75 holes
    # set the thread; heads on the board top (bottom side up) and under the plate
    for i, (dx, dy) in enumerate(((3.5, 3.5), (61.5, 3.5), (3.5, 26.5), (61.5, 26.5))):
        X, Y = o['x0'] + dx, o['y0'] + dy + 1.0
        W.append(box(f'opi:standoff {i}', (X - 2.5, Y - 2.5, Z_UP_PLATE1 + RAISE), (X + 2.5, Y + 2.5, z0), 'hw', board='opi', hw='standoff'))
        W.append(box(f'opi:head(board) {i}', (X - 2.25, Y - 2.25, z1), (X + 2.25, Y + 2.25, z1 + 2.5), 'hw', board='opi', hw='head_board', side='top'))
        W.append(box(f'opi:head(plate) {i}', (X - 2.25, Y - 2.25, Z_UP_PLATE0 + RAISE - 2.5), (X + 2.25, Y + 2.25, Z_UP_PLATE0 + RAISE), 'hw', board='opi',
                     hw='head_plate', side='duct'))
    return W


def rail_x1(ymax=None, h=None):
    """Front end of the rails (or of a module on them): last X (grown) where the front leg sweep stays outside its outer
    edge ymax over its height."""
    X, Z, w = FREE['X'], FREE['Z'], FREE['w78']
    ymax, h = ymax or RAIL['y1'], h or RAIL['h']
    iz = (Z >= TZ1 - 2) & (Z <= TZ1 + h + 2)
    xo = max(x for x in X if x > 0 and all(w[list(X).index(t), iz].min() >= ymax for t in X if 0 < t <= x))
    return float(xo) + (Wd.DL if xo > Wd.X_INS else 0.0)


ANT_MODE = ['along rail']


def C1z(): return CAMERA['z1'] + 1.0 if TOP else TZ1


def rail_modules(x1r):
    """Rail modules placed from the rail's front end: GNSS foremost (sky view clear of the packs), radio behind it, the
    radio's 80 mm quarter-wave along the rail top behind them if the rail is long enough, else a vertical whip in a
    plastic mast on the radio carrier (above the rail)."""
    g1 = min(x1r, rail_x1(GNSS['y1'], RAIL['h'] + GNSS['h'])) - 0.5; g0 = g1 - 25.0
    r1 = min(g0 - 2.0, rail_x1(RADIO['y1'], RAIL['h'] + RADIO['h']) - 0.5); r0 = r1 - 50.0
    GNSS.update(x0=g0, x1=g1); RADIO.update(x0=r0, x1=r1)
    PORTS[0].update(x=g0 - 1.0); PORTS[1].update(x=C1['x'], y=C1['y'])   # port A between radio and GNSS; port B under C1
    if r0 - 2.0 - 80.0 >= -27.0:
        return box('SubGHz_antenna (rail top, behind plastic)', (r0 - 82.0, 95.0, RADIO['z0']), (r0 - 2.0, 101.0, RADIO['z0'] + 6), 'module'), 'along rail'
    return box('SubGHz_antenna (vertical whip in plastic mast)', (r0 + 2.0, 95.0, RADIO['z0'] + RADIO['h']), (r0 + 10.0, 103.0, RADIO['z0'] + RADIO['h'] + 85.0), 'module'), 'vertical mast'


def peripherals():
    W = []
    x1r = rail_x1()
    for sy in (1, -1):
        W.append(box(f'Rail{sy:+d}', (-28.0, min(sy * RAIL['y0'], sy * RAIL['y1']), TZ1), (x1r, max(sy * RAIL['y0'], sy * RAIL['y1']), TZ1 + RAIL['h']), 'rail'))
    r, g = RADIO, GNSS
    ant, ANT_MODE[0] = rail_modules(x1r)
    W.append(box('SubGHz_radio (rail)', (r['x0'], r['y0'], r['z0']), (r['x1'], r['y1'], r['z0'] + r['h']), 'module'))
    W.append(ant)
    W.append(box('GNSS_module (rail)', (g['x0'], g['y0'], g['z0']), (g['x1'], g['y1'], g['z0'] + g['h']), 'module'))
    c = CAMERA
    W.append(box('StereoCamera_IMX219-83', (c['x0'], c['y0'], c['z0']), (c['x1'], c['y1'], c['z1']), 'module'))
    W.append(box('C1_lidar (C1 build only)', (C1['x'] - 27.8, C1['y'] - 27.8, C1z()), (C1['x'] + 27.8, C1['y'] + 27.8, C1z() + C1['h']),
                 'lidar'))
    return W


def build():
    W = []
    for sx in (1, -1):
        fx, ft = Wd.frame_x(sx), Wd.foot_x(sx)
        W.append(box(f'EndFrame{sx:+d}', (sx * fx, -97, -46), (sx * (fx + 13), 97, DECK_Z0), 'frame'))
        if not BELLY:   # belly variants rest on the trough; the feet would only carry the breakouts' outer standoffs
            W.append(box(f'FloorFoot{sx:+d}', (sx * ft, -24, -46), (sx * fx, 24, -37), 'frame'))
    W.append(box('TwinPackReceiver', (RECV['x0'], -RECV['y'], RECV['z0']), (RECV['x1'], RECV['y'], RECV['z1']), 'recv'))
    for sy in (1, -1):
        W.append(box(f'Pack{sy:+d}', (-162.6, sy * 11, 51.9), (-28.0, sy * 97.4, 140.8), 'pack'))
    dz = (DECK_Z0, DECK_Z1); dw = DECK_WIN
    W += [box('Deck_rear', (-FRAME_X, -97, dz[0]), (dw['x0'], 97, dz[1]), 'deck'),
          box('Deck_front', (dw['x1'], -97, TZ0), (FX + FRAME_T + 1.0 if COMPACT else FX, 97, TZ1), 'deck'),
          box('Deck_side+', (dw['x0'], dw['y1'], TZ0), (dw['x1'], 97, TZ1), 'deck'),
          box('Deck_side-', (dw['x0'], -97, TZ0), (dw['x1'], dw['y0'], TZ1), 'deck')]
    if BELLY:   # trough |Y| <= 50 dropped to clear the breakouts' deepest parts by 2; the rest of the pan as before
        W += [box('BellyPan_trough', (-FRAME_X, -TROUGH_Y, PAN_IN_V - 2.4), (FX, TROUGH_Y, PAN_IN_V), 'pan'),
              box('BellyPan+', (-FRAME_X, TROUGH_Y, PAN_OUT), (FX, 97.9, PAN_IN), 'pan'),
              box('BellyPan-', (-FRAME_X, -97.9, PAN_OUT), (FX, -TROUGH_Y, PAN_IN), 'pan')]
    else:
        W.append(box('BellyPan', (-FRAME_X, -97.9, PAN_OUT), (FX, 97.9, PAN_IN), 'pan'))
    # board box: plates between the end webs (X -94.9 .. front guard), end tongues |Y| < 35, upper plate tab under the
    # pdn2 end-J ear over the plenum
    for nm, z0, z1 in (('UpperPlate', Z_UP_PLATE0, Z_UP_PLATE1), ('LowerPlate', Z_LO_PLATE0, Z_LO_PLATE1)):
        r_ = RAISE if nm == 'UpperPlate' else 0.0
        if r_:   # stepped plate: low under pdn2, raised from X_STEP forward (two bends)
            W.append(box(nm, (-GUARD_X, WEB_NEG_Y, z0), (X_STEP, WEB_POS_Y, z1), 'plate'))
            W.append(box(nm + '_raised', (X_STEP, WEB_NEG_Y, z0 + r_), (FX, WEB_POS_Y, z1 + r_), 'plate'))
        else:
            W.append(box(nm, (-GUARD_X, WEB_NEG_Y, z0), (FRONT_GUARD, WEB_POS_Y, z1), 'plate'))
        W.append(box(f'{nm}_tongue-1', (-FRAME_X, -35, z0), (-GUARD_X, 35, z1), 'plate'))
        W.append(box(f'{nm}_tongue+1', (FRONT_GUARD, -35, z0 + r_), (FX, 35, z1 + r_), 'plate'))
    W.append(box('UpperPlate_tab (pdn2 end-J ear)', (P2_X1 - 16, -(97.9 + SWELL) + 2, Z_UP_PLATE0), (P2_X1 - 0, WEB_NEG_Y, Z_UP_PLATE1), 'plate'))
    W.append(box('UpperPlate_tab (logic -Y edge)', (LOGIC_X0, -78.0, Z_UP_PLATE0 + RAISE), (min(LOGIC_X0 + 112, FX if TOP else FRONT_GUARD), WEB_NEG_Y, Z_UP_PLATE1 + RAISE), 'plate'))

    # webs: +Y full length; -Y at -70 behind the logic (with an opening for pdn2's fin ends) and at -79.5 under the logic
    W.append(box('Web+Y_perf', (-GUARD_X, WEB_POS_Y - 1.5, Z_LO_PLATE1), (FRONT_GUARD, WEB_POS_Y, Z_UP_PLATE0), 'web'))
    W.append(box('Web-Y_perf', (-GUARD_X, WEB_NEG_Y, Z_LO_PLATE1), (LOGIC_X0, WEB_NEG_Y + 1.5, Z_UP_PLATE0), 'web'))
    W.append(box('Web-Y_perf (logic)', (LOGIC_X0, -79.5, Z_LO_PLATE1), (FRONT_GUARD, -78.0, Z_UP_PLATE0), 'web'))
    for i, (x0, x1, y0) in enumerate(FANS):
        W.append(box(f'Fan{i + 1}_NF-A6x25', (x0, y0, FAN_Z[0]), (x1, y0 + 25.0, FAN_Z[1]), 'fan'))
    r = BRAKE_R; W.append(box('BrakeResistor_75x32x18', (r['x0'], r['y0'], r['z0']), (r['x1'], r['y1'], r['z1']), 'resistor'))
    for nm, pl in PLACE.items():
        W += world_parts(nm, pl); W += hardware(nm, pl)
    W += opi_parts() + peripherals()
    return W


def sinks():
    out = []
    for nm, (x0, y0, x1, y1), depth in (('logic', (11.5, 7.5, 53.0, 46.0), 15.5), ('pdn', (25.0, 27.0, 86.0, 85.0), 25.0)):
        pl = PLACE[nm]; xy = xyf(pl)
        c = np.array([xy(x0, y0), xy(x1, y1)])
        z = pl['z']; up = pl['face'] == 'up'
        zz = (z - PCB_T - depth, z - PCB_T) if up else (z + PCB_T, z + PCB_T + depth)
        out.append(box(f'{nm}:sink', (c[:, 0].min(), c[:, 1].min(), zz[0]), (c[:, 0].max(), c[:, 1].max(), zz[1]), 'part',
                       board=nm, ref='sink', h=depth, user=False))
    return out


# ======================================================================= checks
def leg_ok(q):
    X, Z, w = FREE['X'], FREE['Z'], FREE['w78']
    ix = (X >= Wd.old_x(q['a'][0]) - 3) & (X <= Wd.old_x(q['b'][0]) + 3); iz = (Z >= q['a'][2] - 2) & (Z <= q['b'][2] + 2)
    if not ix.any() or not iz.any(): return 99.0
    return float(w[np.ix_(ix, iz)].min() - max(abs(q['a'][1]), abs(q['b'][1])))


def ov(p, q, tol=0.05):
    return bool(np.all(p['a'] < q['b'] - tol) and np.all(q['a'] < p['b'] - tol))


def gapd(p, q):
    d = np.maximum(0, np.maximum(p['a'] - q['b'], q['a'] - p['b']))
    return float(np.linalg.norm(d))


SOLID = ('pcb', 'part', 'fan', 'resistor', 'plate', 'web', 'module', 'hw')


def static_checks(W):
    res = []
    movable = [q for q in W if q['kind'] in SOLID]
    statics = [q for q in W if q['kind'] in ('frame', 'deck', 'pan', 'recv')]
    for q in movable:
        if q['n'].startswith('StereoCamera') or q['n'].startswith('C1'): continue      # outside the body box
        g = motor_gap(q['a'], q['b'])
        lim = 1.0 if q['kind'] in ('plate', 'web') else G
        if g < lim - 1e-6: res.append(('motor', q['n'], round(g, 2)))
        si = side_in(q['a'][0], q['b'][0])
        if 'rail' not in q['n'] and 'mast' not in q['n'] and max(abs(q['a'][1]), abs(q['b'][1])) > si + 1e-6: res.append(('skin', q['n'], round(max(abs(q['a'][1]), abs(q['b'][1])) - si, 2)))
        for s in statics:
            if ov(q, s) and not (q['kind'] in ('plate', 'web', 'resistor') and s['kind'] == 'frame'):
                res.append(('static', q['n'], s['n']))
        if Wd.old_x(q['b'][0]) > 18 and q['kind'] in ('pcb', 'part', 'fan', 'module'):
            m = leg_ok(q)
            if m < 0: res.append(('leg', q['n'], round(m, 2)))
    solids = [q for q in W if q['kind'] in SOLID]
    for i, p in enumerate(solids):
        for q in solids[i + 1:]:
            if p.get('board') and p.get('board') == q.get('board'): continue
            if p['kind'] in ('plate', 'web') and q['kind'] in ('plate', 'web'): continue
            if ov(p, q):
                pair = p['n'] + q['n']
                if {p['kind'], q['kind']} == {'part', 'plate'} and re.search('cooler|sink|fins', pair): continue   # plate windows
                if 'Web-Y' in pair and 'pdn2:fins' in pair: continue          # fin ends pass the web through its opening
                if 'hw' in (p['kind'], q['kind']) and 'plate' in (p['kind'], q['kind']):
                    continue        # standoffs land on, and heads bear on, their own plate faces (modelled flush)
                res.append(('clash', p['n'], q['n']))
    return res


# ======================================================================= access (D40)
STROKE = {'fuse': 22.0, 'post': 25.0, 'gh': 12.0, 'header': 14.0, 'xiao': 14.0, 'csi': 8.0, 'other': 14.0}
AISLE = {'XT60': 32.0, 'XT30': 25.0, 'USB_C': 25.0, 'OPI_USBC': 8.0, 'LINK': 25.0, 'KF': 12.0, 'SW': 12.0}
PAD = 10.0
BODY = {'XT60': 16.0, 'XT30': 12.0, 'USB_C': 12.0, 'OPI_USBC': 8.0, 'LINK': 12.0}


def body_len(q):
    f, r = q.get('fp', ''), q.get('ref', '')
    if 'XT60' in f: return BODY['XT60']
    if 'XT30' in f: return BODY['XT30']
    if r.startswith('J_USBC') and q.get('board') == 'opi': return BODY['OPI_USBC']
    if 'USB_C' in f: return BODY['USB_C']
    return BODY['LINK']


def classify(q):
    f, r = q.get('fp', ''), q.get('ref', '')
    if 'FUSE_ATO' in f: return 'fuse'
    if 'M5_STANDOFF' in f or r.startswith('P_'): return 'post'
    if 'JST_GH' in f: return 'gh'
    if 'PinHeader' in f or 'GPIO40' in r: return 'header'
    if 'XIAO' in f or 'XIAO' in r: return 'xiao'
    if 'CSI' in r: return 'csi'
    return 'other'


def aisle_len(q):
    f, r = q.get('fp', ''), q.get('ref', '')
    if 'XT60' in f: return AISLE['XT60']
    if 'XT30' in f: return AISLE['XT30']
    if r.startswith('J_USBC') and q.get('board') == 'opi': return AISLE['OPI_USBC']
    if 'USB_C' in f: return AISLE['USB_C']
    if 'J_LINK' in r: return AISLE['LINK']
    if 'KF' in f or 'SCREW' in r or 'BRAKE_DUMP' in r or 'BAT_MID' in r: return AISLE['KF']
    if r.startswith('SW_'): return AISLE['SW']
    return 20.0


def is_up(q): return q.get('board') == 'opi' or PLACE[q['board']]['face'] == 'up'


def envelopes(q, W):
    pcb = next(p for p in W if p['kind'] == 'pcb' and p.get('board') == q.get('board'))
    up = is_up(q); sgn = 1 if up else -1
    top = q['b'][2] if up else q['a'][2]
    md = edge_mate(q, pcb)
    env = []
    def hand(h0, h1):
        # inside the skin; above the deck the hand is inside the deck opening
        si = side_in(h0[0], h1[0]); h0[1], h1[1] = max(h0[1], -si), min(h1[1], si)
        if up and h1[2] > TZ0:
            if h0[2] < TZ0: env.append(('hand', box('hand', h0, (h1[0], h1[1], TZ0), 'env')))
            env.append(('hand', box('hand above deck', (h0[0], max(h0[1], DECK_WIN['y0']), max(h0[2], TZ0)), (h1[0], min(h1[1], DECK_WIN['y1']), h1[2]), 'env')))
        else:
            env.append(('hand', box('hand', h0, h1, 'env')))
    if md is not None and abs(md[2]) < 0.5:
        L = aisle_len(q); a, b = q['a'].copy(), q['b'].copy()
        k = int(np.argmax(np.abs(md[:2])))
        if md[k] > 0: a[k], b[k] = q['b'][k], q['b'][k] + L
        else: a[k], b[k] = q['a'][k] - L, q['a'][k]
        env.append(('plug+stroke', box('aisle', a, b, 'env')))
        j = 1 - k
        if re.search(r'KF|SCREW|BRAKE_DUMP|BAT_MID', q.get('fp', '') + q['ref']):
            cx, cy = (q['a'][0] + q['b'][0]) / 2, (q['a'][1] + q['b'][1]) / 2
            env.append(('driver', box('driver', (cx - 3, cy - 3, min(top, top + sgn * 60)), (cx + 3, cy + 3, max(top, top + sgn * 60)), 'env')))
            return env, up
        g0 = top - sgn * min(8.0, q['h'] * 0.6)
        pad = PLIER if (COMPACT and q.get('board') in POWER_BOARDS) else PAD     # D40: pliers on power-board plugs
        for s in (-1, 1):
            pa, pb = a.copy(), b.copy()
            if s < 0: pa[j], pb[j] = a[j] - pad, a[j]
            else: pa[j], pb[j] = b[j], b[j] + pad
            pa[2], pb[2] = min(top, g0), max(top, g0)
            env.append(('pad', box('pad', pa, pb, 'env')))
        hz = (top, top + sgn * 40.0)
        ha, hb = q['a'].copy(), q['b'].copy(); Lb = body_len(q)
        if md[k] > 0: hb[k] = q['b'][k] + Lb
        else: ha[k] = q['a'][k] - Lb
        m = pad if pad == PLIER else 5.0      # plier column around the plug body instead of a hand
        hand(np.array([ha[0] - m, ha[1] - m, min(hz)]), np.array([hb[0] + m, hb[1] + m, max(hz)]))
    else:
        c = classify(q); s = STROKE[c]
        a, b = q['a'].copy(), q['b'].copy()
        za, zb = (top, top + sgn * s)
        env.append(('stroke', box('stroke', (a[0], a[1], min(za, zb)), (b[0], b[1], max(za, zb)), 'env')))
        if c == 'post':
            cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            env.append(('key', box('key', (cx - 5, cy - 5, min(za, za + sgn * 60)), (cx + 5, cy + 5, max(za, za + sgn * 60)), 'env')))
        else:
            wx, wy = b[0] - a[0], b[1] - a[1]; j = 0 if wx < wy else 1
            g0 = top - sgn * min(8.0, q['h'] * 0.6)
            for sd in (-1, 1):
                pa, pb = a.copy(), b.copy()
                if sd < 0: pa[j], pb[j] = a[j] - PAD, a[j]
                else: pa[j], pb[j] = b[j], b[j] + PAD
                pa[2], pb[2] = min(g0, top + sgn * s), max(g0, top + sgn * s)
                env.append(('pad', box('pad', pa, pb, 'env')))
    return env, up


OBST = ('pcb', 'part', 'fan', 'resistor', 'plate', 'web', 'frame', 'recv', 'pack', 'module', 'hw', 'deck', 'lidar', 'seat', 'rail')


HAND_PASS = [
    # (board, ref, blocker regex, reason): the coordinator's rule, applied only when every blocker matches
    (r'breakout6(_front)?$', r'J_LIMB_XT30_2P2_[14]$', r'^roll motor$',
     'outer XT30: only the far end of the model pad box (Y > 52) meets the RS06 can; the pinch on the plug body '
     '(Y 34.5..46.5) is clear of it'),
    (r'logic$', r'J_UMBILICAL_LOGIC_XT60$', r'^roll motor$',
     'only the aisle tip past the front guard meets the can model; the grip on the plug body is in the full-width zone'),
    (r'pdn$', r'SW_ONBOARD_(ARM|MASTER_PWR)$', r'breakout6_front:',
     'slide switch: moved by a fingertip at the board edge from below; the model hand column is for a plug body it lacks'),
    (r'pdn2$', r'J_PDN_NOCTUA_FAN_[12]$', r'^Deck_rear$',
     'only the top 0.5 mm of the rear finger pad box reaches the deck lip; the header plug is gripped from above'),
    (r'opi$', r'J_CSI[01]$', r'^opi:head',
     'CSI latch is opened with a fingernail; Orange Pi connector positions are open (COMPUTE.md), check on the board'),
]


def hand_pass(r):
    for b, ref, blk, why in HAND_PASS:
        if re.match(b, r['board']) and re.match(ref, r['ref']) and r['blocked_by'] and all(re.search(blk, x) for x in r['blocked_by']):
            return why
    return None


# D40 service classes (owner, 2026-12-06). (regex on board:ref, class, reason). First match wins.
SERVICE = [
    (r':F_', 'frequent', 'fuse'),
    (r':J_LIMB_XT30', 'frequent', 'undone to remove a leg'),
    (r'logic:J_USBC_(DATA|UPSTREAM)|opi:J_USBC_USB3', 'frequent', 'user USB port'),
    (r'logic:J_EXP_', 'frequent', 'expansion header'),
    (r'logic:U_XIAO', 'frequent', 'socketed controller, programmed over its USB-C'),
    (r'logic:SW_BTN_SUP_RST', 'frequent', 'debug (reset)'),
    (r'logic:J_SUP_RGB_GPIO|logic:J_LOGIC_OLED_I2C', 'frequent', 'peripheral plug (RGB, OLED)'),
    (r'opi:J_CSI|opi:J_GPIO40', 'frequent', 'peripheral plugs (cameras; GNSS/L2 UART, camera IMU)'),
    (r'pdn2:J_PDN_EXT_XT30', 'frequent', 'accessory 12 V output'),
    (r':P_IN|:P_OUT|:J_LINK|:J_UMBILICAL|logic:J_ORIN_12V_XT60|opi:J_USBC_PWR', 'infrequent', 'board-to-board power or link'),
    (r'NOCTUA_FAN', 'infrequent', 'fan lead'),
    (r'pdn2:J_PDN_TELEM_QWIIC|logic:J_QWIIC_SUP_PDN|logic:J_SBC_GPIO_5V', 'infrequent', 'board-to-board link'),
    (r'pdn:J_BRAKE_DUMP|pdn:J_ESTOP_SCREW|pdn:J_MASTER_PWR_SCREW', 'infrequent', 'internal harness (brake resistor, e-stop, master switch)'),
    (r'pdn:P_BAT|pdn:J_BAT_MID', 'infrequent', 'receiver-to-core feed: packs swap at the receiver (coordinator 2026-12-06)'),
    (r'pdn:SW_ONBOARD', 'infrequent', 'bench switch; user power control is the external button (D91)'),
    (r'logic:J_LIPO_UPS_BACKUP', 'infrequent', 'internal harness (coordinator 2026-12-06)'),
    (r'logic:J_CAN_BUS', 'frequent', 'one bus per leg, undone to remove that leg'),
    (r'opi:J_MICROSD', 'infrequent', 'Orange Pi removed whole to service its microSD (owner)'),
]


# compact: D40 as amended by the owner (2026-12-06): leg plugs are infrequent (a leg may be unbolted first and unplugged
# with its slack). Fuses, user ports, debug and accessory plugs stay frequent.
if COMPACT:
    SERVICE[:0] = [(r':J_LIMB_XT30', 'infrequent', 'leg plug (D40 2026-12-06): undone to remove a leg'),
                   (r'logic:J_CAN_BUS', 'infrequent', 'leg plug (D40 2026-12-06): one bus per leg')]


def service(r):
    k = f"{r['board']}:{r['ref']}"
    for rx, c, why in SERVICE:
        if re.search(rx, k): return c, why
    return 'unsure', 'no rule'


def grade_items(W, c1_fitted=True):
    obstacles = [q for q in W if q['kind'] in OBST and (c1_fitted or q['kind'] != 'lidar')]
    items = [q for q in W if q['kind'] == 'part' and q.get('user')]
    rows = []
    for q in items:
        env, up = envelopes(q, W)
        hits, own = set(), set()
        for nm, e in env:
            for o in obstacles:
                if o is q: continue
                if o.get('board') == q.get('board') and o['kind'] in ('pcb',): continue
                if ov(e, o, 0.3):
                    (own if (o.get('board') == q.get('board') and o['kind'] == 'part') else hits).add(o['n'])
            if motor_gap(e['a'], e['b']) < 0.5: hits.add('roll motor')
        if up:
            inwin = DECK_WIN['x0'] - 0.05 <= q['a'][0] and q['b'][0] <= DECK_WIN['x1'] + 10
            panel = 'top cover' if inwin else 'deck'
            if not inwin: hits.add(panel)
        else:
            panel = 'belly pan'
        rows.append(dict(board=q['board'], ref=q['ref'], cls=classify(q), at=[round(v, 1) for v in (q['a'].tolist() + q['b'].tolist())],
                         face='top' if up else 'bottom', panel=panel, grade='B' if not hits else 'Open', blocked_by=sorted(hits),
                         own_board_neighbours=sorted(own)))
        hp = hand_pass(rows[-1]) if rows[-1]['grade'] == 'Open' else None
        if hp: rows[-1].update(grade='B (hand)', hand_pass=hp)
        rows[-1]['service'], rows[-1]['service_why'] = service(rows[-1])
    return rows


# ======================================================================= screw heads (owner: "don't block anything")
def head_checks(W):
    """Every head: clearance to the nearest foreign solid and to its own board's parts, and any access envelope it enters."""
    heads = [q for q in W if q['kind'] == 'hw' and q.get('hw', '').startswith('head')]
    solids = [q for q in W if q['kind'] in SOLID + ('frame', 'pan', 'deck', 'recv') and q['kind'] != 'hw' or
              (q['kind'] == 'hw' and q.get('hw') == 'standoff')]
    envs = []
    for q in [q for q in W if q['kind'] == 'part' and q.get('user')]:
        for nm, e in envelopes(q, W)[0]: envs.append((q['n'], nm, e))
    rows = []
    for h in heads:
        hz = h['n'].split(' ')[-1]
        best, bn, own_best, own_n = 1e9, None, 1e9, None
        for s in solids:
            if s.get('board') == h.get('board') and s['kind'] in ('pcb', 'plate'): continue
            if s['kind'] == 'hw' and s['n'].split(' ')[-1] == hz and s.get('board') == h.get('board'): continue
            if s['kind'] in ('plate', 'web') : continue          # heads bear on plates by design
            if s.get('board') == h.get('board') and s['kind'] == 'part' and s.get('ref') in ('ear', 'plate', 'fins'): continue
            d = gapd(h, s)
            if s.get('board') == h.get('board'):
                if d < own_best: own_best, own_n = d, s['n']
            elif d < best: best, bn = d, s['n']
        ent = sorted({f'{n}:{k}' for n, k, e in envs if ov(h, e, 0.05) and n.split(':')[0] != h['n'].split(':')[0] + '__'})
        rows.append(dict(head=h['n'], side=h.get('side'), at=[round(v, 1) for v in ((h['a'] + h['b']) / 2).tolist()],
                         nearest=bn, clear_mm=round(best, 2), own_nearest=own_n, own_clear_mm=round(own_best, 2), enters=ent))
    return rows


# ======================================================================= packing, top profile, counts
def packing(W):
    rows = []; vol = 0.0
    for nm in ('logic', 'pdn', 'breakout6', 'breakout6_front', 'pdn2', 'opi'):
        ps = [q for q in W if q.get('board') == nm and q['kind'] in ('pcb', 'part')]
        a = np.min([q['a'] for q in ps], 0); b = np.max([q['b'] for q in ps], 0)
        pcb = next(q for q in ps if q['kind'] == 'pcb'); area = float(np.prod((pcb['b'] - pcb['a'])[:2]))
        v = area * (b[2] - a[2]); vol += v
        rows.append((nm, round(area), round(b[2] - a[2], 1), round(v / 1e3, 1)))
    # interior between the frames, pan to deck, less the four roll-motor cans' inner parts
    L = FX + FRAME_X
    W_ = 2 * 97.9
    bay = L * W_ * (DECK_Z0 - PAN_IN) + DL * 2 * SWELL * (DECK_Z0 - PAN_IN)
    can = math.pi * (MOTOR_R + G) ** 2 / 2 * (FRAME_X - (Wd.MOTOR_X0 - G)) * 2 * 2 * 0.62
    area_top = sum(r[1] for r in rows if r[0] in ('logic', 'pdn2', 'opi'))
    area_bot = sum(r[1] for r in rows if r[0] in ('pdn', 'breakout6', 'breakout6_front'))
    plan_top = (FRONT_GUARD - WIN_X0) * 2 * 97.9 + DL * 0 + (FX - FRONT_GUARD) * 2 * 46.8
    plan_bot = (Wd.foot_x(1) + Wd.foot_x(-1)) * 2 * 97.9
    return rows, vol, bay - can, dict(top_board_mm2=area_top, top_plan_mm2=round(plan_top), top_fill=round(area_top / plan_top, 3),
                                      bottom_board_mm2=area_bot, bottom_plan_mm2=round(plan_bot), bottom_fill=round(area_bot / plan_bot, 3))


def top_profile(W):
    """Minimum enclosing top Z(X) ahead of the packs and the item that sets it (L2 build / C1 build)."""
    out = []
    for x0 in np.arange(-28.0, FX + 13.0, 10.0):
        x1 = x0 + 10.0
        inside = [q for q in W if q['kind'] in SOLID + ('lidar', 'seat', 'rail') and q['a'][0] < x1 and q['b'][0] > x0 and q['b'][2] > 0]
        def top(qs):
            q = max(qs, key=lambda q: q['b'][2]) if qs else None
            return (round(float(q['b'][2]), 2), q['n']) if q else (None, None)
        l2 = [q for q in inside if q['kind'] != 'lidar']
        z_l2, n_l2 = top(l2); z_c1, n_c1 = top(inside)
        out.append(dict(x=[float(x0), float(x1)], deck_top=DECK_Z1, highest_below_deck=z_l2, set_by=n_l2,
                        top_L2_build=max(DECK_Z1, z_l2 or 0), top_C1_build=max(DECK_Z1, z_c1 or 0), C1_item=n_c1 if (z_c1 or 0) > DECK_Z1 else None))
    return out


def counts(W):
    """Interior fabricated pieces, purchased pieces and fastening operations (board box, mounts, peripherals)."""
    m_boards = {k: v['n'] for k, v in MOUNTS.items()}
    so_m3 = sum(m_boards.values())
    so_m25 = 4
    screws = 2 * (so_m3 + so_m25)
    fab = dict(upper_plate=1, lower_plate=1, webs_side=2, webs_end=2, tongue_webs=4, top_shell=1)
    purchased = dict(standoff_M3x6=so_m3, standoff_M25x6=so_m25, screws=screws, rail_fasteners=2 * 2, grommets=1)
    ops = screws + 2 * 2     # rail modules: two rail fasteners each
    return dict(mounts_per_board=m_boards, fabricated=fab, fabricated_total=sum(fab.values()),
                purchased=purchased, purchased_total=sum(purchased.values()), fastening_ops=ops)


def bom():
    """Head style and length per location (consolidated)."""
    rows = []
    for k, v in MOUNTS.items():
        n = v['n']
        if k == 'pdn2':
            rows.append(dict(where='pdn2 ears (3 mm 6061) to standoff', n=n, screw='ISO 4762 M3 x 5', head='socket', thread_in_standoff_mm=2.0))
        else:
            rows.append(dict(where=f'{k} board to standoff (PCB 1.6)', n=n, screw='ISO 4762 M3 x 5', head='socket', thread_in_standoff_mm=3.4))
        rows.append(dict(where=f'{k} standoff to plate (1.6 sheet, from the duct side)', n=n, screw='ISO 4762 M3 x 4', head='socket',
                         thread_in_standoff_mm=2.4))
    rows += [dict(where='radio and GNSS carriers to the accessory rail (rail fastener, profile chosen in the form round)', n=4,
                  screw='one rail fastener type', head='per rail profile'),
             dict(where='Orange Pi (2.75 holes) to M2.5 x 6 standoff, both ends', n=8, screw='ISO 4762 M2.5 x 5 / M2.5 x 4', head='socket')]
    return rows


# ======================================================================= STL
def stl_boxes(W, path):
    tris = []
    for q in W:
        a, b = q['a'], q['b']
        v = np.array([[a[0], a[1], a[2]], [b[0], a[1], a[2]], [b[0], b[1], a[2]], [a[0], b[1], a[2]],
                      [a[0], a[1], b[2]], [b[0], a[1], b[2]], [b[0], b[1], b[2]], [a[0], b[1], b[2]]])
        for f in ((0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)):
            tris.append(v[list(f)])
    for sx in (1, -1):
        x0, x1 = Wd.motor_x(sx)
        for sy in (1, -1):
            t = np.linspace(0, 2 * np.pi, 25); ring = np.c_[sy * RY + MOTOR_R * np.cos(t), MOTOR_R * np.sin(t)]
            for i in range(24):
                p0 = [x0, *ring[i]]; p1 = [x0, *ring[i + 1]]; p2 = [x1, *ring[i + 1]]; p3 = [x1, *ring[i]]
                tris += [np.array([p0, p1, p2]), np.array([p0, p2, p3]), np.array([[x0, sy * RY, 0], p1, p0]), np.array([[x1, sy * RY, 0], p3, p2])]
    with open(path, 'wb') as f:
        f.write(b'Tinfox layout_2deck block-out r4'.ljust(80, b' ')); f.write(struct.pack('<I', len(tris)))
        for t in tris:
            f.write(struct.pack('<3f', 0, 0, 0)); f.write(np.asarray(t, '<f4').tobytes()); f.write(b'\0\0')


def growth_report():
    return dict(DL=round(DL, 2), DL_bottom=round(DL_BOTTOM, 2), DL_top=round(DL_TOP, 2), DL_leg_top_boards=round(DL_LEG, 2), swell_per_side=round(SWELL, 2),
                inserted_at_X=Wd.X_INS, front_frame_inner_X=round(FX, 2), FOOT_X0=FOOT_X0, front_foot=round(Wd.foot_x(1), 2),
                roll_can_assumed=dict(r=MOTOR_R, x0=Wd.MOTOR_X0, x1=Wd.MOTOR_X1), gaps=dict(rear_brk_core=G_RC, core_front_brk=G_CF, plain=GAP_BB),
                chain_bottom=dict(rear_breakout=[R_X0, R_X0 + BRK_L], core=[CORE_X0, CORE_X1], front_breakout=[F_X0, F_X1]),
                chain_top=dict(window_x0=WIN_X0, pdn2=[round(P2_X1 - 76, 2), round(P2_X1, 2)], ears_to=round(P2_X1 + EAR, 2),
                               logic=[round(LOGIC_X0, 2), round(LOGIC_X0 + 112, 2)], front_guard=round(FRONT_GUARD, 2)),
                heights=dict(top_face=Z_TOP_FACE, pdn2_face=Z_P2_FACE, upper_plate=[Z_UP_PLATE0, Z_UP_PLATE1],
                             lower_plate=[Z_LO_PLATE0, Z_LO_PLATE1], core_face=Z_CORE_FACE, duct=round(Z_UP_PLATE0 - Z_LO_PLATE1, 2)))


def main():
    W = build() + sinks()
    chk = static_checks(W)
    acc_c1 = grade_items(W, True); acc_l2 = grade_items(W, False)
    heads = head_checks(W)
    rows, vol, bay_net, fill = packing(W)
    prof = top_profile(W)
    stl_boxes([q for q in W if q['kind'] not in ('env',)], HERE / f'blockout{SUFFIX}.stl')
    gr = growth_report()
    out = dict(round=4, growth=gr, heights=dict(top_face=Z_TOP_FACE, core_face=Z_CORE_FACE, breakout_face=Z_BRK_FACE, pdn2_face=Z_P2_FACE,
                                                upper_plate=[Z_UP_PLATE0, Z_UP_PLATE1], lower_plate=[Z_LO_PLATE0, Z_LO_PLATE1],
                                                raise_front=RAISE, deck_rise=DECK_RISE, top_ceiling=TZ0, pan_in=PAN_IN_V, trough_y=TROUGH_Y if BELLY else None,
                                                brk_standoff=BRK_STANDOFF),
               placements={k: dict(v, O=[round(float(o), 3) for o in v['O']]) for k, v in PLACE.items()}, opi=OPI, fans=FANS, fan_z=FAN_Z,
               deck_window=DECK_WIN, c1=C1, radio=RADIO, gnss=GNSS, camera=CAMERA, rail=dict(RAIL, x0=-28.0, x1=rail_x1()), ports=PORTS,
               service_rules=[dict(match=m, cls=c, why=w) for m, c, w in SERVICE],
               mounts={k: {kk: vv for kk, vv in v.items() if kk != 'pos'} for k, v in MOUNTS.items()},
               checks=chk, access=acc_c1, access_l2_build=acc_l2, heads=heads, top_profile=prof, counts=counts(W), bom=bom(),
               packing=dict(rows=rows, board_vol_cm3=round(vol / 1e3, 1), interior_net_cm3=round(bay_net / 1e3, 1),
                            density=round(vol / bay_net, 3), plan=fill),
               boxes=[dict(n=q['n'], kind=q['kind'], a=q['a'].round(2).tolist(), b=q['b'].round(2).tolist(),
                           board=q.get('board'), user=q.get('user', False)) for q in W])
    (HERE / f'layout{SUFFIX}.json').write_text(json.dumps(out, indent=1, default=float))
    print('growth', json.dumps(gr, indent=None))
    print('checks', len(chk)); [print('  ', c) for c in chk[:80]]
    from collections import Counter
    for nm, acc in (('C1 build', acc_c1), ('L2 build', acc_l2)):
        print('access', nm, Counter((r['service'], r['grade']) for r in acc))
        for r in acc:
            if r['grade'] != 'B': print('  ', r['service'], r['board'], r['ref'], r['cls'], r['panel'], r['blocked_by'][:5])
    print('mounts'); [print('  ', k, v['n'], 'of', v['available'], 'f1', v.get('f1_Hz'), v['why']) for k, v in MOUNTS.items()]
    bad = [h for h in heads if h['clear_mm'] < 1.0 or h['enters']]
    print('heads', len(heads), 'flagged', len(bad)); [print('  ', h) for h in bad[:60]]
    print('packing', rows, round(vol / 1e3, 1), round(bay_net / 1e3, 1), fill)
    print('profile', [(p['x'][0], p['top_L2_build'], p['set_by'], p['top_C1_build']) for p in prof])
    print('counts', counts(W))


if __name__ == '__main__':
    main()
