"""Tinfox two-face layout below the deck: placements, structure, checks, access grading, packing, block-out STL.

Every placement is derived from a stated constraint (comments marked WHY). Run with the study wrapper:
    bash scratch/sensor_bay/study_python.sh scratch/layout_2deck/layout.py
Writes layout.json, blockout.stl (block-out solids) and prints the tables used in the report.
"""
import json, math, re, struct, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from world import (B, FREE, RY, MOTOR_R, MOTOR_X0, MOTOR_X1, FRAME_X, FOOT_X0, DECK_Z0, DECK_Z1, PAN_IN, PCB_T, box, motor_gap)
from maps import box as part_box, is_user

# ======================================================================= fixed envelope (INTERFACES.md, v7, export)
SIDE_IN = 97.9                    # v7 side skin inner face |Y|
PAN_OUT = -62.2                   # v7 belly flat (set by the -45 deg roll stop)
G = 3.0                           # air to static parts (motors, frames, feet, skin)
STRIP = 35.8                      # |Y| between the roll motor cans at the axis height (78 - 39.2 - 3)
RECV = dict(x0=-127.8, x1=-62.8, y=77.7, z0=47.2, z1=51.9)   # TwinPackReceiver: blocks the deck above it
PACK_FRONT = -28.0

# ======================================================================= heights (derived, not chosen)
# Top face: parts face up; tallest logic part is the 19 mm fuse/XIAO class -> face <= 49.25 - 1.5 - 19 = 28.75.
Z_TOP_FACE = 28.0
# Bottom face: both boards share one face level so the lower plate is flat with equal standoffs. The rear breakout
# reaches 3.1 mm over the floor foot (top Z -37), so its face sits 0.05 above it: -36.95. Its tallest part (C_BRK_BULK
# 20.5) then ends at -57.45 (2.35 above the pan); the core's (C_PROT_BULK 20.5) likewise.
Z_BRK_FACE = -36.95
Z_CORE_FACE = Z_BRK_FACE
BACK_GAP = 6.0     # board back to plate: a ventilated back channel (gaps double as duct channels), not a dead layer
PLATE_T = 1.5      # 5052 sheet, same gauge class as today's hat
Z_UP_PLATE1 = Z_TOP_FACE - PCB_T - BACK_GAP                 # 20.4  upper plate top
Z_UP_PLATE0 = Z_UP_PLATE1 - PLATE_T                         # 18.9
Z_LO_PLATE0 = Z_CORE_FACE + PCB_T + BACK_GAP                # -25.6 lower plate bottom
Z_LO_PLATE1 = Z_LO_PLATE0 + PLATE_T                         # -24.1
WEB_POS_Y, WEB_NEG_Y = 95.0, -70.0   # box side webs: +Y inlet face at the skin; -Y face leaves the fan plenum

# ----------------------------------------------------------------------- peripheral bay: fixed fence + hinged hat
# pdn2 and the front breakout ride on the bay's top plate (the hat) and hang under it, component side down. The hat
# hinges on its top rear edge (X -28, the pack front line) and opens 90 deg up and back against the pack fronts: its
# boards then face forward at the operator, their end plugs stroke +-Y into free air above the body, and the whole deck
# opening (top face) is clear below it. The fence (fixed side, front and rear walls on the deck) stays on the body and
# carries the vents and the neck grommet. Bay height is set by the tallest hung stack, pdn2:
HAT_T = 1.5            # hat plate, 5052 sheet
PDN2_PLATE_H = 19.0    # pdn2 finned back plate (16 fins + 3 base), fins up against the hat (the hat shrouds them)
PDN2_TALL = 20.5       # pdn2 tallest part (C_RAW, 12.5 dia radial caps)
BAY_CLR = 1.5          # lowest hung part to the deck top
BAY_H = BAY_CLR + PDN2_TALL + PCB_T + PDN2_PLATE_H + HAT_T   # 44.1 above the deck top
HAT_TOP = DECK_Z1 + BAY_H                                     # 96.525
HINGE = (-28.0, HAT_TOP)                                      # hinge axis (X, Z), along Y
Z_PDN2_FACE = HAT_TOP - HAT_T - PDN2_PLATE_H - PCB_T          # 74.425, component face (down)
BRK_STANDOFF = 3.0
Z_BRKF_FACE = HAT_TOP - HAT_T - BRK_STANDOFF - PCB_T          # 90.425
STROKE_PLUG = 8.0      # withdrawal stroke inside each plug aisle; aisle - stroke = mated plug + cable bend (lid closed)

