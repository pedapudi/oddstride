#!/usr/bin/env python3
"""Apply the Dec 5 circuit to the existing placed/routed PCB and repair affected nets."""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path
import re
import shutil
import time
from collections import defaultdict,Counter

from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union

from route_cuts import E, OUT, Contract, pcb, R, LAYERS, F, IN1, IN2, IN3, IN4, B, GRID
from route_cuts import position, segment, engine, shield_for, copper_items, connect_line, drc, save, min_vias, trace
from route_logic import pname, via_ok, new_via, add_zone, merge_zones, nm, mm, vec, search, pad_shape
from gen import schematic, pcb_board

WORK = E/'tools/.work/logic-dec05'
RESULT = E/'layout/logic/dec05-checks'
ORIGINAL = E/'layout/logic/ref/before-dec05-project/logic.kicad_pcb'
OUTPUT = OUT/'logic.kicad_pcb'
SBC = 'USB_HOST_VBUS_RAW'
BANK = '+5V_USBC_BANK2'
GROUND = 'LOGIC_GND'
LOGIC_SIGNAL = (1<<F)|(1<<IN2)|(1<<IN3)|(1<<B)


def lookup_net(b,name):
    n=b.FindNet(name)
    if n is None:
        n=pcb.NETINFO_ITEM(b,name)
        b.Add(n)
    return n


def same_pad_order(pads):
    # Repeated physical contacts on one pin have a stable local position and size.
    items=defaultdict(list)
    for p in pads:
        items[p.GetNumber()].append(p)
    return items


def area_pad(p,layer):
    return pad_shape(p,layer) if p.IsOnLayer(layer) and p.FlashLayer(layer) else Point()


def stage(c):
    staged=WORK/'generated'
    staged.mkdir(exist_ok=True)
    real_pcb,real_out,real_manifest=c.pcb,c.out,c.manifest
    c.out=staged
    c.pcb=staged/'logic.kicad_pcb'
    root,meta=schematic(c)
    pcb_board(c,root,meta)
    generated=pcb.LoadBoard(str(c.pcb))
    c.out,c.pcb,c.manifest=real_out,real_pcb,real_manifest
    return staged,generated


def apply_contract(c,b,generated):
    surviving={f.GetReference():f for f in b.GetFootprints()}
    target={f.GetReference():f for f in generated.GetFootprints()}
    coords={r['ref']:r for r in csv.DictReader((c.src/'positions.csv').open())}
    old_coords={r['ref']:r for r in csv.DictReader((E/'layout/logic/ref/before-dec05-circuit/positions.csv').open())}
    affected=set()
    changed_pads=[]
    old_p5=surviving['J_EXP_SUP'].FindPadByNumber('6')
    old_p5_area=pad_shape(old_p5,pcb.F_Cu)
    # Remove the old P5 copper where it would drive the new D3 contact.
    for t in list(b.GetTracks()):
        n=t.GetNetname()
        if n=='+5V_SBC_HDR' or n=='USB_HOST_VBUS_IN' or (
            n=='SUP_REC_P5' and (t.Type()==pcb.PCB_VIA_T and old_p5_area.intersects(Point(position(t)).buffer(.3))
             or t.Type()==pcb.PCB_TRACE_T and t.GetLayer()==pcb.F_Cu
                and old_p5_area.intersects(LineString(segment(t)).buffer(mm(t.GetWidth())/2)))):
            b.RemoveNative(t)
            continue
        if re.fullmatch(r'CAN[1-4]_[HL]_RAW',n):
            t.SetNet(lookup_net(b,n.replace('_RAW','_OUT')))
        elif n not in c.classes:
            b.RemoveNative(t)
    for z in list(b.Zones()):
        if z.GetIsRuleArea():
            continue
        n=z.GetNetname()
        if n not in c.classes:
            b.RemoveNative(z)
    for ref,f in surviving.items():
        if ref not in target:
            b.RemoveNative(f)
    for ref,new in target.items():
        fresh=ref not in surviving
        fp=c.footprint(c.byref[ref]) if fresh else surviving[ref]
        if fresh:
            b.Add(fp)
        fp.SetPath(new.GetPath())
        fp.SetValue(new.GetValue())
        fp.SetAttributes(new.GetAttributes())
        fp.Reference().SetVisible(False)
        fp.Value().SetVisible(False)
        moved=False
        if ref in coords and (fresh or coords[ref]!=old_coords.get(ref)):
            row=coords[ref]
            xy=vec(float(row['x']),float(row['y']))
            rot=float(row['rotation'])
            moved=fp.GetPosition()!=xy or abs(fp.GetOrientationDegrees()-rot)>1e-6
            if moved:
                fp.SetPosition(xy); fp.SetOrientationDegrees(rot)
        oldpads=same_pad_order(fp.Pads())
        newpads=same_pad_order(new.Pads())
        for number, by_num in oldpads.items():
            for here,want in zip(by_num,newpads[number],strict=True):
                changed=here.GetNetname()!=want.GetNetname()
                if changed:
                    here.SetNet(lookup_net(b,want.GetNetname()) if want.GetNetname() else None)
                here.SetPinFunction(want.GetPinFunction())
                here.SetPinType(want.GetPinType())
                if fresh or moved or changed:
                    changed_pads.append(here)
                    affected.add(want.GetNetname())
    return changed_pads,affected


