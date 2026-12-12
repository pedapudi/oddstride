#!/usr/bin/env python3
"""Build and screen the recessed M6 roll-cradle candidate beside the M5 model."""
from contextlib import contextmanager
from itertools import product
from math import hypot, pi, sqrt
import json
import os
import sys

from check import inspect
import joint_loads as loads
from model import CAD, ROOT, RELEASE_MM, assembly, build, c, insert, sculpt_profiles as p
import tinfox_params

ROW, EAR_R, EAR_T = p.M6_ROW,p.M6_EAR_R,p.M6_EAR_T
# With flat keys the ear pad drops FLAT_EAR_DEPTH into the wall and the tap
# starts at the pocket floor. Deepen the counterbore and the inside thread pads
# by the same amount: the M6 x 30, its grip and its 17.2 mm engagement stay.
# With the flat back the thread starts at the top of the wall's boss, level with
# the wall face again, so nothing drops.
DROP = 0 if p.FLAT_BACK else p.FLAT_EAR_DEPTH if p.FLAT_KEYS else 0
BACK = p.FLAT_EAR_DEPTH   # flat back: the housing's back plane sits this far into the wall
CB_D, CB_DEPTH, CLEAR = p.M6_RECESS_D,p.M6_RECESS_DEPTH+DROP,p.M6_PASSAGE_D
SEAT = 173.8 + EAR_T - CB_DEPTH
WASHER_T = 1.6
SCREW = 30
BOSS_INNER = p.M6_WALL_BACK-DROP
EAR_Y, EAR_Z = (7.2,20.6),(15.5,35.5)
THROAT = (18.4,31.6)
TOE_Y, TOE_Z = (18.5,28.8),(19.0,33.5)
FLARE = 1.6
PITCH_ARM, YAW_ARM = 57.2, 8.5
SERVICE_ROLL = p.M6_SERVICE_ROLL


@contextmanager
def temporary(module, changes):
    values = {key:getattr(module,key) for key in changes}
    try:
        for key,value in changes.items(): setattr(module,key,value)
        yield
    finally:
        for key,value in values.items(): setattr(module,key,value)


def flared_wall(top):
    """Add tangent support at the ear heights using the same R9 end turns."""
    def flank(limit,flat,sign):
        cap,tip = p.wall_cap(limit,flat,9,sign)
        end = cap[1][-1]
        centre_z = limit-sign*9
        rise = centre_z
        run = 22.5-flat
        r = (run**2+rise**2-81)/(2*(9-run))
        centre_y = 22.5+r
        def point(z):
            return (centre_y-sqrt(r*r-z*z),z)
        def slope(z):
            return z/sqrt(r*r-z*z)
        start = point(sign*8)
        finish = point(sign*min(38,abs(end[1])-1.5))
        mid = point(sign*26)
        # The lower liner approaches the waist during the axial service pull.
        raised = (mid[0]+(FLARE if sign>0 else FLARE-.25),mid[1])
        def blend(a,b):
            h=(b[1]-a[1])/3
            return p.blend(a,(a[0]+h*slope(a[1]),a[1]+h),
                           (b[0]-h*slope(b[1]),b[1]-h),b)
        centre=(centre_y,0)
        return [p.circle_arc(centre,(22.5,0),start),blend(start,raised),blend(raised,finish),
                p.circle_arc(centre,finish,end),tip]
    bottom,top_flat=28,16.25 if top>50 else 19
    side=p.reverse(flank(-47.325,bottom,-1))+flank(top,top_flat,1)
    return [p.line((-bottom,-47.325),(bottom,-47.325)),*side,
            p.line((top_flat,top),(-top_flat,top)),*p.mirror(side,axis=0)]


KEY_CHANGES={"EAR_Y":EAR_Y,"EAR_Z":EAR_Z,"EAR_LOWER_Y_MAX":19.4,"EAR_ISLAND_Z":THROAT}


