from ins import *
import math
exec(open("e8.py").read().split("pts = ")[0])
# profile drawn on the far side of the revolve axis: the revolve seam then lies outside the part
pts = [[f"{-698 - y(z):.4f} mm", f"{z} mm"] for z in zs]
spl = [C("sketch.create", plane="YZ", name="CrownSp"), C("sketch.spline.fit_point", points=pts),
       C("sketch.line", points=[pts[-1], ["-698 mm", "-210 mm"], ["-698 mm", "64 mm"], pts[0]]), C("sketch.finish"),
       C("solid.revolve", sketch="CrownSp", axis={"origin": [0, "-349 mm", 0], "dir": [0, 0, 1]}, operation="intersect", targets=["T"], name="Crown")]
many({"i_spline_far": base + spl + [C("solid.fillet", edges=[[0, round(y(44), 3), 44]], radius="6 mm", name="Rim")]})
