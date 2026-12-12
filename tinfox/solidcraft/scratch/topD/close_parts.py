"""Private follow-up parts for one-cover service, seals, and pack retention."""
from concurrent.futures import ThreadPoolExecutor
import json

from dfma_body import SKIN
from harness_interfaces import sources
from overhang import RAIL_REAR
from study import HERE, box, build, cmd, cyl, ins, paint, rounded

ASA = ("ASA", 1.05, SKIN)
PAHT = ("PAHT-CF", 1.06, "#434d50")
TPU = ("TPU seal", 1.20, "#303a3b")
STEEL = ("301 stainless", 7.9, "#a3aaac")
DOOR = (-82., 67.5, .50, 44.2)


def material(n, definition):
    name, density, colour = definition
    return [cmd("material.create",name=name,density_g_cm3=density,color=colour)] + paint(n,colour,name)


def skin(source, dest, name, operations=()):
    build(dest, [*operations,*material(name,ASA)], HERE/(source+".sc"))


def upper():
    name = "CrownWithTail"
    x0,x1,z0,z1 = DOOR
    # The panel follows the existing crown section. Both cut edges sit
    # inside a flat XZ reveal; the structural spine is separate.
    door = rounded("OneCoverMaster","XZ",63.,
                   [x0,-z1],[x1,-z0],3.,68.,op="intersect",target=name)
    # The centre span is entirely within the constant roll-section
    # extrusion. Offset its cylindrical wall to 2.4 mm, keeping the
    # original thickness at the screw lands and reveal.
    door += [cyl("DoorCentreSkin",[-66.,68.,0.],49.25-2.4,118.,"X",target=name)]
    cut = rounded("CoverReveal","XZ",62.9,
                  [x0-.45,-z1-.45],[x1+.45,-z0+.20],3.45,68.5,op="cut",target=name)
    for s in (-1,1):
        lo,hi=sorted((s * 30.3, s * 78.1))
        cut += [box("MetalRailLand",[-82.5,lo,43.8],[-62.6,hi,48.],
                    "cut",name)]
    for i, (x, outer) in enumerate(((-78.4, -84.5),(63.8,70.))):
        for j,z in enumerate((13.,32.)):
            # The hidden jamb reaches across the reveal to the door.
            # Its ends stay outside the PCB extraction width.
            pad=f"Jamb{i}_{j}"
            y=68.+(49.25**2-z*z)**.5
            xlo,xhi=sorted((x,outer))
            cut += [box(pad,[xlo-2.,y-6.4,z-3.5],[xhi+2.,y-2.3,z+3.5]),
                    cmd("solid.combine",target=name,tools=[pad],operation="join"),
                    cyl("JambM3Pilot",[x,y-7.,z],1.25,5.1,"Y",target=name)]
            door += [cyl("DoorM3Clearance",[x,y-4.,z],1.7,7.0,"Y",target=name)]
    skin("HarnessLinkUpper","CloseAccessDoor",name,door)
    skin("HarnessLinkUpper","CloseUpper",name,cut)


def seals():
    result = []
    motors, _ = sources()
    for leg in ("FL","FR","RL","RR"):
        sx = 1 if leg[0] == "F" else -1
        sy = 1 if leg[1] == "L" else -1
        x0,x1 = sorted((sx*25.05,sx*91.15))
        y0,y1 = sorted((sy*33.15,sy*125.))
        for half,z0,z1 in (("Top",-39.75,.5),("Bottom",-49.65,-39.85)):
            name = f"CloseSeal{leg}{half}"
            n = "ExtendedPan"
            p = rounded("SealProfile","XY",z0,[x0,y0],[x1,y1],1.5,
                        z1-z0,op="intersect",target=n)
            for j in ("Roll","Hip","Knee"):
                x,y,z = motors[leg+j].mouth
                p += [box("BootLip",[x-7.8,y0-.5,z-4.3],
                          [x+7.8,y1+.5,z+4.3],"cut",n)]
            # Imported instances get their own names in the assembly.
            build(name,p+material(n,TPU),HERE/"DfmaPan.sc")
            result.append(name)
    build("CloseSeals",[ins(HERE/(n+".sc"),n) for n in result])


def catches():
    p=[cmd("material.create",name=STEEL[0],density_g_cm3=STEEL[1],color=STEEL[2])]
    for sy in (-1,1):
        y=sy*54.2
        n=f"RailCatch{sy:+d}"
        # Transverse swing gate behind the nominal guide entrance.
        # In the unlocked position it lies along the gap between rails.
        # The OEM tooth profile is unavailable, so the rail-end gauge
        # remains part of the mechanical acceptance.
        p += rounded(n,"XY",48.3,[RAIL_REAR-2.7,y-20.0],
                     [RAIL_REAR-.35,y+20.],.8,2.8)
        p += [cyl("GatePivot",[RAIL_REAR-1.55,y,48.0],.85,3.5,target=n)]
        p += paint(n,STEEL[2],STEEL[0])
        p += [cyl(f"PivotPin{sy:+d}",[RAIL_REAR-1.55,y,44.8],.84,6.30)]
        p += paint(f"PivotPin{sy:+d}",STEEL[2],STEEL[0])
    build("CloseRailCatches",p)
    bridge=[cyl("GatePinSeat",[RAIL_REAR-1.55,s*54.2,44.25],.85,3.4,
                target="BrakePackBridge") for s in (-1,1)]
    build("CloseBridgeCapture",bridge,HERE/"HarnessPackBridge.sc")


def main():
    with ThreadPoolExecutor(4) as pool:
        jobs=[pool.submit(upper), pool.submit(seals),pool.submit(catches)]
        for src,dst,n in (("HarnessRecessedPan","ClosePan","ExtendedPan"),
                          ("HarnessLinkBay","CloseBay","PrintBay"),
                          ("DfmaBayLid","CloseBayLid","PrintBay"),
                          ("DfmaHead","CloseHead","HeadCradle")):
            jobs.append(pool.submit(skin,src,dst,n))
        jobs.append(pool.submit(build,"CloseRack",material("ServiceRack",PAHT),
                                HERE/"HarnessLinkRack.sc"))
        for job in jobs:
            job.result()


if __name__ == "__main__":
    main()