def wall(part):
    with temporary(p,{**KEY_CHANGES,"wall_profile":flared_wall,"EAR_TOE_Y":TOE_Y,"EAR_TOE_Z":TOE_Z}):
        commands=p.recipe(part)
    commands=[cmd for cmd in commands if not cmd['params'].get('name','').startswith('HipTap')]
    # The inboard column land on both walls; the taps that start on the inside
    # face (brake resistor, stop M4) start on its face instead.
    depth, half_y, half_z, radius = p.column_land(part)
    taps = [cmd for cmd in commands if cmd['params'].get('name','').startswith(('ResistorTap','StopTap'))]
    commands = [cmd for cmd in commands if cmd not in taps]
    commands += p.locating_box('Column land','Wall',f'ev_fi - {depth} mm',depth+.25,
                               (-half_y,half_y),(-half_z,half_z),radius,'join')
    for tap in taps:
        tap['params']['base'][0] = f'ev_fi - {depth+1} mm'
        if tap['params']['name'].startswith('StopTap'):
            tap['params']['height'] = f'ev_t + {depth+2} mm'
    commands += taps
    # Inboard thread pads lengthen the M6 thread where the wall is thin. When
    # the column land is already at least as deep (flat back: thread from the
    # wall face, land face at 153.8), the land carries the thread and the tap
    # runs through it.
    land_face = 173.8-p.COLUMN_T
    pads = BOSS_INNER < land_face
    tap_from = (BOSS_INNER if pads else land_face)-1
    for side,sign in product((-1,1),repeat=2):
        y,z=side*ROW,sign*25
        if pads:
            commands += [c('solid.cylinder',base=[BOSS_INNER,y,z],diameter=10.5,height=4.5+DROP,
                           axis='X',operation='join',targets=['Wall'],name=f'Thread pad {side:+} {sign:+}')]
        commands += [c('solid.cylinder',base=[tap_from,y,z],diameter=5,height=175.3-tap_from,
                       axis='X',operation='cut',targets=['Wall'],name=f'M6 tap drill {side:+} {sign:+}')]
    state=build(f'M6_{part}',commands)
    step=state.with_suffix('.step')
    inspect(state,'file.export',{'path':str(step),'format':'step'})
    return build(f'M6_{part}_rt',[],step)


