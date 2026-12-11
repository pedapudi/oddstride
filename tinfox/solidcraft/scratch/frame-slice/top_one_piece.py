#!/usr/bin/env python3
"""One-piece bent top: a single 3.175 mm 6061-T6 sheet replaces the deck and the spine.

The rear wall seats the sheet at Z = 49.25 mm and the front wall at 61.40 mm. One joggle
(two 35 degree bends) takes up the 12.15 mm rise just ahead of the deck shoulder, where
the old deck already narrowed to the 38.1 mm strip. The plan outline is the old deck
behind the shoulder (including the PDN2 ear, which stays flat) and the old spine ahead
of X = 46 mm, joined by the strip.

Construction: (joggled side profile over the strip, plus the flat rear deck and ear)
intersected with the plan outline, then the holes. The formed part is modelled; the
fab derives the flat pattern from it.
"""
import json
import math
import sys

import numpy as np

from model import CAD, build, c, insert  # also puts the solidcraft root on sys.path
import sculpt_profiles as p
from sculpt_profiles import line, mirror, quarter, reflect, reverse, sketch

T = 3.175                       # 1/8 in 6061-T6, the same stock as the old deck
REAR_Z, FRONT_Z = 49.25, 61.40  # wall seats (underside of the sheet)
BEND = math.radians(35)
INSIDE_R = 2 * T                # 6061-T6: 2t inside radius; confirm with the shop's tooling
BEND_START = -52.35             # end of the deck shoulder's R4 return
FRONT, SHOULDER_X, HALF = 173.8, -56.35, 19.05
ESTOP_X, POWER_X = -9.0, 24.0   # moved forward off the bend's distortion zone
LID_TAPS_X = (40.0, 70.0, 105.0, 140.0)
E_FO = 173.8
COLOUR = "#b87e45"


def joggle(start=BEND_START, inside_r=INSIDE_R):
    """Tangent points of the two bends on the mid-plane: a, b (rear arc), d, e (front arc)."""
    r = inside_r + T / 2
    rise = FRONT_Z - REAR_Z
    dz, dx = r * (1 - math.cos(BEND)), r * math.sin(BEND)
    flat = (rise - 2 * dz) / math.sin(BEND)
    a = np.array([start, REAR_Z + T / 2])
    b = a + [dx, dz]
    d = b + flat * np.array([math.cos(BEND), math.sin(BEND)])
    e = d + [dx, dz]
    apex = e[0] - r * math.tan(BEND / 2)
    return a, b, d, e, flat, apex


def side_profile(x_lo, x_hi, inside_r=INSIDE_R):
    """Closed XZ outline of the joggled sheet from x_lo to x_hi (both on flats)."""
    a, _, _, e, *_ = joggle(inside_r=inside_r)
    rm = inside_r + T / 2
    lower_c, upper_c = a + [0, rm], e - [0, rm]
    sides = []
    for offset in (-T / 2, T / 2):
        def first(t):
            return tuple(lower_c + (rm - offset) * np.array([math.sin(t), -math.cos(t)]))

        def last(t):
            return tuple(upper_c + (rm + offset) * np.array([-math.sin(t), math.cos(t)]))
        sides.append([line((x_lo, first(0)[1]), first(0)), p.arc(first(0), first(BEND / 2), first(BEND)),
                      line(first(BEND), last(BEND)), p.arc(last(BEND), last(BEND / 2), last(0)),
                      line(last(0), (x_hi, last(0)[1]))])
    lower, upper = sides
    return [*lower, line(lower[-1][1][-1], upper[-1][1][-1]), *reverse(upper),
            line(upper[0][1][0], lower[0][1][0])]


def plan_outline():
    """The deck outline behind the shoulder, the strip, and the spine's front outline."""
    deck = p.deck_profile()
    # The deck's tongue closes with a straight line across X = -52.35; replace it.
    t = (SHOULDER_X + p.RETURN, -HALF)
    close = [i for i, (kind, pts) in enumerate(deck)
             if kind == "line" and tuple(pts[0]) == t and tuple(pts[1]) == (t[0], HALF)]
    assert len(close) == 1, close
    spine_side = p.spine_profile()[4:9]          # +Y side from (46, 19.05) to the crown tip
    assert spine_side[0][1][0] == (46, HALF), spine_side[0]
    upper = [line((t[0], HALF), (46, HALF)), *spine_side]
    strip = [*reflect(upper), *reverse(upper)]
    i = close[0]
    return deck[:i] + strip + deck[i + 1:]


HOLES = [
    # (name, x, y, diameter): rear lap, both dowels 9.2 mm inside the rear edge
    *[(f"RearScrew{i}", -(E_FO - 6.35), y, 4.5) for i, y in enumerate((-16, -4, 4, 16))],
    ("RearDowel0", -(E_FO - 9.2), -10, 4.0), ("RearDowel1", -(E_FO - 9.2), 10, 4.0),
    # front lap: screws spread to +/-2.5 and +/-14.5, both dowels 9.2 mm inside the front edge
    *[(f"FrontScrew{i}", E_FO - 6.35, y, 4.5) for i, y in enumerate((-14.5, -2.5, 2.5, 14.5))],
    ("FrontDowel0", E_FO - 9.2, 8.5, 4.0), ("FrontDowel1", E_FO - 9.2, -8.5, 4.0),
    # lid: M3 tapped in the sheet, screw tips no lower than the underside above the logic board
    *[(f"LidTap{i}", x, 0, 2.5) for i, x in enumerate(LID_TAPS_X)],
    ("DockTap0", -150, 0, 2.5), ("DockTap1", -125, 0, 2.5),
    ("Pdn2Hang0", -52, -58, 3.4), ("Pdn2Hang1", -30, -58, 3.4),
    ("PassBattery", -109.98, -49.99, 8.5), ("PassPackGh", -103.0, -57.5, 4.6),
    ("EStopHole", ESTOP_X, 0, 22.3), ("PowerHole", POWER_X, 0, 16.2),
]


