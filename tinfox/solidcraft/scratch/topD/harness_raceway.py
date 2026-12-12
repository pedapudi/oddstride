"""Fixed breakout throats and removable lower access in the DFMA body."""
import json
from dataclasses import replace

import numpy as np

from dfma_views import PART_ORDER, base, boards, extra, translation
from harness_interfaces import sources
from study import HERE, box, build, cmd, ins, paint, read, rounded
from working_harness import LEGS, linework


def outlet_stubs():
    motor, _ = sources()
    routes = []
    for leg, (sx, sy) in LEGS.items():
        for i, role in enumerate(("Roll", "Hip", "Knee")):
            key = leg + role
            port = motor[key]
            a = port.point(port.boot_length)
            # The farthest branch takes the outermost raceway lane so
            # the other two elbows do not cross its path.
            y = sy * (76 - 7 * i)
            p = [a, [a[0], y, a[2]], [sx * 110, y, -50.]]
            routes.append(linework("Fixed" + key, leg, p, 4.68, 12.9))
    return routes


def pan_throats(open_sides=False):
    n = "ExtendedPan"
    commands = []
    if open_sides:
        commands += [box("SectionAtCentreline", [-190, -135, -80],
                         [145, -1, 10], "cut", n)]
    # Run the openings from the screw-free split to the bottom of each
    # boot's extraction envelope. The lower tray can drop straight down.
    # Each end receives two split inserts, mounted to the stationary side.
    for sx in (-1, 1):
        for sy in (-1, 1):
            a, b = sorted((sx*24.9, sx*91.3))
            y0, y1 = sorted((sy*33.0, sy*125.0))
            commands += rounded(f"CombGlandOpening{sx}_{sy}", "XY", -49.8,
                                [a, y0], [b, y1], 1.6, 51.,
                                op="cut", target=n)
    return commands


def true_link_board(key, port):
    orig = "DFCore" if key == "Core" else "DFComputerPower"
    connector = orig + "J_LINK"
    existing = read(HERE/("DfmaBoard"+key+".json"))
    recipe = [c for c in existing if c["params"].get("body_name") != connector
              and c["params"].get("bodies") != [connector]]
    recipe += [box(connector, *port.body)] + paint(connector, "#e4ded0", "PLA")
    dest = "HarnessBoard" + key
    build(dest, recipe)
    return dest


def scenes():
    routes = outlet_stubs()
    motor, links = sources()
    commands = [p for run in routes for p in run.commands]
    commands += [p for k, ref in motor.items() for p in ref.commands("Boot" + k)]
    build("HarnessBellyStubs", commands)
    build("HarnessRecessedPan", pan_throats(), HERE/"DfmaPan.sc")
    build("HarnessCutawayPan", pan_throats(True), HERE/"DfmaPan.sc")
    # The actual right-angle mates set the access gates.
    revised_core, revised_power = (true_link_board(k, v) for k,v in links.items())
    shift = np.array([-5.5,0.,0.])
    core = links["Core"]
    links["Core"] = replace(core, mouth=core.mouth+shift, boot_length=19.6)
    plug_geometry = [p for k, ref in links.items() for p in ref.commands("LinkMate" + k)]
    p0, p1 = (links[key].point(links[key].boot_length) for key in ("Power", "Core"))
    riser = p1[0] + 18.2
    guide = [p0, [p0[0], 114, p0[2]], [riser, 114, p0[2]],
             [riser, p1[1], p0[2]], [riser, p1[1], p1[2]], p1]
    link = linework("PdnLinkFixed", "BAT", guide, 9., 18.)
    build("HarnessLinkMates", plug_geometry + link.commands)
    pocket = [[5.5, 68.0, 38.5], [21.9, 111., 104.1]]
    recipes = {
        "HarnessLinkBay": ("DfmaBay", [box("ActualMateAccess", *pocket, "cut", "PrintBay")]),
        "HarnessLinkRack": ("DfmaRack", [
            box("ActualMateAccess", [51.6,-59.3,.05],[99.,-20.,16.2],"cut","ServiceRack"),
            box("CoreRearGuideRelief",[-72.1,-66,-.4],[-67.8,66,2.65],"cut","ServiceRack"),
            *[box("CoreTerminalRelief",[-77.,y-9.,2.15],[-65.,y+9.,20.2],
                  "cut","ServiceRack") for y in (-31.,14.,39.5)],
            box("NewCoreRearGuide",[-78.,-64.9,-1.4],[-74.,64.9,1.]),
            box("GuideRoot",[-76.,-27.,-2.3],[-69.,27.,-.3]),
            cmd("solid.combine",target="ServiceRack",tools=["GuideRoot","NewCoreRearGuide"],operation="join")]),
        "HarnessLinkUpper": ("DfmaUpper", [
            box("ActualMateAccess",*pocket,"cut","CrownWithTail"),
            box("OuterLinkWall", [7.1,67.9,43.8],[20.3,110.,65.0],"cut","CrownWithTail"),
            box("DescendingLinkRiser",[riser-6.7,-46.4,5.0],[riser+6.7,-28.,50.8],"cut","CrownWithTail")]),
    }
    for dest, (source, recipe) in recipes.items():
        build(dest, recipe, HERE/(source+".sc"))
    omitted = ("DfmaPan", "DfmaBay", "DfmaRack", "DfmaUpper")
    p = base(full=True, packs=True, optics=True) + extra(k for k in PART_ORDER
                                                         if k not in omitted) + boards(("Front","Rear","Logic"))
    p += [ins(HERE/(name+".sc"), name) for name in recipes]
    p += [ins(HERE/(revised_core+".sc"),"CircuitCore",translation(*shift)),
          ins(HERE/(revised_power+".sc"),"CircuitPower")]
    p += [ins(HERE/"HarnessRecessedPan.sc", "RecessedPan"),
          ins(HERE/"HarnessBellyStubs.sc", "MotorFixedStubs"),
          ins(HERE/"HarnessLinkMates.sc", "LinkFitWitness")]
    build("HarnessRacewayFit", p)
    (HERE/"HarnessFixedStubs.json").write_text(json.dumps({
        v.name: {"length_mm": v.length, "bend_mm": v.radius, "OD_mm": v.diameter,
                 "centers": v.points} for v in [*routes, link]}, indent=1) + "\n")
    build("HarnessFixedCheck", [cmd("inspect.measure", names_only=True)],
          HERE/"HarnessRacewayFit.sc", keep=False, results=True)


def fit():
    names = [b["name"] for b in json.loads((HERE/"HarnessFixedCheck_out.json").read_text())[-1]["bodies"]]
    tests=((("Fixed","Boot"), ("ExtendedPan","DFFrontBreakout","DFRearBreakout",
                               "Brake","RS02","EndFrame","CrownWithTail")),
           (("LinkMate","PdnLinkFixed"),("CrownWithTail","PrintBay","ServiceRack","DFComputerPower",
                                         "DFCore","DFLogic","HeadCradle","EndFrame","RS02")))
    b = [cmd("inspect.interference", bodies=[n for n in names if n.startswith(c)],
             against=[n for n in names if n.startswith(s)], budget_s=30) for c,s in tests]
    build("HarnessFixedInterferences", b, HERE/"HarnessRacewayFit.sc", keep=False, results=True)


if __name__=="__main__":
    scenes()
    fit()