def housing(motor):
    env_key='TINFOX_PARAMS'
    prior=os.environ.get(env_key)
    if motor=='RS02': os.environ[env_key]='params_rs02roll.json'
    try:
        commands=tinfox_params.commands()
    finally:
        if prior is None: os.environ.pop(env_key,None)
        else: os.environ[env_key]=prior
    commands+=json.loads((ROOT/'parts/roll_housing.json').read_text())['commands']
    update={'ear_y':f'{ROW} mm - roll_y','ear_t':f'{EAR_T} mm','rh_ear_r':f'{EAR_R} mm'}
    for cmd in commands:
        q=cmd['params']; name=q.get('name')
        if cmd['command']=='parameters.add' and name in update: q['expression']=update[name]
        if name in ('SleeveBoreTop','SleeveBoreBottom'): q['diameter']=CLEAR
    commands=[cmd for cmd in commands if not cmd['params'].get('name','').startswith('SleeveRelief')]
    relief_start, relief_depth = 'hx0 - 1 mm', 34
    if p.FLAT_BACK:
        # The ear plate's own sketch, extruded back BACK mm right after the ears
        # (before the bores and motor pilot are cut), makes one flat back.
        at = next(i for i,cmd in enumerate(commands) if cmd['params'].get('name')=='Ears')
        start = next(i for i,cmd in enumerate(commands) if cmd['params'].get('name')=='EarSketch')
        copy = json.loads(json.dumps(commands[start:at]))
        copy[0]['params'].update(offset=f'hx0 - {BACK} mm', name='FlatBackSketch')
        copy.append(c('solid.extrude',sketch='FlatBackSketch',distance=f'{BACK} mm',operation='join',
                      targets=['RollHousing'],name='Flat back'))
        commands[at+1:at+1] = copy
        relief_start, relief_depth = f'hx0 - {BACK+1} mm', 34+BACK
    elif p.FLAT_KEYS:
        commands += p.ear_pads('RollHousing',f'hx0 - {DROP} mm',DROP+.6,'join',local_y=-68)
        hx0=-76.45  # the cradle's mating face in its own coordinates
        commands += p.pad_edges('RollHousing',hx0,local_y=-68)
    else:
        with temporary(p,KEY_CHANGES):
            commands += p.ear_insets('RollHousing','hx0 - 5.5 mm',6.1,'join',local_y=-68)
    commands += p.locating_box('Stop service relief','RollHousing',relief_start,relief_depth,(-75,-45.35),(-15.4,15.4),3,'cut')
    if p.FLAT_BACK:
        hx0, ey = -76.45, ROW-68
        back, bore_floor, rb = hx0-BACK, hx0+p.BOSS_TOP_DROP, p.BOSS_D/2+p.BORE_GAP
        commands += [c('solid.fillet',body='RollHousing',radius=p.EAR_PAD_ROUND,tangent_chain=False,
                       edges=[[hx0-2,ey-EAR_R,s*15.4] for s in (-1,1)],name='Ear inner corner rounds')]
        commands += [c('solid.cylinder',base=[back-1,ey,s*25],axis='X',diameter=2*rb,height=1+BACK+p.BOSS_TOP_DROP,
                       operation='cut',targets=['RollHousing'],name=f'Boss bore {s:+}') for s in (-1,1)]
        commands += [c('solid.fillet',body='RollHousing',radius=p.POCKET_FLOOR_R,name='Boss bore floor rounds',
                       edges=[[bore_floor,ey+rb,s*25] for s in (-1,1)]),
                     c('solid.chamfer',body='RollHousing',distance=p.KEY_BREAK,name='Back edge and bore mouth chamfers',
                       edges=[[back,ey,25+EAR_R],[back,ey,-25-EAR_R]]+[[back,ey+rb,s*25] for s in (-1,1)])]
    for sign in (-1,1):
        commands += [c('solid.cylinder',base=['hx0 - 6 mm',f'{ROW} mm - roll_y',sign*25],
                       diameter=CLEAR,height=25,axis='X',operation='cut',targets=['RollHousing'],name=f'M6 passage {sign:+}'),
                     c('solid.cylinder',base=[f'hx0 + {EAR_T-CB_DEPTH} mm',f'{ROW} mm - roll_y',sign*25],
                       diameter=CB_D,height=CB_DEPTH+.2,axis='X',operation='cut',targets=['RollHousing'],name=f'M6 counterbore {sign:+}')]
    commands += [c('material.create',name='7075-T651',density_g_cm3=2.81,color='#1e211f'),
                 c('material.assign',material='7075-T651',bodies=['RollHousing'])]
    return build(f'M6_{motor}_housing',tinfox_params.resolve_picks(commands))


