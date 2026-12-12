"""The rectangular front bay with an integral relieved saddle."""
from concurrent.futures import ThreadPoolExecutor
import json
import sys

import rectangular_bay as b
import study as d
from study import HERE, WALL, R1, R2, R3, DECK, build, cmd, box, rounded, cyl, paint, ins

SHELF = 98
FLOOR = SHELF + WALL
APEX = d.PACK_TOP - 2
SEAM = 124.5
STEM_X = (14.5,80.5)
STEM_Y = 73
MOUNTS = [(x,y) for x in (17.5,77.5) for y in (-59,59)]

# The previous master and interior operations share the unchanged plan.
b.APEX = APEX
b.BOTTOM = DECK
b.SEAM = SEAM
b.FLOOR = FLOOR
b.LID_BOTTOM = SEAM + R3
b.PCB_Z = FLOOR + 3.2

BODY = b.NAME


def blank():
    p = d.parameters() + [cmd("parameters.add",name=k,expression=f"{v} mm")
                          for k,v in (("BayApex",APEX),("CrownRadius",b.CROWN_R))]
    p += b.crowned_profile(BODY, DECK)
    outer, stem = "BelowShelfRelief", "KeepSaddle"
    p += [box(outer,[b.X0-3,-104,DECK-3],[b.X1+3,104,SHELF])]
    p += rounded(stem,"XY",DECK-4,[STEM_X[0],-STEM_Y],[STEM_X[1],STEM_Y],
                 R1,SHELF-DECK+6)
    p += [cmd("solid.combine",target=outer,tools=[stem],operation="cut"),
          cmd("solid.combine",target=BODY,tools=[outer],operation="cut"),
          cmd("solid.fillet",body=BODY,faces=[[b.XC,85,SHELF]],radius="DetailRadius",
              name="ContinuousShelfRounds")]
    return p


def body():
    lower = "LowerBayTool"
    p = [box("BelowLid",[b.X0-2,-100,DECK-1],[b.X1+2,100,SEAM],"intersect",BODY)]
    p += b.lower_pocket(lower) + [cmd("solid.combine",target=BODY,tools=[lower],operation="cut")]
    p += rounded("SaddleServiceTunnel","XY",DECK-1,[STEM_X[0]+6,-STEM_Y+6],
                 [STEM_X[1]-6,STEM_Y-6],R2,SHELF-DECK+1,op="cut",target=BODY)
    p += rounded("HarnessTransfer","XY",SHELF-1,b.PORT[0],b.PORT[1],R2,
                 WALL+2,op="cut",target=BODY)
    for i,(x,y) in enumerate(MOUNTS):
        p += [cyl(f"CrownThreadPilot{i}",[x,y,DECK-1],1.65,10,target=BODY)]
    for i,x in enumerate(b.POST_X):
        p += [cmd("solid.cylinder",name=f"Lug{i}",base=[x,0,FLOOR-.25],radius=R2,
                  height=SEAM-FLOOR+.25,axis="Z",operation="join",targets=[BODY]),
              cyl(f"LidPilot{i}",[x,0,SEAM-8],1.25,9,target=BODY)]
    return p+paint(BODY,d.GRAPHITE)


def crown():
    n="CrownWithTail"
    p=rounded("RaisedBayHarness","XY",DECK-d.SHEET-1,b.PORT[0],b.PORT[1],R2,
              d.SHEET+2,op="cut",target=n)
    for i,(x,y) in enumerate(MOUNTS):
        p += [cyl(f"RaisedBayBolt{i}",[x,y,DECK-d.SHEET-1],2.25,d.SHEET+2,target=n)]
    return p


def parts():
    build("LiftedBayBlank",blank())
    source=HERE/"LiftedBayBlank.sc"
    tasks=(("LiftedBayBody",body(),source),("LiftedBayLid",b.lid(),source),
           ("LiftedCrown",crown(),HERE/"OverhangCrown.sc"),("LiftedPdn",b.board(),None))
    with ThreadPoolExecutor(4) as pool:
        results=[pool.submit(build,*job) for job in tasks]
        for result in results:
            result.result()


def assembly():
    p=d.read(HERE/"PanStanding.json")
    for c in p:
        if c["params"].get("name")=="PackCrown":
            c["params"]["path"]=str(HERE/"LiftedCrown.sc")
    p += [ins(HERE/f"LiftedBay{k}.sc", f"Bay{k}") for k in ("Body","Lid")]
    build("LiftedBayStanding",p)


if __name__=="__main__":
    if sys.argv[1]=="parts":
        parts()
        assembly()
    elif sys.argv[1]=="volume":
        # Reuse the previously constructed metering operations at the raised datums.
        b.volume.__globals__["build"]=lambda name,p,source,**kw: build(
            "LiftedBayAir",p,HERE/"LiftedBayBlank.sc",**kw)
        b.volume()
