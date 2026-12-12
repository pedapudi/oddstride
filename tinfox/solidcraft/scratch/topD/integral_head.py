"""SolidCraft study of the integral front bay, lidar land and camera face."""
import json
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import rectangular_bay as old
import study as d
from study import HERE, ROOT, R1, R2, R3, WALL, DECK, box, build, cmd, cyl, ins, paint, rounded, run

X0 = old.X0
W = old.HALF_WIDTH
FRONT = 257
LID_EDGE = 113
RISE_X = (LID_EDGE + WALL,158)
LOW = d.PACK_TOP - 2
SEAT = LOW + R1 + WALL
LIDAR_X = FRONT - 45 - R1
LIDAR_OFFSET = 21.5
BAY_SHELF, HEAD_SHELF = 98,107
STEP_X = 105
FLOOR, SEAM = 101,126
SADDLE_X, SADDLE_Y = (14.5,173.65),34.0
PAD_START_X, PAD_Z = 145.8,42.8
DECK_MOUNTS = [(x,y) for x in (20,78) for y in (-27,27)]
PAD_MOUNTS = [(160,-28),(160,28)]
SENSOR_Y = (-48,0,48)
SENSOR_Z = 127
CAMERA_R = 9.5
GRAPHITE = d.GRAPHITE
NAME = "IntegratedHead"
LID = "HeadLid"


def parameters():
    p=d.parameters()
    return p+[cmd("parameters.add",name=k,expression=f"{v} mm") for k,v in (
        ("BayRoof",LOW),("HeadRise",SEAT-LOW),("BayWidth",2*W),("FrontPlane",FRONT),
        ("BayShelf",BAY_SHELF),("HeadShelf",HEAD_SHELF))]


def profile_edges(offset=0):
    a,b=RISE_X
    low=LOW-offset
    rise=SEAT-LOW
    run=b-a
    radius=(run*run+rise*rise)/(4*rise)
    lowc=(a,low+radius)
    highc=(b,low+rise-radius)
    # Sign is reversed in the XZ sketch's local vertical coordinate.
    pt=lambda p:(p[0],-p[1])
    shoulder=(a+run/2,low+rise/2)
    p=[(X0-4,low),(a,low),shoulder,(b,low+rise),(FRONT+4,low+rise),
       (FRONT+4,PAD_Z-5),(X0-4,PAD_Z-5)]
    return [(typ,pt(p[i]),pt(p[(i+1)%len(p)]),pt(c) if c else None)
            for i,(typ,c) in enumerate((("line",None),("cw",lowc),("ccw",highc),
                                          ("line",None),("line",None),("line",None),("line",None)))]


def primary(name, offset=0, x0=X0, x1=FRONT, z0=PAD_Z, edge_round=True):
    w=W-offset
    radius=2*R1-offset
    p=[cmd("sketch.create",plane="XY",offset=z0,name=f"{name}Plan"),
       cmd("sketch.rectangle.rounded",p0=[x0,-w],p1=[x1,w],radius=radius),
       cmd("sketch.finish"),
       cmd("solid.extrude",distance=f"BayRoof + HeadRise - {z0-offset-2} mm",
           operation="new",body_name=name,name=name)]
    tool=f"{name}RoofTool"
    p += d.arcs_sketch(tool,"XZ",-W-4,profile_edges(offset))
    p += [cmd("solid.extrude",distance=2*W+8,operation="new",body_name=tool,name=tool),
          cmd("solid.combine",target=name,tools=[tool],operation="intersect")]
    if edge_round:
        p += [cmd("solid.fillet",body=name,edges=[[max(x0+22,RISE_X[0]-30),w,LOW-offset]],
                  radius=f"Shoulder - {offset} mm",name=f"{name}ContinuousShoulder")]
    return p


def relief():
    tool,stem="LowerShelfRelief","SaddleStock"
    p=[box(tool,[X0-3,-W-5,PAD_Z-3],[FRONT+3,W+5,BAY_SHELF])]
    p+=rounded(stem,"XY",PAD_Z-4,[SADDLE_X[0],-SADDLE_Y],[SADDLE_X[1],SADDLE_Y],
               R1,BAY_SHELF-PAD_Z+6)
    p += [cmd("solid.combine",target=tool,tools=[stem],operation="cut"),
          cmd("solid.combine",target=NAME,tools=[tool],operation="cut")]
    # Remove one broad lower shoulder ahead of the electronics edge. The
    # straight transverse break is formed before any pocketing.
    trim,land="RaisedNoseRelief","FrontRootLand"
    p += [box(trim,[STEP_X,-W-5,PAD_Z-4],[FRONT+3,W+5,HEAD_SHELF])]
    p += rounded(land,"XY",PAD_Z-5,[SADDLE_X[0],-SADDLE_Y],
                 [SADDLE_X[1],SADDLE_Y],R1,HEAD_SHELF-PAD_Z+8)
    p += [cmd("solid.combine",target=trim,tools=[land],operation="cut"),
          cmd("solid.combine",target=NAME,tools=[trim],operation="cut"),
          box("CrownLanding",[X0-2,-W-4,PAD_Z-2],[PAD_START_X,W+4,DECK],"cut",NAME),
          box("ClearFrameRim",[96.9,-W-4,PAD_Z-2],[PAD_START_X,W+4,49.25+R3],"cut",NAME)]
    return p


