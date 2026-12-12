"""Master profiles for the machined frame study. Dimensions are in millimetres."""
import json
from math import cos, radians, sin, sqrt, tan
from pathlib import Path

import tinfox_params

ROOT = Path(__file__).resolve().parents[2]
PARTS = ("spine", "floor", "deck", "wall_front", "wall_rear", "stop")
SHOULDER = 8.0
RETURN = SHOULDER / 2
RIM = 0.8
STOP_TIP = 0.45
STOP_FRONT_ROUND = 0.4
STOP_FACE_ANGLE = 10
STOP_BACK_X = 192.55
STOP_FRONT_X = 205.25
STOP_MATE_X = 173.8
PAD_THICKNESS, PAD_PROUD = 4.0, .8
PAD_AXIAL = (203.35, 205.05)
PAD_RADIAL = (47.8, 51.18)
PAD_CORNER = .30
PAD_TAB_X, PAD_ACCESS_X = 202.25, 205.25
PAD_SCREW_R, PAD_SCREW_N = 55.8, -2.55
PAD_POSITIONS = ((1,1),(1,-1),(-1,1),(-1,-1))
EAR_DEPTH, STOP_DEPTH = 5.5, 7.5
M6_ROW, M6_EAR_R, M6_EAR_T = 16.6, 9.2, 17.3
M6_RECESS_D, M6_RECESS_DEPTH, M6_PASSAGE_D = 12.4, 8.0, 6.6
M6_WALL_BACK, M6_SERVICE_ROLL = 155.3, -50
FRONT_WAIST = (2.0, 17.0, 33.0, 4.0)  # depth, half-width, half-height, corner radius
EAR_Y, EAR_Z = (7.2, 19.4), (15.5, 34.5)
EAR_LOWER_Y_MAX = None
EAR_ISLAND_Y, EAR_ISLAND_Z = 10.0, (20.25, 29.75)
EAR_TAP_DRILL = 4.2
EAR_TOE_Y, EAR_TOE_Z, EAR_TOE_R = (18.5, 26.2), (17.5, 35.5), 3.0
STOP_KEY_Y, STOP_KEY_Z = (-6.5, 6.5), (-12.5, 12.5)
EAR_RADIUS, STOP_RADIUS, FIT_GAP = 1.2, 2.0, 0.04
WALL_THICKNESS = {"wall_front": 16.0, "wall_rear": 15.5}
LINER_RADIUS, LINER_X = 48.1, 160.1
LOGIC_Z, LOGIC_X = 45.5, 159.8
# One bent 3.175 mm sheet replaces the deck and spine (top_one_piece.py).
ONE_PIECE_TOP = True
FRONT_LAP_SCREW_Y = {"-13 mm": "-14.5 mm", "-4 mm": "-2.5 mm", "4 mm": "2.5 mm", "13 mm": "14.5 mm"}
# Flat keys (owner, 2026-12-11): each wall pocket takes its part's own outline,
# so neither the ears nor the stop carry a shaped key. The ear pad is the ear's
# own D outline (inner side, lower side and the R9.2 end round the M6) cut off
# by one straight shoulder where the ear meets the ring body; it stays a pad
# because the ring seats on the wall face and fixes the hip. The stop's key is
# its own 12 mm rib, kept to |z| <= 13: above that the rib ends sit 1.4 mm from
# the ears, and pocketing them would leave 1.3 mm webs between the stop pocket
# and the ear pockets, which are what the ears push against. Depths come from
# the pocket-bearing and twist screen in flat_keys.py.
FLAT_KEYS = True
FLAT_EAR_DEPTH, FLAT_STOP_DEPTH = 5.0, 6.0
# No sharp corners along the depth either (owner, 2026-12-11). Pocket floors
# take a 0.5 mm corner-radius end mill; pad and key roots take R0.5. Each part
# tip and each pocket rim then carries a 0.6 mm chamfer to clear its partner's
# round. The breaks cost 1.2 mm of bearing depth, so the pockets are 1 mm
# deeper than the 4 / 5 mm sharp-cornered versions.
POCKET_FLOOR_R, KEY_ROOT_R, KEY_BREAK = .5, .5, .6
EAR_PAD_IN, EAR_PAD_LOW, EAR_PAD_BODY = 7.4, 15.5, 20.6
EAR_PAD_ROUND = 2.0      # pocket corners take a 4 mm end mill
# Flat housing back (owner, 2026-12-11, "shaping the ears like the letter C"):
# the cradle housing's whole back (ears, webs, ring face) is one plane, 5 mm
# into the wall. Each ear's M6 runs through a round boss left standing in the
# wall pocket, and a bore in the ear's back fits over it, so the ear wraps the
# boss and the two bosses locate the housing in every in-plane direction. The
# pocket follows the housing outline with 1 mm clearance and locates nothing.
# Rounds: pocket floor and boss root R0.5 (corner-radius end mill), bore floor
# R0.5; boss top, bore mouth, back-face edge and pocket rim chamfered 0.6.
FLAT_BACK = True
# Twist models read the M6 walls' plate outline here, below the deepest
# outer-face cut (the 6 mm stop slot): the flat-back pocket runs out through
# the wall's sides, so a section inside it no longer shows the plate width.
WALL_OUTLINE_X = 173.8 - 6.5
BACK_GAP, BOSS_D, BORE_GAP, BOSS_TOP_DROP = 1.0, 12.0, .02, .1
STOP_KEY_HALF, STOP_KEY_END = 6.0, 13.0
# Wall columns (owner, 2026-12-11): the column between the motor windows
# stays 20 mm thick (within ⅞-inch plate) over |y| <= 19, |z| <= 44,
# clear of the tunnel liners and the front logic relief; the interior parts
# leave 6.5 mm free behind both columns. It replaces the front wall's 2 mm waist
# land and roughly halves the columns' share of body twist.
COLUMN_T, COLUMN_HALF_Y, COLUMN_HALF_Z, COLUMN_R = 20.0, 19.0, 44.0, 4.0