# ======================================================================= placements
# M maps board-local (x, y) to world (X, Y); O is the world position of the local origin.
# Face-up boards need det(M) = +1, face-down boards det(M) = -1 (a board turned over is a mirror in plan).
PLACE = {
    # WHY logic: most frequent service (XIAO swaps, USB, CAN, F_ORIN) -> top face, front of the packs (X > -28) so
    # the peripheral-bay lid exposes it with the packs on. USB-C edge (local -x) faces +X so the two camera ports and
    # the computer port point at the head and project into the front end strip, which is otherwise dead space between
    # the front roll motors. That forces local y -> -Y (rotation), so the XT60 edge faces -Y; O_y is the smallest value
    # that keeps the 32 mm XT60 plug aisle inside the side skin: 97.9 - 32 - 112 = -46.1 -> O_y = 47.5 (1.4 slack).
    # X: the umbilical XT60 sits at the board's front corner; its +X finger pad (10 mm) must clear the front roll motor
    # (inner face 97.9 - 3): edge at 94.9 - 10 + 0.3 -> O_x = 85.2. Rear edge then at -24.8, ahead of the packs (-28).
    'logic': dict(face='up', z=Z_TOP_FACE, M=[[-1, 0], [0, -1]], O=(85.2, 47.5)),
    # WHY core: battery cables (8 AWG class, R36 bends) arrive from the receiver above; on the bottom face they drop
    # outside the board edge and hook under to the posts, which needs height the top band (21 mm) does not have.
    # Hot side (25 mm half-brick sink) faces up into the box duct. 116 along X: 130 wide in Y cannot pass between the
    # motors, so the core sits in the central block, front edge at the front motor guard (97.9 - 3 = 94.9). Switches
    # and screw terminals (local y = 0 edge) face +X and use the front end strip as their finger aisle. P_BAT (local
    # x = 9) on the +Y side, J_LINK and the P_OUT posts on the -Y side.
    'pdn': dict(face='down', z=Z_CORE_FACE, M=[[0, -1], [-1, 0]], O=(94.9, 65.0)),
    # WHY rear breakout: D77 beside its own legs. 91 along X with its posts end in the rear end strip (67 wide < 71.6),
    # XT30 rows mate +-Y in the rear (no leg intrusion behind X 18). The core's rear border carries the tall brake
    # bulk capacitors, so nothing can tuck under it: the breakout ends 3 mm short of the core (X -24.1) and therefore
    # starts at X -115.1, 3.1 mm over the floor foot. Over the foot it has only its two rear mounting holes (left
    # unused; the PCB end bears on the foot through a 0.5 mm insulating pad, a positive locating face).
    # Round 2: 3 mm further back, until its P_IN posts are 0.5 mm from the floor foot (posts at local x 6.6).
    # Round 3 (XT30_6 for D40): turned 180 deg about Z. Its XT30 row (local x 20.5..91) now starts at the rear end and its
    # posts (local x 6.6..18.6) face the core. The XT30 nearest the core then ends 17 mm from the core's west edge, so no
    # plug withdraws past the brake-bulk capacitors or H_MOUNT_1; the posts' vertical key columns need no side aisle.
    # The rear end now carries the outer XT30 pair, their ATO fuses and holders, flush with the board end, so nothing may
    # overhang the floor foot any more. X chain: core front edge 94.9 (front motor guard) - 116 core - 0.5 board gap
    # - 91 breakout = -112.6 for the board end, 0.6 mm past the foot face at -112. The board moves forward into the old
    # 6 mm gap (O_x -21.6, 0.5 mm from the core). The outer pair's hand column (plug footprint + 5 mm, 40 mm below the
    # plug) then reaches X -117.6 at |Y| >= 15.3, Z <= -42.2, inside the foot (|Y| <= 24, Z -46..-37): the foot's inner
    # face moves from 112 to 118.1 (FOOT_X0, a body change). Its outer end and ground line are unchanged, so the support
    # polygon is the same; the foot no longer has to carry the breakout's end.
    # Round 3b: board-to-board gap from a worst-case stack along X (Edge.Cuts 130 x 116 and 91 x 67, NPTH 3.2 holes, M3
    # screws in PEM-type standoffs clinched into the laser-cut 5052 lower plate): outline routing 0.2 + 0.2, float on
    # the screws (3.25 hole max - 2.874 M3 6g minor-tolerance major dia) / 2 = 0.188 + 0.188, plate hole position
    # 0.1 + 0.1 -> 0.976 worst case (RSS 0.41). Gap = 0.976 + 0.2 = 1.18: O_x -21.6 - 0.68; FOOT_X0 moves 0.68 with it.
    'breakout6': dict(face='down', z=Z_BRK_FACE, M=[[-1, 0], [0, 1]], O=(-22.28, -33.5)),
    # WHY pdn2 on the hat: below the deck it has no place (see report: the core sink column blocks a 76 mm strip along
    # X, and along Y its 25 + 146 + 32 = 203 mm plug run exceeds the 195.8 mm between the side skins). Long axis along
    # Y so its plate fins lie along the transverse flow; that is also the only direction the hat is wide enough for
    # the closed-lid plug run (17 + 146 + 24 = 187 within the fence, |Y| <= 96 for X < 60). Rear edge at the hinge
    # line so the front of the hat stays free for the breakout. XT60/XT30 end at -Y, J_LINK at +Y.
    'pdn2': dict(face='down', z=Z_PDN2_FACE, M=[[0, -1], [-1, 0]], O=(49.0, 74.5), hat=True),
    # WHY front breakout on the hat, in front of pdn2: D77 beside its own legs; long axis along X so its XT30 rows
    # mate +-Y inside the narrowing front of the fence (|Y| <= 33.5 + 1 + 17 = 51.5); posts end toward pdn2.
    # X: its front-lower corner (dx 171, dz -26.6 from the hinge axis) swings 2.06 mm forward before rising, so its front
    # end sits 2.06 + 0.3 short of the fixed front wall (143.45): 141.1, i.e. O_x 50.1, 1.1 mm from pdn2. When the hat is
    # open the wall is below it, so the front XT30 finger pads are in free air.
    'breakout6_front': dict(src='breakout6', face='down', z=Z_BRKF_FACE, M=[[1, 0], [0, -1]], O=(50.1, 33.5), hat=True),
}
UNPLACED = {}
HAT_BOARDS = {k for k, v in PLACE.items() if v.get('hat')}