def blank():
    return parameters()+primary(NAME)



PORT=([55,-15],[82,15])
BAY_PORT=([94.5,-16],[116,16])
HATCH_FASTENERS=[(x,y) for x in (150,223,243) for y in (-88,88)]
BAY_HOLES=(9,98.5)
CAP_HOLES_Y=(-63,63)


def common_shell():
    p=relief()
    # Two flat shelf sections protect the unbroken plan. Only the stem
    # continues down to the existing crown and frame pad.
    p += [cmd("solid.fillet",body=NAME,edges=[[7,W,BAY_SHELF],[192,W,HEAD_SHELF]],
              radius="DetailRadius",name="LowerShelfEdge")]
    return p


def open_bay():
    # Floor stays at Z101 behind the raised forward edge.
    name="BayInterior"
    p=rounded(name,"XY",FLOOR,[X0+WALL,-W+WALL],[STEP_X-1,W-WALL],
              2*R1-WALL,SEAT-FLOOR+2)
    p += [cmd("solid.fillet",body=name,faces=[[48,0,FLOOR]],
              radius="DetailRadius",name="PocketFloor"),
          cmd("solid.combine",target=NAME,tools=[name],operation="cut")]
    # A cable chase at the back wall of the hollow head bridges the two
    # voids without cutting through the visible lid reveal.
    p += rounded("ConcealedChase","YZ",STEP_X-4,[-88,110.8],[88,124.5],R2,40,
                 op="cut",target=NAME)
    return p


def body():
    p=common_shell()
    p += [box("LidOpening",[X0-2,-W-2,SEAM],[LID_EDGE,W+2,SEAT+2],"cut",NAME)]
    p += open_bay()
    # The forward shell is open to a straight tool from below.
    p += primary("HeadPocket", offset=WALL,x0=LID_EDGE+WALL, x1=FRONT-WALL,
                 z0=HEAD_SHELF-1)
    for y0,y1 in ((24,34),(-34,-24)):
        p += rounded(f"HeadRootWeb{y0}","XY",HEAD_SHELF-3,[LID_EDGE+WALL-2,y0],
                     [SADDLE_X[1],y1],R2,SEAT-HEAD_SHELF+5,
                     op="cut",target="HeadPocket")
    for x,y in HATCH_FASTENERS:
        p += [cyl("HatchLandStock",[x,y,HEAD_SHELF-3],5,SEAT-HEAD_SHELF+4,
                  target="HeadPocket")]
    p += [cmd("solid.combine",target=NAME,tools=["HeadPocket"],operation="cut")]
    for x,y in HATCH_FASTENERS:
        p += [cyl("HatchSeat",[x,y,HEAD_SHELF-1],5.1,4,target=NAME),
              cyl("HatchPilot",[x,y,HEAD_SHELF+2.9],1.25,8,target=NAME)]
    # The two chassis lands and the root pad share a central hollow saddle.
    p += rounded("RearSaddleDuct","XY",DECK-1,[SADDLE_X[0]+5,-21],[92,21],
                 R2,51.775,op="cut",target=NAME)
    p += rounded("ForwardSaddleDuct","XY",PAD_Z-1,[91,-22],[173,22],
                 R2,62,op="cut",target=NAME)
    p += rounded("SensorDeckPassage","XY",BAY_SHELF-3,BAY_PORT[0],BAY_PORT[1],R2,27,
                 op="cut",target=NAME)
    p += rounded("BridgeWebAccess","XZ",22,[141.5,-124.8],[160.5,-113.2],R2,14,
                 op="cut",target=NAME)
    for x,y in DECK_MOUNTS:
        p += [cyl("CrownM4",[x,y,DECK-1],1.65,10,target=NAME)]
    for y in (-28,28):
        p += [cyl("FrameRootM4",[160,y,PAD_Z-1],2.25,110,target=NAME),
              cyl("RootDriverAccess",[160,y,PAD_Z+4],4.25,110,target=NAME)]
    # Stock CAD puck holes are accurate for the preview stand-in.
    for x in (LIDAR_X-41/math.sqrt(2),LIDAR_X+41/math.sqrt(2)):
        for y in (-41/math.sqrt(2),41/math.sqrt(2)):
            p += [cyl("PuckM3",[x,y,SEAT-10],1.65,12,target=NAME)]
    p += rounded("LidarLeadPort","XY",SEAT-9,[LIDAR_X-7,58],
                 [LIDAR_X+7,81],R2,11,op="cut",target=NAME)
    for y in SENSOR_Y:
        p += [cyl("CameraBore",[FRONT-8,y,SENSOR_Z],CAMERA_R,10,"X",target=NAME)]
    for sy in (-1,1):
        p += [cyl("CameraCarrierM3",[FRONT-19,sy*63,SENSOR_Z],1.65,20,"X",target=NAME)]
    # Lid lugs are part of the lower pocket and stop on its planar reveal.
    for x in BAY_HOLES:
        for y in CAP_HOLES_Y:
            p += [cmd("solid.cylinder",name="LidScrewLand",base=[x,y,FLOOR-.3],
                      radius=R2,height=SEAM-FLOOR+.3,axis="Z",operation="join",targets=[NAME]),
                  cyl("LidM3Pilot",[x,y,SEAM-8],1.25,9,target=NAME)]
    return p+paint(NAME,GRAPHITE)


