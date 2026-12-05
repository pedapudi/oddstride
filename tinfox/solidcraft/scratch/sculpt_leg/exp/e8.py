from ins import *
import math
th = load_gen(ROOT/"scratch/sculpt_leg/gen_thigh.py"); P = th.P
base = th.OUTLINE_PARAMS + th.outline_cmds("OSk", "cheek_out_y0 - 26.3 mm") + [
    C("solid.extrude", distance="42.3 mm", operation="new", body_name="T", name="Prism")]
# spline through the same cap+cone profile samples (u = Y, v = Z)
R1, s = 220.0, 4/170
def y(z):
    zt = -s*R1/math.sqrt(1+s*s)
    if z >= zt: return 101 - R1 + math.sqrt(R1*R1 - z*z)
    return 101 - R1 + R1/math.sqrt(1+s*s) + s*(z - zt)
zs = [64, 40, 20, 0, -20, -60, -110, -170, -210]
pts = [[f"{y(z):.4f} mm", f"{z} mm"] for z in zs]
spl = [C("sketch.create", plane="YZ", name="CrownSp"), C("sketch.spline.fit_point", points=pts),
       C("sketch.line", points=[pts[-1], ["0 mm", "-210 mm"], ["0 mm", "64 mm"], pts[0]]), C("sketch.finish"),
       C("solid.revolve", sketch="CrownSp", axis={"origin": [0, "-349 mm", 0], "dir": [0, 0, 1]}, operation="intersect", targets=["T"], name="Crown")]
many({"i_spline_crown": base + spl + [C("solid.fillet", edges=[[0, round(y(44), 3), 44]], radius="6 mm", name="Rim")],
      "i_spline_crown_nofillet": base + spl})
