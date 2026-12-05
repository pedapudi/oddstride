import json
def build(conv, faces=None):
    C=[]
    c=lambda cmd,**p: C.append({"command":cmd,"params":p})
    c("sheet.manage_rules",name="AL2",thickness="2 mm",k_factor=0.5,bend_radius="2 mm",active=True)
    c("sketch.create",plane="XY",name="BaseSk")
    c("sketch.line",points=[[0,0],[40,0],[40,10],[40,11],[50,11],[50,19],[40,19],[40,20],[40,30],[0,30]],closed=True)
    c("sketch.finish")
    c("solid.extrude",distance="2 mm",operation="new",body_name="P",name="Base")
    for i,(y0,y1) in enumerate(((0,10),(20,30))):
        c("sketch.create",plane="XZ",offset=f"{y0} mm",name=f"BendSk{i}")
        c("sketch.line",points=[[40,0],[40,-2]])
        c("sketch.arc.center_point",center=[40,-4],start="l1.end",end=[42,-4],clockwise=True)
        c("sketch.line",points=["a1.end",[44,-4]])
        c("sketch.arc.center_point",center=[40,-4],start="l2.end",end="l1.start",clockwise=False)
        c("sketch.finish")
        c("solid.extrude",distance=f"{y1-y0} mm",operation="join",name=f"Bend{i}")
    c("sketch.create",plane="YZ",offset="42 mm",name="FlSk")
    c("sketch.line",points=[[0,4],[10,4],[10,10],[20,10],[20,4],[30,4],[30,30],[0,30]],closed=True)
    c("sketch.finish")
    c("solid.extrude",distance="2 mm",operation="join",name="Flange")
    c("inspect.measure")
    p=dict(conv[1]); 
    c(conv[0],**p)
    c("inspect.measure")
    c("sheet.flat_pattern",body="P",summary=True)
    return {"commands":C}
v={"recognize":("sheet.recognize",dict(body="P",rule="AL2")),
   "convert":("sheet.convert",dict(body="P",face=[20,15,2],faces=[[40+2*0.7071,5,4-2*0.7071],[40+2*0.7071,25,4-2*0.7071],[42,15,20]],rule="AL2"))}
for k,cv in v.items():
    json.dump(build(cv),open(f"repro2_bridge_{k}.json","w"),indent=1)