def column_land(part):
    """(depth, half-width, half-height, corner radius) of the inboard column land."""
    return (COLUMN_T-WALL_THICKNESS[part], COLUMN_HALF_Y, COLUMN_HALF_Z, COLUMN_R)


def c(command, **params):
    return {"command": command, "params": params}


def fillet(body, points, radius, name):
    return c("solid.fillet", body=body, edges=points, radius=radius, name=name)


def line(a, b):
    return ("line", (a, b))


def arc(a, middle, b):
    return ("arc", (a, middle, b))


def quarter(a, center, b):
    middle = tuple(o + ((p - o) + (q - o)) / sqrt(2) for p, o, q in zip(a, center, b))
    return arc(a, middle, b)


def blend(a, out, into, b):
    # A cubic Bezier. The first and last handles set the tangents at the datums.
    return ("blend", (a, out, into, b))


def reverse(segments):
    return [(kind, tuple(reversed(points))) for kind, points in reversed(segments)]


def reflect(segments, axis=1):
    return [(kind, [tuple(-v if i == axis else v for i, v in enumerate(p))
                    for p in points]) for kind, points in segments]


def mirror(segments, axis=1):
    return reverse(reflect(segments, axis))


def sketch(segments):
    commands = []
    for kind, points in segments:
        if kind == "arc":
            start, mid, end = points
            commands.append(c("sketch.arc.three_point", start=start, through=mid, end=end))
        else:
            command = "sketch.line" if kind == "line" else "sketch.spline.control_point"
            commands.append(c(command, points=points))
    return commands


def ellipse_quarter(a, center, b):
    """Quarter elliptical nose using a tangent cubic at both cardinal points."""
    k = 4 * (sqrt(2) - 1) / 3
    return blend(a, tuple(p + k * (q-o) for p, o, q in zip(a, center, b)),
                 tuple(q + k * (p-o) for p, o, q in zip(a, center, b)), b)


def spine_profile():
    # Widen the two load-entry lands over the original bolt centres. A
    # tangent scallop keeps the rear land clear of the power button.
    half, rear, front = 19.05, 25, 173.8
    button_radius, lip = 12, 2
    lip_y = sqrt((button_radius+lip)**2 - (rear+lip-16)**2)
    k = button_radius/(button_radius+lip)
    q = (16+k*(rear+lip-16), k*lip_y)
    # A shallow crown retains a full pad behind the front screw line.
    # Its small tangent end rounds keep the sheet rim cutter accessible.
    crown_r, tip_r = 700, 5
    crown = (front-crown_r, 0)
    tip = (crown[0]+sqrt((crown_r-tip_r)**2-20**2), 20)
    join = (crown[0]+(tip[0]-crown[0])*crown_r/(crown_r-tip_r),
            tip[1]*crown_r/(crown_r-tip_r))
    a, b, d, e, f, g, h = ((rear, half-6), (rear+6, half), (46, half), (84, 18.7),
                            (119.5, 18.7), (tip[0], 25), (front, 0))
    side = [circle_arc((rear+lip, lip_y), q, (rear, lip_y)),
            line((rear, lip_y), a), quarter(a, (rear+6, half-6), b), line(b, d),
            blend(d, (59, half), (71, 18.7), e), line(e, f),
            blend(f, (137, 18.7), (149, 25), g),
            circle_arc(tip, g, join), circle_arc(crown, join, h)]
    return [*side, *mirror(side), arc((q[0], -q[1]), (16+button_radius, 0), q)]


def circle_arc(center, start, end):
    # The minor circular arc through the specified points.
    directions = [(p[0]-center[0], p[1]-center[1]) for p in (start, end)]
    bisector = tuple(a+b for a,b in zip(*directions))
    ratio = sqrt(sum(v*v for v in directions[0]) / sum(v*v for v in bisector))
    middle = tuple(o + ratio*v for o,v in zip(center, bisector))
    return arc(start, middle, end)


def wall_cap(z, flat, radius, sign):
    # A broad concave circle about the motor-height datum meets the terminal
    # convex arc tangentially. The lap bolt land fixes the arc's centre in Y.
    waist = 22.5
    edge_center = (flat, z - sign*radius)
    run = waist - flat
    rise = edge_center[1]
    sweep_radius = (run**2 + rise**2 - radius**2) / (2 * (radius-run))
    sweep_center = (waist+sweep_radius, 0)
    a = sweep_radius / (sweep_radius+radius)
    meet = (sweep_center[0] + a*(flat-sweep_center[0]), a*rise)
    return [circle_arc(sweep_center, (waist, 0), meet),
            circle_arc(edge_center, meet, (flat, z))]