def physical():
    case=max((loads.worst_stop_pull(a,drive,PITCH_ARM,YAW_ARM,ROW)
              for a,drive in product((-62,62),(0,loads.PEAK))),key=lambda r:r['external_pull_N'])
    grip=SEAT-(173.8-DROP)+WASHER_T
    old_grip=16+1.2
    length=grip+17.2/2+3
    stiff=200_000*20.1/length
    effective_thread=17.2
    capacity=pi*5.350/2*effective_thread*loads.AL_SHEAR
    proof=19_500
    # Five micrometres of seating takes at most 0.72 kN through the bolt
    # and joint springs in series. Reserve 7% of nominal (0.756 kN).
    # Shorter grip makes the upper load fraction higher than the M5 estimate.
    pull=case['external_pull_N']
    preload=10_800
    alternatives={}
    for scatter in (.20,.25):
        min_force=preload*(1-scatter-.07)
        peak=preload*(1+scatter)+.39*pull
        demand=peak/(2*sqrt(3))
        # The C key's tapped island had a thin lip toward the recess. Flat
        # keys bury the tap below the pocket floor, so there is no lip.
        thread_web=None if p.FLAT_KEYS else min(ROW-p.EAR_ISLAND_Y,25-THROAT[0],THROAT[1]-25)-p.FIT_GAP-3
        alternatives[str(scatter)]={"retained_clamp_low_N":min_force,"peak_N":peak,
            "separation_margin":min_force/(.80*pull),"proof_margin":proof/peak,
            "wall_thread_margin":capacity/peak,"lip_margin":None if thread_web is None else 2*thread_web*p.EAR_DEPTH*loads.AL_SHEAR/demand,
            "washer_area_required_at_181_MPa":peak/loads.BEARING_LIMIT,
            "washer_area_required_at_315_MPa":peak/315}
    return {"governing_case":case,"preload_nom_N":preload,"torque_at_K_0_17_Nm":.17*.006*preload,
            "load_fraction_range":[.20,.39],"preload_settling_allowance_fraction":.07,
            "old_grip_mm":old_grip,"recessed_grip_mm":grip,
            "surface_grip_mm":EAR_T+WASHER_T,"full_thread_mm":effective_thread,
            "m6_grip_with_head_and_thread_compliance_mm":length,"bolt_stiffness_N_per_mm":stiff,
            "stretch_at_nominal_mm":preload/stiff,"wall_thread_capacity_N":capacity,
            "wall_deeper_threads_mm":173.8-DROP-min(BOSS_INNER,173.8-p.COLUMN_T),"min_bolt_projection_mm":SCREW-grip-.4,
            "scatters":alternatives}


def fit():
    walls={part:CAD/f'M6_{part}_rt.sc' for part in ('wall_front','wall_rear')}
    stop=CAD/'Pocketed_stop.sc'
    env=('Brow','Dock','Lid','Belly','Nose','TunnelFront','TunnelRear','Pack','Pack (2)',
         'BreakoutFront','BreakoutRear','Core','PDN2','Logic')
    rotation=assembly.rot('z',180)
    geometry=[insert(walls['wall_front'],'M6 Front'),insert(walls['wall_rear'],'M6 Rear',rotation=rotation),
              insert(stop,'Stop Front'),insert(stop,'Stop Rear',rotation=rotation)]
    for part in ('spine','deck','floor'):
        geometry.append(insert(CAD/f'Pocketed_{part}.sc',part))
    queries=[['Wall' if side==1 else 'Wall (2)',n] for side in (1,-1) for n in env]
    queries += [['Wall','Stop'],['Wall (2)','Stop (2)'],['Wall','Spine'],['Wall (2)','Deck'],
                ['Wall','Floor'],['Wall (2)','Floor']]
    for sign in (-1,1):
        for side in (-1,1):
            for end in (-1,1):
                tag=f'Driver and extracted screw {sign:+} {side:+} {end:+}'
                geometry.append(c('solid.cylinder',base=[sign*SEAT,side*ROW,end*25],diameter=10.2,
                                  height=59,axis=[sign,0,0],body_name=tag))
                queries.extend([[tag,name] for name in (*env,'Stop','Stop (2)')])
    path=build('M6_Package',geometry,CAD/'Pocket.sc')
    out=inspect(path,'inspect.clearance',{'pairs':queries,'min_volume':.01,'clearance':.7})
    report={"package":out}
    for motor in ('RS02','RS06'):
        hole=CAD/f'M6_{motor}_housing.sc'
        candidate=build(f'M6_{motor}_Fitting',[insert(walls['wall_front'],'Wall'),insert(stop,'Stop'),
                                              insert(hole,'Trial housing',(250.25,68,0))])
        q=inspect(candidate,'inspect.clearance',{'pairs':[['RollHousing','Wall'],['RollHousing','Stop']],
                                                  'min_volume':.001,'clearance':1.5})
        probes=[]
        seat_pairs=[]
        for end in (-1,1):
            name=f'Washer flat {end:+}'
            probes += [c('solid.cylinder',name=name,body_name=name,base=[SEAT-.05,ROW,end*25],
                         axis='X',diameter=11.57,height=.05),
                       c('solid.cylinder',base=[SEAT-.06,ROW,end*25],diameter=6.62,height=.08,
                         operation='cut',targets=[name],axis='X')]
            seat_pairs.append([name,'RollHousing'])
        sample=build(f'M6_{motor}_Seats',probes,candidate)
        seat=inspect(sample,'inspect.clearance',{'pairs':seat_pairs,'min_volume':.0001})
        old=CAD/f'Pocket{motor}Housing.sc'
        report[motor]={"fit":q,"seat_area_mm2":[r['volume_mm3']/.05 for r in seat['overlaps']],
                      "seat_unchecked":seat['unchecked'],
                      "mass_g":inspect(hole,'inspect.measure',{})['total']['volume_mm3']*.00281,
                      "reference_mass_g":inspect(old,'inspect.measure',{})['total']['volume_mm3']*.00270}
    report['walls_mass_g']={part:[inspect(CAD/f'Pocketed_{part}.sc','inspect.measure',{})['total']['volume_mm3']*.00270,
                                 inspect(path,'inspect.measure',{})['total']['volume_mm3']*.00270]
                            for part,path in walls.items()}
    return report