# Orange Pi Zero 3W, mounted inverted: bottom side (two CSI connectors, 40-pin header soldered on that side) faces up
# to the hand; SoC side with heatsink and fan faces down through a window into the box duct (hot side to the duct).
# WHY here: packs-on access (X > -28), beside the logic's +Y edge (vertical GH plugs, no aisle), its USB-C port edge
# toward the +Y skin with right-angle plugs (8 mm aisle), and a 10 mm finger gap to the logic's vertical GH plugs:
# 47.5 + 10 + 32 + 8 = 97.5 < 97.9 (0.4 mm: the tightest dimension in the layout).
# Round 2: moved forward until the hand column over its +Y USB-C plugs meets the bay fence, which narrows ahead of X 68
# for the front-left leg sweep: USB3 plug at x0 + 44..53, hand column 5 mm beyond -> x0 + 58 <= 68 -> x0 = 10. Further
# forward the plugs would sit under the fence. (The front strip between the motors holds the logic's USB-C aisles.)
OPI = dict(x0=10.0, x1=75.0, y0=57.5, y1=89.5, pcb=(Z_TOP_FACE - 1.6, Z_TOP_FACE - 0.4), cooler=15.0)

FANS = [(-94.5, -34.5), (-34.5, 25.5)]   # two NF-A6x25 in the -Y exhaust plenum, X ranges; Y -97.9..-72.9, Z -30..30
FAN_Y, FAN_Z = (-97.9, -72.9), (-30.0, 30.0)
# Brake resistor (75 x 32 x 18 class, unverified): flat on the upper-plate rear tongue against the rear frame, in the top
# band under the receiver, where no user item can be (the receiver blocks the hand). 75 along Y fits |Y| < 39 at Z 22-40.
BRAKE_R = dict(x0=-FRAME_X + 0.5, x1=-FRAME_X + 32.5, y0=-37.5, y1=37.5, z0=Z_UP_PLATE1, z1=Z_UP_PLATE1 + 18.0)
DECK_WIN = dict(x0=-26.0, x1=128.0, y0=-92.0, y1=92.0)    # deck opening under the peripheral-bay lid


def fence_outline(step=6.0):
    """Fence inner half-width per X step: the leg-free |Y| (union sweep, guard 5.25 in the map) over the bay height,
    less a 2 mm wall, capped at the side-skin line (wall outer 97.9). Front wall on the front frame's outer face line."""
    X, Z, w = FREE['X'], FREE['Z'], FREE['w78']
    iz = (Z >= DECK_Z1 - 2) & (Z <= HAT_TOP + 2)
    out = []
    for x0 in np.arange(-28.0, FRAME_X + 13, step):
        x1 = min(x0 + step, FRAME_X + 13)
        ix = (X >= x0 - 3) & (X <= x1 + 3)
        wf = float(w[np.ix_(ix, iz)].min()) if ix.any() else out[-1][2] + 2.0
        out.append((float(x0), float(x1), min(wf - 2.0, SIDE_IN - 2.0)))
    return out


FENCE = fence_outline()
C1 = dict(x=114.65, y=-44.2)   # C1 on the hat top (lidar.py, seat h = BAY_H, kept on the hat plate)
SUBGHZ = dict(x0=72.0, x1=122.0, z0=60.0, z1=90.0, t=10.0)   # 50 x 30 x 10 module on edge on the +Y fence wall, ahead of
# the Orange Pi's USB-C hand columns (X <= 68) and beside the hat's front breakout (closed XT30 plugs |Y| <= 51.5)


def world_parts(name, pl):
    """World boxes of a placed board: PCB, parts, user items (with mating direction in world)."""
    b = B[pl.get('src', name)]; W, H = b['size']; M = np.array(pl['M'], float); O = np.array(pl['O'], float)
    up = pl['face'] == 'up'; z = pl['z']
    def xy(x, y): return O + M @ np.array([x, y])
    c = np.array([xy(0, 0), xy(W, H)]); pcb = box(f'{name}:PCB', (c[:, 0].min(), c[:, 1].min(), z - PCB_T if up else z),
                                                      (c[:, 0].max(), c[:, 1].max(), z if up else z + PCB_T), 'pcb', board=name,
                                                      hat=bool(pl.get('hat')))
    out = [pcb]
    if name == 'pdn2':     # finned back plate 142 x 75 x 19 on the board back, centred
        cc = np.array([xy(2, 0.5), xy(144, 75.5)])
        out.append(box('pdn2:plate', (cc[:, 0].min(), cc[:, 1].min(), z + PCB_T), (cc[:, 0].max(), cc[:, 1].max(), z + PCB_T + PDN2_PLATE_H),
                       'part', board=name, ref='plate', h=PDN2_PLATE_H, user=False, hat=True))
    for p in b['parts']:
        x0, y0, x1, y1 = part_box(p); h = p['h']
        if p['ref'].startswith('H_') or p['ref'].startswith('TP_'):      # mounting-hole screw heads, flat test pads
            cx, cy = p['c']; x0, y0, x1, y1, h = cx - 3, cy - 3, cx + 3, cy + 3, (3.0 if p['ref'].startswith('H_') else 0.2)
            if name == 'breakout6' and abs(xy(cx, cy)[0]) > FOOT_X0 - 3: continue   # holes over the floor foot stay unused
        cc = np.array([xy(x0, y0), xy(x1, y1)])
        zz = (z, z + h) if up else (z - h, z)
        q = box(f"{name}:{p['ref']}", (cc[:, 0].min(), cc[:, 1].min(), zz[0]), (cc[:, 0].max(), cc[:, 1].max(), zz[1]),
                'part', board=name, ref=p['ref'], fp=p['fp'], h=h, user=is_user(p), hat=bool(pl.get('hat')))
        mh = p.get('mate_hint')
        if mh: q['mate'] = (M @ np.array(mh, float)).round(3).tolist()
        out.append(q)
    return out


