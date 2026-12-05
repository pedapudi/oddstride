"""Minimal reproducers for the two kernel failures met while building the thigh form."""
import json, math, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
from formlib import C, P, section_points, profile_quarter
H = pathlib.Path(__file__).parent
# 1: loft whose first section coincides with a revolved dome's equator section -> boolean join fails
dome = profile_quarter("44 mm", 44, 36.5, 4.5, "61.5 mm", "36.5 mm", k=6, up=True)
c = [C("sketch.create", plane="XY", name="HubSketch"),
     C("sketch.line", points=[dome[-1], ["0 mm", "46 mm"], ["44 mm", "46 mm"], dome[0]]),
     C("sketch.spline.fit_point", points=dome), C("sketch.finish"),
     C("solid.revolve", sketch="HubSketch", axis="Y", angle="360 deg", operation="new", body_name="Form")]
for i, (z, xf, xr) in enumerate([(0, 44, -44), (-40, 37.5, -45.9), (-80, 9, -46)]):
    xc = (xf + xr) / 2
    pts = section_points(xc, xf - xc, xc - xr, 36.5, 15.5, 4.5 if i == 0 else 3.5, 3.0, "61.5 mm", "36.5 mm", "15.5 mm", 6)
    c += [C("sketch.create", plane="XY", offset=f"{z} mm", name=f"S{i}"), C("sketch.spline.fit_point", points=pts, periodic=True), C("sketch.finish")]
c.append(C("solid.loft", sections=[{"sketch": f"S{i}"} for i in range(3)], operation="join", targets=["Form"], name="Limb"))
(H / "loft_on_revolve_equator_join.json").write_text(json.dumps({"commands": c}, indent=0))
