#!/usr/bin/env python3
"""Tinfox body massing in the URDF body frame. Distances are in millimetres."""

import argparse
import json
import math
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree

import fcl
import numpy as np
import vtk
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation
from shapely import constrained_delaunay_triangles
from shapely.geometry import LineString, MultiPoint, Point, Polygon, box as planar_box
from shapely.ops import unary_union
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray, vtk_to_numpy

ROOT = Path(__file__).resolve().parents[2]
URDF = ROOT / "export/urdf"
LEGS = ("FL", "FR", "RL", "RR")


def vector(element, attr, default="0 0 0"):
    return np.fromstring(element.get(attr, default) if element is not None else default,
                         sep=" ")


def origin(element):
    transform = np.eye(4)
    transform[:3, :3] = Rotation.from_euler("xyz", vector(element, "rpy")).as_matrix()
    transform[:3, 3] = 1000 * vector(element, "xyz")
    return transform


def transform_points(points, transform):
    return points @ transform[:3, :3].T + transform[:3, 3]


class Robot:
    def __init__(self):
        robot = ElementTree.parse(URDF / "tinfox.urdf").getroot()
        self.joints = robot.findall("joint")
        self.visuals = {}
        self.meshes = {}
        for link in robot.findall("link"):
            visual = link.find("visual")
            if visual is None:
                continue
            mesh = visual.find("geometry/mesh")
            reader = vtk.vtkSTLReader()
            path = URDF / mesh.attrib["filename"]
            if not path.is_file():
                path = ROOT / "export/mjcf" / path.name
            reader.SetFileName(str(path))
            reader.Update()
            poly = reader.GetOutput()
            self.visuals[link.attrib["name"]] = origin(visual.find("origin"))
            self.meshes[link.attrib["name"]] = poly

    def pose(self, angles, spread=0):
        frames = {"base_link": np.eye(4)}
        for joint in self.joints:
            parent = joint.find("parent").attrib["link"]
            child = joint.find("child").attrib["link"]
            joint_origin = origin(joint.find("origin"))
            if child.endswith("_rollfixed"):
                joint_origin[0, 3] += math.copysign(spread, joint_origin[0, 3])
            frame = frames[parent] @ joint_origin
            if joint.attrib["type"] != "fixed":
                mimic = joint.find("mimic")
                angle = math.radians(angles.get(joint.attrib["name"], 0))
                if mimic is not None:
                    angle = (math.radians(angles[mimic.attrib["joint"]])
                             * float(mimic.get("multiplier", 1))
                             + float(mimic.get("offset", 0)))
                axis = vector(joint.find("axis"), "xyz", "1 0 0")
                frame[:3, :3] = frame[:3, :3] @ Rotation.from_rotvec(
                    angle * axis).as_matrix()
            frames[child] = frame
        result = {}
        for name, local in self.visuals.items():
            transform = frames[name] @ local
            transform[:3, :3] *= 1000  # STL vertices in metres
            result[name] = transform
        return result

    def points(self, pose, name):
        vertices = vtk_to_numpy(self.meshes[name].GetPoints().GetData())
        return transform_points(vertices, pose[name])


def poses():
    rows = json.loads((ROOT / "checks/fastcheck-sweep-asm_lite_p1.json").read_text())["rows"]
    sit = next(row["joints_deg"] for row in rows
               if row["motion"] == "sit" and row["phase"] == "1.3")
    nominal = {
        "Stand": rows[0]["joints_deg"],
        "Tuck": dict.fromkeys(LEGS, (0, 80, -150)),
        "Sit": sit,
    }
    result = {}
    for name, legs in nominal.items():
        for extreme in ((0,) if name == "Sit" else (0, -62, 62)):
            angles = {}
            for leg, (roll, hip, knee) in legs.items():
                # Study roll is mirrored left/right, as in scratch/top/checks.py.
                roll = (extreme or roll) * (1 if leg.endswith("L") else -1)
                angles.update({f"{leg}_roll": roll, f"{leg}_hip": hip, f"{leg}_knee": knee})
            result[name if extreme == 0 else f"{name} {extreme:+}°"] = angles
    return result

# Form brief
# One continuous, rounded plan follows the rear and front electronics zones.
# The roll-axis plane is the upper datum for the board bay. The motor lands stay fixed in Y/Z.
# Flat deck and sloping plan flanks surround a through-trough open to both sides.
# R9 underside shoulders, R4.5 plan corners and R0.8 tray details follow the top study.
# Graphite is structure, cool gray is the service plate, orange marks releases and packs.

DECK, SHEET = 47.225, 3.175
WALL, SHOULDER, CORNER, EDGE = 3, 9, 4.5, 0.8
SPLIT = 0
TOP_BELLY = -49.25
TUCK_RESERVE = 33  # retained level-tuck margin from V2, rounded to the study's mm
PACK_L, PACK_W, PACK_H, PACK_KG = 134.6, 86.4, 88.9, 1.08
FINGER, RELEASE_TRAVEL = 22, 3  # 22 clear housing lane from the top study
RELEASE_OFFSET, RELEASE_L, RELEASE_H = 18, 20, 10
RAIL_W, RAIL_RUN, WITHDRAW = 47, 65, 135  # preliminary rail/withdrawal allowances
RAIL_STACK = 5 + 3  # receiver/rail + slip and assembly allowance above tray
PCB, BOARD_GAP, BOARD_EDGE = 1.6, 10, 8  # gaps allow routing at massing fidelity
ROOF_AIR, LEAD_DEPTH = 4, 5
SINK_X, SINK_Y, SINK_H, SINK_AIR = 61, 58, 25, 5
LUG_H, LUG_AIR = 8, 6
STRUCTURE, PAN, DECK_COLOR = "#58686f", "#35484f", "#bbc5c3"
PACK_COLOR, LATCH, RAIL = "#9a4c32", "#ed9a58", "#293b42"
LEG_COLORS = {"thigh": "#a15a34", "shin": "#909f9e", "carrier": "#34434b",
              "rollfixed": "#43525a", "crank_2": "#48565b", "rod": "#a0aaa7"}


@dataclass(frozen=True)
class Variant:
    label: str
    recess: bool
    pan: bool = False
    use_tuck_limit: bool = False


VARIANTS = {
    "A": Variant("Inverted on deck", recess=False),
    "B": Variant("Recessed receivers", recess=True),
    "C": Variant("Deep recess + belly pan", recess=True, pan=True, use_tuck_limit=True),
    "D": Variant("Continuous tube + shallow saddle", recess=True, pan=True, use_tuck_limit=True),
}


@dataclass(frozen=True)
class LidarBay:
    seat_x: float = 165       # existing cradle seat centre, parts/head_cradle.json
    seat_radius: float = 25.5 # Ø51 mounting datum
    fascia_offset: float = 52.5
    neck_run: float = 37     # existing cradle foot radius reserved ahead of the bay
    scan_offset: float = 21.5
    scan_gap: float = 2
    motion_gap: float = 3
    fit_gap: float = 4       # per board edge, before connectors and service
    lid: float = SHEET       # removable from above, with the lidar
    color: str = "#d4ddce"


LIDAR_BAY = LidarBay()
LONG = "+129 mm wheelbase"
LOGIC_REDUCTION = 0.20
TUBE_RADIUS = 49.25  # roll-centred section from the packs-on-top study
TUBE_ROLL_Y = 68
TUBE_CROWN_BAND = SHOULDER  # retain one shoulder radius outboard of each receiver
SIT_RESERVE = 134      # earlier V2 sit ground clearance


@dataclass(frozen=True)
class Board:
    name: str
    center: tuple
    size: tuple
    above: float
    color: str
    ledger: str
    level: int = 0

    @property
    def outline(self):
        x, y = self.center
        dx, dy = np.asarray(self.size) / 2
        return planar_box(x - dx, y - dy, x + dx, y + dy)


def board_plan():
    # Rear column houses the sink and logic side by side. The two breakouts
    # share a transverse row ahead of it, keeping the underside lugs away
    # from the rolled front thigh. The supply closes the narrow forward end.
    rear_x = 116
    half = (rear_x + BOARD_GAP + 91 + BOARD_GAP + 76) / 2
    rear = -half + rear_x / 2
    breakout = -half + rear_x + BOARD_GAP + 91 / 2
    return (
        Board("Core", (rear, -(112 + BOARD_GAP) / 2), (116, 130), PCB + 21.5,
              "#4e806b", "Core assembly"),
        Board("Logic", (rear, (130 + BOARD_GAP) / 2), (110, 112), PCB + 20,
              "#557f97", "Logic"),
        Board("PDN2", (half - 76 / 2, 0), (76, 142), PCB + 25,
              "#8671a0", "PDN2"),
        Board("Breakout 1", (breakout, -(69 + BOARD_GAP) / 2), (91, 69), 20.6,
              "#a58043", "2 breakouts and supports"),
        Board("Breakout 2", (breakout, (69 + BOARD_GAP) / 2), (91, 69), 20.6,
              "#bd9754", "2 breakouts and supports"),
    )


BOARDS = board_plan()
BOARD_AREA = sum(board.outline.area for board in BOARDS)
FOOTPRINT = unary_union([board.outline for board in BOARDS]).convex_hull
TRAY_HALF_X = PACK_W + 1.5 * FINGER
PACK_X = (PACK_W + FINGER) / 2
# The long-wheelbase reference has a deep Y tray between the motor backs.
# Stock-wheelbase pack and rail positions are derived in stock_frame().
TRAY_X = -(TRAY_HALF_X - PACK_W - FINGER)
TRAY_Y = PACK_L / 2 + RELEASE_TRAVEL
TRAY_X0, TRAY_X1 = TRAY_X - TRAY_HALF_X, TRAY_X + TRAY_HALF_X