def edge_mate(q, pcb):
    """In-plane mating direction for edge connectors without a hint: toward the nearest board edge (USB-C, Mini-Fit,
    KF screw terminals, slide switches); None for vertical parts (posts, fuses, GH BM top entry, headers, XIAO)."""
    fp = q['fp']
    if 'mate' in q: return np.array(q['mate'][:2] + [0.0])
    if not re.search(r'USB_C|MiniFit|Molex|KF128|KF950|SK12D07|SW_SPDT|SLIDE|J_LINK', fp + q['ref']): return None
    a, b = q['a'], q['b']; d = {(-1, 0): a[0] - pcb['a'][0], (1, 0): pcb['b'][0] - b[0], (0, -1): a[1] - pcb['a'][1],
                                (0, 1): pcb['b'][1] - b[1]}
    k = min(d, key=d.get); return np.array([k[0], k[1], 0.0])


# FOOT_X0 (floor-foot inner face, both ends) comes from world.py: 118.1, as parts/*end_frame.json ef_foot_x0 and body_form v8


def build():
    W = []
    for sx in (1, -1):
        W.append(box(f'EndFrame{sx:+d}', (sx * FRAME_X, -97, -46), (sx * (FRAME_X + 13), 97, DECK_Z0), 'frame'))
        W.append(box(f'FloorFoot{sx:+d}', (sx * FOOT_X0, -24, -46), (sx * FRAME_X, 24, -37), 'frame'))
    W.append(box('TwinPackReceiver', (RECV['x0'], -RECV['y'], RECV['z0']), (RECV['x1'], RECV['y'], RECV['z1']), 'recv'))
    for sy in (1, -1):
        W.append(box(f'Pack{sy:+d}', (-162.6, sy * 11, 51.9), (-28.0, sy * 97.4, 140.8), 'pack'))
    # deck: solid except the window (four strips around it)
    dz = (DECK_Z0, DECK_Z1); dw = DECK_WIN
    W += [box('Deck_rear', (-FRAME_X, -97, dz[0]), (dw['x0'], 97, dz[1]), 'deck'),
          box('Deck_front', (dw['x1'], -97, dz[0]), (FRAME_X, 97, dz[1]), 'deck'),
          box('Deck_side+', (dw['x0'], dw['y1'], dz[0]), (dw['x1'], 97, dz[1]), 'deck'),
          box('Deck_side-', (dw['x0'], -97, dz[0]), (dw['x1'], dw['y0'], dz[1]), 'deck'),
          box('BellyPan', (-FRAME_X, -SIDE_IN, PAN_OUT), (FRAME_X, SIDE_IN, PAN_IN), 'pan')]
    # board box: upper and lower plates (central |X| < 94.9 full width between the webs, end tongues |Y| < 35)
    for nm, z0, z1 in (('UpperPlate', Z_UP_PLATE0, Z_UP_PLATE1), ('LowerPlate', Z_LO_PLATE0, Z_LO_PLATE1)):
        W.append(box(nm, (-94.9, WEB_NEG_Y, z0), (94.9, WEB_POS_Y, z1), 'plate'))
        for sx in (1, -1):
            W.append(box(f'{nm}_tongue{sx:+d}', (sx * 94.9, -35, z0), (sx * FRAME_X, 35, z1), 'plate'))
    for nm, y in (('Web+Y_perf', WEB_POS_Y), ('Web-Y_perf', WEB_NEG_Y)):
        W.append(box(nm, (-94.9, y - 1.5 if y > 0 else y, Z_LO_PLATE0), (94.9, y if y > 0 else y + 1.5, Z_UP_PLATE1), 'web'))
    for sx in (1, -1):
        for nm, ya, yb in (('+', 35, WEB_POS_Y), ('-', WEB_NEG_Y, -35)):
            W.append(box(f'EndWeb{sx:+d}{nm}', (sx * 94.9 - (1.5 if sx > 0 else 0), ya, Z_LO_PLATE0),
                         (sx * 94.9 + (0 if sx > 0 else 1.5), yb, Z_UP_PLATE1), 'web'))
        for sy in (1, -1):
            W.append(box(f'TongueWeb{sx:+d}{sy:+d}', (sx * 94.9, sy * 35 - (1.5 if sy > 0 else 0), Z_LO_PLATE0),
                         (sx * FRAME_X, sy * 35 + (0 if sy > 0 else 1.5), Z_UP_PLATE1), 'web'))
    for i, (x0, x1) in enumerate(FANS):
        W.append(box(f'Fan{i + 1}_NF-A6x25', (x0, FAN_Y[0], FAN_Z[0]), (x1, FAN_Y[1], FAN_Z[1]), 'fan'))
    r = BRAKE_R; W.append(box('BrakeResistor_75x32x18', (r['x0'], r['y0'], r['z0']), (r['x1'], r['y1'], r['z1']), 'resistor'))
    # peripheral-bay fence (fixed, on the deck) and the hat plate (hinged, carries pdn2 and the front breakout)
    for i, (x0, x1, yi) in enumerate(FENCE):
        for sy in (1, -1):
            W.append(box(f'Fence{sy:+d}_{i}', (x0, min(sy * yi, sy * (yi + 2)), DECK_Z1), (x1, max(sy * yi, sy * (yi + 2)), HAT_TOP - HAT_T), 'fence'))
        W.append(box(f'Hat_{i}', (x0, -(yi + 2), HAT_TOP - HAT_T), (x1, yi + 2, HAT_TOP), 'hat', hat=True))
    # Front wall fixed, full height, with the neck grommet below the hung parts. Opening about the top rear edge moves every
    # part below the axis forward first (by sqrt(dx^2 + dz^2) - dx), so the front breakout ends that much short of it.
    xf = FENCE[-1]
    W.append(box('Fence_front', (FRAME_X + 11, -xf[2], DECK_Z1), (FRAME_X + 13, xf[2], HAT_TOP - HAT_T), 'fence'))
    yi = min(v for x0, x1, v in FENCE if x1 > SUBGHZ['x0'] and x0 < SUBGHZ['x1'])
    W.append(box('C1_lidar', (C1['x'] - 27.8, C1['y'] - 27.8, HAT_TOP), (C1['x'] + 27.8, C1['y'] + 27.8, HAT_TOP + 41.3), 'module', hat=True))
    W.append(box('SubGHz_module', (SUBGHZ['x0'], yi - SUBGHZ['t'], SUBGHZ['z0']), (SUBGHZ['x1'], yi, SUBGHZ['z1']), 'module'))
    # boards
    for nm, pl in PLACE.items(): W += world_parts(nm, pl)
    o = OPI
    W.append(box('opi:PCB', (o['x0'], o['y0'], o['pcb'][0]), (o['x1'], o['y1'], o['pcb'][1]), 'pcb', board='opi'))
    W.append(box('opi:cooler', (o['x0'] + 8, o['y0'] + 2, o['pcb'][0] - o['cooler']), (o['x1'] - 8, o['y1'] - 2, o['pcb'][0]),
                 'part', board='opi', ref='cooler', h=o['cooler'], user=False))
    zt = o['pcb'][1]
    for ref, xa, xb, ya, yb, h, mate in (
            ('J_CSI0', o['x0'] + 4, o['x0'] + 26, o['y0'] + 6, o['y0'] + 11, 2.5, None),
            ('J_CSI1', o['x1'] - 26, o['x1'] - 4, o['y0'] + 6, o['y0'] + 11, 2.5, None),
            ('J_GPIO40', o['x0'] + 7, o['x1'] - 7, o['y0'] + 0.5, o['y0'] + 5.6, 8.5, None),
            ('J_USBC_PWR', o['x0'] + 30, o['x0'] + 39, o['y1'] - 7, o['y1'], 3.3, [0, 1, 0]),
            ('J_USBC_USB3', o['x0'] + 44, o['x0'] + 53, o['y1'] - 7, o['y1'], 3.3, [0, 1, 0])):
        q = box(f'opi:{ref}', (xa, ya, zt), (xb, yb, zt + h), 'part', board='opi', ref=ref, fp='OPI', h=h, user=True)
        if mate: q['mate'] = mate
        W.append(q)
    return W


