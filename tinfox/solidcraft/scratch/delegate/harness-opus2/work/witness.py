"""Closest points for named (segment, part) pairs at standing/tucks or given sweep indices.
usage: witness.py POSES(comma: Stand0,Tuck-62,Tuck62 or ints) SEG:PART [SEG:PART ...]"""
import sys,os
sys.path.insert(0,'scratch/delegate/harness-opus2/work')
import loop; loop.activate()
import importlib
mod=os.environ.get('W_MODULE')
if mod: importlib.import_module(mod).activate()
import trimesh, route
from datum import *
from verify import EYE,frame_id
from segment_check import installed_segments,poses,station_samples
k,refs,raw=installed_segments();w=route.world(k,raw)
want=sys.argv[1].split(',')
PL=list(poses(k,refs,True))
sel=[(l,q) for i,(l,q) in enumerate(PL) if str(l) in want or str(i) in want]
for lab,q in sel:
  D=k.deltas(q)
  segs={s.name:s for s in (*route.flex(k,q,D),*route.static(k))}
  for pair in sys.argv[2:]:
    sn,n=pair.split(':')
    seg=segs[sn]; p=station_samples(seg.sections)
    if seg.frame not in ('roll','pitch'):
        T=D.get(frame_id(k,seg.leg,seg.frame),EYE); p=p@T[:3,:3].T+T[:3,3]
    o,v,f=w[n];T=D.get(o,EYE) if o else EYE;rel=(p-T[:3,3])@T[:3,:3]
    mesh=trimesh.Trimesh(vertices=v,faces=f,process=False)
    surf,ds,fi=trimesh.proximity.closest_point(mesh,rel)
    inside=mesh.contains(rel);ds[inside]*=-1
    j=np.argmin(ds)
    print(lab,sn,n,'gap %.2f'%(ds[j]-seg.envelope_diameter/2),'path(world)',p[j].round(2),'path(part)',rel[j].round(2),'surf(part)',surf[j].round(2),'i/N %d/%d'%(j,len(p)),flush=True)