def bay_outline(inset=0):
    return FOOTPRINT.buffer(BOARD_EDGE - CORNER - inset, join_style=2).buffer(
        CORNER, quad_segs=6)


HULL = bay_outline()


def rounded_rect(x0, x1, y0, y1, radius):
    return planar_box(x0 + radius, y0 + radius, x1 - radius, y1 - radius).buffer(
        radius, quad_segs=6)


def polydata(points, triangles):
    points = np.asarray(points, dtype=float)
    triangles = np.asarray(triangles, dtype=np.int64)
    vertices = vtk.vtkPoints()
    vertices.SetData(numpy_to_vtk(points, deep=True))
    cells = vtk.vtkCellArray()
    cells.SetData(numpy_to_vtkIdTypeArray(np.arange(len(triangles) + 1) * 3, deep=True),
                  numpy_to_vtkIdTypeArray(triangles.ravel(), deep=True))
    mesh = vtk.vtkPolyData()
    mesh.SetPoints(vertices)
    mesh.SetPolys(cells)
    return mesh


def loft(sections, axis="Z"):
    rings = []
    for profile, z in sections:
        ring = np.asarray(profile.exterior.coords[:-1])
        if not profile.exterior.is_ccw:
            ring = ring[::-1]
        rings.append(np.column_stack((ring, np.full(len(ring), z))))
    n = len(rings[0])
    p = np.vstack(rings)
    if axis == "X":
        p = p[:, [2, 0, 1]]
    top = n * (len(rings) - 1)
    profile = sections[0][0]
    if profile.equals(profile.convex_hull):
        caps = [(0, k, k + 1) for k in range(1, n - 1)]
    else:
        index = {tuple(v): i for i, v in enumerate(rings[0][:, :2])}
        caps = []
        for triangle in constrained_delaunay_triangles(profile).geoms:
            coordinates = list(triangle.exterior.coords[:-1])
            if not triangle.exterior.is_ccw:
                coordinates.reverse()
            caps.append(tuple(index[v] for v in coordinates))
    faces = [(a, c, b) for a, b, c in caps]
    faces += [(top + a, top + b, top + c) for a, b, c in caps]
    for offset in range(0, top, n):
        for i in range(n):
            a, b = offset + i, offset + (i + 1) % n
            faces += [(a, b, n + b), (a, n + b, n + a)]
    return polydata(p, faces)


def extrude(profile, z0, z1, axis="Z"):
    return loft([(profile, z0), (profile, z1)], axis)


def bay_blank(bottom, top):
    # Tangent quarter-round retracts the underside from the leg envelope.
    sections = [(bay_outline(SHOULDER * (1 - math.sin(t))),
                 bottom + SHOULDER * (1 - math.cos(t)))
                for t in np.linspace(0, math.pi / 2, 9)]
    sections.append((HULL, top))
    return loft(sections)


@dataclass
class Part:
    name: str
    mesh: object
    color: str


def slab(name, bounds, z0, z1, radius, color):
    return Part(name, extrude(rounded_rect(*bounds, radius), z0, z1), color)


def ground(robot, pose, name):
    shin = {leg: robot.points(pose, f"{leg}_shin") for leg in LEGS}
    normal = np.array([0., 0., 1.])
    if name == "Sit":
        # Lower common support tangent of the front and rear shin/foot meshes.
        front = np.concatenate((shin["FL"], shin["FR"]))[:, [0, 2]]
        rear = np.concatenate((shin["RL"], shin["RR"]))[:, [0, 2]]
        xz = np.vstack((front, rear))
        for i, j in ConvexHull(xz).simplices:
            if (i < len(front)) == (j < len(front)):
                continue
            dx, dz = xz[j] - xz[i]
            if abs(dx) < 1e-6:
                continue
            n = np.array([-dz, dx]) * np.sign(dx) / math.hypot(dx, dz)
            if np.min((xz - xz[i]) @ n) >= -1e-6:
                normal[[0, 2]] = n
                break
        else:
            raise ValueError("The sit pose has no common lower foot tangent.")
    floor = min(np.min(robot.points(pose, link) @ normal) for link in pose if link != "Body")
    return normal, floor


def motor_spread(robot, stand):
    # One continuous bay needs the board polygon, perimeter walls and one wall
    # thickness of interface space before the inboard fixed-roll motor envelope.
    motor_back = min(np.min(np.abs(robot.points(stand, f"{leg}_rollfixed")[:, 0]))
                     for leg in LEGS)
    return max(0, max(abs(HULL.bounds[0]), HULL.bounds[2]) + WALL - round(motor_back, 2))


def lidars(parts, pack_top, spread):
    # Top study optical datum and normal-mode 2 mm rearward ray clearance.
    seat = pack_top + 2 - 21.5
    x = 165 + spread
    # The mounting circle comes from the study's Ø51 mounting pattern. Run
    # the neck toward the centre so its support clears the rolled carriers.
    parts.append(slab("Sensor bridge", (HULL.bounds[2] - 12, x + 3, -18, 18),
                      DECK - 3, DECK + 3, CORNER, STRUCTURE))
    parts.append(slab("Sensor cradle", (x - 35, x + 9, -18, 18),
                      DECK, seat, SHOULDER, STRUCTURE))
    puck = Point(x - 13, 0).buffer(25.5, quad_segs=12)
    parts.append(Part("Lidar envelope", extrude(puck, seat, seat + 43), RAIL))
    return seat


def extended_model(key, level_ground, spread):
    spec = VARIANTS[key]
    tallest = max(b.above for b in BOARDS)
    zero_pcb_z = SPLIT - tallest - ROOF_AIR
    minimum_belly = min(TOP_BELLY, zero_pcb_z - SINK_H - SINK_AIR - WALL)
    belly_z = level_ground + TUCK_RESERVE if spec.use_tuck_limit else minimum_belly
    pcb_z = belly_z + WALL + SINK_AIR + SINK_H
    mount_z = (pcb_z + tallest + ROOF_AIR + LEAD_DEPTH + SHEET
               if spec.recess else DECK)
    pack_bottom = mount_z + RAIL_STACK
    pack_top = pack_bottom + PACK_H
    shell_top = pcb_z + tallest + ROOF_AIR
    tray_under = mount_z - SHEET
    # A shallow board bay with local underside space for the sink and socket
    # lugs. The lug strip is 8 mm wide at the same 12.6 mm board-edge datum
    # as the top reference. Broad forward floor stays up out of the tuck.
    front_floor = pcb_z - ROOF_AIR - WALL
    shell = Part("Board bay", bay_blank(front_floor, shell_top), STRUCTURE)
    core, _, _, *breakouts = BOARDS
    xmin, ymin, xmax, ymax = HULL.bounds
    rear_edge = core.outline.bounds[2] + BOARD_GAP / 2
    rear_pan = rounded_rect(xmin + WALL, rear_edge, ymin + WALL, ymax - WALL, SHOULDER)
    parts = [shell, Part("Belly pan" if spec.pan else "Sink pocket",
                         extrude(rear_pan, belly_z, front_floor + EDGE),
                         PAN if spec.pan else STRUCTURE)]
    for breakout in breakouts:
        bx, by, _, _ = breakout.outline.bounds
        lug_x = bx + 12.6
        parts.append(slab(f"{breakout.name} lug pocket",
                          (lug_x - 4 - WALL, lug_x + 4 + WALL,
                           by + 11.5 - 4 - WALL, by + 57.5 + 4 + WALL),
                          pcb_z - LUG_H - LUG_AIR - WALL, front_floor + EDGE,
                          CORNER, STRUCTURE))
    parts += [
        slab("Receiver support", (TRAY_X0, TRAY_X1, -TRAY_Y, TRAY_Y),
             shell_top, tray_under, CORNER, STRUCTURE),
        slab("Through tray", (TRAY_X0, TRAY_X1, -TRAY_Y, TRAY_Y),
             tray_under, mount_z, CORNER, DECK_COLOR),
        # Shoulder cheeks end at the fixed body-deck datum. The nose cheek
        # narrows above the electronics roof for thigh and driver access.
        slab("Rear shoulder", (xmin, TRAY_X0, -TRAY_Y, TRAY_Y),
             shell_top, DECK, CORNER, STRUCTURE),
        slab("Front shoulder", (TRAY_X1, xmax, -36, 36),
             shell_top, DECK, CORNER, STRUCTURE),
    ]
    for sign in (-1, 1):
        x = TRAY_X + sign * PACK_X
        parts.append(slab(f"Rail receiver {sign:+}", (x - RAIL_W / 2, x + RAIL_W / 2,
                                           -RAIL_RUN / 2, RAIL_RUN / 2),
                          mount_z, pack_bottom, EDGE, RAIL))
        parts.append(slab(f"Pack {sign:+}", (x - PACK_W / 2, x + PACK_W / 2,
                                           -PACK_L / 2, PACK_L / 2),
                          pack_bottom, pack_top, CORNER, PACK_COLOR))
        # Orange strips locate the assumed pinch zone, inside the pack envelope.
        y = -sign * (PACK_L / 2 - RELEASE_OFFSET)
        for flank in (-1, 1):
            a, b = sorted((x + flank * PACK_W / 2, x + flank * (PACK_W / 2 - EDGE)))
            parts.append(slab("Release marker", (a, b, y - RELEASE_L / 2, y + RELEASE_L / 2),
                              pack_bottom + EDGE, pack_bottom + RELEASE_H, EDGE / 3, LATCH))
    seat = lidars(parts, pack_top, spread)
    floor_inset = SHOULDER - math.sqrt(SHOULDER**2 - (SHOULDER - (pcb_z - front_floor))**2)
    board_floor = bay_outline(floor_inset).buffer(-WALL)
    assert all(board_floor.covers(b.outline) for b in BOARDS)
    return dict(parts=parts, pack_top=pack_top, pack_bottom=pack_bottom, mount_z=mount_z,
                belly_z=belly_z, pcb_z=pcb_z, front_floor=front_floor, pan=rear_pan,
                floor_area=board_floor.area, lidar_seat=seat, spread=spread,
                board_floor=board_floor)


