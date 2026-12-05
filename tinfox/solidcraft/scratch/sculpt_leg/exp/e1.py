from h import *
th = load_gen(ROOT/"scratch/thigh/gen.py")
P = th.P
crown = [P("sl_cy", "cheek_out_y1 + 5 mm"), P("sl_ax_y", "-100 mm"), P("sl_r_up", "323 mm"), P("sl_r_dn", "2890 mm"),
         P("sl_z_up", "60 mm"), P("sl_z_dn", "knee_z - 40 mm")]
def crown_tool(op, targets):
    return [C("sketch.create", plane="YZ", name="CrownSk"),
        C("sketch.line", points=[["0 mm", "sl_z_dn"], ["0 mm", "sl_z_up"], ["sl_cy - sl_r_up + sqrt(sl_r_up^2 - sl_z_up^2)", "sl_z_up"]]),
        C("sketch.arc.center_point", center=["sl_cy - sl_r_up", "0 mm"], start="l2.end", end=["sl_cy", "0 mm"], clockwise=True),
        C("sketch.arc.center_point", center=["sl_cy - sl_r_dn", "0 mm"], start="a1.end", end=["sl_cy - sl_r_dn + sqrt(sl_r_dn^2 - sl_z_dn^2)", "sl_z_dn"], clockwise=True),
        C("sketch.line", points=["a2.end", "l1.start"]),
        C("sketch.finish"),
        C("solid.revolve", sketch="CrownSk", axis={"origin": [0, "sl_ax_y", 0], "dir": [0, 0, 1]}, operation=op, targets=targets, name="Crown")]
base = th.OUTLINE_PARAMS + crown + th.outline_cmds("OSk", "cheek_out_y0 - 26.3 mm") + [
    C("solid.extrude", distance="40 mm", operation="new", body_name="T", name="Prism")]
r = run("e1_crown", base + crown_tool("intersect", ["T"]))
r = run("e1_crown_fillet8", base + crown_tool("intersect", ["T"]) + [C("solid.fillet", edges=[[0, 98.0, 44]], radius="8 mm", name="Rim")])
r = run("e1_crown_fillet6", base + crown_tool("intersect", ["T"]) + [C("solid.fillet", edges=[[0, 98.0, 44]], radius="6 mm", name="Rim")])
