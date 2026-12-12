from port_layout import *
from close_tails import matrix

STOCK={"brg_6810","brg_6001","brg_6201","roll_stock","knee_stock","pivot_sleeve"}
def mounted_hardware(kin,load):
    fixed={c["params"].get("name"):c for c in read(HERE/"PanStanding.json")}
    ids={label.split(":")[0]:o for o,label in kin.occ.items()}
    result={};mesh={}
    for leg in LEGS:
        for group,recipe in (("rollfixed","roll_fixed"),("carrier","carrier_group"),("thigh","thigh_group"),
                             ("crank","crank_group"),("rod","rod_group"),("shin","shin_group")):
            side="_R" if group in ("thigh","crank","rod","shin") and leg[1]=="R" else ""
            group_name=leg+"_"+group
            for i,c in enumerate(read(ROOT/"assemblies"/(recipe+side+".json"))):
                path=Path(c["params"]["path"]);stem=path.stem
                if stem.removesuffix("_R") not in STOCK:continue
                if stem not in mesh:
                    dest=DIR/(stem+".stl")
                    if not dest.exists():make("Mesh"+stem,[cmd("file.export",path=str(dest),chord=.045)],path,keep=False)
                    mesh[stem]=load(dest)
                o=ids[group_name];v,f=mesh[stem]
                t=matrix(fixed[group_name])@(matrix(c) if "matrix" in c["params"] else np.eye(4))
                result[leg+group+stem+str(i)]=(0 if o in kin.fixed else o,v@t[:3,:3].T+t[:3,3],f)
    return result