def top_study():
    # The study uses a capsule built around the two roll axes and blocked off
    # at the deck. Keep its pack placement and optical datums before inversion.
    capsule = LineString([(-68, 0), (68, 0)]).buffer(49.25, quad_segs=16)
    capsule = capsule.intersection(planar_box(-120, -49.25, 120, DECK))
    parts = [Part("Top study bay", extrude(capsule, -131.65, 131.65, axis="X"), STRUCTURE),
             slab("Service deck", (-112, 112, -90, 90), DECK - SHEET, DECK, CORNER,
                  DECK_COLOR)]
    for side in (-1, 1):
        x = side * 51.5
        parts.append(slab("Side-on pack", (x - PACK_H / 2, x + PACK_H / 2,
                                          -PACK_L / 2, PACK_L / 2),
                          DECK + 3, DECK + 3 + PACK_W, CORNER, PACK_COLOR))
        inside = x - side * PACK_H / 2
        a, b = sorted((inside, inside - side * 3))
        parts.append(slab("Inward receiver", (a, b, -RAIL_RUN / 2, RAIL_RUN / 2),
                          DECK, DECK + RAIL_W, EDGE, RAIL))
    lidars(parts, DECK + 3 + PACK_W, 0)
    return parts


def front_envelope(robot, posed, stems=("FL_", "FR_"), moving_only=False):
    """Collect triangles once for the stated static poses."""
    surfaces = vtk.vtkAppendPolyData()
    for pose in posed.values():
        for name in robot.meshes:
            if name.startswith(stems) and not (moving_only and name.endswith("rollfixed")):
                mesh = robot.meshes[name]
                cells = vtk_to_numpy(mesh.GetPolys().GetConnectivityArray()).reshape(-1, 3)
                surfaces.AddInputData(polydata(robot.points(pose, name), cells))
    surfaces.Update()
    return surfaces.GetOutput()


def clipped_surface(surface, limits):
    """Extrema include triangle/plane intersections as well as STL vertices."""
    for axis, bound, sign in limits:
        plane = vtk.vtkPlane()
        normal = np.eye(3)[axis] * sign
        plane.SetOrigin(*(np.eye(3)[axis] * bound))
        plane.SetNormal(*normal)
        clip = vtk.vtkClipPolyData()
        clip.SetClipFunction(plane)
        clip.SetInputData(surface)
        clip.Update()
        surface = clip.GetOutput()
    return surface


def clipped_points(surface, limits):
    mesh = clipped_surface(surface, limits)
    return mesh_points(mesh) if mesh.GetNumberOfPoints() else np.empty((0, 3))


def round_inside(profile, radius):
    return profile.buffer(-radius, quad_segs=6).buffer(radius, quad_segs=6).intersection(profile)


def stock_frame(robot, posed):
    bay = LIDAR_BAY
    stand = posed["Stand"]
    fixed = robot.points(stand, "FL_rollfixed")
    back = round(float(fixed[:, 0].min()), 2)
    crown = round(float(fixed[:, 2].max()), 2)
    # Both cases pull rearwards over the standing hip/covers. Their allowed
    # height then gives the forward X limit at the rolled tuck envelope.
    stand_top = max(robot.points(stand, name)[:, 2].max()
                    for name in stand if name != "Body")
    withdrawal_z = round(float(stand_top), 2) + bay.motion_gap
    motion = front_envelope(robot, posed)
    case_y = PACK_W + FINGER / 2 + bay.motion_gap
    there = clipped_points(motion, [(1, -case_y, 1), (1, case_y, -1),
                                    (2, withdrawal_z - bay.motion_gap, 1)])
    pack_front = float(there[:, 0].min() - bay.motion_gap)
    shoulder_width = 2 * np.max(np.abs(robot.points(stand, "Body")[:, 1]))
    hip_x = float(stand["FL_thigh"][0, 3])
    x0 = pack_front + bay.motion_gap
    knee = back - crown                      # one motor radius behind its back
    x2 = bay.seat_x + bay.seat_radius
    nose = hip_x + bay.fascia_offset
    x3 = nose - bay.neck_run
    floor = max(DECK, crown + bay.motion_gap)
    xs = (x0, knee, x2, x3)
    half = shoulder_width / 2
    widths = []
    for start, end in zip(xs, xs[1:]):
        points = clipped_points(motion, [(0, start - bay.motion_gap, 1),
                                         (0, end + bay.motion_gap, -1),
                                         (2, floor - bay.motion_gap, 1)])
        widths.append(min(half, np.min(np.abs(points[:, 1])) - bay.motion_gap))
    # Taper before crossing each verified clearance strip. Retain a straight
    # run for the tray and a short slope the length of one shoulder radius.
    sections = [(x0, widths[0]), (knee - SHOULDER, widths[0]), (knee, widths[1]),
                (x2 - SHOULDER, widths[1]), (x2, widths[2]), (x3, widths[2])]
    profile = round_inside(Polygon([(x, -w) for x, w in sections]
                                   + [(x, w) for x, w in reversed(sections)]), CORNER)
    roof = round_inside(Polygon([(x0, -half), (knee, -half), (x3, -widths[-1]),
                                 (x3, widths[-1]), (knee, half), (x0, half)]), SHOULDER)
    interior = profile.buffer(-WALL, join_style=2)
    return dict(back=back, crown=crown, withdrawal_z=withdrawal_z, pack_front=pack_front,
                bay_floor=floor, bay_plan=profile, bay_roof=roof, bay_inside=interior,
                shoulder_width=shoulder_width, nose=nose, seat_x=bay.seat_x,
                wheelbase=2 * hip_x)


def stock_boards(frame):
    x = frame["back"] - 0.8 - WALL - 0.2  # frame reveal, wall and board land
    core = Board("Core", (-x + 116 / 2, 0), (116, 130), PCB + 21.5,
                 "#4e806b", "Core assembly")
    logic = Board("Logic", (-x + 110 / 2, 0), (110, 112), PCB + 20,
                  "#557f97", "Logic", 1)
    pdn_x = frame["bay_inside"].bounds[0] + LIDAR_BAY.fit_gap + 142 / 2
    pdn = Board("PDN2", (pdn_x, 0), (142, 76), PCB + 25,
                "#8671a0", "PDN2", 2)
    breakouts = tuple(Board(f"Breakout {i + 1}", (x - 69 / 2, 0), (69, 91), 20.6,
                            color, "2 breakouts and supports", i)
                      for i, color in enumerate(("#a58043", "#bd9754")))
    return (core, logic, pdn, *breakouts)