def wall_profile(top):
    # Flat pads and the pack/lid keep-outs bound the end turns. The two long
    # concave arcs share a vertical tangent at the hip centre. No side flats
    # or intermediate shoulder lobes interrupt the silhouette.
    flat_bottom = 28.0
    flat_top = 16.25 if top > 50 else 19.0
    lower = wall_cap(-47.325, flat_bottom, 9.0, -1)
    upper = wall_cap(top, flat_top, 9.0, 1)
    side = reverse(lower) + upper
    return [line((-flat_bottom, -47.325), (flat_bottom, -47.325)),
            *side, line((flat_top, top), (-flat_top, top)), *mirror(side, axis=0)]


def floor_profile():
    # Broad side rails support the service windows and recover the wall column
    # stiffness. The two sides share their terminal curves and stay broad
    # through the length between the bolted laps.
    a, b, d, e, f, g = ((-174.8, 42), (-158.8, 58), (-112, 64), (108, 64),
                         (158.8, 57), (174.8, 41))
    approach = blend(b, (-142, 58), (-126, 64), d)
    departure = blend(e, (125, 64), (143, 57), f)
    round_in = quarter(a, (-158.8, 42), b)
    round_out = quarter(f, (158.8, 41), g)
    edge = [round_in, approach, line(d, e), departure, round_out]
    # Round the standoff tab as a full R4 nose between its two service slots.
    # Its straight sides keep the existing 0.5 mm fingertip margin.
    exits = [*floor_exit(-7, 16.5, left_mouth=True),
             arc((16.5, -59), (21.5, -64), (26.5, -59)),
             *floor_exit(26.5, 57.5, left_mouth=False)]
    south = [*reflect(edge[:2]), line((-112, -64), (-11, -64)), *exits,
             line((61.5, -64), (108, -64)), *reflect(edge[-2:])]
    return [line((-174.8, -42), a), *edge, line(g, (174.8, -41)), *reverse(south)]


def floor_exit(x0, x1, left_mouth):
    y, lip, r = -64, -47.7, RETURN
    d, e = (x0, lip-r), (x0+r, lip)
    f, g = (x1-r, lip), (x1, lip-r)
    up = [line((x0, y+(r if left_mouth else 5)), d)]
    down = [line(g, (x1, y+(5 if left_mouth else r)))]
    if left_mouth:
        up.insert(0, quarter((x0-r, y), (x0-r, y+r), (x0, y+r)))
    else:
        down.append(quarter((x1, y+r), (x1+r, y+r), (x1+r, y)))
    return [*up, quarter(d, (x0+r, lip-r), e), line(e, f),
            quarter(f, (x1-r, lip-r), g), *down]


def deck_profile():
    # The two R16 rear corners share the floor's broad sweep. The jogged tongue
    # joins on its flat foot, with R4 tangent inner corners in the blank.
    a, b, d, e = (-174.2, -40), (-158.2, -56), (-103, -64.8), (-32, -64.8)
    f, g, h = (-24, -56.8), (-32, -48.8), (-56.35, -34)
    i, j, k, l, m = (-56.35, 52), (-68.35, 64), (-101, 64), (-158.2, 57), (-174.2, 41)
    tongue_x, tongue_half = -56.35 + RETURN, 19.05
    s, t = (-56.35, -(tongue_half+RETURN)), (tongue_x, -tongue_half)
    shoulder = quarter(s, (tongue_x, s[1]), t)
    # Retain the battery wire's R4.25 seat and blend both lips into its open exit.
    cx, cy, cable_r = -60.35, 42.95, 4.25
    p, q = (-56.35, cy-cable_r-RETURN), (cx, cy-cable_r)
    u, v = (cx, cy+cable_r), (-56.35, cy+cable_r+RETURN)
    return [quarter(a, (-158.2, -40), b),
            blend(b, (-139, -56), (-125, -64.8), d), line(d, e),
            quarter(e, (-32, -56.8), f), quarter(f, (-32, -56.8), g),
            blend(g, (-44, -48.8), (-56.35, -46), h),
            line(h, s), shoulder, line(t, (tongue_x, tongue_half)), *mirror([shoulder]),
            line((-56.35, -s[1]), p), quarter(p, (cx, p[1]), q),
            arc(q, (cx-cable_r, cy), u), quarter(u, (cx, v[1]), v), line(v, i),
            quarter(i, (-68.35, 52), j), line(j, k),
            blend(k, (-124, 64), (-145, 57), l), quarter(l, (-158.2, 41), m), line(m, a)]


def stop_profile():
    # Preserve the working planes and round their outer ends inside the
    # original motion envelope. The radius leaves a flat contact strip
    # on each wing for the full width of the carrier finger.
    angle, roll_y, contact = radians(STOP_FACE_ANGLE), 68, 47.2
    corner_z = (roll_y - 6) * tan(angle)
    shoulder = 5.0
    setback = shoulder * tan(radians(40))
    a, b = (0, 30), (6, 24)
    p = (6, corner_z + setback)
    q = (6 + setback * cos(angle), corner_z - setback * sin(angle))
    middle = (6 + shoulder - shoulder*cos(radians(40)), p[1] - shoulder*sin(radians(40)))
    face_r = sqrt((contact+STOP_TIP)**2 - STOP_TIP**2)
    t = (roll_y - face_r*cos(angle), face_r*sin(angle))
    center = (t[0]-STOP_TIP*sin(angle), t[1]-STOP_TIP*cos(angle))
    factor = contact/(contact+STOP_TIP)
    u = (roll_y + factor*(center[0]-roll_y), factor*center[1])
    upper = [quarter(a, (0, 24), b), line(b, p), arc(p, middle, q), line(q, t),
             circle_arc(center, t, u)]
    right = [*upper, arc(u, (roll_y-contact, 0), (u[0], -u[1])), *mirror(upper)]
    return [*right, *mirror(right, axis=0)]


