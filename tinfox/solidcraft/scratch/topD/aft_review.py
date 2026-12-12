"""Nominal SolidCraft interference and clear bay volume."""
import json
from ramp import *

def scene():
    path=HERE/"AftStanding.sc"
    build("AftFinalNames",[cmd("inspect.measure",names_only=True)],path,keep=False,results=True)
    r=json.loads((HERE/"AftFinalNames_out.json").read_text())[-1]
    names=[b["name"] for b in r["bodies"]]
    altered=[n for n in names if n.startswith(("ForwardCrown","ServiceTray","RollShell","Pack","Receiver","LidarPuck"))]
    comparison=[n for n in names if n.startswith((
        "EndFrame","RollHousing","RollRetainer","HeadCradle","SensorFascia",
        "Carrier","Thigh","KneeStator","Shin","Foot","Pushrod","InputCrank","RS02"))]
    checks=[cmd("inspect.clearance",bodies=altered,against=comparison,clearance=.1,nearest=1),
            cmd("inspect.clearance",pairs=[["ForwardCrown","LidarPuck"],["ForwardCrown","ServiceTray"],
                                            ["ForwardCrown","RollShell (2)"]],clearance=.1),
            cmd("inspect.measure",bodies=altered)]
    build("AftFinalCheck",checks,path,keep=False,results=True)
    c,interfaces,m=json.loads((HERE/"AftFinalCheck_out.json").read_text())[-3:]
    print("Interface overlaps",interfaces["overlaps"])
    print("Standing entries:",len(c["overlaps"]),c["unchecked_count"])
    print(json.dumps(c["overlaps"],indent=1))
    print("Sizes",[(b["name"],b["bbox"]) for b in m["bodies"]])

def cavity():
    n="ClearAir"
    p=d.parameters()+ruled(n,WALL)
    p += [box("AboveTray",[TRAY_X,-130,TRAY_Z+d.SHEET],[END-WALL,130,137],"intersect",n),
          cyl("NeckReserved",[SEAT_X,0,TRAY_Z-3],49.5,101-TRAY_Z+3,target=n),
          box("ArmReserved",[199,-19,TRAY_Z-2],[END+1,19,84],"cut",n),
          cmd("inspect.measure")]
    build("ClearAir",p,results=True)
    c=json.loads((HERE/"ClearAir_out.json").read_text())[-1]
    print("Clear bay",[(b["bbox"],b["volume_mm3"]/1e6) for b in c["bodies"]])

if __name__=="__main__":
    if sys.argv[1]=="bay": cavity()
    else: scene()
