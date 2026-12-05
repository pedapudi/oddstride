import json
def X(u,v): return f"({u})*cos(crank_phase) - ({v})*sin(crank_phase)"
def Y(u,v): return f"-(({u})*sin(crank_phase) + ({v})*cos(crank_phase))"   # sketch y on XZ plane = -z
def pt(u,v): return [X(u,v), Y(u,v)]
C=[]
def add(cmd, **p): C.append({"command":cmd,"params":p})
for n,e in [("cr_hub_r","18 mm"),("cr_boss_r","8 mm"),("cr_hub_t","6.3 mm"),
            ("cr_y0","knee_motor_face_y + cr_hub_t"),("cr_y1","cr_y0 + fork_seat_span"),
            ("cr_g0","rod_y - fork_gap/2"),("cr_g1","rod_y + fork_gap/2"),
            ("cr_ct","cr_g0 - cr_y0"),
            ("cr_cb","(cr_hub_r - cr_boss_r)/crank_r"),("cr_sb","sqrt(1 - cr_cb*cr_cb)"),
            ("cr_tab_a","crank_r - 8 mm"),("cr_tab_b","crank_r + 8 mm"),
            ("cr_wall_in","-8.5 mm"),("cr_wall_out","-11.5 mm")]:
    add("parameters.add", name=n, expression=e)
add("solid.cylinder", radius="cr_hub_r", height="cr_hub_t", base=[0,"knee_motor_face_y",0], axis="Y",
    operation="new", body_name="InputCrank", name="Hub")
add("solid.cylinder", radius="cr_hub_r", height="cr_ct", base=[0,"cr_y0",0], axis="Y", operation="join", name="InnerHubPlateau")
add("solid.cylinder", radius="cr_boss_r", height="cr_ct", base=["crank_px","cr_y0","crank_pz"], axis="Y", operation="join", name="InnerBoss")
def poly(sk, off, pts, name, dist):
    add("sketch.create", plane="XZ", offset=off, name=sk)
    add("sketch.line", points=pts, closed=True)
    add("sketch.finish")
    add("solid.extrude", distance=dist, operation="join", name=name)
# inner cheek outline: tangent from the hub circle (lower, -v side) to the tab corner B, tab, boss tangent, upper hull line back to the hub
for n,e in [("cr_ad","sqrt(cr_tab_b*cr_tab_b + cr_wall_out*cr_wall_out)"),("cr_cg","cr_hub_r/cr_ad"),("cr_sg","sqrt(1 - cr_cg*cr_cg)")]:
    add("parameters.add", name=n, expression=e)
tab=lambda: [pt("cr_tab_a","cr_wall_out"),pt("cr_tab_b","cr_wall_out"),pt("cr_tab_b","0 mm"),pt("cr_tab_a","0 mm")]
poly("InnerOutlineSk","cr_y0",[pt("cr_hub_r*(cr_tab_b*cr_cg + cr_wall_out*cr_sg)/cr_ad","cr_hub_r*(cr_wall_out*cr_cg - cr_tab_b*cr_sg)/cr_ad"),
     pt("cr_tab_b","cr_wall_out"),pt("cr_tab_b","0 mm"),
     pt("crank_r + cr_boss_r*cr_cb","cr_boss_r*cr_sb"), pt("cr_hub_r*cr_cb","cr_hub_r*cr_sb")],"InnerOutline","cr_ct")
add("solid.cylinder", radius="cr_boss_r", height="cr_y1 - cr_g1", base=["crank_px","cr_g1","crank_pz"], axis="Y", operation="join", name="OuterBoss")
poly("OuterTabSk","cr_g1",tab(),"OuterTab","cr_y1 - cr_g1")
poly("BridgeSk","cr_g0",[pt("cr_tab_a","cr_wall_out"),pt("cr_tab_b","cr_wall_out"),pt("cr_tab_b","cr_wall_in"),pt("cr_tab_a","cr_wall_in")],"Bridge","fork_gap")
# cuts
add("solid.cylinder", diameter="6.1 mm", height="cr_y1 - cr_y0 + 2 mm", base=["crank_px","cr_y0 - 1 mm","crank_pz"], axis="Y", operation="cut", name="PinBore")
add("solid.cylinder", diameter="10 mm", height="cr_y0 - knee_motor_face_y + cr_ct + 2 mm", base=[0,"knee_motor_face_y - 1 mm",0], axis="Y", operation="cut", name="CentreBore")
add("solid.cylinder", diameter="m4_clear", height="cr_hub_t + 2 mm", base=["output_bc_r","knee_motor_face_y - 1 mm",0], axis="Y", operation="cut", name="ScrewHole")
add("solid.cylinder", diameter="8.5 mm", height="cr_ct + 1 mm", base=["output_bc_r","cr_y0",0], axis="Y", operation="cut", name="HeadPocket")
add("solid.pattern.circular", features=["ScrewHole","HeadPocket"], axis="Y", count=6, name="ScrewPattern")
add("material.assign", bodies=["InputCrank"], material="Aluminum")
add("appearance.assign", bodies=["InputCrank"], color="#1e211f")
meta={"bodies":["InputCrank"],"mirror_y":True,"material":"6061-T6 CNC (print PETG-CF first)",
 "process":"3 axis CNC, 3 setups",
 "setups":"-Y (hub face y 57.4): hub contour R18, 6 x 4.5 holes (or drill from +Y), centre 10 bore. +Y (outer seat face y 82.3): arm/outer cheek contour down to the inner cheek top face (y 68.625), pin bore 6.1 through, inner cheek contour, 6 x 8.5 head pockets (4.9 deep) and centre bore. Side setup, cutter axis along the crank-local +v direction (tangent, 12 deg below +x in the leg frame, i.e. direction (cos(-12), 0, sin(-12))): the fork gap slot, flat floor at the bridge inner face; opens to +v and radially inward, no undercut. All outline joints are tangent (no sharp inside corners); the 3 mm bridge-end/cheek-top corner is left to the cutter corner radius. Bridge is on the -v side of the pin: the rod only ever leaves the pin toward +v (36..144 deg from the radial direction)."}
json.dump({"meta":meta,"commands":C}, open("parts/input_crank.json","w"), indent=1)
