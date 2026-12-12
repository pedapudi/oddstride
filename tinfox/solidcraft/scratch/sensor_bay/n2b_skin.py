"""Set back the forward skin to a guarded tuck surface from the posed thigh hulls."""
import json
import sys

import cadquery as cq
import numpy as np
from scipy.optimize import linprog
from scipy.spatial import ConvexHull, HalfspaceIntersection

from check import exact_bound, shape
from extended import step
from geometry import V, box
from map_e import limb_shapes, states
from n2b import DEST
from studio import HERE, h2, run


PARTS=('ThighForkPlate','ThighForkPlate (2)','ThighInner','ThighInner (2)','ThighOuter','ThighOuter (2)')
SKINS=('Crown','AccessDoor','Pan')


def convex_tool(points, side, margin, start):
    # A convex overbound to the guarded thigh is opened straight outboard.
    # Discarding the outboard-facing supporting planes gives an open draw;
    # the remaining planes retain the medial shape of the tuck envelope.
    points=points*np.array([1,side,1])
    hull=ConvexHull(points)
    faces=hull.equations[hull.equations[:,1]<=1.e-8].copy()
    faces[:,3]-=margin
    faces=np.unique(np.round(faces,10),axis=0)
    caps=np.array([[-1,0,0,start],[1,0,0,-111.],[0,-1,0,68.5],
                   [0,1,0,-125.],[0,0,-1,11.],[0,0,1,-51.]])
    planes=np.vstack((faces,caps))
    opt=linprog([0,0,0,-1],A_ub=np.column_stack((planes[:,:3],np.ones(len(planes)))),
                b_ub=-planes[:,3],bounds=[(None,None)]*4,method='highs')
    if not opt.success or opt.x[3]<1.e-6:return None
    xyz=HalfspaceIntersection(planes,opt.x[:3]).intersections
    solid=box(start,68.5,11.,111.-start,56.5,40.)
    for normal,d in zip(faces[:,:3],faces[:,3]):
        vertices=xyz[abs(xyz@normal+d)<3.e-6].copy()
        if len(vertices)<3:continue
        u=np.cross(normal,np.eye(3)[np.argmin(abs(normal))]);u/=np.linalg.norm(u)
        v=np.cross(normal,u)
        outline=vertices@np.column_stack((u,v))
        if np.linalg.matrix_rank(outline-outline.mean(0),tol=.00001)<2:continue
        if ConvexHull(outline).volume<.06:continue
        plane=cq.Plane(origin=V(*(-d*normal)),xDir=V(*u),normal=V(*normal))
        exterior=cq.Workplane(plane).rect(600.,600.).extrude(400.).val()
        clipped=solid.cut(exterior)
        if clipped.isValid():solid=clipped
    solid=solid.clean()
    if side<0:solid=solid.mirror('XZ')
    if not solid.isValid():raise ValueError('Invalid tuck envelope')
    return solid


def layout(margin):
    k,r,l=limb_shapes()
    q=next(q for p,q in states(k,r) if p=='tuck +62')
    delta=k.deltas(q)
    tools=[]
    for n in PARTS:
        oid,v,_=l[n];pose=delta[oid]
        p=v@pose[:3,:3].T+pose[:3,3]
        side=-1 if n.endswith('(2)') else 1
        tool=convex_tool(p,side,margin,-48.)
        if tool is not None:tools.append((n,tool))
    return tools


def create(margin):
    DEST.mkdir(exist_ok=True)
    files=HERE/'scallop_two'
    tools=layout(margin)
    facts={}
    for n in SKINS:
        original=shape(files/f'{n}.step')
        result=original
        for _,tool in tools:
            # Sequential cuts apply the union even when the separate tuck
            # tools overlap one another.
            result=result.cut(tool)
        items=sorted(result.Solids(),key=lambda s:-s.Volume())
        main=items[0].clean()
        facts[n]=dict(cut_mm3=original.Volume()-main.Volume(),
                      offcuts_mm3=[s.Volume() for s in items[1:]],bounds=exact_bound(main))
        step(n,main,DEST)
    (DEST/'skin_geometry.json').write_text(json.dumps(dict(tuck_offset_mm=margin,parts=facts),indent=2)+'\n')
    print(facts,flush=True)


if __name__=='__main__':
    create(float(sys.argv[1]) if len(sys.argv)>1 else 4.90)