# ======================================================================= checks
def leg_ok(q, guard_extra=0.0):
    """Margin to the union leg sweep (guard 5.25 already in the map) over the box's X, Z span."""
    X, Z, w = FREE['X'], FREE['Z'], FREE['w78']
    ix = (X >= q['a'][0] - 3) & (X <= q['b'][0] + 3); iz = (Z >= q['a'][2] - 2) & (Z <= q['b'][2] + 2)
    if not ix.any() or not iz.any(): return 99.0
    return float(w[np.ix_(ix, iz)].min() - max(abs(q['a'][1]), abs(q['b'][1])))


def ov(p, q, tol=0.05):
    return bool(np.all(p['a'] < q['b'] - tol) and np.all(q['a'] < p['b'] - tol))


def static_checks(W):
    res = []
    movable = [q for q in W if q['kind'] in ('pcb', 'part', 'fan', 'resistor', 'plate', 'web', 'module')]
    statics = [q for q in W if q['kind'] in ('frame', 'deck', 'pan', 'recv', 'fence')]
    for q in movable:
        g = motor_gap(q['a'], q['b'])
        if g < G - 1e-6 and q['kind'] not in ('plate', 'web'): res.append(('motor', q['n'], round(g, 2)))
        if q['kind'] in ('plate', 'web') and g < 1.0: res.append(('motor', q['n'], round(g, 2)))
        if max(abs(q['a'][1]), abs(q['b'][1])) > SIDE_IN + 1e-6: res.append(('skin', q['n'], round(max(abs(q['a'][1]), abs(q['b'][1])) - SIDE_IN, 2)))
        for s in statics:
            if ov(q, s) and not (q['kind'] in ('plate', 'web', 'resistor') and s['kind'] == 'frame'):
                res.append(('static', q['n'], s['n']))
        if q['b'][0] > 18 and q['kind'] in ('pcb', 'part', 'fan', 'module'):
            m = leg_ok(q)
            if m < 0: res.append(('leg', q['n'], round(m, 2)))
    # hat swing: every hat-mounted box, rotated about the hinge axis 0..90 deg in 2 deg steps, against fixed objects
    fixed = [q for q in W if q['kind'] in ('fence', 'deck', 'module', 'frame') and not q.get('hat')] + \
            [q for q in W if q['kind'] == 'pack']
    hx, hz = HINGE
    for q in [q for q in W if q.get('hat') and q['kind'] in ('pcb', 'part', 'hat', 'module')]:
        cx = np.array([q['a'][0], q['b'][0]]); cz = np.array([q['a'][2], q['b'][2]])
        P = np.array([(x - hx, z - hz) for x in cx for z in cz])
        for th in np.radians(np.arange(2, 91, 2)):
            X = hx + P[:, 0] * np.cos(th) - P[:, 1] * np.sin(th); Z = hz + P[:, 0] * np.sin(th) + P[:, 1] * np.cos(th)
            r = box('swing', (X.min(), q['a'][1], Z.min()), (X.max(), q['b'][1], Z.max()), 'env')
            hit = next((f['n'] for f in fixed if ov(r, f, 0.3)), None)
            if hit: res.append(('hat swing', q['n'], hit, round(math.degrees(th)))); break
    # boards against each other and against the structure
    solids = [q for q in W if q['kind'] in ('pcb', 'part', 'fan', 'resistor', 'plate', 'web', 'module', 'hat')]
    # lid-closed plug run: each hat edge plug's mated plug and cable bend (aisle - stroke) stays inside the fence
    for q in W:
        if q.get('hat') and q['kind'] == 'part' and q.get('user'):
            pcb = next(p for p in W if p['kind'] == 'pcb' and p.get('board') == q['board'])
            md = edge_mate(q, pcb)
            if md is None: continue
            k = int(np.argmax(np.abs(md[:2]))); L = aisle_len(q) - STROKE_PLUG
            end = q['b'][k] + L if md[k] > 0 else q['a'][k] - L
            if k == 1:
                yi = min(v for x0, x1, v in FENCE if x1 > q['a'][0] and x0 < q['b'][0])
                if abs(end) > yi: res.append(('closed plug past fence', q['n'], round(abs(end) - yi, 2)))
            elif end > FRAME_X + 11 or end < HINGE[0]: res.append(('closed plug past fence', q['n'], round(end, 1)))
    for i, p in enumerate(solids):
        for q in solids[i + 1:]:
            if p.get('board') and p.get('board') == q.get('board'): continue
            if p['kind'] in ('plate', 'web') and q['kind'] in ('plate', 'web'): continue
            if 'hat' in (p['kind'], q['kind']) and p.get('hat') and q.get('hat'): continue   # boards bolted under the hat
            if ov(p, q):
                if {p['kind'], q['kind']} == {'part', 'plate'} and 'cooler' in (p['n'] + q['n']): continue   # cooler window
                if ('sink' in p['n'] or 'sink' in q['n']) and 'Plate' in (p['n'] + q['n']): continue
                res.append(('clash', p['n'], q['n']))
    return res


