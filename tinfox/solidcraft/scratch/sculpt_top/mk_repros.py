import json
def C(c, **p): return {"command": c, "params": p}
def rr(name, z, hx, hy, r):
    return [C("sketch.create", plane="XY", offset=f"{z} mm", name=name),
            C("sketch.rectangle.rounded", p0=[-hx, -hy], p1=[hx, hy], radius=r), C("sketch.finish")]
R = {}
# 1. loft with a point section and more than two sections
R["repro_loft_point3"] = rr("S0", 0, 50, 40, 15) + rr("S1", 20, 45, 35, 12) + [
    C("sketch.create", plane="XY", offset="30 mm", name="Apex"), C("sketch.point", point=[0, 0]), C("sketch.finish"),
    C("solid.loft", sections=[{"sketch": "S0"}, {"sketch": "S1"}, {"sketch": "Apex", "point": "p1", "tip": "tangent"}], name="L")]
# 2. leave angle at the last section of a flat-topped loft (both signs)
for tag, ang in (("pos", 15), ("neg", -45)):
    R[f"repro_loft_leave_{tag}"] = rr("S0", 0, 50, 40, 15) + rr("S1", 20, 45, 35, 12) + rr("S2", 24, 30, 20, 6) + [
        C("solid.loft", sections=[{"sketch": "S0"}, {"sketch": "S1"}, {"sketch": "S2"}], leave=[None, {"angle": ang}], name="L")]
# 3. patch with G1 over the open top of a surface loft through rounded rectangles (8-edge smooth loop)
R["repro_patch_8edge"] = rr("S0", 0, 50, 40, 15) + rr("S1", 20, 45, 35, 12) + [
    C("surface.loft", sections=[{"sketch": "S0"}, {"sketch": "S1"}], name="Skin", body_name="Skin"),
    C("surface.patch", edges=[[0, 35, 20], [0, -35, 20], [45, 0, 20], [-45, 0, 20],
                               [33 + 12 * 0.7071, 23 + 12 * 0.7071, 20], [33 + 12 * 0.7071, -23 - 12 * 0.7071, 20],
                               [-33 - 12 * 0.7071, 23 + 12 * 0.7071, 20], [-33 - 12 * 0.7071, -23 - 12 * 0.7071, 20]],
          body="Skin", continuity="g1", points=[[0, 0, 24]], name="Roof")]
# 4. shell after an elliptical dome on a rounded-rectangle top face
R["repro_dome_shell"] = rr("S0", 0, 50, 40, 15) + [
    C("solid.extrude", distance=20, operation="new", body_name="B", name="Block"),
    C("solid.dome", face=[0, 0, 20], height=8, name="Dome"),
    C("solid.shell", faces=[[0, 0, 0]], thickness=2, name="Shell")]
# 5. timing: crowned top (cylinder intersect) + fillet + shell, vs flat
for tag, crown in (("flat", False), ("crown", True)):
    c = rr("S0", 0, 125, 97, 40) + [C("solid.extrude", distance=58, taper="-1.5 deg", operation="new", body_name="B", name="Block")]
    if crown: c += [C("solid.cylinder", radius=1800, height=400, base=[-200, 0, 58 - 1800], axis="X", operation="intersect", targets=["B"], name="Crown")]
    yt = 97 - 58 * 0.026186
    c += [C("solid.fillet", edges=[[0, yt, 58 - (yt * yt / 3600 if crown else 0)]], radius=30, name="Round"),
          C("solid.shell", faces=[[0, 0, 0]], thickness=3, name="Shell")]
    R[f"timing_shell_{tag}"] = c
for k, v in R.items():
    json.dump({"commands": v}, open(f"{k}.json", "w"), indent=1)
print(list(R))