def pad_name(side, end):
    return f"Bumper {side:+} {end:+}"


def face_yz(side, end, radius, normal):
    angle = radians(STOP_FACE_ANGLE)
    return (side*(68-radius*cos(angle)+normal*sin(angle)),
            end*(radius*sin(angle)+normal*cos(angle)))


def face_prism(name, side, end, axial, radial, normal, corner, operation, body, top_corner=None):
    r0,r1 = radial
    n0,n1 = normal
    r,t = corner,corner if top_corner is None else top_corner
    outline = []
    for a,o,b in (((r0+r,n0),(r0+r,n0+r),(r0,n0+r)),
                  ((r0,n1-t),(r0+t,n1-t),(r0+t,n1)),
                  ((r1-t,n1),(r1-t,n1-t),(r1,n1-t)),
                  ((r1,n0+r),(r1-r,n0+r),(r1-r,n0))):
        outline.append(quarter(a,o,b))
    profile = []
    for i,edge in enumerate(outline):
        profile += [edge,line(edge[1][-1],outline[(i+1)%4][1][0])]
    transformed = [(kind,tuple(face_yz(side,end,*point) for point in points)) for kind,points in profile]
    return [c("sketch.create", plane="YZ", offset=axial[0], name=name), *sketch(transformed),
            c("sketch.finish"), c("solid.extrude", sketch=name, distance=axial[1]-axial[0],
                                 operation=operation, name=name,
                                 **({"body_name":body} if operation=="new" else {"targets":[body]}))]


def stop_bumper_seats():
    features = []
    for side,end in PAD_POSITIONS:
        name = pad_name(side,end)
        y,z = face_yz(side,end,PAD_SCREW_R,PAD_SCREW_N)
        features += face_prism(name+" open cushion pocket",side,end,(PAD_AXIAL[0]-.15,PAD_ACCESS_X+.45),
                               (47.65,51.35),(PAD_PROUD-PAD_THICKNESS,1.4),1,"cut","Stop")
        features += face_prism(name+" flange counterseat",side,end,(PAD_TAB_X,PAD_ACCESS_X+.45),
                               (50.65,59.45),(-5.85,1.3),1,"cut","Stop")
        features.append(c("solid.cylinder",name=name+" M3 tap drill",base=[PAD_ACCESS_X+.15,y,z],axis=[-1,0,0],
                          diameter=2.5,height=10,operation="cut",targets=["Stop"]))
    return features


def bumper_recipe(side,end):
    name = pad_name(side,end)
    y,z = face_yz(side,end,PAD_SCREW_R,PAD_SCREW_N)
    features = face_prism(name,side,end,PAD_AXIAL,PAD_RADIAL,
                         (PAD_PROUD-PAD_THICKNESS,PAD_PROUD),1.15,"new",name,top_corner=PAD_CORNER)
    features += face_prism(name+" flange",side,end,(PAD_TAB_X,PAD_AXIAL[1]),
                           (50.82,59.23),(-5.62,.35),1.15,"join",name)
    features += [c("solid.cylinder",name=name+" spacer bore",base=[PAD_ACCESS_X+.75,y,z],axis=[-1,0,0],
                   diameter=5.15,height=4,operation="cut",targets=[name]),
                 c("appearance.assign",bodies=[name],color="#cf8738"),
                 c("body.print_face",body=name,point=[PAD_AXIAL[1],*face_yz(side,end,49.4,-1.0)])]
    return features


def stop_recipe(original):
    for entry in original[:8]:
        if entry['params'].get('name') == 'st_x0':
            entry['params']['expression'] = f'e_fo + {STOP_BACK_X-STOP_MATE_X:.2f} mm'
    commands = [*original[:8], c("sketch.create", plane="YZ", offset="e_fo", name="StopLens"),
                *sketch(stop_profile()), c("sketch.finish"),
                c("solid.extrude", sketch="StopLens", distance="st_x1 - e_fo",
                  body_name="Stop", name="Stop working wings and screw rib")]
    # Back-face open pockets set the axial land width. Their vertical
    # roots are reachable with a corner-radius mill from the rear face.
    for sign, tag in ((1, "Right"), (-1, "Left")):
        name = f"{tag}Cheek"
        commands += [c("sketch.create", plane="YZ", offset="e_fo - 1 mm", name=name),
                     c("sketch.rectangle.two_point", p0=[6*sign, -32], p1=[25*sign, 32]),
                     c("sketch.finish"),
                     c("solid.extrude", sketch=name, distance="st_x0 - e_fo + 1 mm",
                       operation="cut", targets=["Stop"], name=f"{tag} relief")]
    commands += [c("solid.fillet", body="Stop", edges=[[STOP_BACK_X, y, 0] for y in (-6, 6)],
                   radius=3, tangent_chain=False, name="Wing root return")]
    for entry in original[20:24]:
        entry["params"]["diameter"] = 9.3 if "Cbore" in entry["params"]["name"] else 4.5
    commands += original[20:24]
    commands += [c("material.assign", bodies=["Stop"], material="Aluminum"),
                 c("appearance.assign", bodies=["Stop"], color="#8094a0")]
    return commands