def remove_pad_conflicts(c,b,changed):
    pad_obs=[]
    for p in changed:
        for layer in LAYERS:
            sh=area_pad(p,layer)
            if sh.is_empty:
                continue
            clr=c.classes.get(p.GetNetname(),{}).get('clearance',.16)
            pad_obs.append((p.GetParentFootprint().GetReference(),p.GetNetname(),layer,clr,sh))
    removed=Counter()
    for t in list(b.GetTracks()):
        n=t.GetNetname()
        isvia=t.Type()==pcb.PCB_VIA_T
        if isvia:
            shape=Point(position(t)).buffer(mm(t.GetWidth(pcb.F_Cu))/2)
        else:
            shape=LineString(segment(t)).buffer(mm(t.GetWidth())/2)
        for ref,net,layer,clr,sh in pad_obs:
            if (net!=n and (isvia or layer==t.GetLayer()) and
                shape.distance(sh)<max(clr,c.classes[n]['clearance'])+.004):
                if n in ('HUB1_UP_DM','HUB1_UP_DP','HUB_CASCADE2_DM','HUB_CASCADE2_DP',
                         'USB_EXP1_DM','USB_EXP1_DP','USB_EXP2_DM','USB_EXP2_DP'):
                    raise ValueError(f'{ref} overlaps preserved fast USB copper {n}')
                b.RemoveNative(t)
                removed[n]+=1
                break
    return removed


def label(b,text,at,layer=pcb.F_SilkS,rotation=0,height=1.2,parent=None):
    t=pcb.PCB_TEXT(parent or b)
    t.SetText(text)
    t.SetPosition(vec(*at))
    t.SetLayer(layer)
    t.SetTextAngleDegrees(rotation)
    t.SetTextSize(vec(height,height))
    t.SetTextThickness(nm(.16))
    t.SetMirrored(layer==pcb.B_SilkS)
    if parent:
        parent.Add(t)
    else:
        b.Add(t)


