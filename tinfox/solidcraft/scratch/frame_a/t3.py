import math
import json
C=[]
def c(cmd,**p): C.append({"command":cmd,"params":p})
c("sheet.manage_rules",name="AL5052",thickness="3.175 mm",k_factor=0.42,bend_radius="3.175 mm",active=True)
c("sketch.create",plane="XY",offset="-49.175 mm",name="BaseSk")
c("sketch.line",points=[[96,-25],[139.1,-25],[139.1,-17],[152,-17],[152,17],[139.1,17],[139.1,25],[96,25]],closed=True)
c("sketch.finish")
c("solid.extrude",distance="3.175 mm",operation="new",body_name="Floor",name="Base")
def bend_y(name,cx,cz,y0,y1,a0pt,a1pt,cw):
    # quarter annulus in XZ plane (sketch y=-Z); a0pt/a1pt are unit dirs (dx,dz) from centre
    ri,ro=3.175,6.35
    p=lambda r,d:[cx+r*d[0],-(cz+r*d[1])]
    c("sketch.create",plane="XZ",offset=f"{y0} mm",name=name+"Sk")
    c("sketch.line",points=[p(ro,a0pt),p(ri,a0pt)])
    c("sketch.arc.center_point",center=[cx,-cz],start="l1.end",end=p(ri,a1pt),clockwise=cw)
    c("sketch.line",points=["a1.end",p(ro,a1pt)])
    c("sketch.arc.center_point",center=[cx,-cz],start="l2.end",end="l1.start",clockwise=not cw)
    c("sketch.finish")
    c("solid.extrude",distance=f"{y1-y0} mm",operation="join",name=name)
bend_y("BendA",139.1,-42.825,18,25,(0,-1),(1,0),True)
bend_y("BendB",139.1,-42.825,-25,-18,(0,-1),(1,0),True)
# flange panel in YZ plane at X 142.275 (sketch x=+Y, y=+Z)
c("sketch.create",plane="YZ",offset="142.275 mm",name="FlangeSk")
c("sketch.line",points=[[-25,-42.825],[-18,-42.825],[-18,-35.5],[18,-35.5],[18,-42.825],[25,-42.825],[25,36.45],[-25,36.45]],closed=True)
for y,z in ((15,25),(-15,25),(15,-25),(-15,-25)):
    c("sketch.circle.center",center=[y,z],diameter="8.1 mm")
c("sketch.finish")
c("solid.extrude",distance="3.175 mm",operation="join",name="Flange")
bend_y("TopBend",148.625,36.45,-25,25,(-1,0),(0,1),False)
c("sketch.create",plane="XY",offset="39.625 mm",name="RetSk")
c("sketch.line",points=[[148.625,-25],[184.5,-25],[184.5,25],[148.625,25]],closed=True)
c("sketch.finish")
c("solid.extrude",distance="3.175 mm",operation="join",name="Return")
c("sheet.convert",body="Floor",face=[120,0,-46],faces=[[139.1+3.175*math.cos(math.radians(-45)),21,-42.825+3.175*math.sin(math.radians(-45))],[139.1+3.175*math.cos(math.radians(-45)),-21,-42.825+3.175*math.sin(math.radians(-45))],[142.275,0,0],[148.625-6.35*math.cos(math.radians(45)),0,36.45+6.35*math.sin(math.radians(45))],[170,0,42.8]],rule="AL5052")
c("sheet.flat_pattern",body="Floor",summary=True)
json.dump({"commands":C},open("t3.json","w"),indent=0)