def locating_box(name, target, plane, throw, ys, zs, radius, operation):
    """A straight-access recess or its matching rounded key in the YZ plane."""
    return [
        c("sketch.create", plane="YZ", offset=plane, name=name),
        c("sketch.rectangle.rounded", p0=[ys[0], zs[0]], p1=[ys[1], zs[1]], radius=radius),
        c("sketch.finish"),
        c("solid.extrude", sketch=name, distance=throw, operation=operation, targets=[target], name=name),
    ]


def ear_profile(cut, side=1, end=1, local_y=0):
    # The throat leaves a standing land around the M5 tap. The two full-width
    # ends carry vertical shear. The inner flat clears the stop on extraction.
    g = FIT_GAP if cut else 0
    y0,y1 = EAR_Y[0]-g,EAR_Y[1]+g
    z0,z1 = EAR_Z[0]-g,EAR_Z[1]+g
    lo,hi = EAR_ISLAND_Z[0]+g,EAR_ISLAND_Z[1]-g
    inside = EAR_ISLAND_Y+g
    lower_y = y1 if EAR_LOWER_Y_MAX is None else EAR_LOWER_Y_MAX+g
    points = [(y0,z0),(lower_y,z0),(lower_y,lo),(inside,lo),(inside,hi),(y1,hi),(y1,z1),(y0,z1)]
    points = [(side*y+local_y,end*z) for y,z in points]
    radius = EAR_RADIUS if cut else EAR_RADIUS+.08
    def tangent(vertex, neighbor):
        return tuple(p+radius*(1 if q>p else -1 if q<p else 0) for p,q in zip(vertex,neighbor))
    rounds = []
    for i,vertex in enumerate(points):
        a = tangent(vertex,points[i-1])
        b = tangent(vertex,points[(i+1)%len(points)])
        center = tuple(x+y-p for x,y,p in zip(a,b,vertex))
        rounds.append(quarter(a,center,b))
    profile = []
    for i,edge in enumerate(rounds):
        profile.extend([edge,line(edge[1][-1],rounds[(i+1)%len(rounds)][1][0])])
    return profile


def ear_insets(target, datum, direction, operation, local_y=0):
    cut = operation=="cut"
    features = []
    for side in ((-1,1) if cut else (1,)):
        for end in (-1,1):
            name = f"Ear inset {side:+} {end:+}"
            features += [c("sketch.create", plane="YZ", offset=datum, name=name),
                         *sketch(ear_profile(cut,side,end,local_y)), c("sketch.finish"),
                         c("solid.extrude", sketch=name, distance=direction,
                           operation=operation, targets=[target], name=name)]
    return features


def ear_pad_profile(cut, side=1, end=1, local_y=0):
    """The ear's D outline: inner side, lower side, R9.2 end and body shoulder."""
    g = FIT_GAP if cut else 0
    cy, cz = M6_ROW, 25.0
    rho, r = M6_EAR_R + g, EAR_PAD_ROUND + g
    a, b, low = EAR_PAD_IN - g, EAR_PAD_BODY + g, EAR_PAD_LOW - g
    # Round between the shoulder and the end circle, tangent to both.
    fy = b - r
    fz = cz + sqrt((rho-r)**2 - (fy-cy)**2)
    on_arc = (cy + (fy-cy)*rho/(rho-r), cz + (fz-cz)*rho/(rho-r))
    segments = [line((a, low+r), (a, cz)), circle_arc((cy, cz), (a, cz), (cy, cz+rho)),
                circle_arc((cy, cz), (cy, cz+rho), on_arc), circle_arc((fy, fz), on_arc, (b, fz)),
                line((b, fz), (b, low+r)), quarter((b, low+r), (b-r, low+r), (b-r, low)),
                line((b-r, low), (a+r, low)), quarter((a+r, low), (a+r, low+r), (a, low+r))]
    return [(kind, tuple((side*y+local_y, end*z) for y, z in points)) for kind, points in segments]


def ear_pads(target, datum, depth, operation, local_y=0):
    cut = operation == "cut"
    features = []
    for side in ((-1, 1) if cut else (1,)):
        for end in (-1, 1):
            name = f"Ear pad {side:+} {end:+}"
            features += [c("sketch.create", plane="YZ", offset=datum, name=name),
                         *sketch(ear_pad_profile(cut, side, end, local_y)), c("sketch.finish"),
                         c("solid.extrude", sketch=name, distance=depth,
                           operation=operation, targets=[target], name=name)]
    return features


def stop_key(name, target, datum, depth, operation):
    """The stop rib's own section over |z| <= STOP_KEY_END, as a slot with R6 ends."""
    g = FIT_GAP if operation == "cut" else 0
    w, centre = STOP_KEY_HALF + g, STOP_KEY_END - STOP_KEY_HALF
    outline = [line((w, -centre), (w, centre)), arc((w, centre), (0, centre+w), (-w, centre)),
               line((-w, centre), (-w, -centre)), arc((-w, -centre), (0, -centre-w), (w, -centre))]
    return [c("sketch.create", plane="YZ", offset=datum, name=name), *sketch(outline), c("sketch.finish"),
            c("solid.extrude", sketch=name, distance=depth, operation=operation, targets=[target], name=name)]


