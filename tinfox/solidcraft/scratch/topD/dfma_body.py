"""Private DFMA body geometry and installed PCB keep-ins."""
import json
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

import study as d
import overhang as o
import rectangular_bay as b
import working_boards as pcb
import pan_extension as pan
from study import HERE, ROOT, DECK, R1, R2, R3, WALL, CAMERAS
from study import box, rounded, cyl, cmd, paint, build, ins

SKIN="#687476"
FORMED="#c4a06e"
CUT="#adb9ba"
OPTICAL="#445053"
W=2*b.HALF_WIDTH
BEAM_X=132.45
BEAM_Y=25
TOP=-5.5
BASE=TOP-24
THICK=2.5
BEND=3
PAN_HOLES=[(x,y) for x in (-104,104) for y in (-16.5,16.5)]
SENSOR_SEAT=121.29
BAY_APEX=112
BAY_SPLIT=98
PDN_X=6.6
PDN_BOTTOM=32.25

def plastic(n, color=SKIN):
    return [cmd("material.create",name="PETG-CF study",density_g_cm3=1.27,color=color),
            cmd("material.assign",bodies=[n],material="PETG-CF study"),
            cmd("appearance.assign",bodies=[n],color=color)]

def profile(name,plane,offset,points,depth):
    return [cmd("sketch.create",plane=plane,offset=offset,name=name+"Profile"),
            cmd("sketch.line",points=points+[points[0]]),cmd("sketch.finish"),
            cmd("solid.extrude",distance=depth,operation="new",body_name=name,name=name)]

def hat():
    n="BrakeHat"
    y=BEAM_Y
    t=THICK
    r=BEND
    yc=y-(r+t)
    zc=TOP-r-t
    center=(yc,zc)
    half=[
        ("line",(0,TOP),(yc,TOP),None),
        ("cw",(yc,TOP),(y,zc),center),
        ("line",(y,zc),(y,BASE+t),None),
        ("line",(y,BASE+t),(y-t,BASE+t),None),
        ("line",(y-t,BASE+t),(y-t,zc),None),
        ("ccw",(y-t,zc),(yc,TOP-t),center),
        ("line",(yc,TOP-t),(0,TOP-t),None)]
    flip=lambda p:(-p[0],p[1]) if p else None
    whole=half+[ (s,flip(z),flip(a),flip(c)) for s,a,z,c in reversed(half)]
    p=d.arcs_sketch("ConstantBrakeSection","YZ",-(BEAM_X-t),whole)
    p += [cmd("solid.extrude",distance=2*(BEAM_X-t),operation="new",body_name=n,name=n)]
    for x in (-74,-64):
        for y in (-13,13):
            p += [cyl("BridgeM4Pem",[x,y,TOP-3],2.25,4,target=n)]
    for x in (-52,58):
        for y in (-14,14):
            p += [cyl("RackM3Pem",[x,y,TOP-3],1.7,4,target=n)]
    return p+paint(n,FORMED)

def frame():
    n="EndFrame"
    p=[]
    for y in (-13,13):
        for z in (BASE+7,TOP-6.5):
            p += [cyl("VisibleFrameM4",[131.6,y,z],2.25,45.6,"X",target=n),
                  cyl("FrameSocketSeat",[141.45,y,z],4.25,35.75,"X",target=n)]
    for y in (-20,20):
        p += [cyl("FrameBodyDowel",[131.8,y,BASE+12],2,4.65,"X",target=n)]
    return p+paint(n,CUT)

def closure():
    n="BrakeClosure"
    t=THICK
    # Two end tabs turn up from the closure and bolt face-on to the stock
    # frames. They locate the brake skeleton before the frame screws engage.
    q=[(-BEAM_X,BASE), (BEAM_X,BASE), (BEAM_X,TOP),
       (BEAM_X-t,TOP), (BEAM_X-t,BASE+t),(-BEAM_X+t,BASE+t),
       (-BEAM_X+t,TOP),(-BEAM_X,TOP)]
    p=profile(n,"XZ",-BEAM_Y,[(x,-z) for x,z in q],2*BEAM_Y)
    for x in (-BEAM_X,BEAM_X):
        a=x-3 if x>0 else x-1
        for y in (-13,13):
            for z in (BASE+7,TOP-6.5):
                p += [cyl("FrameM4",[a,y,z],2.25,4,"X",target=n)]
    for x in (-BEAM_X,BEAM_X):
        a=x-3 if x>0 else x-1
        for y in (-20,20):
            p+=[cyl("LocatingDowel",[a,y,BASE+12],2.05,4,"X",target=n)]
    for x,y in PAN_HOLES:
        p+=[cyl("PanNutSeat",[x,y,BASE-.5],2.1,3.5,target=n)]
    for sx in (-1,1):
        for x in (5.7,89.3):
            for y in (-16.5,16.5):
                p+=[cyl("BreakoutM3Pem",[sx*x,y,BASE-.5],2,3.5,target=n)]
    return p + paint(n,FORMED)

