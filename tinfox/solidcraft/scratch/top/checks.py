"""Private exact static checks and comparative mass ledger."""
import re
from model import *
import math

BASE=ROOT/"build/asm_lite/tinfox.sc"
LEGS=("FL","FR","RL","RR")
KIT=json.loads((ROOT/"checks/fastcheck-sweep-asm_lite_p1.json").read_text())["rows"]
POSES={
    "Stand":KIT[0]["joints_deg"],
    "Tuck":{leg:[0,80,-150] for leg in LEGS},
    "Sit":next(r["joints_deg"] for r in KIT if r["motion"]=="sit" and r["phase"]=="1.3"),
}

def measure(path,label,**p):
    script(label,[cmd("inspect.measure",**p)],source=path,save=False,results=True)
    return json.loads((HERE/(label+"_out.json")).read_text())[-1]

def pose_check():
    extra=placements(with_boards=False)
    insertions=[c for c in extra if Path(c["params"]["path"]).parent==HERE or
                c["params"].get("name","").endswith("Pack")]
    script("Motion_"+TAG,insertions,source=BASE)
    baseline={x["name"] for x in json.loads((HERE/"base_names.json").read_text())["bodies"]}
    path=HERE/("Motion_"+TAG+".sc")
    names=[x["name"] for x in measure(path,"MotionNames",names_only=True)["bodies"]]
    # Old body remains loaded as the kinematic ground. Pair filter selects only
    # the inserted proposal and moving leg bodies, excluding fixed attachments.
    moving=[n for n in names if n in baseline and re.match(
        r"^(Carrier|Thigh|KneeStator|InputCrank|Pushrod|Shin|Foot|RS02)",n)
        and n not in {"RS02","RS02 (4)","RS02 (7)","RS02 (10)"}]
    inserted=[n for n in names if n not in baseline and not n.startswith("LidarPuck")]
    task={}
    for pose,qs in POSES.items():
        for roll in (-62,0,62):
            drives=[]
            for leg,(_,hip,knee) in qs.items():
                roll_drive=roll if leg.endswith("L") else -roll
                for name,value in (("knee",knee),("hip",hip),("roll",roll_drive)):
                    drives.append(cmd("joint.drive",joint=leg+"_"+name,value=value))
            task[f"{pose}_{roll:+d}"]=drives+[cmd("inspect.clearance",bodies=inserted,against=moving,
                                                  clearance=1,nearest=1)]
    with ThreadPoolExecutor(3) as pool:
        futures=[pool.submit(script,n,steps,source=path,save=False,results=True) for n,steps in task.items()]
        for f in futures:
            f.result()

def mass_check():
    baseline=[x["name"] for x in json.loads((HERE/"base_names.json").read_text())["bodies"]]
    subset=[n for n in baseline if not re.match(r"^(Board|Enclosure|CoverAccent|M18Pack|LidarPuck|Cam[LR]|CamCentre)",n)]
    today=measure(BASE,"MassToday",bodies=subset)["bodies"]
    current_path=HERE/("standing_"+TAG+".sc")
    current_names=[x["name"] for x in measure(current_path,"CurrentNames",names_only=True)["bodies"]]
    current_subset=[n for n in current_names if re.match(r"^(EndFrame|Capsule|ServiceDeck|RailReceiver|FrameShoe|ForwardExtension|HeadCradle|FinnedSpreader|AxialFan)",n)]
    current=measure(current_path,"MassTop",bodies=current_subset)["bodies"]
    def entry(row):
        return [row["name"],round(row["mass_g"]/1000,4),round(row["center_of_mass"][2],3)]
    unchanged=[entry(r) for r in today if not re.match(
        r"^(Deck|Floor|HeadCradle|PackReceiver|BlockKeeper|BayBracket|SideDoor|Standoff|EndFrame)",r["name"])]
    # Both comparators have the same 5-board complement for the mass comparison,
    # even though neither reference CAD depicts a compliant breakout placement.
    # Assembly estimates in kg, excluding bolts and purchased bearing/spacer
    # shapes missing from the lite scene. Add common purchased items explicitly.
    fixed_bought=[["Bearings, sleeves and stock (allowance)",.46,-33],
                  ["Cameras",.045,0],["Common hardware (allowance)",.25,-17]]
    common = unchanged + fixed_bought
    today_body=[entry(r) for r in today if r["mass_g"] and r["name"] not in [a[0] for a in unchanged]]
    today_body += [["Cover estimated",.311,92],["Lidar",.230,132.5],
                   ["Packs",2.16,-1.55],["Core assembly",.23,82],
                   ["Logic",.12,82],["PDN2",.25,0],["2 breakouts and supports",.16,-68],
                   ["Harness",.23,5]]
    v2_changed=[]
    for name, qty in [("deck2",1),("floor2",1),("end",2),("receiver7",1),
                      ("v2door",1),("v2service",1),("chord",1)]:
        data=json.loads((ROOT/"scratch/belly"/(name+"_measure.json")).read_text())
        if isinstance(data,list):
            data=data[-1]
        for b in data["bodies"]:
            n,m,z=entry(b); v2_changed.append([name+"/"+n,m*qty,z])
    v2_replaced=("SideDoor","Floor","Deck","EndFrame","PackReceiver")
    v2_body=[r for r in today_body if not r[0].startswith(v2_replaced)]+v2_changed
    top_body=[entry(r) for r in current if r["mass_g"]]
    top_body += [["Packs",2.16,PACK_BOTTOM+PACK_W/2],["Lidar",.230,SEAT+32.5],
                 ["Core assembly",.23,CORE_Z-3],["Logic",.12,LOGIC_FACE-6],
                 ["PDN2",.25,PDN_Z0+43],["2 breakouts and supports",.16,(FRONT_Z+UPPER_Z)/2+8],
                 ["Harness",.23,-4],["Duct, swing trays, standoffs and latches",.18,3]]
    def total(entries):
        m=sum(r[1] for r in entries); return [round(m,3),round(sum(r[1]*r[2] for r in entries)/m,2)]
    result={"common":common,"today_body":today_body,"v2_body":v2_body,"top_body":top_body,
            "totals_kg_z_mm":{name:total(common+body) for name,body in [
                ("Today",today_body),("V2",v2_body),("Top",top_body)]}}
    (HERE/"mass.json").write_text(json.dumps(result,indent=1)+"\n")
    print(result["totals_kg_z_mm"])

if __name__=="__main__":
    {"motion":pose_check,"mass":mass_check}[sys.argv[1]]()