def pocket_edges():
    """Round the pocket floors and chamfer the rims; one pick takes each tangent loop."""
    face, low = 173.8, EAR_PAD_LOW-FIT_GAP
    ears = [(side*13.5, end*low) for side in (-1, 1) for end in (-1, 1)]
    slot = STOP_KEY_HALF+FIT_GAP
    return [c("solid.fillet", body="Wall", radius=POCKET_FLOOR_R, name="Pocket floor rounds",
              edges=[[face-FLAT_EAR_DEPTH, y, z] for y, z in ears]+[[face-FLAT_STOP_DEPTH, slot, 0]]),
            c("solid.chamfer", body="Wall", distance=KEY_BREAK, name="Pocket rim chamfers",
              edges=[[face, y, z] for y, z in ears]+[[face, slot, 0]])]


def pad_edges(target, face, local_y=0):
    """Root rounds where each ear pad leaves the cradle face, and tip chamfers."""
    shoulder = EAR_PAD_BODY+local_y
    tip = [[face-FLAT_EAR_DEPTH, 13.5+local_y, end*EAR_PAD_LOW] for end in (-1, 1)]
    return [c("solid.fillet", body=target, radius=KEY_ROOT_R, name="Ear pad root rounds",
              edges=[[face, shoulder, end*24] for end in (-1, 1)]),
            c("solid.chamfer", body=target, distance=KEY_BREAK, name="Ear pad tip chamfers", edges=tip)]


def flat_back_outline(side, g=BACK_GAP):
    """The wall pocket for the housing's flat back, in body YZ, for the hip at y = side*68.

    Each ear's end round (R9.2 about the M6, grown by g) runs from the pocket's
    inner side over the ear top, then a straight run at the ear-top height out
    past the wall's motor scallop (r 45.5 about the hip). The housing's own
    barrel blend lies below that run, so it clears by g. The run leaves the wall
    at a blunt corner (141 deg at the lower ear, where it crosses the 45.5 mm
    motor scallop; about 90 deg at the upper ear, through the straight side)
    where following the blend would cross the scallop near-tangentially and
    leave a knife-edge of wall. The stop land between the ears is restored separately.
    """
    ey, ez, R = M6_ROW - 68, 25.0, M6_EAR_R
    inner, top, out = ey-R-g, ez+R+g, -20.0      # out: local y well past the scallop
    local = [line((inner, -ez), (inner, ez)), circle_arc((ey, ez), (inner, ez), (ey, top)),
             line((ey, top), (out, top)), line((out, top), (out, -top)), line((out, -top), (ey, -top)),
             circle_arc((ey, -ez), (ey, -top), (inner, -ez))]
    return [(kind, tuple((side*(y+68), z) for y, z in points)) for kind, points in local]


def flat_back_pockets():
    """One clearance pocket per hip with two M6 bosses left standing."""
    D, g = FLAT_EAR_DEPTH, BACK_GAP
    inner = M6_ROW - M6_EAR_R - g            # body |y| of the pocket's inner side
    out = []
    for side in (-1, 1):
        name = f"Housing pocket {side:+}"
        out += [c("sketch.create", plane="YZ", offset=f"e_fo - {D} mm", name=name),
                *sketch(flat_back_outline(side)), c("sketch.finish"),
                c("solid.extrude", sketch=name, distance=D+1, operation="cut", targets=["Wall"], name=name)]
        # The wall between the ears where the housing is relieved for the stop.
        ys = sorted(side*y for y in (-7.0, 68-45.35-g))
        out += locating_box(f"Stop land {side:+}", "Wall", f"e_fo - {D} mm", D, ys, (-15.4+g, 15.4-g), 3-g, "join")
        out += [c("solid.fillet", body="Wall", radius=EAR_PAD_ROUND+g, tangent_chain=False,
                  edges=[[173.8-D/2, side*inner, end*(15.4-g)] for end in (-1, 1)], name=f"Pocket corners {side:+}")]
        out += [c("solid.cylinder", base=[f"e_fo - {D} mm", side*M6_ROW, end*25], axis="X", diameter=BOSS_D,
                  height=D-BOSS_TOP_DROP, operation="join", targets=["Wall"], name=f"M6 boss {side:+} {end:+}")
                for end in (-1, 1)]
    face, floor = 173.8, 173.8-D
    bosses = [(side*(M6_ROW+BOSS_D/2), end*25) for side in (-1, 1) for end in (-1, 1)]
    out += [c("solid.fillet", body="Wall", radius=POCKET_FLOOR_R, name="Pocket floor and boss roots",
              edges=[[floor, side*inner, 20] for side in (-1, 1)]+[[floor, y, z] for y, z in bosses]),
            c("solid.chamfer", body="Wall", distance=KEY_BREAK, name="Pocket rims and boss tops",
              edges=[[face, side*inner, 20] for side in (-1, 1)]+[[face-BOSS_TOP_DROP, y, z] for y, z in bosses])]
    return out