def sinks():
    """Hot-side hardware: logic land sink (L69 38.5 x 41.5 x 12.5 + 3 pad/standoff) at board land x 11.5..53,
    y 7.5..46; core half-brick 61 x 58 x 25 under Q_ID/Q_HS centred near local (55.5, 56)."""
    out = []
    for nm, (x0, y0, x1, y1), depth in (('logic', (11.5, 7.5, 53.0, 46.0), 15.5), ('pdn', (25.0, 27.0, 86.0, 85.0), 25.0)):
        pl = PLACE[nm]; M = np.array(pl['M'], float); O = np.array(pl['O'], float)
        c = np.array([O + M @ np.array([x0, y0]), O + M @ np.array([x1, y1])])
        z = pl['z']; up = pl['face'] == 'up'
        zz = (z - PCB_T - depth, z - PCB_T) if up else (z + PCB_T, z + PCB_T + depth)
        out.append(box(f'{nm}:sink', (c[:, 0].min(), c[:, 1].min(), zz[0]), (c[:, 0].max(), c[:, 1].max(), zz[1]), 'part',
                       board=nm, ref='sink', h=depth, user=False))
    return out


# ======================================================================= access (D40)
# Envelopes (own, in the access68 spirit): vertical pull items need a withdrawal stroke above the part plus finger
# pads on two opposite sides and a hand column to the cover; edge-mating plugs need the mated plug plus stroke along
# the mating direction and the cable bend; tools: 4 mm hex key for M5 posts, 3 mm blade driver for screw terminals.
STROKE = {'fuse': 22.0, 'post': 25.0, 'gh': 12.0, 'header': 14.0, 'xiao': 14.0, 'csi': 8.0, 'other': 14.0}
AISLE = {'XT60': 32.0, 'XT30': 25.0, 'USB_C': 25.0, 'OPI_USBC': 8.0, 'LINK': 25.0, 'KF': 12.0, 'SW': 12.0}
PAD = 10.0     # finger pad width either side
# Mated plug body beyond the receptacle face: the hand holds this, so the hand column rises over the receptacle and the
# body only; the finger pads run beside the plug over the whole aisle (body, cable bend and withdrawal stroke), not
# beside the receptacle, which is soldered to the board among its own neighbours.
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