def legend(c,b):
    old_map={'HOST','SBC 5V','SBC5V','SBC PWR','SUP'}
    old_service=(E/'layout/logic/ref/before-dec05-circuit/placement_notes.md').read_text().split('```json\n',1)[1].split('```',1)[0]
    changed=('J_EXP_SUP','J_SBC_GPIO_5V','J_USBC_UPSTREAM_DATA')
    old_labels=json.loads(old_service)['service']['labels']
    old_map.update(old_labels[r]['text'] for r in changed)
    for art in list(b.GetDrawings()):
        if isinstance(art,pcb.PCB_TEXT) and art.GetText() in old_map:
            b.RemoveNative(art)
    for ref in changed:
        info=c.config['service']['labels'][ref]
        label(b,info['text'],(info['x'],info['y']),rotation=info['rot'],height=info['h_mm'])
    sup=b.FindFootprintByReference('J_EXP_SUP')
    for art in list(sup.GraphicalItems()):
        if isinstance(art,pcb.PCB_TEXT) and art.GetLayer()==pcb.B_SilkS and art.GetText().startswith(('5 ','7 ')):
            old=art.GetText()
            art.SetText('5 D2   6 D3' if old.startswith('5 ') else '7 D6   8 GND')
    for ref,name in (('TP_SUP_D7','D7'),('TP_SUP_REC_P5','P5')):
        q=b.FindFootprintByReference(ref)
        label(b,name,position(q),layer=pcb.B_SilkS,height=1.0)


def finish_generation(c,b,staged):
    for file in staged.iterdir():
        if file.suffix=='.kicad_sch' or file.name in ('schematic.net','schematic-check.json','nc-map.json','fp-lib-table'):
            shutil.copy2(file,OUT/file.name)
    shutil.copy2(c.src/'positions.csv',OUT/'positions.csv')
    d=json.loads((OUT/'manifest.json').read_text())
    d.update(inputs=c.input_hashes(),parts=len(c.parts),nets=len(c.nets),pins=len(c.pins))
    (OUT/'manifest.json').write_text(json.dumps(d,indent=2,sort_keys=True)+'\n')
    save(b)


def prepare():
    c=Contract(E/'logic')
    b=pcb.LoadBoard(str(ORIGINAL))
    staged,generated=stage(c)
    pads,names=apply_contract(c,b,generated)
    clipped=remove_pad_conflicts(c,b,pads)
    legend(c,b)
    finish_generation(c,b,staged)
    result=drc(RESULT/'placed-drc.json')
    print('Remapped board',len(c.parts),'footprints and',len(c.nets),'nets;',len(result['unconnected_items']),'opens.')
    print('Old traces or vias touching new pads:',dict(clipped))
    print('Affected nets:',sorted(n for n in names if n in c.classes))
    (RESULT/'affected.json').write_text(json.dumps(dict(clipped=clipped,affected=sorted(names)),indent=2)+'\n')




def pinmap(b):
    result={}
    for f in b.GetFootprints():
        for p in f.Pads():
            key=pname(p)
            if key not in result or p.GetSize().x*p.GetSize().y > result[key].GetSize().x*result[key].GetSize().y:
                result[key]=p
    return result


def fanout_field(c,b,eng,added,pin,box_mm,amps,throat,plane_layer=None):
    name=pin.GetNetname()
    nc=c.classes[name]
    code=pin.GetNetCode()
    area=box(*box_mm)
    center=position(pin)
    need=min_vias(amps)
    x0,y0,x1,y1=area.bounds
    pitch=.8
    grid=[(round(x0+.42+i*pitch,3),round(y0+.42+j*pitch,3))
          for i in range(max(0,1+int((x1-x0-.84)/pitch)))
          for j in range(max(0,1+int((y1-y0-.84)/pitch)))]
    vias=[]
    for xy in sorted(grid,key=lambda q:math.dist(q,center)):
        if len(vias)==need:
            break
        if via_ok(eng,code,nc,*xy):
            new_via(b,eng,name,nc,*xy,added)
            vias.append(xy)
    if vias:
        neck=LineString([center,*throat]).buffer(.17,join_style=2)
        land=unary_union([area,neck])
        if land.geom_type=='Polygon':
            add_zone(b,c,name,F,land,76,minw=.16)
        if plane_layer is not None:
            add_zone(b,c,name,plane_layer,area,56,minw=.18)
    return dict(pin=pname(pin),net=name,amps=amps,required=need,vias=vias)