def smoothstep(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def transverse_profile(z, halves):
    left = [(-w, level) for w, level in zip(halves, z)]
    right = [(w, level) for w, level in reversed(tuple(zip(halves, z)))]
    return Polygon(left + right)


def tube_design(frame, nominal, robot, level_ground):
    """Use the moving envelopes to size the pan and a single blended nose relief."""
    gap = LIDAR_BAY.motion_gap
    x_half = frame["back"] - EDGE
    x0, x1 = -x_half, x_half
    n, floor = ground(robot, nominal["Sit"], "Sit")
    sit_stop = (floor + SIT_RESERVE + abs(n[0]) * x_half) / n[2]
    belly = max(level_ground + TUCK_RESERVE, sit_stop)
    envelope = front_envelope(robot, nominal, tuple(f"{leg}_" for leg in LEGS),
                              moving_only=True)
    envelope = clipped_surface(envelope, [(0, x0 - gap, 1), (0, x1 + gap, -1)])

    def band(lo, hi):
        return clipped_points(envelope, [(2, lo - gap, 1), (2, hi + gap, -1)])

    rim = min(TUBE_ROLL_Y + TUBE_RADIUS,
              np.min(np.abs(band(-SHOULDER, 0)[:, 1])) - gap)
    # Full-depth lower passage starts to flare above the baseline breakout
    # lug allowance. A tangent blend reaches the shared roll-axis split.
    flare = belly + SINK_H + SINK_AIR - LUG_H - LUG_AIR
    pts = band(belly, 0)
    s = smoothstep((pts[:, 2] + gap - flare) / -flare)
    keep = s < 1 - 1e-6
    floor_half = np.min((np.abs(pts[keep, 1]) - gap - rim * s[keep]) / (1 - s[keep]))
    z = np.sort(np.r_[np.linspace(belly, flare, 6)[:-1], np.linspace(flare, 0, 25)])
    w = floor_half + (rim - floor_half) * smoothstep((z - flare) / -flare)
    blank = transverse_profile(z, w)
    # Round the floor corners and carry the exact common rim into the crown.
    rounded = round_inside(blank, CORNER)
    outer_pan = unary_union([rounded.intersection(planar_box(-rim, belly, rim, -SHOULDER)),
                            blank.intersection(planar_box(-rim, -SHOULDER, rim, 0))])
    inner_pan = outer_pan.buffer(-WALL)

    # Radius is centred on the two roll axes. Retain an uninterrupted band
    # one shoulder radius wide outside the receiver footprint on each flank.
    radial_y = rim - TUBE_ROLL_Y
    band_y = PACK_X + RAIL_W / 2 + EDGE + TUBE_CROWN_BAND
    mount = TUBE_RADIUS * math.sqrt(1 - ((band_y - TUBE_ROLL_Y) / radial_y)**2)
    mount = min(mount, DECK)
    if mount + RAIL_STACK < frame["withdrawal_z"]:
        raise ValueError("The crown band places the receivers below pack withdrawal clearance.")

    def half_at(level):
        return TUBE_ROLL_Y + radial_y * np.sqrt(1 - (np.asarray(level) / TUBE_RADIUS)**2)

    zc = np.unique(np.r_[np.linspace(0, DECK, 33), mount])
    xr = frame["pack_front"]
    xf = frame["back"] - frame["crown"]
    # The rear crown has no relief. The one quadratic transverse relief starts
    # beyond the packs and picks up the front roll shoulder at xf.
    pts = band(0, DECK)
    pz = np.clip(pts[:, 2] - gap, 0, DECK)
    blend = smoothstep((pts[:, 0] - gap - xr) / (xf - xr)) * (pz / DECK)**2
    extra = half_at(pz) + gap - np.abs(pts[:, 1])
    if np.any((extra > 0) & (blend < 1e-6)):
        raise ValueError("The retained tube crown hits the checked motion envelope.")
    need = (extra > 0) & (blend > 1e-6)
    trim = np.max(extra[need] / blend[need], initial=0)
    rear = transverse_profile(zc, half_at(zc))
    nose_rings = [(transverse_profile(zc, half_at(zc)
                   - trim * smoothstep((x - xr) / (xf - xr)) * (zc / DECK)**2), x)
                  for x in np.r_[np.linspace(xr, xf, 13), x1]]
    nose = nose_rings[-1][0]
    center = frame["pack_front"] - PACK_L / 2
    rx0, rx1 = center - RAIL_RUN / 2 - EDGE, center + RAIL_RUN / 2 + EDGE
    slots = unary_union([planar_box(y - RAIL_W / 2 - EDGE, mount,
                                  y + RAIL_W / 2 + EDGE, DECK + EDGE)
                         for y in (-PACK_X, PACK_X)])
    # Rectangular pockets are open to +Z. The central crown and flank
    # continue past both ends of the pockets.
    parts = [
        Part("Full-length belly pan", extrude(outer_pan, x0, x1, "X"), PAN),
        Part("Aft crown", extrude(rear, x0, rx0, "X"), STRUCTURE),
        Part("Saddle crown", extrude(rear.difference(slots), rx0, rx1, "X"), STRUCTURE),
        Part("Mid crown", extrude(rear, rx1, xr, "X"), STRUCTURE),
        Part("Front crown", loft(nose_rings, "X"), STRUCTURE),
    ]
    # The lowest common PCB plane is set by the heatsink air gap and the core
    # board width against the pan flare. The 1 mm assembly allowance is per side.
    fit_y = 130 / 2 + 1
    cross = inner_pan.intersection(LineString([(fit_y, belly), (fit_y, 0)]))
    low = max(belly + WALL + SINK_AIR + SINK_H, cross.bounds[1])
    length = x1 - x0 - 2 * WALL
    bottom = inner_pan.bounds[1]
    width = inner_pan.intersection(
        LineString([(-rim, bottom + 0.001), (rim, bottom + 0.001)])).length
    return dict(parts=parts, belly=belly, low=low, mount=mount, pan=outer_pan,
                inner_pan=inner_pan, rear=rear, nose=nose, x_half=x_half,
                size=(length, width, inner_pan.bounds[3] - bottom),
                litres=inner_pan.area * length / 1e6, trim=trim,
                band_y=band_y, rim=rim)


def stock_model(key, frame, level_ground, tube=None):
    spec = VARIANTS[key]
    bay = LIDAR_BAY
    boards = stock_boards(frame)
    core, logic, pdn, lower, upper = boards
    # The two rear decks use the existing logic and breakout outlines. The
    # upper socket lug over the lower fuse is the governing interplane stack.
    pitch = max(core.above + ROOF_AIR + ROOF_AIR, lower.above + LUG_H + ROOF_AIR)
    tallest = max(logic.above, upper.above)
    sink_stack = WALL + SINK_AIR + SINK_H
    stack = sink_stack + pitch + tallest + ROOF_AIR + SHEET
    floor_a = min(TOP_BELLY, DECK - LEAD_DEPTH - stack)
    belly_z = level_ground + TUCK_RESERVE if spec.use_tuck_limit else floor_a
    if tube is not None:
        belly_z = tube["belly"]
    low = tube["low"] if tube is not None else belly_z + sink_stack
    upper_z = low + pitch
    roof_z = upper_z + tallest + ROOF_AIR
    # A leaves the terminals above an uninterrupted deck. On the recessed
    # trays the leads exit at the front into the saddle, freeing the 5 mm
    # directly under the receivers.
    mount = max(roof_z + SHEET, frame["withdrawal_z"] - RAIL_STACK) if spec.recess else DECK
    if tube is not None:
        mount = tube["mount"]
    pack_bottom, pack_top = mount + RAIL_STACK, mount + RAIL_STACK + PACK_H
    scan = pack_top + bay.scan_gap
    seat = scan - bay.scan_offset
    front_floor = low - ROOF_AIR - WALL
    main = unary_union([b.outline for b in (core, logic, lower, upper)]).convex_hull
    # 2 mm remains to the motor backs after the side wall and edge setback.
    main = main.buffer(BOARD_EDGE, join_style=2).intersection(
        planar_box(-frame["back"] + 0.8, -112 - WALL, frame["back"] - 0.8, 112 + WALL))
    shell = Part("Board bay", extrude(main.convex_hull, front_floor, roof_z), STRUCTURE)
    # The deep pan ends behind the tucked shin. The part under the forward
    # board only drops at its three underside lug positions.
    sink_end = core.center[0] + SINK_X / 2 + SINK_AIR + WALL
    pan = rounded_rect(main.bounds[0] + 1, sink_end, -core.size[1] / 2 - WALL,
                       core.size[1] / 2 + WALL, SHOULDER)
    parts = [shell, Part("Belly pan" if spec.pan else "Sink pocket",
                         extrude(pan, belly_z, front_floor + EDGE),
                         PAN if spec.pan else STRUCTURE)]
    bx, by, _, _ = lower.outline.bounds
    lug_y = by + 12.6
    parts.append(slab("Socket lug pocket",
                      (bx + 11.5 - 4 - WALL, bx + 57.5 + 4 + WALL,
                       lug_y - 4 - WALL, lug_y + 4 + WALL),
                      low - LUG_H - LUG_AIR - WALL, front_floor + EDGE, CORNER, STRUCTURE))
    # A thin deck extension under both rails. Only the cases continue aft over
    # the motors. The wider shoulder starts forward of the pack envelope.
    pack_x1 = frame["pack_front"]
    pack_x0 = pack_x1 - PACK_L
    pack_x = (pack_x0 + pack_x1) / 2
    rail_x0 = pack_x - RAIL_RUN / 2
    rail_x1 = pack_x + RAIL_RUN / 2
    channel_y = PACK_X + RAIL_W / 2 + WALL
    parts.append(slab("Receiver support", (rail_x0, rail_x1, -channel_y, channel_y),
                      roof_z - EDGE, mount - SHEET, CORNER, STRUCTURE))
    parts.append(slab("Through tray", (rail_x0, rail_x1, -channel_y, channel_y),
                      mount - SHEET, mount, CORNER, DECK_COLOR))
    if tube is not None:
        parts = list(tube["parts"])
    packs = {}
    for side in (-1, 1):
        y = side * PACK_X
        packs[side] = (pack_x0, pack_x1, y - PACK_W / 2, y + PACK_W / 2)
        parts.append(slab(f"Rail receiver {side:+}", (rail_x0, rail_x1,
                          y - RAIL_W / 2, y + RAIL_W / 2),
                          mount, pack_bottom, EDGE, RAIL))
        parts.append(slab(f"Pack {side:+}", packs[side],
                          pack_bottom, pack_top, CORNER, PACK_COLOR))
        for flank in (-1, 1):
            a, b = sorted((y + flank * PACK_W / 2, y + flank * (PACK_W / 2 - EDGE)))
            x = pack_x0 + RELEASE_OFFSET
            parts.append(slab("Release marker", (x - RELEASE_L / 2, x + RELEASE_L / 2, a, b),
                              pack_bottom + EDGE, pack_bottom + RELEASE_H, EDGE / 3, LATCH))

    floor = frame["bay_floor"]
    footprint = frame["bay_plan"]
    x0, _, x1, _ = footprint.bounds
    parts += [
        slab("Lidar bay saddle", (x0, min(bay.seat_x - bay.neck_run, frame["back"] - WALL),
                                 -36, 36), roof_z - EDGE, floor, CORNER, STRUCTURE),
        Part("Lidar bay", extrude(footprint, floor, seat - bay.lid), bay.color),
        Part("Lidar platform lid", extrude(frame["bay_roof"], seat - bay.lid, seat), DECK_COLOR),
        slab("Fascia and neck chase", (x1 - WALL, frame["nose"], -24, 24),
             floor, seat - bay.lid, CORNER, STRUCTURE),
        Part("Lidar envelope", extrude(Point(bay.seat_x, 0).buffer(bay.seat_radius, quad_segs=12),
                                      seat, seat + 43), RAIL),
    ]
    if tube is not None:
        parts = [p for p in parts if p.name != "Lidar bay saddle"]
    inner = frame["bay_inside"]
    ix0, iy0, ix1, iy1 = inner.bounds
    nose_half = min(abs(p[1]) for p in inner.exterior.coords)
    height = seat - bay.lid - (floor + WALL)
    footprint_fit = inner.covers(pdn.outline.buffer(bay.fit_gap, join_style=2))
    board_fit = footprint_fit and height >= pdn.above + 2 * bay.fit_gap
    board_floor = main.buffer(-WALL, join_style=2)
    plan_area = board_floor.area
    savings = logic.outline.area * LOGIC_REDUCTION
    floor_loads = [sum(b.outline.area for b in boards if b.level == level)
                   for level in range(3)]
    floor_areas = [plan_area, plan_area, inner.area]
    if tube is not None:
        cut = LineString([(-tube["rim"], low), (tube["rim"], low)])
        floor_areas[0] = tube["inner_pan"].intersection(cut).length * tube["size"][0]
        joined = unary_union([tube["pan"], tube["nose"]]).buffer(-WALL)
        cut = LineString([(-tube["rim"], upper_z), (tube["rim"], upper_z)])
        floor_areas[1] = joined.intersection(cut).length * tube["size"][0]
        plan_area = floor_areas[0]
        pan = tube["pan"]
        assert roof_z + SHEET <= mount
    return dict(parts=parts, boards=boards, board_floor=board_floor, floor_area=plan_area,
                pcb_z=low, board_z=(low, upper_z, floor + WALL + bay.fit_gap),
                belly_z=belly_z, front_floor=front_floor, pan=pan, mount_z=mount,
                pack_bottom=pack_bottom, pack_top=pack_top, packs=packs, slide_axis="X",
                lidar_seat=seat, scan=scan, spread=0, bay=frame, bay_fit=board_fit,
                bay_size=(ix1 - ix0, 2 * nose_half, height), bay_litres=inner.area * height / 1e6,
                floor_loads=floor_loads, floor_areas=floor_areas, logic_savings=savings,
                tube=tube)


def mesh_points(mesh):
    return vtk_to_numpy(mesh.GetPoints().GetData())


def collision_mesh(mesh, scale=1):
    vertices = np.ascontiguousarray(mesh_points(mesh), dtype=np.float64) * scale
    triangles = vtk_to_numpy(mesh.GetPolys().GetConnectivityArray()).reshape(-1, 3)
    geometry = fcl.BVHModel()
    geometry.beginModel(len(triangles), len(vertices))
    geometry.addSubModel(vertices, np.ascontiguousarray(triangles, dtype=np.int32))
    geometry.endModel()
    return geometry


def collision_object(geometry, points, transform=None):
    vertices = points if transform is None else transform_points(points, transform)
    item = (fcl.CollisionObject(geometry) if transform is None else
            fcl.CollisionObject(geometry, fcl.Transform(transform[:3, :3] / 1000,
                                                        transform[:3, 3])))
    return item, vertices.min(axis=0), vertices.max(axis=0)


def clearance(body, legs):
    # Broad phase uses the transformed mesh's bounding box. Distances and
    # contacts of the remaining pairs are measured on their triangles.
    best = (math.inf, "", "")
    contacts = []
    for part, (a, alo, ahi) in body.items():
        for link, (b, blo, bhi) in legs.items():
            gap = np.maximum(0, np.maximum(alo - bhi, blo - ahi))
            if np.linalg.norm(gap) > best[0]:
                continue
            count = fcl.collide(a, b, fcl.CollisionRequest(), fcl.CollisionResult())
            if count:
                contacts.append((part, link))
                best = (0., part, link)
            elif best[0] > 0:
                distance = fcl.distance(a, b, fcl.DistanceRequest(), fcl.DistanceResult())
                best = min(best, (max(0., distance), part, link))
    return best, contacts


def posed_collision(robot, pose, geometries, stems=LEGS):
    result = {}
    for name, transform in pose.items():
        if name.startswith(stems):
            result[name] = collision_object(geometries[name], mesh_points(robot.meshes[name]),
                                            transform)
    return result


def check_variant(candidate, robot, pp, leg_geometry):
    parts = candidate["parts"]
    floor = np.vstack([mesh_points(part.mesh) for part in parts])
    body = {p.name: collision_object(collision_mesh(p.mesh), mesh_points(p.mesh)) for p in parts
            if p.name != "Release marker"}
    results, grounds = {}, {}
    for name, pose in pp.items():
        legs = posed_collision(robot, pose, leg_geometry)
        # Fixed housings are mounting neighbours. Measure their proximity
        # separately from the moving-leg gap.
        moving = {k: v for k, v in legs.items() if not k.endswith("rollfixed")}
        results[name] = clearance(body, moving)
        if name in ("Stand", "Tuck", "Sit"):
            n, z = ground(robot, pose, name)
            grounds[name] = float(np.min(floor @ n) - z)
        if name == "Stand":
            candidate["fixed"] = clearance(body, {k: v for k, v in legs.items()
                                                    if k.endswith("rollfixed")})
            travel_gaps = []
            for side in (-1, 1):
                if candidate.get("slide_axis") == "X":
                    x0, x1, y0, y1 = candidate["packs"][side]
                    travel_bounds = (x0 - WITHDRAW, x1, y0, y1)
                else:
                    x = TRAY_X + side * PACK_X
                    y0 = -PACK_L / 2 - (WITHDRAW if side > 0 else 0)
                    y1 = PACK_L / 2 + (WITHDRAW if side < 0 else 0)
                    travel_bounds = (x - PACK_W / 2, x + PACK_W / 2, y0, y1)
                travel = slab("Withdrawal path", travel_bounds,
                              candidate["pack_bottom"], candidate["pack_top"], 0.001, RAIL)
                trajectory = {travel.name: collision_object(collision_mesh(travel.mesh),
                                                             mesh_points(travel.mesh))}
                route = {k: v for k, v in body.items()
                         if k not in {f"Pack {side:+}", f"Rail receiver {side:+}"}}
                travel_gaps.append(clearance(trajectory, legs | route))
            candidate["withdrawal"] = travel_gaps
    candidate["ground"] = grounds
    candidate["poses"] = results


def mass_moment(candidate, ledger):
    """Relocate the top study's carried masses on its original weight basis."""
    z = candidate["pcb_z"]
    new_z = {
        "Packs": candidate["pack_top"] - PACK_H / 2,
        "RailReceiver": candidate["mount_z"] + RAIL_STACK / 2,
        "Core assembly": z - 3,                  # as in the ledger, includes sink
        "Logic": z + (PCB + 20) / 2,
        "PDN2": z + (PCB + 25) / 2,
        "2 breakouts and supports": z + 8,        # as in the ledger
        "Lidar": candidate["lidar_seat"] + 32.5,
    }
    if "board_z" in candidate:
        low, high, nose = candidate["board_z"]
        new_z["Logic"] += high - low
        new_z["PDN2"] += nose - low
        new_z["2 breakouts and supports"] += (high - low) / 2
    base = ledger["common"] + ledger["top_body"]
    mass = sum(m for _, m, _ in base)
    base_moment = sum(m * original for _, m, original in base)
    relocated = []
    for name, m, original in ledger["top_body"]:
        key = "RailReceiver" if name.startswith("RailReceiver") else name
        target = new_z.get(key, original)
        if name == "Capsule":
            target += candidate["belly_z"] - TOP_BELLY
        relocated.append(m * (target - original))
    assert math.isclose(2 * PACK_KG, next(m for name, m, _ in base if name == "Packs"))
    delta = sum(relocated) / mass
    return base_moment / mass + delta, delta


def print_numbers(candidates, selected, ledger):
    print("Z and clearances in mm. Electronics area in mm². ΔCoM Z vs packs-on-top ledger.")
    print("| Variant | Pack top | Belly | Stand / tuck / sit | Leg gap | "
          "Lidar bay usable L × W × H | Bay L | Finger lane | ΔCoM Z |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for key in selected:
        if key not in candidates:
            continue
        model = candidates[key]
        extreme = {p: result for p, result in model["poses"].items() if "°" in p}
        worst = min(result[0][0] for result in extreme.values())
        gap = f"{worst:.1f}" if worst > 0 else "contact"
        ground_values = " / ".join(f"{model['ground'][p]:.1f}" for p in ("Stand", "Tuck", "Sit"))
        _, delta = mass_moment(model, ledger)
        bay_size = " × ".join(f"{d:.1f}" for d in model["bay_size"])
        print(f"| {key} | {model['pack_top']:.1f} | {model['belly_z']:.1f} | {ground_values} "
              f"| {gap} | {bay_size} | {model['bay_litres']:.2f} | {FINGER} | {delta:+.2f} |")
    print()
    for key in selected:
        if key not in candidates:
            continue
        model = candidates[key]
        com_z, _ = mass_moment(model, ledger)
        drop = TOP_BELLY - model["belly_z"]
        print(f"{key}  receiver Z {model['mount_z']:+.2f}  ·  deck recess "
              f"{DECK - model['mount_z']:.2f}  ·  belly drop {drop:.2f}  ·  "
              f"CoM Z {com_z:+.2f}  ·  seat Z {model['lidar_seat']:+.2f}  ·  "
              f"level scan Z {model['scan']:+.2f}")
        if model["tube"] is not None:
            tube = model["tube"]
            size = " × ".join(f"{d:.1f}" for d in tube["size"])
            print(f"  Full pan {size} mm · {tube['litres']:.2f} L before contents.")
            print(f"  Saddle retains {TUBE_CROWN_BAND:g} mm of crown between the "
                  "outboard pocket wall and the uncut shoulder at its floor.")
        for name, ((distance, part, link), contacts) in model["poses"].items():
            finding = (", ".join(f"{a} × {b}" for a, b in contacts) if contacts
                       else f"{distance:.2f} mm · {part} to {link}")
            print(f"  {name:<10} {finding}")
        for route, ((gap, _, link), contacts) in zip(("-Y pack → −X", "+Y pack → −X"),
                                                    model["withdrawal"]):
            print(f"  {route}  {gap:.2f} mm during {WITHDRAW} mm stand slide"
                  + (f"  CONTACT {contacts}" if contacts else f"  ·  {link}"))
    sample = candidates[next(key for key in selected if key in candidates)]
    central, upper, forward = sample["floor_areas"]
    lower_load, upper_load, bay_load = sample["floor_loads"]
    today_margin = central + forward - BOARD_AREA
    print(f"\nWheelbase {sample['bay']['wheelbase']:.1f} mm, stock track and joint origins.")
    print(f"PCB levels: lower {lower_load:,.0f}/{central:,.0f} mm²; "
          f"upper {upper_load:,.0f}/{upper:,.0f} mm²; "
          f"raised lidar shelf {bay_load:,.0f}/{forward:,.0f} mm².")
    margin_label = "Lower floor plus forward bay area margin" if sample["tube"] else "One-plane area margin"
    print(f"{margin_label} {today_margin:+,.0f} mm² with today's logic; "
          f"{today_margin + sample['logic_savings']:+,.0f} mm² with the 20% area reduction.")
    fit = ", ".join(key for key, case in candidates.items() if case["bay_fit"])
    print(f"PDN2 clears the bay allowances in {fit or 'no variant'}. "
          "Bay width in the table is the minimum through-width.")
    print(f"Rearward X slides · {RAIL_RUN} mm engagement allowance · {WITHDRAW} mm full-clear travel · "
          f"{FINGER} mm finger lanes · {RELEASE_TRAVEL} mm release stroke allowance.")
    print(f"Unknown release dimensions use a {RELEASE_L} × {RELEASE_H} mm zone centered "
          f"{RELEASE_OFFSET} mm from each exit end. Receiver + slip stack {RAIL_STACK} mm.")
    print("Stand and tuck floors are level. Sit uses the common lower foot tangent. "
          "Roll extremes measure body-to-moving-leg distance with the body free of the ground.")
    print("CoM holds the top study's part masses constant and relocates the packs, receivers, "
          "boards, lidar and lower shell. Connector and cooling detail are unverified.")


# Image layout
PAPER, CARD, INK, MUTED, RULE = "#f7f8f6", "#edf1ef", "#223239", "#536970", "#b7c6c5"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def rgb(hex_color):
    return tuple(int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5))


def write(draw, xy, text, size=20, color=INK, font=SANS, anchor="lt"):
    draw.text(xy, text, font=ImageFont.truetype(font, size), fill=color, anchor=anchor)


def header(draw, title, subtitle, width):
    write(draw, (30, 20), title, 32, font=BOLD)
    write(draw, (31, 64), subtitle, 18, MUTED)
    draw.rounded_rectangle((width - 187, 23, width - 30, 55), radius=8,
                           fill="#e0e8e5")
    write(draw, (width - 108, 39), "massing model", 16, MUTED, MONO, anchor="mm")


def actor(mesh, color, transform=None):
    mapper = vtk.vtkPolyDataMapper()
    if transform is None:
        normals = vtk.vtkPolyDataNormals()
        normals.SetInputData(mesh)
        normals.SplittingOn()
        normals.SetFeatureAngle(48)
        mapper.SetInputConnection(normals.GetOutputPort())
    else:
        mapper.SetInputData(mesh)
    item = vtk.vtkActor()
    item.SetMapper(mapper)
    if transform is not None:
        matrix = vtk.vtkMatrix4x4()
        for i in range(4):
            for j in range(4):
                matrix.SetElement(i, j, transform[i, j])
        item.SetUserMatrix(matrix)
    p = item.GetProperty()
    p.SetColor(*rgb(color))
    p.SetAmbient(0.32)
    p.SetDiffuse(0.67)
    p.SetSpecular(0.12)
    p.SetSpecularPower(28)
    return item


def scene(robot, pose, parts):
    items = []
    for name, mesh in robot.meshes.items():
        if name == "Body":
            if parts is None:
                items.append(actor(mesh, "#a7aba1", pose[name]))
        else:
            kind = name.split("_", 1)[1]
            items.append(actor(mesh, LEG_COLORS[kind], pose[name]))
    if parts is not None:
        items.extend(actor(p.mesh, p.color) for p in parts)
    return items


def comparison(robot, posed, candidates, extended, selected, name, pose_name):
    parts = {"Today": None, "Top": top_study()}
    parts.update({key: model["parts"] for key, model in candidates.items()})
    if name == "side":
        parts[LONG] = extended["parts"]
    scenes = {key: scene(robot, posed[key], body) for key, body in parts.items()}
    # Fit one orthographic camera to the union. Selecting a single variant
    # still uses the same camera, including the same pose and scale.
    bounds = np.array([item.GetBounds() for key, items in scenes.items() if key != "D"
                       for item in items])
    lo = bounds[:, [0, 2, 4]].min(axis=0)
    hi = bounds[:, [1, 3, 5]].max(axis=0)
    center = (lo + hi) / 2
    direction = np.array((0.67, -1., 0.49) if name == "studio" else (0, -1., 0))
    direction /= np.linalg.norm(direction)
    across = np.cross((0, 0, 1), direction)
    across /= np.linalg.norm(across)
    up = np.cross(direction, across)
    width, view_h = 544, 385
    span = hi - lo
    half_fit = max(np.abs(across) @ span * view_h / width, np.abs(up) @ span) / 2
    camera = vtk.vtkCamera()
    camera.ParallelProjectionOn()
    camera.SetPosition(*(center + 1800 * direction))
    camera.SetFocalPoint(*center)
    camera.SetViewUp(*up)
    camera.SetParallelScale(half_fit * 1.045)
    camera.SetClippingRange(800, 2800)

    window = vtk.vtkEGLRenderWindow()
    window.SetOffScreenRendering(1)
    window.SetSize(width, view_h)
    window.SetMultiSamples(4)
    renderer = vtk.vtkRenderer()
    renderer.SetBackground(*rgb(CARD))
    renderer.SetActiveCamera(camera)
    window.AddRenderer(renderer)
    snapshot = vtk.vtkWindowToImageFilter()
    snapshot.SetInput(window)
    snapshot.ReadFrontBufferOff()
    total_w = max(730, 2 * 24 + len(selected) * (width + 12) - 12)
    page = Image.new("RGB", (total_w, 553), PAPER)
    draw = ImageDraw.Draw(page)
    view = "Three-quarter" if name == "studio" else "Side elevation · +X front"
    header(draw, "Tinfox body study", f"{view}  /  {pose_name}  /  common camera and scale", total_w)
    titles = {"Today": "Today", "Top": "Packs-on-top study", LONG: LONG}
    details = {"Today": "Current body mesh", "Top": "Side-on packs  ·  top Z +136.6 mm",
               LONG: "Previous recessed study  ·  one PCB level"}
    for i, key in enumerate(selected):
        x = 24 + i * (width + 12)
        renderer.RemoveAllViewProps()
        for item in scenes[key]:
            renderer.AddActor(item)
        window.Render()
        snapshot.Modified()
        snapshot.Update()
        pixels = vtk_to_numpy(snapshot.GetOutput().GetPointData().GetScalars())
        page.paste(Image.fromarray(pixels.reshape(view_h, width, 3)[::-1]), (x, 145))
        draw.rectangle((x, 98, x + width - 1, 144), fill=CARD)
        draw.line((x, 98, x + width - 1, 98), fill=RULE, width=1)
        if key in candidates:
            model = candidates[key]
            title = f"{key}  {VARIANTS[key].label}"
            detail = f"Pack top Z {model['pack_top']:+.1f}  ·  Belly Z {model['belly_z']:+.1f} mm"
            if key == "D":
                detail += f"  ·  Recess {DECK - model['mount_z']:.1f} mm"
        else:
            title, detail = titles[key], details[key]
        write(draw, (x + 13, 105), title, 21, font=BOLD)
        write(draw, (x + 13, 131), detail, 15, MUTED)
    write(draw, (28, 536), "Exported leg meshes may predate the latest edits.", 14, MUTED)
    window.Finalize()
    page.save(ROOT / "renders" / f"massing_{name}.png", compress_level=3)


def cross_section(mesh, x):
    plane = vtk.vtkPlane()
    plane.SetOrigin(x, 0, 0)
    plane.SetNormal(1, 0, 0)
    cutter = vtk.vtkCutter()
    cutter.SetCutFunction(plane)
    cutter.SetInputData(mesh)
    cutter.Update()
    section = cutter.GetOutput()
    return (MultiPoint(mesh_points(section)[:, 1:]).convex_hull
            if section.GetNumberOfPoints() >= 3 else None)


def polygon(draw, shape, pixel, fill, outline=None):
    if shape.is_empty:
        return
    if shape.geom_type == "Polygon":
        draw.polygon([pixel(*v) for v in shape.exterior.coords], fill=fill, outline=outline)
    elif shape.geom_type == "MultiPolygon":
        for item in shape.geoms:
            polygon(draw, item, pixel, fill, outline)


def tube_sections(candidates, selected):
    keys = [key for key in selected if key in ("Top", "B", "D")]
    panel_w = 455
    width = max(720, 40 + panel_w * len(keys))
    sheet = Image.new("RGB", (width, 585), PAPER)
    draw = ImageDraw.Draw(sheet)
    header(draw, "Tinfox crown and belly sections", "YZ through the packs  /  common scale", width)
    for i, key in enumerate(keys):
        left = 20 + panel_w * i
        draw.rectangle((left, 98, left + panel_w - 10, 550), fill=CARD)
        m = candidates.get(key)
        tube = m["tube"] if m is not None else None
        station = -51.5 if m is None else sum(m["packs"][1][:2]) / 2
        title = "First packs-on-top study" if m is None else f"{key}  {VARIANTS[key].label}"
        write(draw, (left + 14, 111), title, 19, font=BOLD)
        write(draw, (left + 14, 143), f"X {station:+.1f} mm", 14, MUTED, MONO)

        def yz(y, z):
            return left + 228 + 1.34 * y, 376 - 1.35 * z

        for tick in (-50, 0, 50, 100, 150):
            y = yz(0, tick)[1]
            draw.line((left + 47, y, left + panel_w - 29, y), fill=RULE)
            write(draw, (left + 12, y), f"{tick:+}", 12, MUTED, MONO, anchor="lm")
        walls = {"Top study bay", "Board bay", "Sink pocket", "Belly pan",
                 "Full-length belly pan", "Saddle crown", "Aft crown", "Mid crown", "Front crown"}
        parts = top_study() if m is None else m["parts"]
        cuts = [(p, cross_section(p.mesh, station)) for p in parts]
        cuts = [(p, s) for p, s in cuts if s is not None]
        # Convex section probing fills recesses, so use D's generating YZ
        # profile at the rail station where its saddle actually opens.
        if tube:
            cap = tube["rear"]
            for side in (-1, 1):
                y = side * PACK_X
                outer = RAIL_W / 2 + EDGE
                cap = cap.difference(planar_box(y - outer, m["mount_z"], y + outer, DECK + EDGE))
            skin = tube["pan"].union(cap)
        else:
            skin = unary_union([s for p, s in cuts if p.name in walls])
        polygon(draw, skin, yz, STRUCTURE)
        polygon(draw, skin.buffer(-WALL), yz, "#e2e9e6")
        for p, s in cuts:
            if p.name not in walls:
                polygon(draw, s, yz, p.color, STRUCTURE)
        if m:
            for board in m["boards"]:
                a, y0, b, y1 = board.outline.bounds
                if a <= station <= b:
                    z = m["board_z"][board.level]
                    polygon(draw, planar_box(y0, z, y1, z + board.above), yz, board.color, INK)
                    write(draw, yz((y0 + y1) / 2, z + board.above / 2), board.name, 13,
                          "#ffffff", BOLD, anchor="mm")
            z = m["pcb_z"]
            polygon(draw, planar_box(-SINK_Y / 2, z - SINK_H, SINK_Y / 2, z), yz,
                    "#879b9d", STRUCTURE)
            write(draw, yz(0, z - SINK_H / 2), "Sink", 12, INK, anchor="mm")
            for side in (-1, 1):
                write(draw, yz(side * PACK_X, (m["pack_top"] + m["pack_bottom"]) / 2),
                      "Inverted pack", 14, "#ffffff", BOLD, anchor="mm")
        else:
            write(draw, yz(0, DECK + 46), "Side-on pack", 15, "#ffffff", BOLD, anchor="mm")
        if tube:
            y_floor = m["mount_z"]
            draw.line((yz(82, y_floor), yz(122, y_floor)), fill=PACK_COLOR, width=2)
            write(draw, yz(92, y_floor - 8), "Saddle floor", 12, PACK_COLOR)
            write(draw, (left + 13, 490), f"Continuous pan between motor backs  ·  {tube['litres']:.2f} L",
                  15, INK)
            size = " × ".join(f"{d:.1f}" for d in tube["size"])
            write(draw, (left + 13, 522), f"{size} mm clear envelope", 14, MUTED, MONO)
        elif m:
            write(draw, (left + 13, 489), "Recessed receiver tray", 15, INK)
            write(draw, (left + 13, 522), "Below it, the local sink pocket", 14, MUTED)
        else:
            write(draw, (left + 13, 489), "Roll-centred capsule and flat service deck", 15, INK)
    write(draw, (23, 563), "Exported leg meshes may predate the latest edits.", 14, MUTED)
    sheet.save(ROOT / "renders/massing_section.png", compress_level=3)


def section_sheet(candidates, selected):
    selected = [key for key in selected if key in candidates]
    if not selected:
        return
    panel_w = 496
    width = max(775, 40 + panel_w * len(selected))
    sheet = Image.new("RGB", (width, 732), PAPER)
    draw = ImageDraw.Draw(sheet)
    header(draw, "Tinfox pack and lidar sections",
           "Stock wheelbase  /  common scale across body variants", width)
    for i, key in enumerate(selected):
        c = candidates[key]
        left = 20 + panel_w * i
        draw.rectangle((left, 98, left + panel_w - 12, 700), fill=CARD)
        write(draw, (left + 14, 110), f"{key}  {VARIANTS[key].label}", 21, font=BOLD)
        sample = c["packs"][1]
        station = (sample[0] + sample[1]) / 2
        write(draw, (left + 14, 142), f"YZ at X {station:+.1f}  /  through both packs", 14, MUTED)

        def yz(y, z):
            return left + 238 + 1.35 * y, 364 - 1.28 * z

        for z in (-50, 0, 50, 100, 150):
            y = yz(0, z)[1]
            draw.line((left + 58, y, left + panel_w - 32, y), fill=RULE)
            write(draw, (left + 17, y), f"{z:+}", 12, MUTED, MONO, anchor="lm")
        cut_parts = [(p, cross_section(p.mesh, station)) for p in c["parts"]]
        wall_names = {"Board bay", "Sink pocket", "Belly pan"}
        skin = unary_union([s for p, s in cut_parts if s is not None and p.name in wall_names])
        inside = skin.buffer(-WALL)
        polygon(draw, skin, yz, PAN if VARIANTS[key].pan else STRUCTURE)
        polygon(draw, inside, yz, "#e2e9e6")
        for p, s in cut_parts:
            if s is not None and p.name not in wall_names:
                polygon(draw, s, yz, p.color, STRUCTURE)
        for b in c["boards"]:
            x0, y0, x1, y1 = b.outline.bounds
            if x0 <= station <= x1:
                z = c["board_z"][b.level]
                polygon(draw, planar_box(y0, z, y1, z + b.above), yz, b.color, INK)
                write(draw, yz((y0 + y1) / 2, z + b.above / 2),
                      b.name, 13, "#ffffff", BOLD, anchor="mm")
        z = c["pcb_z"]
        polygon(draw, planar_box(-SINK_Y / 2, z - SINK_H, SINK_Y / 2, z),
                yz, "#879b9d", STRUCTURE)
        write(draw, yz(0, z - SINK_H / 2), "Sink", 13, INK, anchor="mm")
        for s in (-1, 1):
            write(draw, yz(s * PACK_X, (c["pack_top"] + c["pack_bottom"]) / 2),
                  "Inverted", 14, "#ffffff", BOLD, anchor="mm")

        write(draw, (left + 14, 469), "XZ centerline  /  bay and proposed board fit", 14, MUTED)

        def xz(x, z):
            return left + 147 + 1.17 * x, 653 - 0.92 * z

        frame = c["bay"]
        x0, _, x1, _ = frame["bay_plan"].bounds
        floor = frame["bay_floor"]
        seat = c["lidar_seat"]
        front = frame["nose"]
        # Show the hollow bay, removable roof, and central chase at true height.
        polygon(draw, planar_box(x0, floor, x1, seat), xz, LIDAR_BAY.color, STRUCTURE)
        polygon(draw, planar_box(x0 + WALL, floor + WALL, x1 - WALL,
                                 seat - LIDAR_BAY.lid), xz, PAPER, RULE)
        polygon(draw, planar_box(x1, floor, front, seat - LIDAR_BAY.lid), xz, STRUCTURE)
        sx = frame["seat_x"]
        rm = LIDAR_BAY.seat_radius
        polygon(draw, planar_box(sx - rm, seat, sx + rm, seat + 43), xz, RAIL)
        # The scan plane extends above the projected packs for a rearward ray.
        draw.line((xz(sample[0], c["scan"]), xz(front, c["scan"])), fill=PACK_COLOR, width=1)
        write(draw, xz(sample[0], c["scan"] + 3), "Level scan", 12, PACK_COLOR, anchor="lb")
        polygon(draw, planar_box(sample[0], c["pack_bottom"], sample[1], c["pack_top"]),
                xz, None, PACK_COLOR)
        write(draw, xz((sample[0] + sample[1]) / 2, c["pack_bottom"] + 39),
              "Pack projection", 12, PACK_COLOR, anchor="mm")
        pdn = next(b for b in c["boards"] if b.level == 2)
        bx0, _, bx1, _ = pdn.outline.bounds
        bz = c["board_z"][2]
        polygon(draw, planar_box(bx0, bz, bx1, bz + pdn.above), xz, pdn.color, INK)
        write(draw, xz((bx0 + bx1) / 2, bz + pdn.above / 2),
              "PDN2 fit" if c["bay_fit"] else "PDN2 conflict", 13, "#ffffff",
              BOLD, anchor="mm")
        write(draw, (left + 15, 675), f"Seat Z {seat:+.1f}  /  bay {c['bay_litres']:.2f} L",
              15, MUTED, MONO)
    write(draw, (25, 711), "Exported leg meshes may predate the latest edits. The PDN2 placement is a fit proposal.",
          14, MUTED)
    sheet.save(ROOT / "renders/massing_section.png", compress_level=3)


def plan_sheet(candidate, robot, stand):
    c = candidate
    frame = c["bay"]
    width, height = 1250, 700
    image = Image.new("RGB", (width, height), PAPER)
    draw = ImageDraw.Draw(image)
    header(draw, "Tinfox bay and board plan", "Common to A, B and C  /  +X forward", width)
    draw.rectangle((20, 98, 815, 661), fill=CARD)
    draw.rectangle((827, 98, 1230, 661), fill=CARD)

    def xy(x, y):
        return 410 + 1.35 * x, 382 - 1.62 * y

    for name in stand:
        if not name.endswith(("rollfixed", "carrier")):
            continue
        points = robot.points(stand, name)[:, :2]
        outline = MultiPoint(points[ConvexHull(points).vertices]).convex_hull
        polygon(draw, outline, xy, "#d4dcda", "#acbdbc")

    draw.line((xy(-148, 0), xy(293, 0)), fill=RULE)
    polygon(draw, c["board_floor"], xy, "#f1f3ee", RULE)
    polygon(draw, frame["bay_roof"], xy, "#dfe7d8", "#9cae9c")
    polygon(draw, frame["bay_inside"], xy, "#bfceb8", "#849c83")

    def dashed(outline, pixel, color):
        points = [pixel(*v) for v in outline.exterior.coords]
        for a, b in zip(points, points[1:]):
            start = np.asarray(a)
            delta = np.asarray(b) - start
            length = np.linalg.norm(delta)
            for u in np.arange(0, length, 10):
                draw.line(tuple(start + delta * u / length)
                          + tuple(start + delta * min(length, u + 6) / length),
                          fill=color, width=2)

    for side, limits in c["packs"].items():
        x0, x1, y0, y1 = limits
        pack = planar_box(x0, y0, x1, y1)
        polygon(draw, pack, xy, "#efe0d4", PACK_COLOR)
        y = (y0 + y1) / 2
        start, end = xy(x0, y), xy(x0 - 43, y)
        draw.line((start, end), fill=PACK_COLOR, width=3)
        draw.polygon((end, (end[0] + 10, end[1] - 5), (end[0] + 10, end[1] + 5)),
                     fill=PACK_COLOR)
        for flank in (-1, 1):
            edge = y0 if flank < 0 else y1
            a, b = sorted((edge, edge + flank * FINGER))
            x = x0 + RELEASE_OFFSET
            polygon(draw, planar_box(x - RELEASE_L / 2, a, x + RELEASE_L / 2, b), xy, LATCH)
    pdn = next(b for b in c["boards"] if b.level == 2)
    polygon(draw, pdn.outline, xy, pdn.color)
    write(draw, xy(pdn.outline.bounds[2] - 56, -9),
          "PDN2 fit" if c["bay_fit"] else "PDN2 conflict", 15, "#ffffff", BOLD, anchor="mm")
    for b in c["boards"]:
        x0, y0, x1, y1 = b.outline.bounds
        if b.level == 0:
            dashed(b.outline, xy, b.color)
            if b.name == "Core":
                write(draw, xy((x0 + x1) / 2, y0 - 4), "Core · lower", 13,
                      b.color, BOLD, anchor="mt")
        elif b.level == 1:
            polygon(draw, b.outline, xy, None, b.color)
            if b.name == "Logic":
                write(draw, xy((x0 + x1) / 2, y1 - 14), "Logic · upper", 13,
                      b.color, BOLD, anchor="mm")
    breakout = next(b for b in c["boards"] if b.name == "Breakout 1")
    bx, by, _, _ = breakout.outline.bounds
    bx += breakout.size[0] / 2
    draw.line((xy(bx, by), xy(bx, by - 34)), fill=INK)
    write(draw, xy(bx, by - 38), "Breakouts ×2 · lower and upper", 13, INK, BOLD, anchor="mt")
    seat = Point(frame["seat_x"], 0).buffer(LIDAR_BAY.seat_radius, quad_segs=9)
    dashed(seat, xy, RAIL)
    draw.line((xy(-139, 169), xy(291, 169)), fill=RULE)
    write(draw, xy(-137, 162), "WORKING PLAN", 14, MUTED, MONO)
    write(draw, xy(287, 162), "FRONT →", 14, MUTED, MONO, anchor="rt")
    write(draw, (34, 631), "Dashed boards are on the lower body level. Orange zones mark finger access.",
          15, MUTED)

    right = 844
    write(draw, (right, 117), "Forward lidar bay", 24, font=BOLD)
    write(draw, (right, 157), "Removable lid at the lidar seat", 16, MUTED)
    write(draw, (right, 186), f"{frame['shoulder_width']:.0f} mm lid width at the shoulders",
          16, INK)
    write(draw, (right, 216), "Thigh envelope narrows the floor forward.", 15, MUTED)
    write(draw, (right, 240), "Front chase reserves the head and neck.", 15, MUTED)
    write(draw, (right, 264), "PDN2 envelope clears the wider span." if c["bay_fit"]
          else "PDN2 envelope conflicts with the bay.", 15, MUTED)
    draw.line((right, 298, 1210, 298), fill=RULE)
    write(draw, (right, 315), "Board area by level", 20, font=BOLD)
    for j, level in enumerate(("Lower body", "Upper body", "Raised bay")):
        y = 353 + j * 38
        write(draw, (right, y), level, 16, INK)
        write(draw, (1209, y), f"{c['floor_loads'][j]:,.0f} / {c['floor_areas'][j]:,.0f}",
              16, MUTED, MONO, anchor="rt")
    write(draw, (right, 479), "Bare board / usable floor in mm²", 15, MUTED)
    draw.line((right, 506, 1210, 506), fill=RULE)
    write(draw, (right, 524), "One-plane area shortfall", 20, font=BOLD)
    short = BOARD_AREA - c["floor_areas"][0] - c["floor_areas"][2]
    write(draw, (right, 563), f"{short:,.0f} mm² with today's logic board", 16, INK)
    write(draw, (right, 593), f"{short - c['logic_savings']:,.0f} mm² after the 20% logic area cut",
          16, INK)
    write(draw, (25, 675), "Exported leg meshes may predate the latest edits. Boards show massing envelopes.",
          14, MUTED)
    image.save(ROOT / "renders/massing_plan.png", compress_level=3)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variant", choices=("tube", "all", "today", "top", *VARIANTS),
                        default="tube", help="choose comparison panels (default: Top, B and D)")
    parser.add_argument("--pose", choices=("stand", "tuck", "sit", "stand-in", "stand-out",
                                          "tuck-in", "tuck-out"), default="stand")
    parser.add_argument("--numbers-only", action="store_true", help="skip PNG output")
    args = parser.parse_args()
    robot = Robot()
    angles = poses()
    nominal = {name: robot.pose(q) for name, q in angles.items()}
    frame = stock_frame(robot, nominal)
    _, tuck_ground = ground(robot, nominal["Tuck"], "Tuck")
    tube = tube_design(frame, nominal, robot, tuck_ground)
    candidates = {key: stock_model(key, frame, tuck_ground, tube if key == "D" else None)
                  for key in VARIANTS}
    labels = {"today": "Today", "top": "Top"}
    if args.variant == "tube":
        selected = ["Top", "B", "D"]
    elif args.variant == "all":
        selected = list(labels.values()) + list(VARIANTS)
    else:
        selected = [labels.get(args.variant, args.variant)]
    if any(key in candidates for key in selected):
        collision_models = {n: collision_mesh(mesh, 1000) for n, mesh in robot.meshes.items()
                            if n != "Body"}
        for key in selected:
            if key in candidates:
                check_variant(candidates[key], robot, nominal, collision_models)
        ledger = json.loads((ROOT / "scratch/top/mass.json").read_text())
        print_numbers(candidates, selected, ledger)
    if args.numbers_only:
        return
    pose_name = {
        "stand-in": "Stand -62°", "stand-out": "Stand +62°",
        "tuck-in": "Tuck -62°", "tuck-out": "Tuck +62°",
    }.get(args.pose, args.pose.capitalize())
    spread = motor_spread(robot, nominal["Stand"])
    extended = extended_model("B", tuck_ground, spread)
    posed = dict.fromkeys(list(labels.values()) + list(VARIANTS), nominal[pose_name])
    posed[LONG] = robot.pose(angles[pose_name], spread)
    comparison(robot, posed, candidates, extended, selected, "studio", pose_name)
    side_selected = selected + [LONG] if args.variant == "all" else selected
    comparison(robot, posed, candidates, extended, side_selected, "side", pose_name)
    if args.variant in ("tube", "all", "D", "top"):
        tube_sections(candidates, selected)
    else:
        section_sheet(candidates, selected)
    if args.variant == "all":
        plan_sheet(candidates["B"], robot, nominal["Stand"])


if __name__ == "__main__":
    main()
