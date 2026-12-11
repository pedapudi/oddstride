#!/usr/bin/env python3
"""Measure material between the openings of the proposed structural parts."""
import csv
from dataclasses import dataclass
from functools import cache
import itertools
import json
import math

import numpy as np
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import nearest_points
import trimesh

from check import inspect
from model import CAD, FRAME_REVISION, HERE
from tinfox_params import evaluate


@dataclass(frozen=True)
class View:
    title: str
    part: str
    axis: int
    levels: tuple
    t: float


VIEWS = (
    View("Floor", "floor", 2, (-48.9125, -50.45, -47.375), 3.175),
    View("Deck blank", "deck", 2, (50.8375, 49.30, 52.375), 3.175),
    View("Deck tongue", "deck", 2, (69.3375, 67.80, 70.875), 3.175),
    View("Spine", "spine", 2, (64.575, 61.45, 67.70), 6.35),
    View("Front wall", "wall_front", 0, (172.5, 173.75, 160.65), 14),
    View("Rear wall", "wall_rear", 0, (172.5, 173.75, 161.95), 12.7),
    View("Front floor lap", "wall_front", 2, (-46.475, -47.275), 14),
    View("Rear floor lap", "wall_rear", 2, (-46.475, -47.275), 12.7),
    View("Front upper lap", "wall_front", 2, (60.55, 61.35), 14),
    View("Rear upper lap", "wall_rear", 2, (48.40, 49.20), 12.7),
    View("Stop working wings", "stop", 0, (195.6, 196.0, 205.20), 11.4),
    View("Stop mounting rib", "stop", 0, (175.0, 173.85, 190.0), 31.45),
)

WINDOW_CENTRES = {"Link window": (-78.5, -39), "Output posts": (-52.5, 20),
                  "Aux fuse": (-36.5, -33), "Brake fuse": (16, 45),
                  "Battery minus / brake": (61.5, 25.5), "Battery plus": (56, -31),
                  "Air window": (4, 5), "Camera cable slot": (146.4, 0)}


@cache
def mesh_for(revision, part):
    path = CAD / f"web-audit-{revision}-{part}.stl"
    model = CAD / f"{revision}_{part}.sc"
    if not path.exists() or path.stat().st_mtime < model.stat().st_mtime:
        inspect(model, "file.export", {"path": str(path), "chord": .025})
    mesh = trimesh.load_mesh(path)
    if not mesh.is_watertight:
        raise ValueError(f"{model.name} did not export as a closed mesh")
    return mesh


def outline(revision, view, level):
    axis = np.eye(3)[view.axis]
    cut = mesh_for(revision, view.part).section(plane_normal=axis, plane_origin=axis*level)
    polygons = [Polygon(np.delete(path, view.axis, axis=1)).buffer(0) for path in cut.discrete]
    # Empty space is inside an odd number of boundary loops.
    sheet = Polygon()
    for polygon in polygons:
        sheet = sheet.symmetric_difference(polygon)
    return sheet if sheet.geom_type == "Polygon" else max(sheet.geoms, key=lambda part: part.area)


@cache
def drills(revision, part):
    env, items = {}, []
    recipe = json.loads((CAD / f"{revision}_{part}.json").read_text())["commands"]
    for entry in recipe:
        p = entry["params"]
        if entry["command"] == "parameters.add":
            env[p["name"]] = evaluate(p["expression"], env)
        if entry["command"] != "solid.cylinder" or p.get("operation") != "cut":
            continue
        axis = "XYZ".index(p["axis"])
        base = [evaluate(value, env) for value in p["base"]]
        dia = evaluate(p["diameter"], env)
        end = base[axis] + evaluate(p["height"], env)
        items.append((p["name"], axis, base, end, dia))
    return items


def nominal_fastener(name, diameter):
    if "Dowel" in name or "Sleeve" in name or "Pass" in name or "Hole" in name and diameter > 5:
        return None
    if name.startswith(("PostHole", "SpineHole", "FrameHole", "FloorTap", "TopTap",
                        "BrowTap", "HipTap", "StopTap", "TongueTap", "ScrewHole", "ScrewCbore")):
        return 4
    if name.startswith(("CoreStandoff", "BellyTap", "TunnelTap", "LidTap", "DockTap",
                        "ResistorTap", "Pdn2Hang")):
        return 3
    return None


