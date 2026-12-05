import json, math
def dump(name, meta, C): json.dump({"meta":meta,"commands":C}, open(f"parts/{name}.json","w"), indent=1)
def mk():
    C=[]
    return C, (lambda cmd, **p: C.append({"command":cmd,"params":p}))
# ---- RS02
C,add=mk()
add("parameters.add", name="rs_body_len", expression="27.5 mm")
add("solid.cylinder", radius="motor_r", height="rs_body_len", base=[0,0,"-rs_body_len"], axis="Z", operation="new", body_name="RS02", name="MotorBody")
add("solid.cylinder", radius="36 mm", height="motor_depth - rs_body_len", base=[0,0,"-motor_depth"], axis="Z", operation="join", name="RearCap")
for ang in (45,225):
    c,s=math.cos(math.radians(ang)),math.sin(math.radians(ang))
    def P(r,t): return [f"({r})*cos({ang} deg) - ({t})*sin({ang} deg)", f"({r})*sin({ang} deg) + ({t})*cos({ang} deg)"]
    add("sketch.create", plane="XY", offset="-motor_depth", name=f"Conn{ang}Sk")
    add("sketch.line", points=[P("22 mm","-3 mm"),P("38 mm","-3 mm"),P("38 mm","3 mm"),P("22 mm","3 mm")], closed=True)
    add("sketch.finish")
    add("solid.extrude", distance="12.4 mm", operation="join", name=f"Connector{ang}")
add("solid.cylinder", diameter="2.5 mm", height="6.5 mm", base=["stator_bc_r",0,"-6 mm"], axis="Z", operation="cut", name="StatorHole")
add("solid.pattern.circular", features=["StatorHole"], axis="Z", count=9, name="StatorHoles")
add("solid.cylinder", diameter="3.3 mm", height="6.5 mm", base=["output_bc_r",0,"-6 mm"], axis="Z", operation="cut", name="OutputHole")
add("solid.pattern.circular", features=["OutputHole"], axis="Z", count=6, name="OutputHoles")
add("material.create", name="RS02 equivalent 405 g", density_g_cm3=405/205.7058, color="#8a8d90")
add("material.assign", bodies=["RS02"], material="RS02 equivalent 405 g")
add("appearance.assign", bodies=["RS02"], color="#8a8d90")
dump("rs02_envelope",{"bodies":["RS02"],"mirror_y":False,"material":"purchased (RobStride RS02 envelope)","setups":"purchased part stand-in; canonical frame (axis Z, output face z=0 facing +Z)"},C)
# ---- bearings
for nm,body,od,idd,w in [("brg_6810","Brg6810","brg_od","brg_id","brg_w"),("brg_6001","Brg6001","knee_brg_od","knee_brg_id","knee_brg_w")]:
    C,add=mk()
    add("solid.cylinder", diameter=od, height=w, base=[0,0,0], axis="Z", operation="new", body_name=body, name="Outer")
    add("solid.cylinder", diameter=idd, height=f"({w}) + 2 mm", base=[0,0,"-1 mm"], axis="Z", operation="cut", targets=[body], name="Bore")
    add("material.assign", bodies=[body], material="Steel")
    add("appearance.assign", bodies=[body], color="#b8bcc0")
    dump(nm,{"bodies":[body],"mirror_y":False,"material":"purchased bearing envelope (sealed ring; no balls modeled)","setups":"purchased"},C)
# ---- M18 pack
C,add=mk()
for n,e in [("pk_len","134.6 mm"),("pk_w","86.4 mm"),("pk_h","88.9 mm"),("pk_head_top","79.5 mm"),("pk_rail_h","12.7 mm"),
            ("pk_head_len","64.5 mm"),("pk_front_gap","16.2 mm"),("pk_slot_w","47 mm")]:
    add("parameters.add", name=n, expression=e)
add("solid.box", length="pk_w", width="pk_len", height="pk_head_top - pk_rail_h", corner=["-pk_w/2",0,0], operation="new", body_name="M18Pack", name="MainBlock")
add("solid.box", length="pk_slot_w", width="pk_head_len", height="pk_h - (pk_head_top - pk_rail_h)", corner=["-pk_slot_w/2","pk_len - pk_front_gap - pk_head_len","pk_head_top - pk_rail_h"], operation="join", name="RailTower")
add("material.create", name="M18 8Ah equivalent 1.08 kg", density_g_cm3=1080/843.8427, color="#7a1414")
add("material.assign", bodies=["M18Pack"], material="M18 8Ah equivalent 1.08 kg")
add("appearance.assign", bodies=["M18Pack"], color="#7a1414")
dump("m18_pack",{"bodies":["M18Pack"],"mirror_y":False,"material":"purchased pack envelope","setups":"purchased"},C)