def service_leg(roll=0):
    def commands(name):
        return json.loads((CAD/f'{name}.json').read_text())['commands']
    group=commands('roll_fixed')
    group[0]['params']['path']=str(CAD/'M6_RS06_housing.sc')
    fixed=build('M6_RollFixed',group)
    stance=commands('FrontRightLeg')
    stance[0]['params']['path']=str(fixed)
    stance[-1]['params']['value']=roll
    return build(f'M6_FrontRightLeg_{roll:+}',stance)


def withdrawal():
    roll=SERVICE_ROLL
    leg=service_leg(roll)
    reports={}
    for action in ('axial','side'):
        axial=action=='axial'
        path=build(f'M6_Withdrawal_{action}',[
            insert(leg,'TravelLimb',(0 if axial else RELEASE_MM,0,0)),
            insert(CAD/'M6_wall_front_rt.sc','Front wall'),
            insert(CAD/'Pocketed_stop.sc','Front stop'),
        ],CAD/'Pocket.sc')
        result=inspect(path,'inspect.sweep_clearance',{
            'occurrence':'TravelLimb:1','direction':[1,0,0] if axial else [0,-1,0],
            'from':.02 if axial else 0,'to':RELEASE_MM if axial else 100,
            'step':.5 if axial else 2,'clearance':.01,
            'against':['Wall','Stop','TunnelFront','Lid','Belly','Nose','Brow']})
        reports[action]={key:result[key] for key in ('steps','pairs_tested','pairs_culled','pairs')}
    reports['service_roll_deg']=roll
    return reports