def track_to_field(c,b,eng,added,pad,field,prio=76):
    name=pad.GetNetname()
    if not field['vias']:
        return 'no collector vias'
    nc=c.classes[name]
    mask=1<<F
    candidates=set()
    area=pad_shape(pad,pcb.F_Cu)
    for x,y in field['vias']:
        candidates.add((round(x/GRID),round(y/GRID),F))
    path,why=search(eng,pad.GetNetCode(),{**nc,'width':.21},eng.seeds(pad,mask),candidates,mask,
                    deadline=time.monotonic()+3,paddings=(2.0,))
    if path is None:
        return why
    points=[(x*GRID,y*GRID) for x,y,_ in path]
    if len(points)>1:
        land=LineString(points).buffer(.105,join_style=2)
        add_zone(b,c,name,F,land,prio,minw=.16)
        eng.poly(land,pad.GetNetCode(),F,nc['clearance'])
    return None


def local_vbus(c,b,eng,added,pins):
    # Source/output bars occupy the space north of the relocated eFuse. Separate
    # via arrays move the source and both duplicated VBUS pairs to the bottom.
    specs=[
        ('U_EFUSE_SBC_HDR.5',(14.15,29.28,18.85,32.63),4.56,[(14.45,29.95),(15.15,29.65)]),
        ('U_EFUSE_SBC_HDR.6',(9.10,28.0,13.95,30.1),4.56,[(13.95,29.98),(13.48,29.55)]),
        ('J_USBC_UPSTREAM_DATA.A4',(9.42,32.4,12.08,34.63),2.28,[(9.2,33.55),(10.0,33.55)]),
        ('J_USBC_UPSTREAM_DATA.A9',(9.44,37.45,12.28,39.55),2.28,[(9.22,38.45),(10.0,38.45)]),
    ]
    fields={}
    for ref,area,amps,neck in specs:
        fields[ref]=fanout_field(c,b,eng,added,pins[ref],area,amps,neck,B)
    power=fields['U_EFUSE_SBC_HDR.5']
    logic=fields['U_EFUSE_SBC_HDR.6']
    # The regulator plane is present to x=16 on In3. Favor an inlet collector
    # bottom-to-In3 bridge whose vias are actually in that overlap.
    rail=bank2_stitch(c,b,eng,added,power)
    # Connect the disjoint bottom collector polygons with a 1.2 mm outer-layer VBUS trunk.
    bvis=set((round(x/GRID),round(y/GRID),B) for x,y in logic['vias'])
    bare=[]
    for key in ('J_USBC_UPSTREAM_DATA.A4','J_USBC_UPSTREAM_DATA.A9'):
        cur=fields[key]
        vis=set((round(x/GRID),round(y/GRID),B) for x,y in cur['vias'])
        path,why=search(eng,b.FindNet(SBC).GetNetCode(),{**c.classes[SBC],'width':1.2},vis,bvis,1<<B,
                        deadline=time.monotonic()+6,paddings=(3,9))
        if path:
            R.lay(b,eng,SBC,{**c.classes[SBC],'width':1.2},path,added)
            bvis.update(path); bvis.update(vis)
        else:
            bare.append({key:why})
    for key in ('C_SBCHDR_OUT.1','U_USB_ESD.5','R_UP_VBUS_BLEED.1','Q_USB_VBUS_SENSE.1'):
        p=pins[key]
        nearby=[f for f in fields.values() if f['net']==SBC and f['vias']]
        if not nearby:
            continue
        target=min(nearby,key=lambda f:min(math.dist(position(p),q) for q in f['vias']))
        if why:=track_to_field(c,b,eng,added,p,target,76):
            # This branch is meter-scale current. A single via is adequate for
            # a detector or reference; the decoupling capacitor remains local.
            why=attach_low_current(c,b,eng,added,p,target)
            if why:
                bare.append({key:why})
    if why:=track_to_field(c,b,eng,added,pins['C_SBCHDR_IN.1'],power):
        bare.append({'C_SBCHDR_IN.1':why})
    return fields,rail,bare