def bridge():
    n="BrakePackBridge"
    deck=[(-131.65,-80),(-82,-80),(-82,80),(-131.65,80)]
    p=profile(n,"XY",44.05,deck,3.175)
    # The descending central brake channel narrows into the 50 mm skeleton.
    # Stock is a continuous blank with two full-width straight bends at
    # the central tongue. CAD records the nominal formed surfaces.
    spine=[(-83,44.05),(-80,44.05),(-80,TOP),(-61,TOP),
           (-61,TOP+3.175),(-76.825,TOP+3.175),(-76.825,47.225),(-83,47.225)]
    p+=profile("BridgeTongue","XZ",-23.5,[(x,-z) for x,z in spine],47)
    p += [cmd("solid.combine",target=n,tools=["BridgeTongue"],operation="join")]
    for x in (-116.5,-91.5):
        for y in (-54.2,54.2):
            p+=[cyl("ReceiverM4",[x,y,43.8],2.2,4,target=n)]
    for x in (-74,-64):
        for y in (-13,13):
            p+=[cyl("BridgeM4",[x,y,TOP-1],2.2,5,target=n)]
    return p+paint(n,FORMED)

def receiver():
    n="TwinPackReceiver"
    a,bx=-127.85,-82
    # One flat-print part shares the rail datum. The centre web ends
    # below both cases and leaves their 22 mm finger lane open above.
    p=rounded(n,"XY",DECK,[a,-77.7],[bx,77.7],R2,2.4)
    for i,y in enumerate((-54.2,54.2)):
        tool=f"PackRail{i}"
        p+=rounded(tool,"XY",DECK+.15,[a,y-23.5],[o.CENTER+32.5,y+23.5],R2,d.PACK_BASE-DECK-.15)
        p+=[cmd("solid.combine",target=n,tools=[tool],operation="join")]
        for k,dy in enumerate((-16.5,16.5)):
            p+=rounded(f"RailChannel{i}_{k}","XY",d.PACK_BASE-2.2,
                       [a-1,y+dy-2.5],[o.CENTER+27,y+dy+2.5],R3,3,
                       op="cut",target=n)
        for x in (-116.5,-91.5):
            p+=[cyl("ReceiverM4",[x,y,DECK-.5],2.25,6,target=n)]
    return p+plastic(n,OPTICAL)

def rack():
    n="ServiceRack"
    # The electronics cassette guides lift out with the upper skin off.
    p=[box(n,[-72,-69,TOP],[-67,69,TOP+2.4])]
    for part,lo,hi in (
        ("RackCrossMember",[-70,-29,TOP],[64,29,TOP+2.4]),
        ("RackFrontRoot",[59,-69,TOP],[64,69,TOP+2.4]),
        ("RackRearWeb",[-72,-68,TOP+2.1],[-70.4,68,23.4]),
        ("RackFrontWeb",[60.4,-68,TOP+2.1],[62.4,68,23.4]),
        ("GuideCoreRear",[-72,-65,-1.4],[-68,65,1]),
        ("GuideCoreFront",[58,-65,-1.4],[62,65,1]),
        ("GuideLogicRear",[-72,-63,21.1],[-50,63,23.5]),
        ("GuideLogicFront",[54,-63,21.1],[62,63,23.5]),
        ("PDNGuideRailLeft",[-72,-72,19.5],[7,-66,23.4]),
        ("PDNLeftRiser",[3.8,-73,21],[6.2,-67.8,104]),
        ("PDNLeftStop",[3.8,-73,29.5],[9,-67.8,32.2])):
        p += [box(part,lo,hi),cmd("solid.combine",target=n,tools=[part],operation="join")]
    p += [box("BridgeLapPocket",[-74,-24.3,-6],[-60,24.3,-2.15],"cut",n)]
    for x in (-52,58):
        for y in (-14,14):
            p += [cyl("RackM3Clearance",[x,y,TOP-1],1.7,6,target=n)]
    return p+plastic(n,"#4d5859")

def upper():
    n="CrownWithTail"
    p=[box("VerticalPackBridgeClearance",[-135,-80.8,-.1],[-75,80.8,60],"cut",n),
       box("ThinTheUnloadedRoof",[-74,-65,43.95],[96,65,DECK-2.4],"cut",n)]
    # Independent transverse PDN board drops through the printed roof.
    p+=rounded("PDNRiserPassage","XY",DECK-5,[0,-77],[46,77],R2,9,op="cut",target=n)
    return p+plastic(n)

def bay_blank():
    n="PrintBay"
    p=d.parameters()+[cmd("parameters.add",name=k,expression=f"{v} mm")
                      for k,v in (("BayApex",BAY_APEX),("CrownRadius",b.CROWN_R))]
    p += b.crowned_profile(n,BAY_SPLIT)
    return p

