import json,sys
# Minimal reproducer: a 2 mm plate whose edge at x=40 carries a bend only over y 10..20; the strip y 0..8
# continues flat past the bend line to x=50 (a "bridge"). The flange rises over y 8..20 from z=10 (notched over the bridge).
def build(conv):
    C=[]
    c=lambda cmd,**p: C.append({"command":cmd,"params":p})
    c("sheet.manage_rules",name="AL2",thickness="2 mm",k_factor=0.5,bend_radius="2 mm",active=True)
    c("sketch.create",plane="XY",name="BaseSk")
    c("sketch.line",points=[[0,0],[50,0],[50,8],[40,8],[40,20],[0,20]],closed=True)
    c("sketch.finish")
    c("solid.extrude",distance="2 mm",operation="new",body_name="P",name="Base")
    # bend: axis along Y through (40, z=4), inner r 2 (base top z=2), outer r 4, from -Z to +X; y 10..20
    c("sketch.create",plane="XZ",offset="10 mm",name="BendSk")
    c("sketch.line",points=[[40,0],[40,-2]])
    c("sketch.arc.center_point",center=[40,-4],start="l1.end",end=[42,-4],clockwise=True)
    c("sketch.line",points=["a1.end",[44,-4]])
    c("sketch.arc.center_point",center=[40,-4],start="l2.end",end="l1.start",clockwise=False)
    c("sketch.finish")
    c("solid.extrude",distance="10 mm",operation="join",name="Bend")
    # flange x 42..44, y 8..20, z 4..30, notched (no material) over y 8..10 below z 10
    c("sketch.create",plane="YZ",offset="42 mm",name="FlSk")
    c("sketch.line",points=[[10,4],[20,4],[20,30],[8,30],[8,10],[10,10]],closed=True)
    c("sketch.finish")
    c("solid.extrude",distance="2 mm",operation="join",name="Flange")
    c("inspect.measure")
    c(conv[0],**conv[1])
    c("inspect.measure")
    c("sheet.flat_pattern",body="P",summary=True)
    return {"commands":C}
v={"convert":("sheet.convert",dict(body="P",face=[20,10,2],rule="AL2")),
   "recognize":("sheet.recognize",dict(body="P",rule="AL2"))}
for k,cv in v.items():
    json.dump(build(cv),open(f"repro_bridge_{k}.json","w"),indent=1)