def bank2_stitch(c,b,eng,added,field):
    plan=box(11.95,29.35,15.93,33.19)
    pin=b.FindFootprintByReference('U_EFUSE_SBC_HDR').FindPadByNumber('5')
    # The overlap is only to the west of x=16 due to the 12 V In3 band.
    result=fanout_field(c,b,eng,added,pin,plan.bounds,4.56,[(14.45,29.95),(15.1,29.75)],B)
    return result


def attach_low_current(c,b,eng,added,pad,target):
    name=pad.GetNetname()
    nc=c.classes[name]
    mask=(1<<F)|(1<<B)
    sites={(round(x/GRID),round(y/GRID),B) for x,y in target['vias']}
    path,why=search(eng,pad.GetNetCode(),{**nc,'width':.21},eng.seeds(pad,mask),sites,mask,
                    deadline=time.monotonic()+4,paddings=(2.5,7))
    if path is None:
        return why
    # Copper fills provide the narrow pad transitions for this small branch. The
    # load-current trunk is unchanged and retains its 1.2 mm routing.
    start=path[0]
    groups=[[start]]
    for cell in path[1:]:
        if cell[2]!=groups[-1][-1][2]:
            x,y=cell[:2]
            new_via(b,eng,name,nc,x*GRID,y*GRID,added)
            groups.append([])
        groups[-1].append(cell)
    for g in groups:
        if len(g)<2:
            continue
        layer=g[0][2]
        line=LineString([(x*GRID,y*GRID) for x,y,_ in g])
        area=line.buffer(.105,join_style=2)
        add_zone(b,c,name,layer,area,76,minw=.16)
        eng.poly(area,pad.GetNetCode(),layer,nc['clearance'])
    return None


def targeted_signals(c,b,dr,eng,added):
    allowed={f'CAN{i}_{side}_OUT' for i in range(1,5) for side in 'HL'}|{
        'SUP_D2_GPIO','SUP_D3_GPIO','SUP_D6_GPIO','SUP_D7_GPIO','SUP_REC_P5','SUP_I2C_SCL',
        'USB_UP_CC1','USB_UP_CC2','USB_UP_ATTACH_N','USBUP_REF','USBUP_REF_RTN',
        'SBCHDR_EN','SBCHDR_ILM','SBCHDR_DVDT','USB_NO_VBUS','USB_HUB_TREE_RST_N',
    }
    items=copper_items(b)
    chosen=[]
    for data in dr.get('unconnected_items',[]):
        item=items.get(data['items'][0]['uuid'])
        if item and item.GetNetname() in allowed:
            chosen.append(data)
    # The routing helper sees only the edited signal nets, never the full board.
    failures=R.route_open(c,b,eng,dict(unconnected_items=chosen),time.monotonic()+90,added)
    return len(chosen),failures


