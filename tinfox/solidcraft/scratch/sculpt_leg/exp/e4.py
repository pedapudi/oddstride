from h import *
from concurrent.futures import ThreadPoolExecutor
def rr(name, plane, off, w, h, r):   # rounded rectangle sketch
    return [C("sketch.create", plane=plane, offset=off, name=name),
            C("sketch.rectangle.rounded", p0=[-w/2, -h/2], p1=[w/2, h/2], radius=r), C("sketch.finish")]
jobs = {
 # loft 3 sections: rounded rect -> ellipse-ish -> circle along Z
 "e4_loft3": rr("S1", "XY", "0 mm", 40, 30, 8) + rr("S2", "XY", "60 mm", 30, 24, 8) +
     [C("sketch.create", plane="XY", offset="120 mm", name="S3"), C("sketch.circle.center", center=[0, 0], radius=12), C("sketch.finish"),
      C("solid.loft", sections=[{"sketch": "S1"}, {"sketch": "S2"}, {"sketch": "S3"}], operation="new", body_name="L", name="Loft")],
 "e4_loft3_shell": rr("S1", "XY", "0 mm", 40, 30, 8) + rr("S2", "XY", "60 mm", 30, 24, 8) +
     [C("sketch.create", plane="XY", offset="120 mm", name="S3"), C("sketch.circle.center", center=[0, 0], radius=12), C("sketch.finish"),
      C("solid.loft", sections=[{"sketch": "S1"}, {"sketch": "S2"}, {"sketch": "S3"}], operation="new", body_name="L", name="Loft"),
      C("solid.shell", faces=[[0, 0, 120]], thickness="3 mm", name="Shell")],
 "e4_loft_fillet_end": rr("S1", "XY", "0 mm", 40, 30, 8) +
     [C("sketch.create", plane="XY", offset="120 mm", name="S3"), C("sketch.circle.center", center=[0, 0], radius=12), C("sketch.finish"),
      C("solid.loft", sections=[{"sketch": "S1"}, {"sketch": "S3"}], operation="new", body_name="L", name="Loft"),
      C("solid.fillet", edges=[[0, 12, 120]], radius="3 mm", name="EndRound")],
 # spline profile extrude + fillet
 "e4_spline_extrude": [C("sketch.create", plane="XZ", name="Sp"),
      C("sketch.spline.fit_point", points=[[0, 0], [20, -5], [40, -20], [45, -60], [30, -100]]),
      C("sketch.line", points=[[30, -100], [0, -100], [0, 0]]), C("sketch.finish"),
      C("solid.extrude", distance="10 mm", operation="new", body_name="P", name="Ex"),
      C("solid.fillet", edges=[[40, 10, 20]], radius="3 mm", name="SplineEdge")],
 # sweep circle along an arc+line path
 "e4_sweep": [C("sketch.create", plane="XZ", name="Path"), C("sketch.line", points=[[0, 0], [0, -50]]),
      C("sketch.arc.center_point", center=[30, -50], start="l1.end", end=[30, -80], clockwise=False), C("sketch.finish"),
      C("sketch.create", plane="XY", name="Prof"), C("sketch.circle.center", center=[0, 0], radius=6), C("sketch.finish"),
      C("solid.sweep", sketch="Prof", path_sketch="Path", path=["l1", "a1"], operation="new", body_name="W", name="Sweep")],
 # draft the side walls of a box
 "e4_draft": [C("solid.box", length=40, width=30, height=20, corner=[0, 0, 0], operation="new", body_name="B", name="Box"),
      C("solid.draft", faces=[[0, 15, 10], [40, 15, 10]], angle="5 deg", neutral="XY", name="Draft")],
 # variable fillet along a straight edge
 "e4_varfillet": [C("solid.box", length=80, width=30, height=20, corner=[0, 0, 0], operation="new", body_name="B", name="Box"),
      C("solid.fillet", edges=[[40, 30, 20]], radius="2 mm", type="variable", radius2="8 mm", start=[0, 30, 20], name="VarR")],
 # elliptical dome on a circular face
 "e4_dome_circle": [C("solid.cylinder", radius=44, height=10, base=[0, 0, 0], axis="Y", operation="new", body_name="D", name="Cyl"),
      C("solid.dome", face=[0, 10, 0], height="5 mm", name="Dome"),
      C("solid.fillet", edges=[[44, 10, 0]], radius="3 mm", name="DomeRim")],
 # shell a crowned (torus-intersected) block
 "e4_shell_crown": [C("solid.box", length=80, width=40, height=30, corner=[-40, 0, -15], operation="new", body_name="B", name="Box"),
      C("solid.cylinder", radius=140, height=60, base=[0, -100, -30], axis="Z", operation="intersect", targets=["B"], name="Crown"),
      C("solid.shell", faces=[[0, 0, 0]], thickness="3 mm", name="Shell")],
}
with ThreadPoolExecutor(8) as ex:
    list(ex.map(lambda kv: run(kv[0], kv[1], save=f"{kv[0]}.sc"), jobs.items()))