def wall_insets():
    if FLAT_BACK:
        slot = STOP_KEY_HALF+FIT_GAP
        return flat_back_pockets() + stop_key("Stop slot", "Wall", f"e_fo - {FLAT_STOP_DEPTH} mm",
                                              FLAT_STOP_DEPTH+1, "cut") + [
            c("solid.fillet", body="Wall", radius=POCKET_FLOOR_R, name="Slot floor round",
              edges=[[173.8-FLAT_STOP_DEPTH, slot, 0]]),
            c("solid.chamfer", body="Wall", distance=KEY_BREAK, name="Slot rim chamfer", edges=[[173.8, slot, 0]])]
    if FLAT_KEYS:
        return ear_pads("Wall", f"e_fo - {FLAT_EAR_DEPTH} mm", FLAT_EAR_DEPTH+1, "cut") + stop_key(
            "Stop slot", "Wall", f"e_fo - {FLAT_STOP_DEPTH} mm", FLAT_STOP_DEPTH+1, "cut") + pocket_edges()
    return ear_insets("Wall", f"e_fo - {EAR_DEPTH} mm", EAR_DEPTH+1, "cut") + locating_box(
        "Stop inset", "Wall", f"e_fo - {STOP_DEPTH} mm", STOP_DEPTH+1,
        (STOP_KEY_Y[0]-FIT_GAP,STOP_KEY_Y[1]+FIT_GAP),
        (STOP_KEY_Z[0]-FIT_GAP,STOP_KEY_Z[1]+FIT_GAP),STOP_RADIUS,"cut")


def wall_ear_toes(part):
    # Extend the compression land behind each ear. The stock runs through
    # the wall so the toe reacts axial load without a cantilevered flange.
    features = []
    for side in (-1,1):
        for end in (-1,1):
            name = f"Ear compression land {side:+} {end:+}"
            ys = sorted(side*y for y in EAR_TOE_Y)
            zs = sorted(end*z for z in EAR_TOE_Z)
            features += locating_box(name,"Wall","ev_fi",WALL_THICKNESS[part],ys,zs,EAR_TOE_R,"join")
    return features


def wall_back_clearance(front):
    # Clear the existing tunnel ends without moving either printed liner.
    relief = [c("solid.cylinder", base=[LINER_X, side*68, 0], axis=[-1,0,0],
                diameter=2*LINER_RADIUS, height=4, operation="cut", targets=["Wall"],
                name=f"Tunnel relief {side:+}") for side in (-1,1)]
    if front:
        relief += [c("sketch.create", plane="YZ", offset=LOGIC_X, name="Logic relief"),
                   c("sketch.rectangle.two_point", p0=[-40, LOGIC_Z], p1=[40, 70]), c("sketch.finish"),
                   c("solid.extrude", sketch="Logic relief", distance=-4,
                     operation="cut", targets=["Wall"])]
    return relief


FLOOR_WINDOWS = {
    "WinLink": ((-92, -60), (-65, -18), 8, (-78.5, -60)),
    "WinPostsOut": ((-62, -14), (-43, 54), 9.49, (-52.5, 54)),
    "WinFuseAux": ((-50, -45), (-23, -21), RETURN, (-36.5, -45)),
    "WinFuseBrake": ((6.9, 31.7), (23.8, 59), 8, (16, 59)),
    "WinBatMinusBrake": ((43, 1), (80, 49), 8, (61.5, 49)),
    "WinBatPlus": ((43, -42), (69, -20), 8, (56, -42)),
    # Run the airflow opening as a capsule within the original equipment
    # bay. The greater height offsets its rounder ends at equivalent area.
    "WinAir": ((-32, -16), (40, 26), 20.99, (4, 26)),
}


def link_window():
    # The narrow GH latch uses the lower-right corner of the same drop window.
    # Keep an R4 turn there and use R8 everywhere else.
    x0, y0 = FLOOR_WINDOWS["WinLink"][0]
    x1, y1 = FLOOR_WINDOWS["WinLink"][1]
    r, latch = SHOULDER, RETURN
    a, b, d, e = (x0+r, y0), (x1-latch, y0), (x1, y0+latch), (x1, y1-r)
    f, g, h, i = (x1-r, y1), (x0+r, y1), (x0, y1-r), (x0, y0+r)
    return [line(a, b), quarter(b, (x1-latch, y0+latch), d), line(d, e),
            quarter(e, (x1-r, y1-r), f), line(f, g), quarter(g, (x0+r, y1-r), h),
            line(h, i), quarter(i, (x0+r, y0+r), a)]


def rims(part):
    if part == "stop":
        return [fillet("Stop", [[205.25, 0, z] for z in (-30, 30)],
                       STOP_FRONT_ROUND, "Working wing round"),
                *([] if FLAT_KEYS else [fillet("Stop", [[173.8, y, 0] for y in (-6, 6)], RIM, "Screw rib round")])]
    if part.startswith("wall"):
        top = 61.4 if part == "wall_front" else 49.25
        return [fillet("Wall", [[x, 0, z] for x in ("ev_fi", 173.8) for z in (-47.325, top)],
                        RIM, "End wall perimeter round")]
    if part == "spine":
        return [fillet("Spine", [[100, -18.7, z] for z in (61.4, 67.75)],
                        RIM, "Spine rim break")]
    if part == "deck":
        contacts = [(49.2, 0), (20, 19.05), (20, -19.05),
                    (45.2+RETURN/sqrt(2), 19.05-RETURN+RETURN/sqrt(2)),
                    (45.2+RETURN/sqrt(2), -(19.05-RETURN+RETURN/sqrt(2)))]
        return [c("solid.fillet", body="Deck", edges=[[x, y, z] for z in (67.75, 70.925)
                   for x, y in contacts], radius=RIM, tangent_chain=False, name="Tongue rim rounds")]
    windows = [entry[3] for entry in FLOOR_WINDOWS.values() if entry[3]]
    windows.append(("e_cam_x0 - 6 mm", 22))
    return [fillet("Floor", [[85, 64, z] for z in (-50.5, -47.325)],
                    RIM, "Floor outline break"),
            fillet("Floor", [[x, y, z] for x, y in windows for z in (-50.5, -47.325)],
                    RIM, "Floor opening rounds")]