def boundary_features(revision, view, sheet):
    # Identify service notches that are part of the outside contour.
    if view.title == "Floor":
        end_a, start_b = (17.5, 25.5) if revision == "Flow" else (16.5, 26.5)
        regions = {"Harness exit A": box(-11.01, -64.01, end_a+.01, -46.9),
                   "Harness exit B": box(start_b-.01, -64.01, 61.51, -46.9)}
    elif view.title == "Deck blank":
        regions = {"Open battery-wire seat": box(-66, 34.6, -55.9, 51.4)}
    elif view.title in ("Front wall", "Rear wall"):
        regions = {"Left roll window": box(21, -30, 45, 35),
                   "Right roll window": box(-45, -30, -21, 35)}
    elif view.title == "Spine" and revision != "Flow":
        regions = {"Power button relief": box(24.9, -8.67, 29, 8.67)}
    else:
        regions = {}
    exterior = sheet.exterior
    cuts = {name: (exterior.intersection(region), "open cut", None, None)
            for name, region in regions.items()}
    for region in regions.values():
        exterior = exterior.difference(region)
    return exterior, {name: values for name, values in cuts.items() if not values[0].is_empty}


def openings(revision, view, level, sheet):
    _, features = boundary_features(revision, view, sheet)
    rings = [LineString(ring) for ring in sheet.interiors]
    used = set()
    for name, axis, base, end, diameter in drills(revision, view.part):
        if axis != view.axis or not base[axis] < level < end:
            continue
        center = Point(*(base[i] for i in range(3) if i != axis))
        labels = [i for i, ring in enumerate(rings) if Polygon(ring).covers(center)]
        if labels:
            index = labels[0]
            # Attribute the section to its larger concentric opening where
            # the pilot and its counterbore are active in the same plane.
            ring = rings[index]
            previous = [key for key, value in features.items() if value[0] is ring]
            if previous and features[previous[0]][3] >= diameter:
                continue
            for key in previous:
                features.pop(key)
            used.add(index)
            features[name] = (ring, "hole", center, diameter)
        elif not Polygon(sheet.exterior).covers(center) and center.distance(sheet.exterior) <= diameter/2+.25:
            features[name] = (center.buffer(diameter/2).boundary, "breakout", center, diameter)
    for i, ring in enumerate(rings):
        if i in used:
            continue
        center = Polygon(ring).centroid
        name = min(WINDOW_CENTRES, key=lambda n: Point(WINDOW_CENTRES[n]).distance(center)) if view.title=="Floor" else f"section opening at {center.x:.1f}, {center.y:.1f}"
        features[name] = (ring, "cutout", None, None)
    return features


def measurement(view, level, label, a, b, x, y):
    first, second = x[0], y[0]
    near_a, near_b = nearest_points(first, second)
    gap = first.distance(second)
    if label == "feature to outline" and x[1] == "breakout":
        gap = 0
    return {"view": view.title, "part": view.part, "t_mm": view.t,
            "axis": "XYZ"[view.axis], "station_mm": level, "check": label,
            "feature_a": a, "feature_b": b, "gap_mm": round(gap, 3),
            "a_u_mm": round(near_a.x, 3), "a_v_mm": round(near_a.y, 3),
            "b_u_mm": round(near_b.x, 3), "b_v_mm": round(near_b.y, 3),
            "centre_to_edge_mm": "", "hole_dia_mm": x[3] or "",
            "nominal_fastener_mm": "", "E_over_fastener_d": "", "E_over_hole_d": ""}


def edge_distance(row, name, hole, edge):
    if hole[2] is not None:
        center_distance = hole[2].distance(edge)
        row["centre_to_edge_mm"] = round(center_distance, 3)
        row["E_over_hole_d"] = round(center_distance/hole[3], 3)
        nominal = nominal_fastener(name, hole[3])
        if nominal:
            row["nominal_fastener_mm"] = nominal
            row["E_over_fastener_d"] = round(center_distance/nominal, 3)


