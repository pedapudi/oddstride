"""Front-thigh sweep and sensor checks on the private E and H2c assemblies."""
from concurrent.futures import ThreadPoolExecutor
from math import radians, tan
import json
import sys

import cadquery as cq
import fcl
import numpy as np
import trimesh
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points

from check import CHORD, exact_bound, intersection_volume, wedge, shape
from extended import E_WALL, HERE, LAYOUT, OLD_WALL, ROOT, SCAN, SEAT, h2, run
from map_e import limb_shapes, states, thigh_meshes
import fastcheck as fc


def cad_run(name, commands, output=None):
    folder=HERE/name
    label='check_'+commands[0]['command'].split('.')[-1]
    recipe=folder/f'{label}.json'
    recipe.write_text(json.dumps(dict(commands=commands)))
    args=['run',recipe,'--in',folder/'tinfox.sc','--quiet']
    if output is not None:
        args += ['--results','--json-out',output]
    run(f'{name}_{label}',*args)
    if output is not None:
        return json.loads(output.read_text())


def fixed_solids(name,layout):
    folder=HERE/name
    peers=['PrintBay','Lid','Fascia','Bracket','Camera','LidarPuck'] if name=='e' else [
          'PrintBay','PrintBay (2)','SensorFascia','Bracket','Camera','LidarPuck']
    # Raster and validation use the same private assembly. Check the joint
    # frames against the shared front-leg mesh cache before reusing it.
    cmd=h2.cmd
    joint_data,=cad_run(name,[cmd('joint.list')],folder/'joint_table.json')
    reference=json.loads((HERE/'limbs/tree.json').read_text())[-1]
    def kinematics(data):
        return {j['name']:(j['frame_a'],j['frame_b'],j['values'],j.get('suppressed'))
                for j in data['joints']}
    assert kinematics(joint_data)==kinematics(reference),name
    files={n:folder/f'fixed_{i}.stl' for i,n in enumerate(peers)}
    steps={n:folder/f'fixed_{i}.step' for i,n in enumerate(peers) if n not in ('LidarPuck',)}
    commands=[cmd('file.export',path=str(p),bodies=[n],chord=CHORD) for n,p in files.items()]
    commands += [cmd('file.export',path=str(p),bodies=[n]) for n,p in steps.items()]
    cad_run(name,commands)
    meshes={n:fc.read_stl(p) for n,p in files.items()}
    v,f=layout.usb.tessellate(CHORD,.08)
    meshes['USB reserve']=(np.array([a.toTuple() for a in v]),np.asarray(f,dtype=np.int32))
    return meshes,{n:shape(p) for n,p in steps.items()}


def make_scene(kin, fixed, moving):
    # Use the project Scene pair and overlap kernel with only the changed
    # body versus front thigh pairs, retaining exact posed mesh distances.
    scene=fc.Scene.__new__(fc.Scene)
    scene.kin=kin
    scene.names=[*fixed,*moving]
    root=min(kin.fixed)
    scene.occ=np.array([root]*len(fixed)+[o for o,_,_ in moving.values()])
    rows=[*fixed.values(),*((v,f) for _,v,f in moving.values())]
    scene.v=[v for v,f in rows]
    scene.f=[f for v,f in rows]
    scene.obj=[fcl.CollisionObject(fc.K.bvh(v,f)) for v,f in rows]
    scene.lo=np.array([v.min(0) for v,f in rows])
    scene.hi=np.array([v.max(0) for v,f in rows])
    return scene


def sweep(kin,refs,limbs, fixed):
    scene=make_scene(kin,fixed,thigh_meshes(kin,limbs))
    count=len(fixed)
    data={}
    poses_with_contact=0
    for pose,q in states(kin,refs):
        transform=kin.deltas(q)
        fixed_t=np.eye(4)
        select=[]
        for i in range(count,len(scene.names)):
            t=transform[scene.occ[i]]
            lo,hi=scene.aabb(i,t)
            gap=np.linalg.norm(np.maximum(0,np.maximum(lo-scene.hi[:count],scene.lo[:count]-hi)),axis=1)
            select.extend((d,i,j,t) for j,d in enumerate(gap))
        best=(float('inf'),)
        for d,i,j,t in sorted(select,key=lambda e:e[0]):
            if d>best[0]:
                break
            distance,points=scene.pair(i,j,t,fixed_t)
            if distance<best[0]:
                best=distance,scene.names[i],scene.names[j],points
            if distance==0:
                break
        data[pose]=best
        if isinstance(pose,int) and best[0]==0:
            poses_with_contact+=1
    assert len(data)==701
    worst=min((d[0],p,*d[1:]) for p,d in data.items() if isinstance(p,int))
    return dict(standing=data['standing'], tuck_minus=data['tuck -62'], tuck_plus=data['tuck +62'],
                sweep_min=worst, sweep_count=698, sweep_contact_count=poses_with_contact)


