from ins import *
th = load_gen(ROOT/"scratch/sculpt_leg/gen_thigh.py"); P = th.P
base = th.OUTLINE_PARAMS + th.outline_cmds("OSk", "cheek_out_y0 - 26.3 mm") + [
    C("solid.extrude", distance="42.3 mm", operation="new", body_name="T", name="Prism")]
tor = [P("to_cy","101 mm"),P("to_cx","0 mm"),P("to_ax_y","-100 mm"),P("to_r_up","323 mm"),P("to_r_dn","3600 mm"),P("to_z_up","64 mm"),P("to_z_dn","knee_z - 40 mm")] + th.crown_tool(["T"])
pick = [[0, 97.99, 44]]
jobs = {
 "i_flat_fillet": base + [C("solid.fillet", edges=[[0, 104.0, 44]], radius="6 mm")],
 "i_tor_fillet": base + tor + [C("solid.fillet", edges=pick, radius="6 mm")],
 "i_tor_chamfer": base + tor + [C("solid.chamfer", edges=pick, distance="4 mm")],
 "i_sph_fillet": base + [C("solid.sphere", radius="800 mm", center=[0, "101 mm - 800 mm", 0], operation="intersect", targets=["T"]), C("solid.fillet", edges=[[0, 99.79, 44]], radius="6 mm")],
 "i_cyl_fillet": base + [C("solid.cylinder", radius="201 mm", height="400 mm", base=[0, "-100 mm", "-300 mm"], axis="Z", operation="intersect", targets=["T"]), C("solid.fillet", edges=[[0, 101, 44]], radius="6 mm")],
 "i_tor_only": base + tor,
}
many(jobs)