def roll_travel():
    axis_at=(250.25,-68,0)
    transform=assembly.LEGS['FR'][2]
    joints=[c('joint.create',name='test_roll',type='revolute',flip=True,
              a={'occurrence':'Trial housing:1','point':axis_at,'z':[1,0,0]},
              b={'occurrence':'Carrier:1','point':axis_at,'z':[1,0,0]})]
    from model import BUILD
    reports={}
    for motor in ('RS02','RS06'):
        features=[insert(CAD/f'M6_{motor}_housing.sc','Trial housing',axis_at,transform),
                  insert(CAD/'JointCarrier.sc','Carrier',axis_at,transform),
                  insert(BUILD/'roll_retainer.sc','Retainer',axis_at,transform),
                  c('occurrence.ground',occurrence='Trial housing:1',grounded=True),*joints]
        tool_pairs=[]
        for end in (-1,1):
            tag=f'M6 socket tool {end:+}'
            features.append(c('solid.cylinder',base=[SEAT,-ROW,end*25],diameter=10.2,height=70,
                              axis='X',body_name=tag))
            tool_pairs += [[tag,name] for name in ('RollHousing','RollRetainer','Carrier','Stop')]
            features.append(c('solid.cylinder',base=[173.8+EAR_T,-ROW,end*25],diameter=12,height=7.8,
                              axis='X',body_name=f'Surface head gauge {end:+}'))
        path=build(f'M6_{motor}_RollTravel',features+[insert(CAD/'Pocketed_stop.sc','Roll stop')])
        tool=inspect(path,'inspect.clearance',{'pairs':tool_pairs,'min_volume':.01,'clearance':1})
        motion=inspect(path,'inspect.sweep_clearance',{'occurrence':'Carrier:1','joint':'test_roll','from':-62,'to':62,
            'step':2,'clearance':.01,'against':['RollHousing','Surface head gauge -1','Surface head gauge +1']})
        reports[motor]={'tools':tool,'roll_against_housing':{key:motion[key] for key in
                          ('steps','pairs_tested','pairs_culled','pairs')}}
    return reports


def sections():
    from shapely.geometry import Point, Polygon
    import sculpt_loads as structure

    chords,walls,*_=structure.twist_inputs()
    results={}
    for side,part,top in (('F','wall_front',61.4),('R','wall_rear',49.25)):
        old=structure.section('Pocketed',part,0,172.5)
        new=structure.section('M6',f'{part}_rt',0,172.5)
        t=p.WALL_THICKNESS[part]
        old_c=structure.wall_compliance(old,top,t,pocketed=True)
        section_limits={k:v for k,v in KEY_CHANGES.items() if hasattr(structure,k)}
        with temporary(structure,section_limits):
            structure.pocket_torsion_ratio.cache_clear()
            new_c=structure.wall_compliance(new,top,t,pocketed=True,
                                            rib=p.column_land(part))
        structure.pocket_torsion_ratio.cache_clear()
        lower,column,upper=walls[side]
        walls[side]=(lower,column*old_c/new_c,upper)
        records={}
        for label,shape,row in [('M5',old,15),('M6',new,ROW)]:
            rings=[Polygon(r) for r in shape.interiors]
            stop=min(rings,key=lambda b:b.centroid.distance(Point(0,0)))
            tops=[]
            for sy,sz in product((-1,1),repeat=2):
                tap=Point(sy*row,sz*25)
                candidates=[r for r in rings if r.centroid.x*sy>2 and r.centroid.y*sz>14]
                pocket=max(candidates,key=lambda r:r.area)
                tops.append({'signs':[sy,sz],
                    'pocket_to_outline_mm':pocket.distance(shape.exterior),
                    'pocket_to_stop_mm':pocket.distance(stop),
                    'tap_centre_to_outline_mm':tap.distance(shape.exterior),
                    'tap_to_throat_mm_at_major_diameter':tap.distance(pocket)-(2.5 if label=='M5' else 3),
                    'outside_halfwidth_at_screw_z_mm':max(x for x,z in shape.exterior.coords if abs(z)<=25.3)})
            records[label]=tops
        results[part]={'column_stiffness_ratio_without_rear_bosses':old_c/new_c,'bands':records}
    k,_=structure.torsion.solve(chords,walls,n_sub=3)
    results['twist_at_33_8_Nm_deg']=180/pi*structure.torsion.T_CASE/k
    return results


if __name__=='__main__':
    action=sys.argv[1] if len(sys.argv)>1 else 'loads'
    if action=='walls':
        for part in ('wall_front','wall_rear'): wall(part)
    elif action=='housings':
        for motor in ('RS06','RS02'): housing(motor)
    else:
        modes={'fit':fit,'loads':physical,'withdrawal':withdrawal,'sections':sections,'roll':roll_travel}
        print(json.dumps(modes[action](),indent=2))