def cut_intervals(triangles, dimension, value):
    """Cross-sections of projected triangles on one ground line."""
    p=triangles
    q=np.roll(p,-1,axis=1)
    d=p[:,:,dimension]-value
    e=q[:,:,dimension]-value
    edges=(d*e<=0)&(d!=e)
    fraction=np.divide(d,d-e,out=np.zeros_like(d),where=edges)
    other=1-dimension
    hits=p[:,:,other]+fraction*(q[:,:,other]-p[:,:,other])
    keep=edges.sum(axis=1)>=2
    low=np.min(np.where(edges,hits,np.inf),axis=1)[keep]
    high=np.max(np.where(edges,hits,-np.inf),axis=1)[keep]
    return list(zip(low,high))


def merged_intervals(intervals):
    merged=[]
    for a,b in sorted(intervals):
        if merged and a<=merged[-1][1]+1.e-6:
            merged[-1]=(merged[-1][0],max(merged[-1][1],b))
        else:
            merged.append((a,b))
    return merged


def ground_shadows(placed, layout, plane, front_x, horizontal):
    afoot, axis=[],[]
    projections=[]
    x=layout.cam_face+.22
    z=layout.cam_z
    for v,f in placed.values():
        # Front actuator and moving-limb geometry lies below the lenses.
        if not len(f) or v[:,0].max()<=x:
            continue
        for y in (-47.5,47.5):
            assert np.max(v[:,2])<z
            view=np.array([x,y,z])
            proj=view[:2]+(v[:,:2]-view[:2])*((z-plane)/(z-v[:,2]))[:,None]
            t=proj[f]
            afoot.extend(cut_intervals(t,0,front_x))
            axis.extend(cut_intervals(t,1,0.))
            projections.append(t)
    centre=front_x
    for low,high in merged_intervals(axis):
        if low<=centre<=high:
            centre=high+.10
    outer=(front_x-x)*horizontal-47.5
    clear_y=None
    across=merged_intervals(afoot)
    trial=[0.]+[side for low,high in across for side in (low-.10,high+.10)]
    for y in sorted(trial,key=abs):
        if abs(y)<outer and all(not low<=y<=high for low,high in across):
            clear_y=y
            break
    if clear_y is not None:
        return centre,[front_x,clear_y]
    # A pair of viewing wedges projects to this common ground trapezoid.
    # Subtract the actual triangle shadows and read the first free station.
    far_y=(centre-x)*horizontal-47.5
    domain=Polygon([(front_x,-outer),(centre,-far_y),(centre,far_y),(front_x,outer)])
    masks=[]
    for t in projections:
        t=t[(t[:,:,0].min(1)<=centre)&(t[:,:,0].max(1)>=front_x)
            &(t[:,:,1].min(1)<=far_y)&(t[:,:,1].max(1)>=-far_y)]
        if len(t):
            polygons=shapely.polygons(t)
            masks.append(shapely.union_all(polygons,grid_size=.01))
    free=domain.difference(shapely.union_all(masks,grid_size=.01))
    if free.is_empty:
        return centre,[centre,0.]
    station=min(centre,free.bounds[0]+.10)
    section=free.intersection(LineString([(station,-far_y),(station,far_y)]))
    if section.is_empty:
        return centre,[centre,0.]
    sample=nearest_points(Point(station,0),section)[1]
    return centre,[float(sample.x),float(sample.y)]