def measure_plate(revision, view, level):
    sheet = outline(revision, view, level)
    features = openings(revision, view, level, sheet)
    for a, x in features.items():
        row = measurement(view, level, "feature to outline", a, "Outer edge", x,
                          (sheet.exterior, "", None, None))
        if x[1] == "open cut":
            row["check"] = "intentional opening into outline"
        edge_distance(row, a, x, sheet.exterior)
        yield row
    for (a, x), (b, y) in itertools.combinations(features.items(), 2):
        # All pairs are retained, including those far apart.
        if x[2] is None and y[2] is not None:
            a, b, x, y = b, a, y, x
        row = measurement(view, level, "opening pair", a, b, x, y)
        if x[2] is not None and y[2] is None:
            edge_distance(row, a, x, y[0])
        yield row


def necks(revision):
    # Probe the gross section across the part at the relevant neck station.
    for title, station, start, end, label in (
        ("Spine", 64.575, (100,-30), (100,30), "Spine waist"),
        ("Front wall", 172.5, (-50,0), (50,0), "Front waist"),
        ("Rear wall", 172.5, (-50,0), (50,0), "Rear waist"),
        ("Floor", -48.9125, (16,-54.5), (27,-54.5), "Standoff tab, gross"),
        ("Deck tongue", 69.3375, (26,-25), (26,25), "Tongue"),
        ("Deck blank", 50.8375, (-46,-70), (-46,-38), "PDN2 ear"),
        ("Stop mounting rib", 180, (-10,0), (10,0), "Stop rib"),
    ):
        view = next(view for view in VIEWS if view.title == title)
        sheet = outline(revision, view, station)
        segment = Polygon(sheet.exterior).intersection(LineString([start, end]))
        a, b = segment.coords[0], segment.coords[-1]
        row = measurement(view, station, "gross neck", label, "Opposite edge", (Point(a), "", None, None), (Point(b), "", None, None))
        yield row


def status(row):
    gap = row["gap_mm"]
    if row["check"].startswith("intentional"):
        return "intentional open connection"
    if gap < .79:
        return "below CNC guide"
    if row["E_over_fastener_d"] != "" and row["E_over_fastener_d"] < 1.5:
        return "below bolt edge-distance screen"
    if gap < 2 or row["E_over_fastener_d"] != "" and row["E_over_fastener_d"] < 2:
        return "borderline"
    return "above geometric screens"


