#!/usr/bin/env python3
"""Chassis E body skin (form stage): one exterior from the masters in masters.py.

  python3 scratch/chassis_e/forms/skin.py            build forms/skin.sc (+ skin.stl for check.py)
  python3 scratch/chassis_e/forms/skin.py render     also render the skin with the legs (forms/skin_*.png)

Construction: body loft (5 sections, 4 rails) + neck loft (2 sections + the collar circle, 4 rails),
collar ring; then the four haunch openings (drum rim + 2, joined to the leg-removal band) and the
pack seat. No splits, hollowing or detail yet.
"""
import json, math, subprocess, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import masters as M
import os
HOLLOW = bool(os.environ.get("SKIN_HOLLOW"))
NAME = ("skin" if M.FORM == "arch" else f"skin_{M.FORM}") + ("_hollow" if HOLLOW else "")

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SC = str(ROOT / "bin" / "sc")
c = lambda command, **p: {"command": command, "params": p}
R = lambda v: round(v, 10)


def pts2(P, flip=False):
    return [[R(-p[0] if flip else p[0]), R(p[1])] for p in P]


def section_cmds(name, x, S, keys):
    """Closed section on plane YZ at x: right half in `keys` order, then the mirrored left half."""
    k = [c("sketch.create", plane="YZ", offset=f"{R(x)} mm", name=name)]
    top, bot = S["top"], S["bottom"]
    k.append(c("sketch.line", points=[[0, R(top[1][1])], [R(top[1][0]), R(top[1][1])]]))
    for key in keys:
        P = S[key]
        k.append(c("sketch.line", points=pts2(P)) if len(P) == 2 else c("sketch.spline.control_point", points=pts2(P)))
    k.append(c("sketch.line", points=[[R(bot[0][0]), R(bot[0][1])], [0, R(bot[0][1])]]))
    k.append(c("sketch.line", points=[[0, R(bot[0][1])], [R(-bot[0][0]), R(bot[0][1])]]))
    for key in reversed(keys):
        P = S[key][::-1]
        k.append(c("sketch.line", points=pts2(P, True)) if len(P) == 2 else c("sketch.spline.control_point", points=pts2(P, True)))
    k.append(c("sketch.line", points=[[R(-top[1][0]), R(top[1][1])], [0, R(top[1][1])]]))
    k.append(c("sketch.finish"))
    return k


def rail2d(name, chain, y=0.0):
    """Rail on plane XZ at y (sketch y = -z; XZ's normal is +y, so offset y). Returns commands and curve ids."""
    k = [c("sketch.create", plane="XZ", offset=f"{R(y)} mm", name=name)]; ids = []; nl = ns = 0
    for kind, *g in chain.segs:
        if kind == "line":
            nl += 1; ids.append(f"l{nl}")
            k.append(c("sketch.line", points=[[R(g[0][0]), R(-g[0][1])], [R(g[1][0]), R(-g[1][1])]]))
        else:
            ns += 1; ids.append(f"s{ns}")
            k.append(c("sketch.spline.control_point", points=[[R(p[0]), R(-p[1])] for p in g[0]]))
    k.append(c("sketch.finish"))
    return k, ids


def rail3d(name, chain, side):
    k = [c("sketch.create3d", name=name)]; n = 0
    for kind, *g in chain.segs:
        n += 1
        P = [g[0], g[1]] if kind == "line" else g[0]
        P = [[R(p[0]), R(side * p[1]), R(p[2])] for p in P]
        k.append(c("sketch.line3d", points=P) if kind == "line" else c("sketch.spline3d.control_point", points=P))
    k.append(c("sketch.finish"))
    return k, [f"w{i + 1}" for i in range(n)]


def collar_section(name):
    cb, r = M.collar_points()
    n = M.L2["n"]
    k = section_cmds(name, 0, M.collar_section(), ["shoulder", "under"])
    k[0] = c("sketch.create", plane={"origin": [R(v) for v in cb], "x_dir": [0, 1, 0], "y_dir": [R(v) for v in n]}, name=name)
    return k