def lid():
    p=[box("RearLidSplit",[X0-2,-W-2,SEAM+R3],[LID_EDGE-R3,W+2,SEAT+2],
           "intersect",NAME)]
    p += rounded("LidPocket","XY",SEAM+R3-1,[X0+R1+WALL,-W+R1+WALL],
                 [LID_EDGE-4,W-R1-WALL],R2,LOW-WALL-(SEAM+R3-1),
                 op="cut",target=NAME)
    for x in BAY_HOLES:
        for y in CAP_HOLES_Y:
            p += [cmd("solid.cylinder",name="LidContactLand",base=[x,y,SEAM],
                      radius=R2,height=LOW-WALL+0.5-SEAM,axis="Z",operation="join",
                      targets=[NAME]),
                  cyl("LidM3Clearance",[x,y,SEAM-1],1.65,LOW-SEAM+3,target=NAME),
                  cyl("LidSpotface",[x,y,LOW-3.1],3.1,5,target=NAME)]
    return p+paint(NAME,GRAPHITE)


def sensors():
    p=[]
    for i,y in enumerate(SENSOR_Y):
        cam=f"Camera{i+1}"
        glass=f"CameraLens{i+1}"
        p += [cyl(cam,[FRONT-15,y,SENSOR_Z],CAMERA_R-0.8,14.7,"X")]
        p += paint(cam,"#344143","PLA")
        p += [cyl(glass,[FRONT-.33,y,SENSOR_Z],5.9,.24,"X")]+paint(glass,"#0e1718","PLA")
    p += rounded("SensorCarrier","YZ",FRONT-15,[-67,SENSOR_Z-13],[67,SENSOR_Z+13],
                 R2,2)
    for i,y in enumerate(SENSOR_Y):
        p += [cyl(f"CarrierBore{i}",[FRONT-16,y,SENSOR_Z],6,4,"X",target="SensorCarrier")]
    for sy in (-1,1):
        p += [cyl("CarrierNutClearance",[FRONT-16,sy*63,SENSOR_Z],1.65,4,"X",
                  target="SensorCarrier")]
    p += paint("SensorCarrier",GRAPHITE)
    return p


def hatch():
    n="HeadUndersideHatch"
    p=rounded(n,"XY",HEAD_SHELF,[LID_EDGE+WALL+R3,-W+WALL+R3],
              [FRONT-WALL-R3,W-WALL-R3],2*R1-WALL,3)
    p += rounded("HeadRootCutout","XY",HEAD_SHELF-1, [LID_EDGE+WALL-4,-SADDLE_Y-R3],
                 [SADDLE_X[1]+R3,SADDLE_Y+R3],R2,5,op="cut",target=n)
    for i,(x,y) in enumerate(HATCH_FASTENERS):
        p += [cyl(f"HatchM3Clearance{i}",[x,y,HEAD_SHELF-.1],1.65,3.2,target=n)]
        p += [cyl(f"HatchFlatHeadPocket{i}",[x,y,HEAD_SHELF-1],3.1,2,target=n)]
    return p+paint(n,GRAPHITE)


def crown():
    n="CrownWithTail"
    p=rounded("HeadFeedthrough","XY",DECK-d.SHEET-1,PORT[0],PORT[1],R2,
              d.SHEET+2,op="cut",target=n)
    for x,y in DECK_MOUNTS:
        p+=[cyl("HeadM4",[x,y,DECK-d.SHEET-1],2.25,d.SHEET+2,target=n)]
    return p+paint(n,GRAPHITE)


def parts():
    source=HERE/"HeadMaster.sc"
    tasks=(("IntegratedHead",body(),source),("IntegratedHeadLid",lid(),source),
           ("IntegratedCrown",crown(),HERE/"OverhangCrown.sc"),
           ("IntegratedSensors",sensors(),None),("IntegratedHatch",hatch(),None))
    with ThreadPoolExecutor(4) as pool:
        worker=[pool.submit(build,*job) for job in tasks]
        for w in worker:
            w.result()


if __name__=="__main__":
    mode=sys.argv[1]
    if mode=="blank":
        build("HeadMaster",blank())
    elif mode=="parts":
        parts()
