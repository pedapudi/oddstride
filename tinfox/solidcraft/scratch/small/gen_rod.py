import json
C=[]
def add(cmd, **p): C.append({"command":cmd,"params":p})
for n,e in [("pr_hw","4.75 mm"),("pr_er","rod_eye_d/2"),("pr_h","sqrt(pr_er*pr_er - pr_hw*pr_hw)")]:
    add("parameters.add", name=n, expression=e)
a="-crank_pz"; b="-crank_pz + thigh_len"   # sketch y = -z : crank eye, rocker eye
px="crank_px"
add("sketch.create", plane="XZ", offset="rod_y - rod_t/2", name="RodSketch")
add("sketch.line", points=[[f"{px}+pr_hw", f"{a}+pr_h"],[f"{px}+pr_hw", f"{b}-pr_h"]], id="l1")
add("sketch.arc.three_point", start=[f"{px}+pr_hw", f"{b}-pr_h"], end=[f"{px}-pr_hw", f"{b}-pr_h"], through=[px, f"{b}+pr_er"])
add("sketch.line", points=[[f"{px}-pr_hw", f"{b}-pr_h"],[f"{px}-pr_hw", f"{a}+pr_h"]])
add("sketch.arc.three_point", start=[f"{px}-pr_hw", f"{a}+pr_h"], end=[f"{px}+pr_hw", f"{a}+pr_h"], through=[px, f"{a}-pr_er"])
add("sketch.circle.center", center=[px,a], diameter="8 mm")
add("sketch.circle.center", center=[px,b], diameter="8 mm")
add("sketch.finish")
add("solid.extrude", distance="rod_t", operation="new", body_name="Pushrod", name="RodPlate")
add("material.assign", bodies=["Pushrod"], material="Aluminum")
add("appearance.assign", bodies=["Pushrod"], color="#9a9b98")
meta={"bodies":["Pushrod"],"mirror_y":False,"material":"6061-T6 6.35 plate, waterjet/CNC; print PETG-CF first","process":"2.5D",
 "setups":"One setup from +Y or -Y: 2 x 8 mm bores, then the outline (inside corners are the eye/stem tangent points, no inside corners below R-large). Part is symmetric about y = rod_y."}
json.dump({"meta":meta,"commands":C}, open("parts/pushrod.json","w"), indent=1)