def small_supply_closure(c,b,eng,added,pins):
    refs=('U_USBC_UP_CC','R_SBCUSB_EN_B','Q_SBCUSB_EN','R_UP_ATTACH_PU','R_USB_RESET_BIAS',
          'C_USBUP_IN','C_USBUP_IN_HF','C_SBCHDR_OUT','C_SBCHDR_IN','C_SBCHDR_DVDT',
          'U_EFUSE_SBC_HDR','Q_USB_RESET','Q_USB_VBUS_SENSE','R_UP_VBUS_BLEED')
    fail=[]
    for ref in refs:
        fp=b.FindFootprintByReference(ref)
        for p in fp.Pads():
            n=p.GetNetname()
            if n not in (GROUND,BANK,'+3V3_CLEAN') or not p.IsOnLayer(pcb.F_Cu) or p.GetDrillSize().x:
                continue
            if ref in ('U_EFUSE_SBC_HDR','C_SBCHDR_IN') and n==BANK:
                continue
            code=p.GetNetCode()
            # A local path to the filled plane is sufficient for these bias and
            # decoupling contacts. Try only the geometric route to that plane.
            if n==GROUND:
                area=box(0,0,88,102)
            elif n==BANK:
                area=box(0,28,16,102)
            else:
                area=box(0,0,88,102)
            x,y=position(p)
            near=area.intersection(Point(x,y).buffer(2.0))
            if n=='+3V3_CLEAN':
                # Existing clean rail track nearby is preferable to adding a
                # separate plane branch; the original neck remains on the board.
                continue
            pts=[(round((x+dx)/GRID)*GRID,round((y+dy)/GRID)*GRID)
                 for dx,dy in ((1,0),(-1,0),(0,1),(0,-1),(1.25,.75),(-1.25,.75))]
            nc=c.classes[n]
            made=False
            for at in pts:
                if not near.covers(Point(*at)) or not via_ok(eng,code,nc,*at) or not eng.clear(code,F,.19,nc['clearance'],(x,y),at):
                    continue
                land=LineString([(x,y),at]).buffer(.10)
                add_zone(b,c,n,F,land,75,minw=.16)
                eng.poly(land,code,F,nc['clearance'])
                new_via(b,eng,n,nc,*at,added)
                made=True
                break
            if not made:
                fail.append(pname(p))
    return fail


def local_route():
    c=Contract(E/'logic')
    b=c.board()
    added=[]
    eng=engine(c,b,shield_for(b))
    pins=pinmap(b)
    fields,rail,power=local_vbus(c,b,eng,added,pins)
    print('Supply field via counts:',[(k,len(f['vias']),f['required']) for k,f in fields.items()],
          'In3 inlet',len(rail['vias']),rail['required'],flush=True)
    stubs=small_supply_closure(c,b,eng,added,pins)
    save(b)
    before=drc(RESULT/'supply-drc.json')
    considered,failed=targeted_signals(c,b,before,eng,added)
    eng.close()
    save(b)
    out=dict(fields=fields,bank2_in3=rail,local_power_unfinished=power,small_supply_unfinished=stubs,
             target_signal_groups=considered,signal_unfinished=failed,added_copper=len(added))
    (RESULT/'local-route.json').write_text(json.dumps(out,indent=2)+'\n')
    print('Local signal groups:',considered,'without path',len(failed),'new copper objects',len(added),flush=True)


def point_cells(points, layer):
    return {(round(x/GRID),round(y/GRID),layer) for x,y in points}


def signal_link(b, eng, added, a, d, width, mask=LOGIC_SIGNAL):
    name=a.GetNetname()
    if name!=d.GetNetname():
        raise ValueError(f'{pname(a)} and {pname(d)} are on different nets')
    nc={**eng.c.classes[name],'width':width}
    path,why=search(eng,a.GetNetCode(),nc,eng.seeds(a,mask),eng.seeds(d,mask),mask,
                    deadline=time.monotonic()+18,paddings=(3.5,7))
    if path:
        R.lay(b,eng,name,nc,path,added)
    return why


def type_c_escapes(c,b,eng,added,pins):
    failures={}
    # Take the two CC pads toward the connector mouth, away from the protected
    # pair. From these separate launch points cross under the receptacle on In2.
    for suffix,ref,xy,end in (
        ('1','A5',(7.24,34.75),'11'),('2','B5',(7.24,37.75),'13')
    ):
        a=pins[f'J_USBC_UPSTREAM_DATA.{ref}']
        d=pins[f'U_USBC_UP_CC.{end}']
        n=a.GetNetname(); code=a.GetNetCode()
        nc=c.classes[n]
        if not via_ok(eng,code,nc,*xy) or not connect_line(
                c,b,eng,added,n,F,[position(a),xy],width=.16):
            failures[n]='connector mouth via does not clear existing copper'
            continue
        new_via(b,eng,n,nc,*xy,added)
        mask=(1<<F)|(1<<IN2)
        path,why=search(eng,code,{**nc,'width':.16},point_cells([xy],IN2),
                        eng.seeds(d,mask),mask,deadline=time.monotonic()+12,paddings=(3.5,7))
        if path:
            R.lay(b,eng,n,{**nc,'width':.16},path,added)
        else:
            failures[n]=why
    return failures