def recipe():
    k = [c("sketch.create", name="TopSide", plane="XZ", offset=-26),
         *sketch([(kind, [(x, -z) for x, z in pts]) for kind, pts in side_profile(BEND_START - 8, FRONT + 2)]),
         c("sketch.finish"),
         c("solid.extrude", sketch="TopSide", distance=52, body_name="Top", name="Joggled strip", operation="new"),
         # The rear deck and the PDN2 ear stay flat on the rear seat.
         c("sketch.create", name="TopFlat", plane="XY", offset=REAR_Z),
         c("sketch.rectangle.two_point", p0=[-180, -70], p1=[BEND_START, 70]),
         c("sketch.rectangle.two_point", p0=[-60, -68], p1=[-20, -45]),
         c("sketch.finish"),
         c("solid.extrude", sketch="TopFlat", distance=T, name="Flat deck and ear", operation="join", targets=["Top"]),
         c("sketch.create", name="TopPlan", plane="XY", offset=40),
         *sketch(plan_outline()),
         c("sketch.finish"),
         c("solid.extrude", sketch="TopPlan", distance=35, name="Plan outline", operation="intersect", targets=["Top"])]
    for name, x, y, d in HOLES:
        k.append(c("solid.cylinder", name=name, base=[x, y, 40], axis="Z", diameter=d, height=35,
                   operation="cut", targets=["Top"]))
    k += [c("material.assign", bodies=["Top"], material="Aluminum"),
          c("appearance.assign", bodies=["Top"], color=COLOUR)]
    return k


def build_top():
    return build("OnePieceTop", recipe())


def controls(estop_x=ESTOP_X, power_x=POWER_X):
    """Switch envelopes from chassis_e/fit.py, with the panel at the sheet's front flat."""
    top, bot = FRONT_Z + T, FRONT_Z
    def cyl(name, x, z, d, h, body=None, new=False):
        params = dict(name=name, base=[x, 0, z], axis="Z", diameter=d, height=h)
        params.update(body_name=body, operation="new") if new else params.update(operation="join", targets=[body])
        return c("solid.cylinder", **params)
    return [cyl("EStopBezel", estop_x, top, 30, 11, "EStopBody", True),
            c("solid.box", name="EStopBack", center=[estop_x, 0, bot - 23], length=42, width=32, height=46,
              operation="join", targets=["EStopBody"]),
            cyl("EStopCollar", estop_x, bot - 4, 30, 4, "EStopBody"),
            cyl("EStopHead", estop_x, top + 12.8, 40, 16, "EStopHead", True),
            cyl("PwrBezel", power_x, top, 19, 2, "PowerButton", True),
            cyl("PwrBody", power_x, bot - 26, 16, 26, "PowerButton"),
            cyl("PwrNut", power_x, bot - 3, 20, 3, "PowerButton")]


def frame_parts(top_path):
    """Machined parts for the views and checks: the one-piece top stands in for the deck."""
    from model import machined_parts_paths
    parts = machined_parts_paths()
    parts["deck"] = top_path
    return parts


def report_geometry():
    a, b, d, e, flat, apex = joggle()
    return {"material": "6061-T6 sheet 3.175 mm", "inside_radius_mm": INSIDE_R,
            "rise_mm": FRONT_Z - REAR_Z, "bend_deg": math.degrees(BEND), "straight_between_tangents_mm": flat,
            "rear_tangent_x": float(a[0]), "front_tangent_x": float(e[0]), "front_apex_x": apex,
            "estop_hole_edge_from_apex_mm": ESTOP_X - 22.3 / 2 - apex}


ENVELOPE = ("Belly", "Lid", "Nose", "Dock", "Brow", "TTrack", "TTrack (2)", "TunnelFront", "TunnelRear",
            "Pack", "Pack (2)", "Pdn2Carrier", "Pdn2Standoffs", "Pdn2Standoffs (2)", "Pdn2Standoffs (3)",
            "Pdn2Standoffs (4)", "Core", "CoreSink", "CoreCap", "Logic", "LogicSink", "LogicSinkFan", "PDN2",
            "Pdn2Booster", "BellyFan", "OrangePi", "BreakoutFront", "BreakoutRear")


def fit():
    """Native clearance of the top and the moved switches in the installed package."""
    from model import bare_frame
    from check import inspect
    design = build("OnePiecePackageAudit", bare_frame(frame_parts(CAD / "OnePieceTop.sc")) + controls(),
                   CAD / "Pocket.sc")
    structure = ("Top", "Wall", "Wall (2)", "Floor", "Stop", "Stop (2)")
    switches = ("EStopBody", "EStopHead", "PowerButton")
    pairs = [["Top", n] for n in ENVELOPE + structure[1:]]
    pairs += [[s, n] for s in switches for n in ENVELOPE + structure]
    hard = inspect(design, "inspect.clearance", {"pairs": pairs, "min_volume": .001})
    near = inspect(design, "inspect.clearance", {"pairs": pairs, "clearance": 1.0, "min_volume": .001})
    keys = ("pairs_checked", "overlaps", "near", "unchecked")
    return {"design": str(design), "touching_or_overlapping": {k: hard.get(k) for k in keys},
            "within_1mm": {k: near.get(k) for k in keys}}


if __name__ == "__main__":
    if sys.argv[1:] == ["build"]:
        print(build_top())
    elif sys.argv[1:] == ["fit"]:
        print(json.dumps(fit(), indent=2))
    else:
        print(json.dumps(report_geometry(), indent=2))
