"""Independent STEP tap-axis alignment and net ligaments of the revised stator mount."""
import re,hashlib
from port_layout import *
from motor_terminals import CASE
def check():
    src=CASE.read_text()
    data={int(i):(k,a) for i,k,a in re.findall(r"#(\d+)\s*=\s*(\w+)\((.*?)\);",src,re.S)}
    def refs(key):return [int(n) for n in re.findall(r"#(\d+)",data[key][1])]
    def vec(key):return np.array([float(x) for x in data[key][1].rsplit("(",1)[1].split(")")[0].split(",")])
    center=vendor_datums()[0]
    errors={}
    for leg in LEGS:
        _,rot,shift,_=layout()[leg+"Roll"]
        frame=placed_frame(leg,"Roll")
        taps=[]
        for i,(kind,val) in data.items():
            if kind!="CYLINDRICAL_SURFACE" or abs(float(val.rsplit(",",1)[1])-1.25)>1e-6:
                continue
            xyz,axis,_=refs(refs(i)[0])
            p=vec(xyz)
            if abs(vec(axis)[2])<.99 or abs(np.linalg.norm((p-center)[:2])-36.5)>.005:
                continue
            yz=((rot@p+shift-frame[:3,3])@frame[:3,:3])[1:]
            if all(np.linalg.norm(yz-other)>.01 for other in taps):
                taps.append(yz)
        holes=[36.5*np.array([math.cos(j*math.tau/9),math.sin(j*math.tau/9)]) for j in range(9)]
        assert len(taps)==9
        errors[leg]=max(min(np.linalg.norm(p-h) for h in holes) for p in taps)
    for leg in LEGS:
        recipe=read(DIR/(leg+"RollModule.json"))
        stems={Path(c["params"]["path"]).stem for c in recipe}
        assert {"roll_housing","roll_retainer"}<=stems
    J=4*(47.5*21.5)**2/(2*(47.5+21.5)/2.5)
    out=dict(common_roll_housing="build/roll_housing.sc",hole_count=len(holes),
        max_stator_axis_error_mm=errors,bearing_bore_ligament_mm=36.5-3.4/2-65/2,
        primary_beam_twist_deg=math.degrees(33800*264.9/(26000*J)),
        machined_local_stresses="Unverified under combined handling and actuator loads.",
        measured_solids={})
    for name in ("PortPanClear","FRBottomGlandClear","FLBottomGlandClear","FLKneeSupport","FRKneeSupport"):
        make(name+"FinalMeasure",[cmd("inspect.measure")],DIR/(name+".sc"),keep=False,results=True)
        f=DIR/(name+"FinalMeasure_out.json")
        out['measured_solids'][name]=[(b['name'],b['closed'],b['volume_mm3']) for b in json.loads(f.read_text())[0]['bodies']]
    (DIR/"mount_check.json").write_text(json.dumps(out,indent=1));print(out)
if __name__=="__main__":check()