def local_bias_feed(c,b,eng,added,pins):
    fails={}
    # Adjacent TPS25810 configuration inputs share one top copper land. Keep the
    # land on the outside of the leads. It carries bias current, not port VBUS.
    n=BANK
    add_zone(b,c,n,F,box(15.72,48.26,16.72,50.43),76,minw=.16)
    eng.poly(box(15.72,48.26,16.72,50.43),pins['U_USBC_UP_CC.2'].GetNetCode(),F,c.classes[n]['clearance'])
    rail={n:unary_union([R.shape(z.GetFilledPolysList(LAYERS[li]))
                        for li in layers for z in b.Zones()
                        if not z.GetIsRuleArea() and z.GetNetname()==n and z.IsOnLayer(LAYERS[li])])
          for n,layers in ((GROUND,(IN1,)),(BANK,(IN3,)))}
    targets=['U_USBC_UP_CC.'+str(i) for i in (2,7,8,12)]+[
        'C_USBUP_IN.1','C_USBUP_IN.2','C_USBUP_IN_HF.1','C_USBUP_IN_HF.2',
        'U_EFUSE_SBC_HDR.2','U_EFUSE_SBC_HDR.8','Q_USB_VBUS_SENSE.2',
        'R_SBCHDR_EN_PU.1']
    for ref in targets:
        p=pins[ref]; n=p.GetNetname(); code=p.GetNetCode()
        x,y=position(p)
        nc=c.classes[n]
        # Each small load takes a short via escape straight into the actual plane.
        # Use the filled outline to avoid landing on an isolated plane neck.
        area=rail[n].buffer(-.30).intersection(Point(x,y).buffer(2.8))
        if area.is_empty:
            fails[ref]='no filled plane within the branch escape region'
            continue
        x0,y0,x1,y1=area.bounds
        step=.2
        cells=[(round(i*step,4),round(j*step,4))
               for i in range(math.ceil(x0/step),math.floor(x1/step)+1)
               for j in range(math.ceil(y0/step),math.floor(y1/step)+1)]
        cells.sort(key=lambda pt:math.dist((x,y),pt))
        for xy in cells:
            if not area.covers(Point(*xy)) or not via_ok(eng,code,nc,*xy):
                continue
            width=nc['width'] if n==GROUND else .18
            if not eng.clear(code,F,width,nc['clearance']+.003,(x,y),xy):
                continue
            if n==GROUND:
                if not connect_line(c,b,eng,added,n,F,[(x,y),xy],width=width):
                    continue
            else:
                land=LineString([(x,y),xy]).buffer(.10)
                add_zone(b,c,n,F,land,76,minw=.16)
                eng.poly(land,code,F,nc['clearance'])
            new_via(b,eng,n,nc,*xy,added)
            break
        else:
            fails[ref]='adjacent pads or existing escapes block a straight plane drop'
    return fails