def audit():
    rows = []
    for rev in ("Flow", FRAME_REVISION):
        batch = [row for view in VIEWS for level in view.levels for row in measure_plate(rev, view, level)]
        batch.extend(necks(rev))
        rows.extend({"revision": rev, **row, "geometric_screen": status(row)} for row in batch)
    with (HERE / "thin-sections.csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return rows


def draw_plans(rows):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    navy, accent, attention = "#193043", "#237592", "#a74e22"
    fig, axes = plt.subplots(3, 2, figsize=(15, 13.4), facecolor="#f2f5f8")
    fig.subplots_adjust(left=.055, right=.965, top=.895, bottom=.09, hspace=.38, wspace=.19)
    fig.text(.055, .965, "Tinfox frame  |  Where the metal is thinnest", fontsize=26, color=navy, weight="bold")
    fig.text(.055, .935, "Web revision · Widths in millimetres · Section widths are measured between cut edges", fontsize=12, color=navy)
    targets = {
        "Floor": (("FrameDowel11", "Outer edge", "End dowel", (.89, .89)),
                  ("CoreStandoff5", "Brake fuse", "Fuse to standoff", (.62, .96)),
                  ("CoreStandoff1", "Harness exit B", "Standoff near exit", (.78, .10)),
                  ("Standoff tab, gross", "Opposite edge", "Tab", (.32, .12))),
        "Deck blank": (("FrameDowel1", "Outer edge", "Rear dowel", (.17, .85)),
                       ("PDN2 ear", "Opposite edge", "PDN2 ear", (.73, .12))),
        "Deck tongue": (("SpineHole2", "Outer edge", "Tongue screw", (.81, .85)),
                        ("Tongue", "Opposite edge", "Tongue neck", (.52, .23))),
        "Spine": (("PostDowel1", "Outer edge", "Front dowel", (.77, .91)),
                  ("TongueTap0", "Outer edge", "Rear tap", (.16, .12)),
                  ("Spine waist", "Opposite edge", "Waist", (.53, .90))),
        "Front wall": (("BrowTap1", "Outer edge", "Brow top land", (.66, .91)),
                       ("Front waist", "Opposite edge", "Waist", (.10, .52))),
        "Rear wall": (("HipSleeveSeat1", "Right roll window", "Sleeve to window", (.84, .83)),
                      ("Rear waist", "Opposite edge", "Waist", (.12, .47))),
        "Stop working wings": (("ScrewCbore0", "Outer edge", "Under screw head", (.84, .16)),
                               ("Stop rib", "Opposite edge", "Rib", (.75, .56))),
    }

    def paint(axis, poly):
        points = np.asarray(poly.exterior.coords)
        axis.fill(*points.T, facecolor="#c5d5df", edgecolor=navy, linewidth=.85)
        for ring in poly.interiors:
            axis.fill(*np.asarray(ring.coords).T, facecolor="#f2f5f8", edgecolor=navy, linewidth=.7)

    def draw_mark(axis, title, spec):
        a,b,label,location = spec
        matches = [r for r in rows if r["revision"]==FRAME_REVISION and {r["feature_a"],r["feature_b"]}=={a,b}
                   and (r["view"]==title or r["check"]=="gross neck")]
        if not matches:
            raise RuntimeError(f"Missing figure dimension {a} to {b}")
        shortest = min(matches,key=lambda r:r["gap_mm"])
        r = shortest
        color = attention if r["geometric_screen"]!="above geometric screens" else accent
        p,q = (r["a_u_mm"],r["a_v_mm"]), (r["b_u_mm"],r["b_v_mm"])
        point = (np.array(p)+np.array(q))/2
        axis.plot(*zip(p,q), color=color, lw=1.5, marker=".", ms=5, zorder=5)
        axis.annotate(f"{label}  {r['gap_mm']:.2f}", xy=point, xytext=location,
                      textcoords="axes fraction", color=color, fontsize=9.5,
                      ha="center", va="center", weight="bold", zorder=6,
                      arrowprops={"arrowstyle":"-", "color":color, "lw":.95},
                      bbox={"fc":"#f2f5f8","ec":"none","pad":1.6})

    panels = (("Floor",), ("Deck blank", "Deck tongue"), ("Spine",),
              ("Stop working wings",), ("Front wall",), ("Rear wall",))
    for axis,titles in zip(axes.flat,panels):
        primary = next(v for v in VIEWS if v.title==titles[0])
        for title in titles:
            view = next(v for v in VIEWS if v.title==title)
            poly = outline(FRAME_REVISION,view,view.levels[0])
            paint(axis,poly)
            for spec in targets[title]:
                draw_mark(axis,title,spec)
        name = "Deck" if len(titles)>1 else primary.title
        axis.set_title(f"{name}   ·   t {primary.t:g} mm", loc="left", color=navy,
                       fontsize=13, weight="bold")
        axis.set_aspect("equal", adjustable="datalim")
        axis.margins(x=.08,y=.28)
        axis.axis("off")
    fig.text(.055,.052,"Orange marks sections close to the geometric screens. The stop’s 11.4 mm wings sit on a 31.45 mm axial rib.",
             fontsize=10,color=navy)
    fig.text(.055,.030,"Closest points may be on a rounded face. The measurement ledger gives both section depth and part coordinates.",
             fontsize=10,color=navy)
    fig.savefig(HERE/"thin-sections.png",dpi=160,facecolor=fig.get_facecolor())


if __name__ == "__main__":
    draw_plans(audit())