def baybody():
    n="PrintBay"
    p=[box("BayLidBreak",[b.X0-1,-100,97],[b.X1+1,100,103],"intersect",n)]
    # A rear transverse well serves the upright PDN. The two arms reach
    # the deck and leave the occupied tube unobstructed.
    stem="PDNWellStock"
    p+=rounded(stem,"XY",DECK,[0,-77],[37,77],R2,56.0)
    p += [cmd("solid.combine",target=n,tools=[stem],operation="join")]
    p += rounded("LowerBayShoulderSkin","XY",DECK,[31,-73],[80.5,73],R2,56.0)
    p += [cmd("solid.combine",target=n,tools=["LowerBayShoulderSkin"],operation="join")]
    p += rounded("OpenShallowBay","XY",100.4,[b.X0+2.4,-94.8],[b.X1-2.4,94.8],
                 2*R1-2.4,5,op="cut",target=n)
    p += rounded("PDNTransverseWell","XY",DECK-1,[2.4,-74.6],[34.6,74.6],R2,58,
                 op="cut",target=n)
    p += rounded("ShoulderHollow","XY",DECK-1,[31,-70.6],[78.1,70.6],R2,51.775,
                 op="cut",target=n)
    p += [box("PDNEdgeBumper",[4.7,71.9,61],[8.2,75.2,88]),
          cmd("solid.combine",target=n,tools=["PDNEdgeBumper"],operation="join")]
    for x in (51,95):
        p += [cmd("solid.cylinder",base=[x,0,100.2],radius=4.5,height=2.8,
                  operation="join",targets=[n],name="BayLidInsert"),
              cyl("BayLidPilot",[x,0,100],2,4,target=n)]
    return p+plastic(n)

def baylid():
    n="PrintBay"
    p=[box("BeneathBayLid",[b.X0-1,-100,103.8],[b.X1+1,100,114],"intersect",n)]
    p+=rounded("BayLidPocket","XY",103,[0,-85],[b.X1-12,85],R2,6.6,
                op="cut",target=n)
    for x in (51,95):
        p+=[cyl("BayLidM3",[x,0,102],1.65,12,target=n),
             cyl("SocketLand",[x,0,109],3.1,5,target=n)]
    return p+plastic(n)

def head():
    p=d.read(HERE/"OpticalCollar.json")
    profile_name="TangentNeckHalfSection"
    k=next(i for i,v in enumerate(p) if v["command"]=="sketch.create")
    p=p[k:-2] # analytic profile, revolve and bores; keep the stock parameter set.
    p.append(cmd("solid.combine",target="HeadCradle",tools=["OpticalCollar"],operation="join"))
    return p+plastic("HeadCradle")

def belly():
    n=pan.PAN
    p=[]
    for i,(x,y) in enumerate(PAN_HOLES):
        p += [cmd("solid.cylinder",name=f"PanPad{i}",base=[x,y,d.BELLY+1.0],radius=6,
                  height=BASE-d.BELLY-1.0,operation="join",targets=[n]),
              cyl(f"PanM3{i}",[x,y,d.BELLY-.5],1.7,BASE-d.BELLY+1,target=n),
              cyl(f"PanToolWell{i}",[x,y,d.BELLY-.5],4.1,BASE-d.BELLY-2,target=n)]
    # Open guides maintain a removable raceway on the inside face.
    for sx in (-1,1):
        for sy in (-1,1):
            for j,y in enumerate((18,32)):
                x=sx*108
                z=d.BELLY+1.7
                guide=f"OpenLoomGuide{sx}_{sy}_{j}"
                p += rounded(guide,"XY",z,[x-6,sy*y-1.2],[x+6,sy*y+1.2],
                             R3,9.8)
                p += [cmd("solid.combine",target=n,tools=[guide],operation="join")]
    # Four axial ports are in the pan's ends. A snap-in boot is separate,
    # allowing a preterminated loom to be freed from a lower shell.
    for x,side in ((pan.TAIL,-1),(pan.NOSE,1)):
        for y in (-20,20):
            x0=x-1 if side<0 else x-4
            p+=[cyl("SplitBootBore",[x0,y,-57.6],8.5,5,"X",target=n)]
    return p+plastic(n)

PARTS=(
    ("DfmaHat",hat,None),("DfmaClosure",closure,None),("DfmaBridge",bridge,None),
    ("DfmaReceivers",receiver,None),("DfmaRack",rack,None),
    ("DfmaUpper",upper,HERE/"OverhangCrown.sc"),("DfmaBay",baybody,HERE/"DfmaBayBlank.sc"),
    ("DfmaBayLid",baylid,HERE/"DfmaBayBlank.sc"),
    ("DfmaHead",head,ROOT/"build/head_cradle.sc"),("DfmaPan",belly,HERE/"PanExtended.sc")
)

if __name__=="__main__":
    build("DfmaBayBlank",bay_blank())
    build("DfmaEndFrame",frame(),ROOT/"build/end_frame.sc")
    with ThreadPoolExecutor(4) as pool:
        jobs=[pool.submit(build,n,fn(),src) for n,fn,src in PARTS]
        for j in jobs:
            j.result()
