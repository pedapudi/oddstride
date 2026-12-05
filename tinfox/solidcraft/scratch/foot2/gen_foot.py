#!/usr/bin/env python3
"""Writes parts/foot.json: stance-tilted wedge foot. Loft ankle(XY, tilted) -> XY z+18 -> three stance-horizontal
sections (planes normal to the stance vertical u), then R60 sole sphere intersect and an R8 rim round."""
import json, math, pathlib, copy
ROOT = pathlib.Path(__file__).resolve().parents[2]
old = json.loads((ROOT / "scratch/foot/foot_old.json").read_text())
def C(c, **p): return {"command": c, "params": p}
ST = math.radians(30)
u = (math.sin(ST), 0, math.cos(ST)); f = (math.cos(ST), 0, -math.sin(ST))
keep = [c for c in old["commands"] if c["command"] == "parameters.add"]
cmds = keep + [C("parameters.add", name=n, expression=e) for n, e in
               [("ft_stance", "30 deg"), ("ft_sole_R", "60 mm"), ("ft_rim_R", "6 mm"), ("ft_low", "22 mm")]]
# sections: (kind, h or dz, f-centre or x-centre, L, W, R)
SECT = [("xy", 30, 0.14, 24.2, 26.1, 8.0), ("g", 36, -9.75, 28.1, 24.6, 9.0),
        ("g", 26, -8.25, 37.5, 30.0, 11.0), ("g", 18, -6.25, 46.5, 35, 13)]
def sec(i, kind, a, cx, L, W, R):
    n = f"PadSec{i}"
    if kind == "xy":
        cmds.append(C("sketch.create", plane="XY", offset=f"foot_z + {a} mm", name=n))
        X0 = cx
    else:
        # plane normal u=(sin st,0,cos st); origin = C + (h - ft_low) u
        org = [f"(({a} mm) - ft_low)*sin(ft_stance)", "shin_split_y", f"foot_z + (({a} mm) - ft_low)*cos(ft_stance)"]
        cmds.append(C("sketch.create", plane={"origin": org, "x_dir": [round(f[0],9), 0, round(f[2],9)], "y_dir": [0, 1, 0]}, name=n))
        X0 = cx
    hx, hy = L / 2, W / 2; k = R * math.sqrt(0.5); ic = (hx - R, hy - R)
    X = lambda v: f"{X0 + v:.4f} mm"
    Y = lambda v: f"shin_split_y + {v:.4f} mm" if kind == "xy" else f"{v:.4f} mm"
    if kind == "g":
        Y = lambda v: f"{v:.4f} mm"
    cmds.extend([C("sketch.line", points=[[X(hx), Y(-ic[1])], [X(hx), Y(ic[1])]]),
     C("sketch.arc.three_point", start=[X(hx), Y(ic[1])], through=[X(ic[0] + k), Y(ic[1] + k)], end=[X(ic[0]), Y(hy)]),
     C("sketch.line", points=[[X(ic[0]), Y(hy)], [X(-ic[0]), Y(hy)]]),
     C("sketch.arc.three_point", start=[X(-ic[0]), Y(hy)], through=[X(-ic[0] - k), Y(ic[1] + k)], end=[X(-hx), Y(ic[1])]),
     C("sketch.line", points=[[X(-hx), Y(ic[1])], [X(-hx), Y(-ic[1])]]),
     C("sketch.arc.three_point", start=[X(-hx), Y(-ic[1])], through=[X(-ic[0] - k), Y(-ic[1] - k)], end=[X(-ic[0]), Y(-hy)]),
     C("sketch.line", points=[[X(-ic[0]), Y(-hy)], [X(ic[0]), Y(-hy)]]),
     C("sketch.arc.three_point", start=[X(ic[0]), Y(-hy)], through=[X(ic[0] + k), Y(-ic[1] - k)], end=[X(hx), Y(-ic[1])]),
     C("sketch.finish")])
    return n
names = [sec(i, *s) for i, s in enumerate(SECT)]
cmds += [C("solid.loft", sections=[{"sketch": n} for n in names], operation="new", body_name="Foot", name="PadLoft"),
         C("solid.extrude", sketch="PadSec3", distance="24 mm", direction="negative", operation="join", targets=["Foot"], name="PadSkirt"),
         C("solid.sphere", radius="ft_sole_R", center=["(ft_sole_R - ft_low)*sin(ft_stance)", "shin_split_y",
           "foot_z + (ft_sole_R - ft_low)*cos(ft_stance)"], operation="intersect", targets=["Foot"], name="SoleCap")]
import sys
pick = json.loads(sys.argv[1]) if len(sys.argv) > 1 else None
if pick: cmds.append(C("solid.fillet", edges=pick, radius="ft_rim_R", tangent_chain=False, name="SoleRim"))
rest = [c for c in old["commands"] if c["command"] != "parameters.add"]
i = next(j for j, c in enumerate(rest) if c["params"].get("name") == "StubSocket")
cmds += rest[i:]
meta = copy.deepcopy(old["meta"])
meta["process"] = ("FDM/TPU print standing on the flat ankle face (sole up, ankle plane on the bed): socket opens on the bed, "
                   "flanks convex, cross holes bridge 4.5 / 8.5 mm; sole is a stance-horizontal R60 sphere, tilted 30 deg to the ankle plane")
meta["setups"] = ("Mould split or print only (elastomer). Socket from +Z (shin axis); cross hole, head counterbore (D8.5, seat y 80.3) "
                  "from +Y, nyloc hex pocket (7 AF, seat y 61.7) from -Y; sole R60 sphere centred (R-22) above C along the stance vertical, "
                  "R8 rim round; mould parting along Y mid-plane, pull +/-Y, core for the socket along the shin axis.")
(ROOT / "parts/foot.json").write_text(json.dumps({"meta": meta, "commands": cmds}, indent=1) + "\n")
