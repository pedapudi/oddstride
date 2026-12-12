"""Fixed sensor branches and motor trial through the four pan transits."""
import json

from study import HERE, build, box, paint
from working_harness import fixed_runs, linework, LOOP_LENGTH, ROLES, LEGS
from working_boards import PLACED
from integral_head import FRONT, SENSOR_Y, SENSOR_Z, SEAT, LIDAR_X
from integral_views import NOSE, TAIL, OUTLET_Y, OUTLET_Z

def datum(x,y,z):
    return [x,y,z]


def sensors():
    # The replaceable bridge and hub sit behind the camera face. All branches
    # are clipped to the fixed shell on the same side of the lid split.
    runs=[]
    for i,y in enumerate(SENSOR_Y):
        yh=(-14,0,14)[i]
        start=[FRONT-15,y,SENSOR_Z]
        runs.append(linework(f"Sense_Camera{i+1}","DATA",
                    [start,[220,y,127],[194,yh,123],[182,yh,123]],3.5,17.5))
    runs.append(linework("Sense_Lidar","DATA",[
        [LIDAR_X,45.5,SEAT+6],[LIDAR_X,72,SEAT+6],[LIDAR_X,72,112.4],
        [153,48,112.4],[141,47,118]],4.2,21))
    runs.append(linework("Sense_BridgeUSB","DATA",[
        [151,42,119],[151,18,119]],4,20))
    # The side chase crosses the bay ahead of the circuit board and then
    # drops diagonally through the central saddle, clear of the lid seam.
    common=[
        [184,18,121],[184,80,121],[113,80,121],[113,8,121],[74,8,63],[74,8,23],
    ]
    usb=[*common,[74,74,28],[-82,74,29],[-82,-16,29],[-54,-16,29]]
    runs.append(linework("Sense_USBToLogic","DATA",usb,4.8,24))
    power=[
        [183,42,118],[183,79,118],[108,79,116],[108,-8,116],
        [70,-8,60],[70,-8,24],[70,74,31],[-25,74,31],[-25,50,31]]
    runs.append(linework("Sense_Fused12V","POWER",power,3.8,19))
    p=[box("CameraHub",[149,-18,114],[184,18,122])]
    p+=paint("CameraHub","#62857e","PLA")
    p += [box("SensorSerialBridge",[139,42,114],[158,56,122])]
    p+=paint("SensorSerialBridge","#62857e","PLA")
    build("IntegratedWiring",p+[c for r in runs for c in r.commands])
    return runs


def motors():
    exits={leg:((NOSE if sx>0 else TAIL),sy*OUTLET_Y,OUTLET_Z)
           for leg,(sx,sy) in LEGS.items()}
    runs=fixed_runs(exits)
    build("IntegratedMotorTrial",[c for r in runs for c in r.commands])
    return runs


if __name__=="__main__":
    sen=sensors()
    mot=motors()
    info={r.name:{"length_mm":r.length,"radius_mm":r.radius,"diameter_mm":r.diameter,
                 "path_mm":r.points} for r in sen+mot}
    for leg in LEGS:
        for role in ROLES:
            feed=info[f"{leg}_{role}_feed"]
            tail=info.get(f"{leg}_{role}_tail",{}).get("length_mm",0)
            extra=0 if role=="Roll" else LOOP_LENGTH+info[f"{leg}_CrossingSleeve"]["length_mm"]
            feed["complete_trial_mm"]=feed["length_mm"]+tail+extra+20
    (HERE/"IntegralWireLedger.json").write_text(json.dumps(info,indent=1)+"\n")
    for n,r in info.items():
        if n.startswith("Sense") or "complete_trial_mm" in r:
            print(n,round(r.get("complete_trial_mm",r["length_mm"]),1),round(r["radius_mm"],2))
