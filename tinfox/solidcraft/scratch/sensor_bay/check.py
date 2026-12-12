from collections import defaultdict
import hashlib
import json
from math import cos, radians, sin, tan
import sys

import cadquery as cq
import fcl
import numpy as np
from OCP.BRepBndLib import BRepBndLib
from OCP.Bnd import Bnd_Box

from geometry import (BASE, BODY_X, CAMERA_Y, CAMERA_Z, FRONT, HERE, LIDAR_X,
                      SEAT, SIZE, WINDOW_HH, WINDOW_HW, box)
from studio import ROOT, REFERENCE, OPTIONS, h2, run

sys.path[:0] = [str(ROOT/'checks'), str(ROOT/'scratch/topD')]
from aft_clearance import sources
from fastcheck_kernels import bvh

CHORD = .045
LEG_SC = REFERENCE / 'h2/tinfox.sc'


def limb_shapes():
    folder = HERE/'limbs'
    folder.mkdir(exist_ok=True)
    results = folder/'tree.json'
    cmd = h2.cmd
    if not results.exists():
        recipe = folder/'tree_recipe.json'
        recipe.write_text(json.dumps({'commands': [cmd('component.list', compact=True, bodies=True), cmd('joint.list')]}))
        run('limb_tree','run',recipe,'--in',LEG_SC,'--quiet','--results','--json-out',results)
    components,joints = json.loads(results.read_text())[-2:]
    occ, grounded, names = {}, [], {}
    for part in components['components']:
        for o in part['occurrences']:
            if o['parent']:
                continue
            occ[o['id']] = o['name']
            if o.get('grounded'):
                grounded.append(o['id'])
            if o['name'].startswith(('FL_', 'FR_')):
                for n in part['bodies']:
                    names[n] = o['id']
    scene = dict(occurrences=occ, grounded=grounded, joints=[
        dict(name=j['name'],type=j['type'],a=j['a'],b=j['b'],origin=j['frame_a']['origin'],
             z=j['frame_a']['z'],origin_b=j['frame_b']['origin'],suppressed=j.get('suppressed',False),
             values=[[v['value'],v.get('limits')] for v in j['values']]) for j in joints['joints']])
    files = {n: folder/f'{i}.stl' for i,n in enumerate(names)}
    commands = [cmd('file.export',path=str(files[n]),bodies=[n],chord=CHORD) for n in names
                if not files[n].exists()]
    if commands:
        recipe = folder/'limbs.json'
        recipe.write_text(json.dumps({'commands':commands}))
        run('limb_export','run',recipe,'--in',LEG_SC,'--quiet')
    f, refs = sources()
    kin = f['Kin'](scene)
    meshes = {n:(o,*f['read_stl'](files[n])) for n,o in names.items()}
    return kin, refs, meshes


def shape(path):
    return cq.importers.importStep(str(path)).val()


def object_for(s):
    v,f = s.tessellate(CHORD, .08)
    return fcl.CollisionObject(bvh(np.array([p.toTuple() for p in v]), np.array(f, dtype=np.int32)))


def exact_bound(s):
    bbox = Bnd_Box()
    BRepBndLib.AddOptimal_s(s.wrapped, bbox, False, False)
    return bbox.Get()


def wedge(sign):
    # Longitudinal roll coordinate s = X for both front housings.
    def p(alpha, r):
        a = radians(alpha)
        return V(172, sign*(68+r*cos(a)), r*sin(a))
    V = cq.Vector
    edges = [cq.Edge.makeThreePointArc(p(100,80),p(135,80),p(170,80)),
             cq.Edge.makeLine(p(170,80),p(170,56)),
             cq.Edge.makeThreePointArc(p(170,56),p(135,56),p(100,56)),
             cq.Edge.makeLine(p(100,56),p(100,80))]
    return cq.Solid.extrudeLinear(cq.Wire.assembleEdges(edges),[],V(28,0,0))


def cone(x, y, z, stop, pupil=0, horizontal=45, vertical=30):
    # Include the published angular tolerance by checking the 90 x 60 deg envelope.
    def section(u, w, h):
        return (cq.Workplane('YZ', origin=(u,y,z)).rect(2*w,2*h)
                .val())
    start = max(.01,pupil)
    dx = stop-x
    return cq.Solid.makeLoft([section(x,start,start),
                              section(stop,start+dx*tan(radians(horizontal)),
                                      start+dx*tan(radians(vertical)))], True)