def build_cmds():
    k = []
    # ---- body loft
    for i, x in enumerate(M.BODY_STATIONS):
        k += section_cmds(f"BodySec{i}", x, M.body_section(x), ["shoulder", "shoulder2", "tuck", "side", "round"])
    rails = []
    for nm, ch in (("BodyTop", M.TOP), ("BodyBottom", M.BOTTOM)):
        cm, ids = rail2d(nm, ch.split_at(M.BODY_STATIONS)); k += cm; rails.append({"sketch": nm, "curves": ids})
    for nm, s in (("BodySideL", 1), ("BodySideR", -1)):
        cm, ids = rail3d(nm, M.SIDE.split_at(M.BODY_STATIONS), s); k += cm; rails.append({"sketch": nm, "curves": ids})
    for nm, s in (("BodyJunctionL", 1), ("BodyJunctionR", -1)):
        cm, ids = rail3d(nm, M.JUNCTION.split_at(M.BODY_STATIONS), s); k += cm; rails.append({"sketch": nm, "curves": ids})
    for nm, s in (("BodyFlatL", 1), ("BodyFlatR", -1)):
        cm, ids = rail2d(nm, M.TOP, s * M.FLAT_Y); k += cm; rails.append({"sketch": nm, "curves": ids})
    # the straight lower side: rails at its top (tuck end) and bottom (start of the bottom round), so the loft keeps it
    # at the full half width between the sections
    for z, nm in ((M.TUCK_Z, "LowerTop"), (M.SIDE_Z, "LowerBottom")):
        line = M.Chain([("line", (-M.FO, z), (M.FO, z))])
        for s in (1, -1):
            cm, ids = rail2d(f"Body{nm}{'L' if s > 0 else 'R'}", line, s * M.HW); k += cm
            rails.append({"sketch": f"Body{nm}{'L' if s > 0 else 'R'}", "curves": ids})
    k.append(c("solid.loft", sections=[{"sketch": f"BodySec{i}"} for i in range(len(M.BODY_STATIONS))], rails=rails,
               operation="new", body_name="Skin", name="BodyLoft"))
    if HOLLOW:      # the body loft takes a closed shell (its end walls stay; the neck cavity opens the front one)
        k.append(c("solid.shell", faces=[], body="Skin", thickness=f"{M.T_SKIN} mm", name="BodyHollow"))
    # ---- neck loft: from the root (sharing the body's roof and upper shoulder at the front face) to the collar circle
    k += section_cmds("NeckRoot", M.FO, M.root_section(M.FO, M.NECK_UNDER)[0], ["shoulder", "under"])
    k += collar_section("CollarSec")
    rails = []
    for nm, ch in (("NeckTop", M.NECK_TOP), ("NeckBottom", M.NECK_BOTTOM)):
        cm, ids = rail2d(nm, ch); k += cm; rails.append({"sketch": nm, "curves": ids})
    for nm, s in (("NeckSideL", 1), ("NeckSideR", -1)):
        cm, ids = rail3d(nm, M.NECK_SIDE, s); k += cm; rails.append({"sketch": nm, "curves": ids})
    for nm, s in (("NeckFlatL", 1), ("NeckFlatR", -1)):
        cm, ids = rail3d(nm, M.NECK_FLAT, s); k += cm; rails.append({"sketch": nm, "curves": ids})
    k.append(c("solid.loft", sections=[{"sketch": "NeckRoot"}, {"sketch": "CollarSec"}], rails=rails, operation="new",
               body_name="Neck", name="NeckLoft"))
    # ---- tail loft: the same root at the rear face, carried to the tail end under the pack rears
    k += section_cmds("TailRoot", -M.FO, M.root_section(-M.FO, M.TAIL_UNDER)[0], ["shoulder", "under"])
    k += section_cmds("TailEnd", M.TAIL_X, M.tail_section(), ["shoulder", "under"])
    rails = []
    for nm, z in (("TailTop", M.ROOF), ("TailBottom", M.TAIL_UNDER)):
        cm, ids = rail2d(nm, M.Chain([("line", (-M.FO, z), (M.TAIL_X, z))])); k += cm; rails.append({"sketch": nm, "curves": ids})
    for nm, s in (("TailSideL", 1), ("TailSideR", -1)):
        cm, ids = rail3d(nm, M.TAIL_SIDE, s); k += cm; rails.append({"sketch": nm, "curves": ids})
    k.append(c("solid.loft", sections=[{"sketch": "TailRoot"}, {"sketch": "TailEnd"}], rails=rails, operation="new",
               body_name="Tail", name="TailLoft"))
    k.append(c("solid.combine", target="Skin", tools=["Neck", "Tail"], operation="join", name="OneSkin"))
    if HOLLOW:      # neck cavity: the neck's own construction offset inward by the skin (masters.neck_inner_rails)
        t = M.T_SKIN
        xr = M.FO - t - 1.0
        k += section_cmds("NeckCavRoot", xr, M.root_inner(t + 0.2), ["shoulder", "under"])   # 0.2 inside the body's inner faces (coincident faces refuse the cut)
        cb = [M.L2["back"][i] + 0.5 * M.L2["a"][i] for i in range(3)]
        cs = section_cmds("NeckCavEnd", 0, M.collar_inner(t), ["shoulder", "under"])
        cs[0] = c("sketch.create", plane={"origin": [R(v) for v in cb], "x_dir": [0, 1, 0], "y_dir": [R(v) for v in M.L2["n"]]}, name="NeckCavEnd")
        k += cs
        top, bot, jun, flat = M.neck_inner_rails(t, x_root=xr, t_root=t + 0.2)
        rails = []
        for nm, ch in (("NeckCavTop", top), ("NeckCavBottom", bot)):
            cm, ids = rail2d(nm, ch); k += cm; rails.append({"sketch": nm, "curves": ids})
        for nm, ch in (("NeckCavSide", jun), ("NeckCavFlat", flat)):
            for s_ in (1, -1):
                cm, ids = rail3d(nm + ("L" if s_ > 0 else "R"), ch, s_); k += cm; rails.append({"sketch": nm + ("L" if s_ > 0 else "R"), "curves": ids})
        k.append(c("solid.loft", sections=[{"sketch": "NeckCavRoot"}, {"sketch": "NeckCavEnd"}], rails=rails, operation="new",
                   body_name="NeckCav", name="NeckCavLoft"))
        k.append(c("solid.combine", target="Skin", tools=["NeckCav"], operation="cut", name="NeckHollow"))
    cb, r = M.collar_points(); a = M.L2["a"]
    # ---- collar ring: the full circle from the neck's end face to the lip, cupping the L2's back
    k += [c("sketch.create", plane={"origin": [R(v) for v in cb], "x_dir": [0, 1, 0], "y_dir": [R(v) for v in M.L2["n"]]},
            name="CollarRingSec")]
    # the ring's outline uses the neck end section's own curves above the chord (so the faces meet exactly) and
    # two cubic arcs below it
    ring = section_cmds("CollarRingSec", 0, M.collar_ring(), ["shoulder", "under", "low"])
    k += ring[1:-1] + [c("sketch.finish"),
          c("solid.extrude", sketch="CollarRingSec", distance=f"{M.COL_S0 + M.COL_S1} mm", operation="join", targets=["Skin"],
            name="CollarRing")]
    # ---- haunch openings: the roll can (r 43.6) + 2 between the tub end and the frame's inner face, the roll housing
    # (r 45.7) + 2 from there out; each joined to the band the leg module sweeps as it slides out (+y, falling 0.35/mm).
    # The end frame between the hood and the belly is left bare: it is the legs' mounting face.
    for sx, nm in ((1, "Front"), (-1, "Rear")):
        for zone, x0, x1, r in (("Can", M.CAN_X0 - 2.0, M.HOUSING_X0 - 2.0, M.CAN_R + M.CAN_GAP), ("Housing", M.HOUSING_X0 - 2.0, M.FO + 40.0, M.DRUM_R + 2.0)):
            H = M.haunch_profile(r)
            for sy, side in ((1, "L"), (-1, "R")):
                sk = f"Haunch{nm}{zone}{side}"
                Y = lambda p: [R(sy * p[0]), R(p[1])]
                k += [c("sketch.create", plane="YZ", offset=f"{R(sx * x0)} mm", name=sk),
                      c("sketch.arc.center_point", center=Y((M.ROLL_Y, 0)), start=Y(H["tu"]), end=Y(H["tl"]), clockwise=(sy < 0)),
                      c("sketch.line", points=[Y(H["tl"]), Y(H["fl"]), Y(H["fu"]), Y(H["tu"])]),
                      c("sketch.finish"),
                      c("solid.extrude", sketch=sk, distance=f"{R(x1 - x0)} mm", direction=("positive" if sx > 0 else "negative"),
                        operation="cut", targets=["Skin"], name=f"{sk}Cut")]
        x0 = M.FI - 0.8
        k.append(c("solid.box", name=f"FrameBand{nm}", corner=[R(x0 if sx > 0 else -M.FO - 40.0), -140, M.FRAME_Z0],
                   length=f"{R(M.FO + 40.0 - x0)} mm", width="280 mm", height=f"{R(M.FRAME_BAND_Z1 - M.FRAME_Z0)} mm",
                   operation="cut", targets=["Skin"]))
    # ---- pack pockets: the roof stays at its height between the packs (a rib |y| < PACK_Y0 - 1) and ahead of them;
    # each pack stands in a pocket open to the rear and outboard (packs withdraw rearward 60, then up)
    for sy, side in ((1, "L"), (-1, "R")):
        y0 = M.PACK_Y0 - 1.0
        k.append(c("solid.box", name=f"PackPocket{side}", corner=[-260, R(y0 if sy > 0 else -200), M.PACK_Z0],
                   length=f"{R(260 + M.PACK_X1 + 0.75)} mm", width=f"{R(200 - y0)} mm", height="120 mm", operation="cut",
                   targets=["Skin"]))
    k.append(c("appearance.assign", bodies=["Skin"], color="#d9d4c7"))
    # ---- L2 (moves with the head drop) for the review renders
    s = M.L2["seat"]
    def P(u, v):
        return [R(s[0] + u * a[0] + v * M.L2["n"][0]), R(-(s[2] + u * a[2] + v * M.L2["n"][2]))]
    k += [c("sketch.create", plane="XZ", offset="0 mm", name="L2Section"),
          c("sketch.line", closed=True, points=[P(0, 0), P(0, 37.5), P(24, 37.5), P(24, 37), P(45, 37), P(65, 20), P(65, 0)]),
          c("sketch.finish"),
          c("solid.revolve", sketch="L2Section", axis={"origin": [R(s[0]), 0, R(s[2])], "dir": [R(v) for v in a]},
            angle="360 deg", operation="new", body_name="L2", name="L2Envelope"),
          c("appearance.assign", bodies=["L2"], color="#202326")]
    k.append(c("solid.cylinder", name="L2Bore", base=[R(v) for v in s], axis=[R(v) for v in a], diameter=f"{2 * (M.COL_R - 3)} mm",
               height="30 mm", operation="cut", targets=["Skin"]))
    return k


def build():
    cmds = build_cmds()
    (HERE / f"{NAME}.json").write_text(json.dumps({"commands": cmds}, indent=1))
    r = subprocess.run([SC, "run", str(HERE / f"{NAME}.json"), "--save", str(HERE / f"{NAME}.sc"), "--quiet",
                        "--json-out", str(HERE / f"{NAME}_results.json"), "--results"], capture_output=True, text=True, cwd=ROOT)
    if r.returncode:
        err = json.loads((HERE / f"{NAME}_results.json").read_text()).get("error") if (HERE / f"{NAME}_results.json").exists() else None
        sys.exit(f"build failed: {err or r.stderr[-2500:]}")
    exp = {"commands": [c("file.export", path=str(HERE / f"{NAME}.stl"), format="stl", bodies=["Skin"], chord=0.2)]}
    r = subprocess.run([SC, "run", "-", "--in", str(HERE / f"{NAME}.sc"), "--quiet"], input=json.dumps(exp),
                       capture_output=True, text=True, cwd=ROOT)
    print("built", r.returncode, r.stderr[-500:])


if __name__ == "__main__":
    build()