def envelopes(q, W, boards):
    """Return list of (name, box) the hand needs for item q."""
    pcb = next(p for p in W if p['kind'] == 'pcb' and p.get('board') == q.get('board'))
    up = q.get('board') == 'opi' or PLACE[q['board']]['face'] == 'up'
    sgn = 1 if up else -1
    top = q['b'][2] if up else q['a'][2]
    md = edge_mate(q, pcb)
    env = []
    if md is not None and abs(md[2]) < 0.5:
        L = aisle_len(q); a, b = q['a'].copy(), q['b'].copy()
        k = int(np.argmax(np.abs(md[:2])))
        if md[k] > 0: a[k], b[k] = q['b'][k], q['b'][k] + L
        else: a[k], b[k] = q['a'][k] - L, q['a'][k]
        env.append(('plug+stroke', box('aisle', a, b, 'env')))
        j = 1 - k                                                     # finger pads beside the mated plug
        if re.search(r'KF|SCREW|BRAKE_DUMP|BAT_MID', q.get('fp', '') + q['ref']):   # screw terminal: wire + 3 mm driver
            cx, cy = (q['a'][0] + q['b'][0]) / 2, (q['a'][1] + q['b'][1]) / 2
            env.append(('driver', box('driver', (cx - 3, cy - 3, min(top, top + sgn * 60)), (cx + 3, cy + 3, max(top, top + sgn * 60)), 'env')))
            return env, up
        # Finger pads on the plug's side faces, along the aisle. Same grip-height rule as the vertical items below:
        # fingers hold the plug's outer min(8, 0.6 h) measured from its free face (the face away from the board),
        # because the bottom millimetres next to the board are crowded by the board's own parts on every plug, edge or
        # vertical alike. The withdrawal is lateral, so the pad does not extend past the free face.
        g0 = top - sgn * min(8.0, q['h'] * 0.6)
        for s in (-1, 1):
            pa, pb = a.copy(), b.copy()
            if s < 0: pa[j], pb[j] = a[j] - PAD, a[j]
            else: pa[j], pb[j] = b[j], b[j] + PAD
            pa[k], pb[k] = a[k], b[k]
            pa[2], pb[2] = min(top, g0), max(top, g0)
            env.append(('pad', box('pad', pa, pb, 'env')))
        hz = (top, top + sgn * 40.0)
        ha, hb = q['a'].copy(), q['b'].copy(); Lb = body_len(q)
        if md[k] > 0: hb[k] = q['b'][k] + Lb
        else: ha[k] = q['a'][k] - Lb
        h0, h1 = np.array([ha[0] - 5, ha[1] - 5, min(hz)]), np.array([hb[0] + 5, hb[1] + 5, max(hz)])
        h0[1], h1[1] = max(h0[1], -SIDE_IN), min(h1[1], SIDE_IN)          # the hand is inside the skin
        if up and q.get('board') in ('logic', 'opi') and h1[2] > DECK_Z0:
            # top face: below the deck the fingers may reach under the deck edge; above it the hand is inside the
            # deck opening, which follows the fence's inner face
            yi = min(v for x0, x1, v in FENCE if x1 > h0[0] and x0 < h1[0])
            env.append(('hand', box('hand', h0, (h1[0], h1[1], DECK_Z0), 'env')))
            env.append(('hand', box('hand above deck', (h0[0], max(h0[1], -yi), DECK_Z0), (h1[0], min(h1[1], yi), h1[2]), 'env')))
        else:
            env.append(('hand', box('hand', h0, h1, 'env')))
    else:
        c = classify(q); s = STROKE[c]
        a, b = q['a'].copy(), q['b'].copy()
        za, zb = (top, top + sgn * s)
        env.append(('stroke', box('stroke', (a[0], a[1], min(za, zb)), (b[0], b[1], max(za, zb)), 'env')))
        if c == 'post':      # 4 mm hex key and lug: key shaft column 10 x 10 to the cover, lug swing 14
            cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            env.append(('key', box('key', (cx - 5, cy - 5, min(za, za + sgn * 60)), (cx + 5, cy + 5, max(za, za + sgn * 60)), 'env')))
        else:                # finger pads on the two long faces, above the board-level parts nearby (grip height 8)
            wx, wy = b[0] - a[0], b[1] - a[1]; j = 0 if wx < wy else 1
            g0 = top - sgn * min(8.0, q['h'] * 0.6)
            for sd in (-1, 1):
                pa, pb = a.copy(), b.copy()
                if sd < 0: pa[j], pb[j] = a[j] - PAD, a[j]
                else: pa[j], pb[j] = b[j], b[j] + PAD
                pa[2], pb[2] = min(g0, top + sgn * s), max(g0, top + sgn * s)
                env.append(('pad', box('pad', pa, pb, 'env')))
    return env, up


def grade_items(W):
    boards = {q.get('board') for q in W if q['kind'] == 'pcb'}
    kinds = ('pcb', 'part', 'fan', 'resistor', 'plate', 'web', 'frame', 'recv', 'pack', 'fence', 'hat', 'module')
    obstacles = [q for q in W if q['kind'] in kinds and not q.get('hat')]
    # the opened hat (90 deg about its top rear edge) as one block above the deck: X -28 .. -28 + BAY_H, Z >= HAT_TOP
    obstacles.append(box('opened hat', (HINGE[0], -97.9, HINGE[1]), (HINGE[0] + BAY_H, 97.9, HINGE[1] + 175.0), 'hat'))
    hat_obs = [q for q in W if q.get('hat')]
    items = [q for q in W if q['kind'] == 'part' and q.get('user')]
    rows = []
    for q in items:
        env, up = envelopes(q, W, boards)
        hits, own = set(), set()
        on_hat = bool(q.get('hat'))
        for nm, e in env:
            for o in (hat_obs if on_hat else obstacles):
                if o is q: continue
                if o.get('board') == q.get('board') and o['kind'] == 'pcb': continue
                if ov(e, o, 0.3):
                    (own if o.get('board') == q.get('board') else hits).add(o['n'])
            g = motor_gap(e['a'], e['b'])
            if g < 0.5 and not on_hat: hits.add('roll motor')
        # cover that must come off: top items through the deck window (peripheral-bay lid), bottom items: belly pan
        cx = (q['a'][0] + q['b'][0]) / 2
        if on_hat:
            panel = 'hat opened'
        elif up:
            inwin = DECK_WIN['x0'] <= q['a'][0] and q['b'][0] <= DECK_WIN['x1'] + 10 and abs(q['a'][1]) < 97 and abs(q['b'][1]) < 97
            panel = 'hat opened (deck opening)' if inwin else ('receiver (packs and receiver off)' if cx < RECV['x1'] else 'deck')
            if not inwin: hits.add(panel)
        else:
            panel = 'belly pan'
        grade = 'B' if not hits else 'Open'
        rows.append(dict(board=q['board'], ref=q['ref'], cls=classify(q), at=[round(v, 1) for v in (q['a'].tolist() + q['b'].tolist())],
                         face='hat' if on_hat else ('top' if up else 'bottom'), panel=panel, grade=grade, blocked_by=sorted(hits),
                         own_board_neighbours=sorted(own)))
    return rows


# ======================================================================= packing, torsion, counts, cables
def packing(W):
    vol = 0.0; rows = []
    for nm in ('logic', 'pdn', 'breakout6', 'opi', 'pdn2', 'breakout6_front'):
        ps = [q for q in W if q.get('board') == nm]
        a = np.min([q['a'] for q in ps], 0); b = np.max([q['b'] for q in ps], 0)
        pcb = next(q for q in ps if q['kind'] == 'pcb'); area = np.prod((pcb['b'] - pcb['a'])[:2])
        stack = b[2] - a[2]; v = area * stack; vol += v
        rows.append((nm, round(area), round(stack, 1), round(v / 1e3, 1)))
    # bay: frame to frame, side to side, pan to deck, less the four roll motor cans (with their 3 mm guard) inside it
    bay = 2 * FRAME_X * 2 * SIDE_IN * (DECK_Z0 - PAN_IN)
    can = math.pi * (MOTOR_R + G) ** 2 / 2 * (FRAME_X - (MOTOR_X0 - G)) * 2 * 2 * 0.62   # inner part of each can, approx
    bay_up = sum((x1 - x0) * 2 * yi for x0, x1, yi in FENCE) * (BAY_H - HAT_T)
    return rows, vol, bay + bay_up, bay - can + bay_up