def ground_view(kin,refs,limbs,layout):
    _,q=next(states(kin,refs))
    D=kin.deltas(q)
    placed={n:(v@D[o][:3,:3].T+D[o][:3,3],f) for n,(o,v,f) in limbs.items()}
    feet=[v for n,(v,f) in placed.items() if n.startswith('Foot')]
    plane=min(v[:,2].min() for v in feet)
    toe=max(v[:,0].max() for v in feet)
    x_cam=layout.cam_face+.22
    horiz,vert=tan(radians(43.5)),tan(radians(29.))
    near_x=x_cam+(layout.cam_z-plane)/vert
    point=np.array([max(toe,near_x),0.,plane])
    near_hits=set()
    downward_hits=set()
    for name,(v,f) in placed.items():
        max_x=v[:,0].max()
        if max_x<=x_cam:
            continue
        if v[:,2].max()<layout.cam_z-(max_x-x_cam)*vert:
            continue
        mesh=trimesh.Trimesh(v,f,process=False)
        for yc in (-47.5,47.5):
            cam=np.array([x_cam,yc,layout.cam_z])
            direction=point-cam
            if mesh.ray.intersects_any([cam],[direction])[0]:
                near_hits.add(name)
            # Check the whole bottom-half view against the front leg meshes.
            # A mesh vertex inside the pyramid or a mesh/pyramid face crossing
            # establishes occlusion even outside the central ray.
            dx=v[:,0]-x_cam
            inside=(dx>=0)&(abs(v[:,1]-yc)<=horiz*dx)&(v[:,2]<=layout.cam_z)&(v[:,2]>=layout.cam_z-vert*dx)
            if inside.any():
                downward_hits.add(name)
                continue
            length=max_x-x_cam+1.
            a=cq.Workplane('YZ',origin=(x_cam,yc,layout.cam_z-.01)).rect(.02,.02).val()
            b=cq.Workplane('YZ',origin=(x_cam+length,yc,layout.cam_z-length*vert/2)).rect(2*length*horiz,length*vert).val()
            cap=cq.Solid.makeLoft([a,b],True)
            vv,ff=cap.tessellate(CHORD,.08)
            cone=fcl.CollisionObject(fc.K.bvh(np.array([x.toTuple() for x in vv]),np.asarray(ff)))
            obj=fcl.CollisionObject(fc.K.bvh(v,f))
            if fc.K.collides(cone,obj):
                downward_hits.add(name)
    axis,nearest=ground_shadows(placed,layout,plane,point[0],horiz)
    closest=[*nearest,plane]
    return dict(ground_z_mm=plane, front_toe_x_mm=toe, bottom_edge_x_mm=point[0],
                nearest_visible_point_xyz_mm=closest,
                nearest_visible_ahead_of_toes_mm=closest[0]-toe,
                centre_visible_x_mm=axis, centre_visible_ahead_of_toes_mm=axis-toe,
                centre_ray_intersections=sorted(near_hits),
                centre_ray_groups=sorted({kin.occ[limbs[n][0]] for n in near_hits}),
                downward_obstruction_groups=sorted({kin.occ[limbs[n][0]] for n in downward_hits}),
                downward_obstructions=sorted(downward_hits))


def packaging(name, layout, solids):
    skin={n:s for n,s in solids.items() if n not in ('Bracket','Camera')}
    body_and_reserve={'Camera':layout.keepout,'USB':layout.usb}
    sector={n:[float(s.distance(wedge(i))) for i in (1,-1)] for n,s in
            dict(skin,Bracket=solids['Bracket'],**body_and_reserve).items()}
    clashes={f'{key}/{name2}':intersection_volume(s,o) for key,s in dict(skin,Bracket=solids['Bracket']).items()
             for name2,o in body_and_reserve.items()}
    housing_pairs={f'{key}/Bracket':intersection_volume(s,solids['Bracket']) for key,s in skin.items()}
    z_top=max(exact_bound(s)[5] for s in skin.values())
    return dict(roll_sector=sector, shell_top_z_mm=z_top, shell_to_scan_mm=SCAN-z_top, lidar_seat_z_mm=SEAT,
                lens_midpoint_xyz_mm=[layout.cam_face+.22,0.,layout.cam_z], tabletop_clashes_mm3=clashes,
                housing_bracket_clashes_mm3=housing_pairs,
                fascia_half_width_mm=94 if name=='h2c' else 72.8)


def option(name, kin,refs,limbs):
    print(name,'checks starting',flush=True)
    layout=LAYOUT[name]
    fixed, solids=fixed_solids(name,layout)
    result=dict(assembly_sha256=fc.sha(HERE/name/'tinfox.sc'), checker='checks/fastcheck.py Scene.pair',
                mesh_chord_mm=CHORD, sightline=ground_view(kin,refs,limbs,layout),
                package=packaging(name,layout,solids), sweep=sweep(kin,refs,limbs,fixed),
                board_gross_added_upper_bound_l=(E_WALL-OLD_WALL)*194.8*14/1.e6 if name=='e' else 0.,
                board_usable_added_l=0.)
    if name=='e':
        result['front_wall_x_mm']=E_WALL
        result['gain_x_mm']=E_WALL-OLD_WALL
        result['tuck_lower_bound_mm']=result['sweep']['tuck_plus'][0]-2*CHORD
        result['lidar_axis_x_mm']=layout.lidar_x
    (HERE/name/'checks.json').write_text(json.dumps(result,indent=2)+'\n')
    print(name,json.dumps(result),flush=True)


if __name__=='__main__':
    k,r,m=limb_shapes()
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(lambda n:option(n,k,r,m),sys.argv[1:] or list(LAYOUT)))
