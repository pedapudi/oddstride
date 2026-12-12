"""Screen saved kit poses for leg geometry appearing above the deck or packs."""
import ast
import hashlib
import json
import math
import numpy as np
from checks import KIT
from layout import *

BASE = ROOT/"build/asm_lite/tinfox.sc"
SHA = hashlib.sha256(BASE.read_bytes()).hexdigest()
CACHE = ROOT/"build/fastcheck_cache"/(SHA[:16]+"-chord0.05")
if not CACHE.exists():
    CACHE=ROOT/"build/fastcheck_cache"/"af18eb4e104e78d8-chord0.05"
# Load only the existing pose transformations. No mesh collision tool or cache
# writer is needed for a footprint/height question.
path = ROOT/"checks/fastcheck.py"
tree = ast.parse(path.read_text(),filename=str(path))
wanted = {"rotm","trans","Kin"}
tree.body = [node for node in tree.body
             if isinstance(node,(ast.FunctionDef,ast.ClassDef)) and node.name in wanted]
bindings = {"np":np,"math":math}
exec(compile(tree,str(path),"exec"),bindings)
kin = bindings["Kin"](json.loads((CACHE/"scene.json").read_text()))
scene = json.loads((CACHE/"scene.json").read_text())
volumes = {
    "Deck": [[-112,-DECK_Y,DECK],[112,DECK_Y,400]],
    "Rear": [[-PACK_X-PACK_H/2,-PACK_L/2,PACK_TOP],[-PACK_X+PACK_H/2,PACK_L/2,400]],
    "Front": [[PACK_X-PACK_H/2,-PACK_L/2,PACK_TOP],[PACK_X+PACK_H/2,PACK_L/2,400]],
}
def clips_box(triangle, a, b):
    polygon = list(triangle)
    for axis in range(3):
        for value, sign in [(a[axis],1),(b[axis],-1)]:
            if not polygon:
                return False
            clipped = []
            previous = polygon[-1]
            previous_height = sign*(previous[axis]-value)
            for vertex in polygon:
                height = sign*(vertex[axis]-value)
                if (height>=0)!=(previous_height>=0):
                    t = previous_height/(previous_height-height)
                    clipped.append(previous+t*(vertex-previous))
                if height>=0:
                    clipped.append(vertex)
                previous,previous_height = vertex,height
            polygon=clipped
    return bool(polygon)

seen = {}
candidates = {}
with np.load(CACHE/"meshes.npz") as data:
    parts=[(b["name"],b["occ"],data[f"v{i}"],data[f"f{i}"]) for i,b in enumerate(scene["bodies"])
           if b["occ"] not in kin.fixed and kin.leg_of.get(b["occ"])]
    for pose in KIT:
        if pose["motion"] not in ("sit","self-right"): continue
        assignments={leg:kin.clamp(leg,kin.sc_values(leg,q))[0] for leg,q in pose["joints_deg"].items()}
        deltas = kin.deltas(assignments)
        for name,occ,vertices,faces in parts:
            transform=deltas[occ]
            v=vertices @ transform[:3,:3].T+transform[:3,3]
            low,high=v.min(axis=0),v.max(axis=0)
            for zone,(a,b) in volumes.items():
                if np.any(low>b) or np.any(high<a): continue
                key=pose["motion"]+" "+zone
                candidates.setdefault(key,[]).append([pose["n"],name])
                triangles=v[faces]
                fits=(np.all(triangles.max(axis=1)>=a,axis=1) &
                      np.all(triangles.min(axis=1)<=b,axis=1))
                if any(clips_box(t,a,b) for t in triangles[fits]):
                    seen.setdefault(key,[]).append([pose["n"],pose["phase"],name])
result={"source":str(CACHE.relative_to(ROOT)), "triangle_hits":{k:[len(v),v[0]] for k,v in seen.items()},
        "bounding_box_candidates":{k:[len(v),v[0]] for k,v in candidates.items()}}
(HERE/"kit_screen.json").write_text(json.dumps(result,indent=1)+"\n")
print(result)