def recipe(part, include_bumpers=True):
    data = json.loads((ROOT / "parts" / f"chassis_ev_{part}.json").read_text())
    base = json.loads((ROOT / data["meta"]["base_recipe"]).read_text())["commands"]
    original = data["commands"]
    if part.startswith("wall"):
        top = 61.4 if part == "wall_front" else 49.25
        original[0]["params"]["expression"] = f"{WALL_THICKNESS[part]} mm"
        original[0]["params"]["comment"] = "Finished wall thickness toward the body"
        holes = [entry for entry in original[37:] if not entry["params"].get("name", "").startswith("HipSleeveSeat")]
        k = original[:3] + sketch(wall_profile(top)) + original[27:29] + holes
        for entry in k:
            name = entry["params"].get("name", "")
            if name.startswith("HipTap"):
                entry["params"]["diameter"] = EAR_TAP_DRILL
            if name.startswith("ResistorTap"):
                # These taps mount from the inside face. Limit their depth
                # to retain metal behind the ear pockets.
                entry["params"]["height"] = "7 mm"
            # Keep the original floor and upper-lap match drills at the
            # same X datums independently of the wall stock thickness.
            if entry["params"].get("name", "").startswith(("Floor", "Top")):
                xyz = entry["params"]["base"]
                if xyz[0] == "e_fo - ev_t/2":
                    xyz[0] = "e_fo - 6.35 mm"
                elif xyz[0] == "ev_fi + 3.5 mm":
                    xyz[0] = "e_fo - 9.2 mm"
            if ONE_PIECE_TOP and name.startswith("Top"):
                # The one-piece top is 3.175 mm sheet at both laps. Its outer
                # dowel sat 3.5 mm from the sheet edge, where the twist case's
                # dowel couple would tear it out. Both dowels now sit 9.2 mm
                # inside the edge; the front screws spread to keep the webs.
                xyz = entry["params"]["base"]
                if name.startswith("TopDowel"):
                    xyz[0] = "e_fo - 9.2 mm"
                elif part == "wall_front":
                    xyz[1] = FRONT_LAP_SCREW_Y[xyz[1]]

    elif part == "stop":
        k = stop_recipe(original)
    elif part == "spine":
        k = original[:1] + sketch(spine_profile()) + original[2:]
    elif part == "deck":
        # Extend the tongue blank only. Its locating holes still derive from
        # the original assembly datums, including e_tongue_x1.
        for point in original[5]["params"]["points"]:
            if point[0] == "e_tongue_x1":
                point[0] = "e_tongue_x1 + 3.2 mm"
        k = original[:1] + sketch(deck_profile()) + original[2:4]
        k += [fillet("Deck", [[-85, 64, z] for z in (49.25, 52.425)], RIM, "Deck blank break")]
        k += [entry for entry in original[4:25] + original[29:]
              if entry["params"].get("name") != "DeckPassBatterym0"]
        k.append(c("solid.fillet", body="Deck", edges=[[49.2, y, 69.3] for y in (-19.05, 19.05)],
                   radius=RETURN, tangent_chain=False, name="Tongue tip outline"))
    else:
        for start, entry in enumerate(original):
            name = entry["params"].get("name")
            if name in FLOOR_WINDOWS:
                lo, hi, radius, _ = FLOOR_WINDOWS[name]
                original[start+1]["params"].update(p0=lo, p1=hi, radius=radius)
        k = original[:1] + sketch(floor_profile()) + original[2:28] + original[36:]
        link = k.index(original[5])
        k[link:link+1] = sketch(link_window())
    recesses = wall_ear_toes(part)+wall_insets()+wall_back_clearance(part=="wall_front") if part.startswith("wall") else []
    if part == "stop" and FLAT_KEYS:
        # The key stops 0.08 mm short of the slot floor so the rib seats on the wall face.
        bottom = f"e_fo - {FLAT_STOP_DEPTH-.08} mm"
        recesses = stop_key("Stop rib key", "Stop", bottom, FLAT_STOP_DEPTH+.17, "join")
        recesses += [c("solid.fillet", body="Stop", edges=[[173.8, 0, z] for z in (-13, 13)],
                         radius=KEY_ROOT_R, name="Key root rounds"),
                     c("solid.chamfer", body="Stop", edges=[[173.8-FLAT_STOP_DEPTH+.08, 0, 13]],
                       distance=KEY_BREAK, name="Key tip chamfer")]
    elif part == "stop":
        recesses = locating_box("Stop inset tongue", "Stop", f"e_fo - {STOP_DEPTH-.08} mm",
                                STOP_DEPTH+.17, STOP_KEY_Y, STOP_KEY_Z, STOP_RADIUS+.08, "join")
        if include_bumpers:
            recesses += stop_bumper_seats()
    return tinfox_params.resolve_picks(tinfox_params.commands() + base + k + rims(part) + recesses)