def torsion():
    """Bredt closed cell, central and end sections in series; G 5052 = 25.9 GPa; T = 33.8 N m (today's basis)."""
    Gm, T = 25900.0, 33.8e3
    h = (Z_UP_PLATE0 + Z_UP_PLATE1) / 2 - (Z_LO_PLATE0 + Z_LO_PLATE1) / 2
    def GJ(w, t_skin, t_web): A = w * h; return 4 * A * A * Gm / (2 * w / t_skin + 2 * h / t_web)
    perf = PLATE_T * 0.25          # perforated web (~50 % open): effective shear thickness about a quarter
    gc = GJ(WEB_POS_Y - WEB_NEG_Y, PLATE_T, perf); ge = GJ(70.0, PLATE_T, PLATE_T)
    Lc, Le = 2 * 94.9, 2 * (FRAME_X - 94.9)
    th = T * (Lc / gc + Le / ge)
    return dict(box_h=round(h, 1), GJ_central_Nmm2=round(gc / 1e9, 2), GJ_end_Nmm2=round(ge / 1e9, 2), twist_deg=round(math.degrees(th), 3),
                today_deg=0.261, note='e9 N mm^2; perforated webs at 25 % effective shear thickness')


# ======================================================================= STL
def stl_boxes(W, path):
    tris = []
    for q in W:
        a, b = q['a'], q['b']
        v = np.array([[a[0], a[1], a[2]], [b[0], a[1], a[2]], [b[0], b[1], a[2]], [a[0], b[1], a[2]],
                      [a[0], a[1], b[2]], [b[0], a[1], b[2]], [b[0], b[1], b[2]], [a[0], b[1], b[2]]])
        for f in ((0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)):
            tris.append(v[list(f)])
    # roll motor cans as 24-gon prisms
    for sx in (1, -1):
        for sy in (1, -1):
            x0, x1 = sorted((sx * MOTOR_X0, sx * MOTOR_X1)); t = np.linspace(0, 2 * np.pi, 25)
            ring = np.c_[sy * RY + MOTOR_R * np.cos(t), MOTOR_R * np.sin(t)]
            for i in range(24):
                p0 = [x0, *ring[i]]; p1 = [x0, *ring[i + 1]]; p2 = [x1, *ring[i + 1]]; p3 = [x1, *ring[i]]
                tris += [np.array([p0, p1, p2]), np.array([p0, p2, p3]), np.array([[x0, sy * RY, 0], p1, p0]), np.array([[x1, sy * RY, 0], p3, p2])]
    with open(path, 'wb') as f:
        f.write(b'Tinfox layout_2deck block-out'.ljust(80, b' ')); f.write(struct.pack('<I', len(tris)))
        for t in tris:
            f.write(struct.pack('<3f', 0, 0, 0)); f.write(np.asarray(t, '<f4').tobytes()); f.write(b'\0\0')


def main():
    W = build() + sinks()
    chk = static_checks(W)
    acc = grade_items(W)
    rows, vol, bay, bay_net = packing(W)
    tor = torsion()
    stl_boxes([q for q in W if q['kind'] not in ('env',)], HERE / 'blockout.stl')
    out = dict(heights=dict(top_face=Z_TOP_FACE, core_face=Z_CORE_FACE, breakout_face=Z_BRK_FACE,
                            upper_plate=[Z_UP_PLATE0, Z_UP_PLATE1], lower_plate=[Z_LO_PLATE0, Z_LO_PLATE1]),
               placements={k: dict(v, O=list(v['O'])) for k, v in PLACE.items()}, opi=OPI, fans=FANS, unplaced=UNPLACED,
               fence=FENCE, bay=dict(bay_h=BAY_H, hat_top=HAT_TOP, hinge=HINGE, pdn2_face=Z_PDN2_FACE, front_breakout_face=Z_BRKF_FACE),
               checks=chk, access=acc, packing=dict(rows=rows, board_vol_cm3=round(vol / 1e3, 1), bay_cm3=round(bay / 1e3, 1),
                                                       bay_net_cm3=round(bay_net / 1e3, 1)), torsion=tor,
               boxes=[dict(n=q['n'], kind=q['kind'], a=q['a'].round(2).tolist(), b=q['b'].round(2).tolist(),
                           board=q.get('board'), user=q.get('user', False), hat=bool(q.get('hat'))) for q in W])
    (HERE / 'layout.json').write_text(json.dumps(out, indent=1))
    print('heights', out['heights'])
    print('checks', len(chk)); [print('  ', c) for c in chk[:60]]
    from collections import Counter
    print('access', Counter((r['face'], r['grade']) for r in acc))
    for r in acc:
        if r['grade'] != 'B': print('  ', r['board'], r['ref'], r['cls'], r['panel'], r['blocked_by'][:4])
    print('own-board neighbours inside the crude envelopes (board design, D43):',
          sum(1 for r in acc if r['own_board_neighbours']), 'of', len(acc))
    print('packing', rows, 'board vol cm3', round(vol / 1e3, 1), 'bay cm3', round(bay / 1e3, 1), 'net', round(bay_net / 1e3, 1))
    print('torsion', tor)


if __name__ == '__main__':
    main()
