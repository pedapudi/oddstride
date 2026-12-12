"""Body mass comparison, native standing check and working-pose clearance."""
import json
import sys
import struct
from pathlib import Path

from study import HERE, ROOT, build, cmd, ins

NEW_BODY=("EndFrame","CrownWithTail","ExtendedPan","OverhangReceiver",
          "IntegratedHead","HeadUndersideHatch","SensorCarrier")
TODAY_EXCLUDE=("lidar_puck","board_stack","m18_pack")
CAMERAS=("CamL","CamR","CamCentre")
SHELLS=("RectangularBay","CrownWithTail","OpticalCollar","Pack","EndFrame","ExtendedPan",
        "IntegratedHead","HeadUndersideHatch","OverhangReceiver","Transit","SensorCarrier",
        "RollHousing","RollRetainer","LidarPuck")


def made_today():
    p=[]
    data=json.loads((ROOT/"frames/B.json").read_text())["parts"]
    for args in data:
        n=args["part"]
        if n in TODAY_EXCLUDE:
            continue
        p += [ins(ROOT/"build"/f"{n}.sc",args.get("name"))]
    p += [cmd("inspect.measure")]
    try:
        build("IntegralTodayLedger",p,keep=False,results=True)
    except RuntimeError as error:
        if "Enclosure: the operation failed" not in str(error):
            raise
    b=json.loads((HERE/"IntegralTodayLedger_out.json").read_text())[-1]["bodies"]
    for row in b:
        if row.get("mass_g") is not None:
            continue
        mesh=HERE/"TodayEnclosureVolume.stl"
        build("TodayEnclosureMesh",[cmd("file.export",path=str(mesh),bodies=["Enclosure"],chord=.045)],
              ROOT/"build/enclosure.sc",keep=False)
        data=mesh.read_bytes()
        fmt=struct.Struct("<12fH")
        signed=0.
        for i in range(int.from_bytes(data[80:84],"little")):
            _,_,_,ax,ay,az,bx,by,bz,cx,cy,cz,_=fmt.unpack_from(data,84+i*fmt.size)
            signed += ax*(by*cz-bz*cy)+ay*(bz*cx-bx*cz)+az*(bx*cy-by*cx)
        row["volume_mm3"]=abs(signed)/6
        row["mass_g"]=row["volume_mm3"]*1.24/1000
        row["material"]="PLA proxy, native STL estimate"
    return [d for d in b if d["name"] not in CAMERAS]


def survey():
    source=HERE/"IntegralFinal.sc"
    build("IntegralCheckNames",[cmd("inspect.measure",names_only=True)],source,keep=False,results=True)
    names=[b["name"] for b in json.loads((HERE/"IntegralCheckNames_out.json").read_text())[-1]["bodies"]]
    revised=[n for n in names if n.startswith(NEW_BODY)]
    installed_boards=[n for n in names if n.startswith(("ComputerPower","Core","Logic","FrontBreakout",
                                                           "RearBreakout","CameraHub","SensorSerialBridge"))]
    signal=[n for n in names if n.startswith("Sense_")]
    tests=[cmd("inspect.measure",bodies=revised),
           cmd("inspect.interference",bodies=installed_boards,
               against=[n for n in names if n.startswith(SHELLS)],budget_s=16),
           cmd("inspect.interference",bodies=[n for n in names if n.startswith(("IntegratedHead","HeadUndersideHatch"))],
               against=[n for n in names if n.startswith(("EndFrame","CrownWithTail","Pack","RollHousing",
                    "Carrier","Thigh", "LidarPuck","HeadUndersideHatch"))],budget_s=15),
           cmd("inspect.interference",bodies=signal,
               against=[n for n in names if n.startswith(SHELLS) or n in
                        ("Core","Logic","FrontBreakout","RearBreakout","ComputerPower")],budget_s=14)]
    build("IntegralStaticAndLedger",tests,source,keep=False,results=True)
    current, boards, head,wires=json.loads((HERE/"IntegralStaticAndLedger_out.json").read_text())[-4:]
    current=current["bodies"]
    before=made_today()
    def clean(rows):
        return [{k:r[k] for k in ("name","mass_g","volume_mm3","material")} for r in rows]
    data={"today":clean(before),"proposal":clean(current),
          "today_body_g":sum(r["mass_g"] for r in before),
          "proposal_body_g":sum(r["mass_g"] for r in current),
          "standing_board_overlaps":boards["interferences"],
          "standing_sensor_overlaps":wires["interferences"],
          "standing_head_overlaps":head["interferences"],
          "standing_board_unchecked":boards.get("unchecked",[]),
          "standing_sensor_unchecked":wires.get("unchecked",[])}
    (HERE/"IntegralBodyLedger.json").write_text(json.dumps(data,indent=1)+"\n")
    print(data["today_body_g"],data["proposal_body_g"],
          len(data["today"]),len(data["proposal"]))
    print("Boards:",data["standing_board_overlaps"])
    print("Head:",data["standing_head_overlaps"])
    print("Sensors:",data["standing_sensor_overlaps"])


def sweep():
    import working_sweep as s
    # The prior geometry and old contact ledger remain available in scratch.
    before=HERE/"RaisedBayHarnessSweep.txt"
    if s.REPORT.exists() and not before.exists():
        before.write_bytes(s.REPORT.read_bytes())
    s.ASSEMBLY=HERE/"IntegralFinal.sc"
    s.MODEL_EDGES=SHELLS
    s.WIRES+=("Sense_",)
    s.run()
    text=s.REPORT.read_text()
    previous="Moving limbs use meshes exported from the private assembly. The active-limb pass is recorded below when available."
    data=json.loads((HERE/"WorkingActiveLimbSweep.json").read_text())
    a,k,n,m=data["best"]
    source_note=(f"Same end frames and moving leg solids as the independent 698-pose native pass. "
                 f"Its minimum stock limb/interface gap was {a:.4f} mm at pose {k}, {n} / {m}; "
                 f"{len(data['contacts'])} sampled overlaps. The replaced fascia and cradle are excluded from reuse.")
    s.REPORT.write_text(text.replace(previous,source_note))


if __name__=="__main__":
    if sys.argv[1]=="survey":
        survey()
    else:
        sweep()
