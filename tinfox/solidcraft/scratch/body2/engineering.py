from slices import *
from shapely import box as rectangle
def run():
    seq=body(); dct={q['params']['name']:q for q in seq}
    shell=trimesh.util.concatenate([m for s in ('Cover','Neck','Scanner') for n,m in mounted(dct[s])])
    proof={}; groups={}
    for group in ('Logic','Core','RearBreakout','FrontBreakout','Power'):
        pieces=[]
        for n,m in mounted(dct[group]):
            # The original rigid envelopes have flat tops. Test hull vertices,
            # including shoulders, rather than the centre of each component.
            pts=m.vertices[np.isclose(m.vertices[:,2],m.bounds[1,2],atol=.001)]
            hull=__import__('shapely').geometry.MultiPoint(pts[:,:2]).convex_hull
            if hull.geom_type!='Polygon':continue
            pts=np.array([(x,y,m.bounds[1,2]) for x,y in hull.exterior.coords[:-1]])
            if n.startswith('XT30'):
                boxmin,boxmax=m.bounds
                # Extruded plug including the 10 mm mated length outside the PCB.
                x,y,_=LAY[group];high=boxmin[0]>x+34.5
                ps=[(x+(79 if high else -10),yp,PZ+1.6+14) for yp in (boxmin[1],boxmax[1])]
                pts=np.vstack([pts,ps]);pts[:,2]=PZ+1.6+14
            loc,ix,_=shell.ray.intersects_location(pts, np.tile([0,0,1],(len(pts),1)),multiple_hits=True)
            loc=np.asarray(loc).reshape(-1,3)
            if not len(loc):print('uncapped',group,n,pts.tolist());continue
            first={int(i):float(z) for i,z in zip(ix,loc[:,2])}
            for i,z in zip(ix,loc[:,2]):first[int(i)]=min(first[int(i)],float(z))
            clear=[(first[i]-p[2],p.tolist()) for i,p in enumerate(pts) if i in first]
            if not clear:continue
            # True minimum on many near-vertical shoulder faces.
            closest,dist,_=trimesh.proximity.closest_point(shell,pts)
            k=int(np.argmin(dist))
            pieces.append(dict(name=n,vertical_mm=min(clear)[0],nearest_mm=dist[k],point=pts[k].tolist(),roof=closest[k].tolist(),missing_rays=len(pts)-len(first)))
        groups[group]=pieces
    proof['electronics']=groups
    for group,p in groups.items():
        print(group,[(value,min((round(e[value],3),e['name'],e['point']) for e in p)) for value in ('nearest_mm','vertical_mm')],sum(e['missing_rays'] for e in p))
    extmesh=next(iter(obj(str(D/'Exterior.sc')).values()))
    poly=polygons(extmesh,0,.003)[0].buffer(-1)
    cell=poly.intersection(rectangle(-200,-100,-80.2,45.125))
    y=-80.2
    from shapely.geometry import LineString
    chord=cell.intersection(LineString([(y,-100),(y,100)])).length
    moment=33800;g=26000;J=4*cell.area**2/((cell.length-chord)/2+chord/1.6)
    q=moment/(2*cell.area);theta=math.degrees(moment*150/(g*J))
    proof['D_section']=dict(area_mm2=cell.area,perimeter_mm=cell.length,chord_mm=chord,J_mm4=J,q_N_mm=q,pitch_mm=40,screw_load_N=q*40,bearing_stress_MPa=q*40/4.8,twist_deg=theta)
    print(proof['D_section'])
    exposed=polygons(extmesh,2,84.025)[0].buffer(-2);proof['usable_plan_mm2']=exposed.area;print('plan',exposed.area)
    s=max((m.bounds[1,2],n) for q in seq if q['params']['name']!='Scanner' for n,m in mounted(q))
    proof['highest_fixed_obstruction']=[s[0],s[1]];print(s)
    fas=[(n,m.bounds.tolist()) for n,m in mounted(dct['CameraHead'])];print(fas[:4])
    from collections import Counter
    k=json.loads((D/'static_results.json').read_text())[-1];t=json.loads((D/'static_positions_placements.json').read_text());mp={b:e['name'] for e in t for b in e['bodies']}
    proof['leg_overlaps_by_pose']=dict(Counter(j['leg_group'].split('_')[0] for j in json.loads((D/'final_gate.json').read_text())['overlaps']));print(proof['leg_overlaps_by_pose'])
    (D/'engineering.json').write_text(json.dumps(proof,indent=2))
if __name__=='__main__':run()