def intersection_volume(a,b):
    return sum(s.Volume() for s in a.intersect(b).Solids())


def measure(option, kin, refs, limbs):
    folder = HERE/option
    shell, bracket, camera = [shape(folder/f'{n}.step') for n in ('Shell','Bracket','Camera')]
    plug = box(BASE[0],BASE[1]+SIZE[1],BASE[2],35,25,35)
    peers = dict(Shell=shell, Bracket=bracket, Camera=camera, USB=plug)
    records = {}
    records['shell_bbox'] = exact_bound(shell)
    records['roll_sector'] = {n:[s.distance(wedge(sign)) for sign in (1,-1)]
                              for n,s in peers.items()}
    records['inside_reservations'] = {f'{n}/{m}':intersection_volume(a,b)
        for n,a in peers.items() for m,b in peers.items() if n<m and (n,m)!=('Camera','USB')}
    records['lidar_scan_z'] = 142.79
    records['optical_window'] = dict(face_x=FRONT, lens_x=BODY_X+.22, center_y=CAMERA_Y,
        line_z=CAMERA_Z, half_width=WINDOW_HW, half_height=WINDOW_HH, depth_positions=[CAMERA_Y-47.5,CAMERA_Y+47.5])
    fixtures = {n:object_for(s) for n,s in peers.items()}
    moving = {n:fcl.CollisionObject(bvh(v,f)) for n,(o,v,f) in limbs.items()}
    distances = defaultdict(lambda: (1e6, '', 0))
    ends = {}
    for angle in np.linspace(-62,62,125):
        target = {leg:kin.sc_values(leg,(float(angle),refs['Tuck'][leg+'_hip'],refs['Tuck'][leg+'_knee']))
                  for leg in kin.legs}
        deltas = kin.deltas(target)
        for n,(o,v,f) in limbs.items():
            if not kin.occ[o].split(':')[0].endswith('_thigh'):
                continue
            t = deltas[o]
            moving[n].setTransform(fcl.Transform(t[:3,:3],t[:3,3]))
            for name,obj in fixtures.items():
                sample = fcl.distance(obj,moving[n], fcl.DistanceRequest(),fcl.DistanceResult())
                distances[name] = min(distances[name],(sample, n, float(angle)))
                if abs(angle) == 62:
                    key = (name, int(angle))
                    ends[key] = min(ends.get(key,(1e6,'')),(sample,n))
    records['tuck_1_deg_samples_mm'] = dict(distances)
    records['full_roll_tuck_mm'] = {name:{a:ends[name,a] for a in (-62,62)} for name in fixtures}
    records['window_FOV_overlap_mm3'] = []
    for dy, pupil in ((-47.5,6.35),(47.5,6.35),(-12,4.3),(11,3.5)):
        near_cone = cone(BODY_X+.22, CAMERA_Y+dy, CAMERA_Z, FRONT+1, pupil)
        records['window_FOV_overlap_mm3'].append(intersection_volume(shell,near_cone))
    target = {leg:kin.sc_values(leg,(0,refs['Stand'][leg+'_hip'],refs['Stand'][leg+'_knee']))
              for leg in kin.legs}
    transforms = kin.deltas(target)
    cones = [object_for(cone(BODY_X+.22,CAMERA_Y+dy,CAMERA_Z,410.,pupil))
             for dy,pupil in ((-47.5,6.35),(47.5,6.35),(-12,4.3),(11,3.5))]
    near = []
    for n,(o,v,f) in limbs.items():
        t = transforms[o]
        moving[n].setTransform(fcl.Transform(t[:3,:3],t[:3,3]))
        for index,c in enumerate(cones):
            near.append((fcl.distance(c,moving[n],fcl.DistanceRequest(),fcl.DistanceResult()),n,index))
    records['standing_FOV_leg_mesh_gap_mm'] = min(near)
    records['lidar_ahead_of_lenses_mm'] = LIDAR_X+45-(BODY_X+.22)
    records['sha256'] = {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
        for p in [LEG_SC,*[folder/f'{n}.step' for n in ('Shell','Bracket','Camera')]]}
    return records


if __name__ == '__main__':
    kin, refs, limbs = limb_shapes()
    out = {variant:measure(variant,kin,refs,limbs) for variant in OPTIONS}
    (HERE/'checks.json').write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps(out,indent=2))