def closure():
    c=Contract(E/'logic')
    b=c.board()
    # The three eFuse control nets used to end beside the old GPIO supply.
    # This copper no longer serves a pad and would leave unterminated stubs.
    for t in list(b.GetTracks()):
        if t.GetNetname() in ('SBCHDR_EN','SBCHDR_DVDT','SBCHDR_ILM') and position(t)[1]>55:
            b.RemoveNative(t)
    eng=engine(c,b,shield_for(b))
    pins=pinmap(b)
    added=[]
    failures=type_c_escapes(c,b,eng,added,pins)
    for a,d,w,mask in (
        ('C_SBCHDR_DVDT.1','U_EFUSE_SBC_HDR.7',.16,LOGIC_SIGNAL),
        ('Q_SBCUSB_EN.3','U_EFUSE_SBC_HDR.1',.16,LOGIC_SIGNAL),
        ('R_SBCHDR_EN_PU.2','U_EFUSE_SBC_HDR.1',.16,LOGIC_SIGNAL),
        ('R_SBCUSB_EN_B.1','U_EFUSE_SBC_HDR.1',.16,LOGIC_SIGNAL),
        ('U_RECOVERY.10','R_REC_P5_PD.1',.16,(1<<F)|(1<<IN2)),
        ('U_XIAO_SUP_5.4','J_EXP_SUP.6',.16,(1<<F)|(1<<IN2)|(1<<IN3)),
        ('U_XIAO_SUP_5.7','J_EXP_SUP.7',.16,(1<<F)|(1<<IN2)),
        ('U_XIAO_SUP_5.8','TP_SUP_D7.1',.16,(1<<F)|(1<<IN3)),
        ('J_EXP_SUP.5','U_XIAO_SUP_5.3',.16,(1<<F)|(1<<IN2)|(1<<IN3)),
    ):
        if why:=signal_link(b,eng,added,pins[a],pins[d],w,mask):
            failures[f'{a} to {d}']=why
    failures.update(local_bias_feed(c,b,eng,added,pins))
    eng.close()
    merge_zones(b,c)
    save(b)
    (RESULT/'closure.json').write_text(json.dumps(dict(failures=failures,added_copper=len(added)),indent=2)+'\n')
    print(len(added),'local copper objects and',len(failures),'unfinished scripted links or plane drops.')


def finish():
    c=Contract(E/'logic')
    b=c.board()
    eng=engine(c,b,shield_for(b))
    added=[]
    pins=pinmap(b)
    fixes=[]
    # Keep all return stubs at the committed LOGIC_GND track width.
    positions={position(pins[r]) for r in ('C_USBUP_IN.2','C_USBUP_IN_HF.2','Q_USB_VBUS_SENSE.2')}
    for t in list(b.GetTracks()):
        if (t.GetNetname()!=GROUND or t.Type()!=pcb.PCB_TRACE_T or
                t.GetLayer()!=pcb.F_Cu or position(t) not in positions or mm(t.GetWidth())>=.30):
            continue
        a,d=segment(t)
        if eng.clear(t.GetNetCode(),F,.30,.168,a,d):
            t.SetWidth(nm(.30))
            eng.add_track(t)
            fixes.append(a)
        else:
            b.RemoveNative(t)
    # Connect the consecutive straps across the upper edge of the package.
    # The controller draws 12 mA on these pins and the external eFuse carries VBUS.
    land=LineString([(14.65,47.675),(15.15,47.675),(15.825,48.35)]).buffer(.105,join_style=2)
    if all(eng.clear(pins['U_USBC_UP_CC.7'].GetNetCode(),F,.21,.165,a,d)
           for a,d in zip([(14.65,47.675),(15.15,47.675)],[(15.15,47.675),(15.825,48.35)])):
        add_zone(b,c,BANK,F,land,76,minw=.16)
    # Ground has a direct path under the body to the exposed return land.
    a=(12.975,48.85); d=(13.82,48.85)
    if eng.clear(pins['U_USBC_UP_CC.12'].GetNetCode(),F,.30,.165,a,d):
        trace(b,eng,GROUND,.30,F,a,d,added)
    eng.close()
    merge_zones(b,c)
    save(b)
    (RESULT/'finished.json').write_text(json.dumps(dict(widened_return_tracks=fixes),indent=2)+'\n')


if __name__=='__main__':
    import argparse
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('stage',choices=('prepare','local','closure','finish'))
    {'prepare':prepare,'local':local_route,'closure':closure,'finish':finish}[a.parse_args().stage]()
