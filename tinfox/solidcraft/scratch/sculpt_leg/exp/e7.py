from ins import *
th = load_gen(ROOT/"scratch/sculpt_leg/gen_thigh.py"); P = th.P
base = th.OUTLINE_PARAMS + th.outline_cmds("OSk", "cheek_out_y0 - 26.3 mm") + [
    C("solid.extrude", distance="42.3 mm", operation="new", body_name="T", name="Prism")]
def crown(ax_y, r1, fall="4 mm"):
    pr = [P("to_cy","101 mm"),P("to_cx","0 mm"),P("to_ax_y",ax_y),P("to_r_up",r1),P("to_fall",fall),
          P("to_s","to_fall / 170 mm", unit=""), P("to_k","1 / sqrt(1 + to_s^2)", unit=""),
          P("to_z_up","64 mm"),P("to_z_dn","knee_z - 40 mm")]
    return pr + [C("sketch.create", plane="YZ", offset="to_cx", name="CrownSketch"),
        C("sketch.line", points=[["0 mm", "to_z_dn"], ["0 mm", "to_z_up"], ["to_cy - to_r_up + sqrt(to_r_up^2 - to_z_up^2)", "to_z_up"]]),
        C("sketch.arc.center_point", center=["to_cy - to_r_up", "0 mm"], start="l2.end",
          end=["to_cy - to_r_up + to_r_up*to_k", "-to_s*to_r_up*to_k"], clockwise=True),
        C("sketch.line", points=["a1.end", ["to_cy - to_r_up + to_r_up*to_k + to_s*(to_z_dn + to_s*to_r_up*to_k)", "to_z_dn"], "l1.start"]),
        C("sketch.finish"),
        C("solid.revolve", sketch="CrownSketch", axis={"origin": ["to_cx", "to_ax_y", 0], "dir": [0, 0, 1]}, operation="intersect", targets=["T"], name="Crown")]
def rim(y): return [C("solid.fillet", edges=[[0, y, 44]], radius="6 mm", name="Rim")]
import math
def ytop44(r1): return 101 - (r1 - math.sqrt(r1**2 - 44**2))
jobs = {
 "i_C_450_220": base + crown("-349 mm", "220 mm") + rim(ytop44(220)),
 "i_B_700_323": base + crown("-599 mm", "323 mm") + rim(ytop44(323)),
 "i_D_300_140": base + crown("-199 mm", "140 mm") + rim(ytop44(140)),
}
many(jobs)
