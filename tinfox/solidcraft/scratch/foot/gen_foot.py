#!/usr/bin/env python3
"""Writes parts/foot.json: lofted flared pad + R60 sole cap + R8 rim round; socket/pin features as before."""
import json, math, pathlib, copy
ROOT = pathlib.Path(__file__).resolve().parents[2]
old = json.loads((ROOT / "scratch/foot/foot_old.json").read_text())
def C(c, **p): return {"command": c, "params": p}
def mm(v): return f"{v:.4f} mm"

# (z offset from foot_z, length x, width y, corner R, centre x)
SECT = [(30, 24, 26, 9, 0.0), (16, 34, 30, 10, 0.3), (2, 41.5, 36, 12, 0.7), (-12, 46, 40, 14, 1.0), (-23, 46, 40, 14, 1.0)]
cmds = [C("parameters.add", name=n, expression=e) for n, e in
        [("ft_sole_R", "60 mm"), ("ft_rim_R", "8 mm"), ("ft_low", "foot_z - 22 mm")]]
# keep the old parameter definitions (socket, pin, seats)
keep = [c for c in old["commands"] if c["command"] == "parameters.add"]
cmds = keep + cmds
names = []
for i, (dz, L, W, R, cx) in enumerate(SECT):
    n = f"PadSec{i}"; names.append(n)
    hx, hy = L / 2, W / 2
    X = lambda v: f"{cx + v:.4f} mm"
    Y = lambda v: f"shin_split_y + {v:.4f} mm"
    k = R * math.sqrt(0.5)
    ic = (hx - R, hy - R)
    # counter-clockwise from the +x side, 8 curves: line, arc, ...
    P = lambda sx, sy, ax, ay: [X(sx * ax), Y(sy * ay)]
    pts = []
    cmds += [C("sketch.create", plane="XY", offset=f"foot_z + {dz} mm", name=n)]
    cmds += [C("sketch.line", points=[[X(hx), Y(-ic[1])], [X(hx), Y(ic[1])]]),
             C("sketch.arc.three_point", start=[X(hx), Y(ic[1])], through=[X(ic[0] + k), Y(ic[1] + k)], end=[X(ic[0]), Y(hy)]),
             C("sketch.line", points=[[X(ic[0]), Y(hy)], [X(-ic[0]), Y(hy)]]),
             C("sketch.arc.three_point", start=[X(-ic[0]), Y(hy)], through=[X(-ic[0] - k), Y(ic[1] + k)], end=[X(-hx), Y(ic[1])]),
             C("sketch.line", points=[[X(-hx), Y(ic[1])], [X(-hx), Y(-ic[1])]]),
             C("sketch.arc.three_point", start=[X(-hx), Y(-ic[1])], through=[X(-ic[0] - k), Y(-ic[1] - k)], end=[X(-ic[0]), Y(-hy)]),
             C("sketch.line", points=[[X(-ic[0]), Y(-hy)], [X(ic[0]), Y(-hy)]]),
             C("sketch.arc.three_point", start=[X(ic[0]), Y(-hy)], through=[X(ic[0] + k), Y(-ic[1] - k)], end=[X(hx), Y(-ic[1])]),
             C("sketch.finish")]
cmds += [C("solid.loft", sections=[{"sketch": n} for n in names], operation="new", body_name="Foot", name="PadLoft"),
         C("solid.sphere", radius="ft_sole_R", center=["0 mm", "shin_split_y", "ft_low + ft_sole_R"], operation="intersect",
           targets=["Foot"], name="SoleCap")]
zc = -318 + 38

toe = [24.2666, 68.0, zc - math.sqrt(3600 - 24.2666 ** 2 - 9)]
cmds += [C("solid.fillet", edges=[toe], radius="ft_rim_R", name="SoleRim")]
# socket, cross hole, counterbore, nut hex, material
rest = [c for c in old["commands"] if c["command"] not in ("parameters.add",)]
i = next(j for j, c in enumerate(rest) if c["params"].get("name") == "StubSocket")
cmds += rest[i:]
meta = copy.deepcopy(old["meta"])
meta["process"] = ("FDM print standing on the flat ankle face (sole up), no supports: the socket opens on the bed, "
                   "the flanks flare convexly (max overhang about 10 deg off vertical), the cross holes bridge 4.5 / 8.5 mm")
meta["setups"] = ("Mould split or print only (elastomer). Straight access: socket from +Z, cross hole, head counterbore "
                  "(D8.5, seat at y 80.3) from +Y, nyloc hex pocket (7 AF, seat at y 61.7) from -Y. Sole: R60 spherical cap "
                  "centred on x=0, y=shin_split_y, lowest point foot_z-22, R8 rim round; pad footprint 46 x 40 centred x=+1.")
(ROOT / "parts/foot.json").write_text(json.dumps({"meta": meta, "commands": cmds}, indent=1) + "\n")
