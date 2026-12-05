"""Place the stocked inductor and rebuild the power copper for the bay plate."""
import csv
import time

from shapely.geometry import Point, box

import d84_board as board_tools
from build_noiso import OUTPUT, add_trace, add_vias, common, gen, mm, pcb, rectangle, vec
from d84_circuit import SRC
from d85_board import move
import route

STAGE = OUTPUT/'bay-work/cad'
SEED = OUTPUT/'superseded/d85-before-bay/pdn2.kicad_pcb'
SEAM = 78.8
EXTENSION = 4.
MOVED = {'C_RAW_3': (78.75, 69., 0), 'C_RAW_4': (18.5, 69.5, 0),
         'R_BUCK_HG': (52.1, 47.7, 90), 'L_BUCK': (63.25, 53.6, 90)}
BIAS = {
    'D_BUCK_VIN': (32.3,48.,0),
    'U_GATE_BIAS': (37.9,65.5,0),
    'D_GATE_BIAS': (37.0,62.2,0),
    'C_GATE_BIAS_IN': (43.,65.4,0),
    'C_GATE_BIAS_OUT': (33.2,65.6,90),
    'R_GATE_BIAS_TOP': (36.7,68.55,0),
    'R_GATE_BIAS_BOTTOM': (37.45,70.55,0),
}
BRAKE = {
    'R_BRAKE_T': (50.,38.5,0),
    'R_BRAKE_B_HI': (92.,43.,90),
    'U_BRAKE_SHED': (89.5,38.5,0),
    'R_BRAKE_RT': (89.8,28.5,0),
    'R_BRAKE_RB': (93.25,36.1,0),
    'R_BRAKE_H': (95.4,38.2,0),
    'R_BRAKE_B': (91.3,41.8,90),
    'C_BRAKE': (94.5,42.2,0),
}
CONTACTS = (
    (31.5,53.,53.6,69.5),
    (40.2,45.,53.6,53.),
    (53.2,40.,83.,62.35),
    (95.7,51.,119.4,63.),
    (104.,11.8,118.,41.6),
)


def shift(point):
    return vec(mm(point.x)+(EXTENSION if mm(point.x)>=SEAM else 0),mm(point.y))


def stretch(board):
    # Translate the USB and disconnect block intact. Stretch only the nets
    # and fills that cross the vertical cut in the south power region.
    near = [(pad.GetNetname(), fp.GetPosition().x,
             common.pad_shape(pad, pcb.F_Cu))
            for fp in board.GetFootprints() for pad in fp.Pads() if pad.IsOnLayer(pcb.F_Cu)
            and abs(mm(pad.GetPosition().x)-SEAM)<4]

    def endpoint(track, p):
        point = Point(mm(p.x),mm(p.y))
        for net,anchor,geom in near:
            if net==track.GetNetname() and geom.covers(point):
                return vec(point.x+(EXTENSION if mm(anchor)>=SEAM else 0),point.y)
        return shift(p)

    for track in board.GetTracks():
        if track.Type()==pcb.PCB_VIA_T:
            track.SetPosition(endpoint(track,track.GetPosition()))
        else:
            started,ended = track.GetStart(),track.GetEnd()
            track.SetStart(endpoint(track,started))
            track.SetEnd(endpoint(track,ended))
    for fp in board.GetFootprints():
        fp.SetPosition(shift(fp.GetPosition()))
    for zone in board.Zones():
        zone.UnFill()
        polygon=zone.Outline()
        for i in range(polygon.OutlineCount()):
            for contour in [polygon.Outline(i),*(polygon.Hole(i,j) for j in range(polygon.HoleCount(i)))]:
                for j in range(contour.PointCount()):
                    contour.SetPoint(j,shift(contour.CPoint(j)))
        zone.CacheBoundingBox()
    for item in list(board.GetDrawings()):
        if item.GetLayer()==pcb.B_Mask and isinstance(item,pcb.PCB_SHAPE) and item.IsFilled():
            board.RemoveNative(item)
        elif isinstance(item,pcb.PCB_SHAPE) and item.GetLayer()==pcb.Edge_Cuts:
            item.SetStart(shift(item.GetStart()))
            item.SetEnd(shift(item.GetEnd()))
        elif mm(item.GetPosition().x)>=SEAM:
            item.Move(vec(EXTENSION,0))


def old_fanout(board):
    # Keep the broad power zones, and discard the small signal fan-out at
    # the old gate resistor. The capacitor holes will be refilled in place.
    for track in list(board.GetTracks()):
        if track.GetNetname() in ('BUCK_HO','BUCK_HG') or (
                track.Type()==pcb.PCB_TRACE_T and track.GetNetname()=='BUCK_LS_SOURCE'):
            board.RemoveNative(track)
    board.RemoveNative(board.FindFootprintByReference('L_BUCK'))


def power_lands(board,contract):
    inductor=board.FindFootprintByReference('L_BUCK')
    lands={pad.GetNetname():common.pad_shape(pad,pcb.F_Cu) for pad in inductor.Pads()}
    for track in list(board.GetTracks()):
        if track.Type()==pcb.PCB_VIA_T and track.GetNetname() in ('BUCK_RAW','BUCK_SW'):
            center=Point(board_tools.xy(track))
            obsolete_grid=track.GetNetname()=='BUCK_RAW' and box(68.4,54.4,75.7,61.8).covers(center)
            if obsolete_grid or any(land.distance(center)<.8 for net,land in lands.items() if net!=track.GetNetname()):
                board.RemoveNative(track)
    rectangle(board,'BUCK_SW','B.Cu',(51.0,54.9,63.9,61.2),56,.21)
    rectangle(board,'GND','B.Cu',(30.2,54.,38.5,60.8),57,.21)
    rectangle(board,'BUCK_LS_SOURCE','B.Cu',(44.0,57.65,48.25,63.5),55,.21)
    rectangle(board,'BUCK_LS_SOURCE','In3.Cu',(44.0,57.65,48.25,68.65),55,.21)
    # These arrays connect the low-side source and shunt pads without
    # making the copper run rely on three entrance barrels. Their drills
    # are filled and capped under L1.
    source_barrels=[(x,y) for x in (44.9,45.65,46.45) for y in (58.4,59.65,60.9)]
    add_vias(board,'BUCK_LS_SOURCE',source_barrels+[(45.9,65.7),(45.9,68.2)],.8,.4)


    for layer in ('F.Cu','B.Cu','In3.Cu'):
        # The switched pad crosses the inductor body in three copper
        # layers. The raw pad lands directly on the east-side reservoir.
        rectangle(board,'BUCK_SW',layer,(60.5,55.1,80.45,61.1),57,.2)
        rectangle(board,'BUCK_RAW',layer,(74.5,45.15,83.5,52.1),56,.2)
        rectangle(board,'BUCK_RAW',layer,(73.3,63.,89.,72.4),55,.24)
    for layer in ('B.Cu','In2.Cu'):
        rectangle(board,'BUCK_RAW',layer,(15.1,68.8,78.5,73.5),55,.24)
    # Preserve clearance to the enable and current-sense tracks crossing
    # under the raw land.
    eng=route.Engine(contract,board)
    try:
        for net,x,y in (('BUCK_RAW',77.6,48.525),('BUCK_SW',77.6,58.675)):
            code=board.FindNet(net).GetNetCode()
            fleet=[(x+dx,y+dy) for dx in (-1.8,-.6,.6,1.8) for dy in (-1.8,-.6,.6,1.8)]
            add_vias(board,net,[p for p in fleet if eng.lib.router_clear_via(eng.ptr,code,.8,.2,.4,*p)],.8,.4)
        fanout=[(x,y) for x in (61.2,62.4,63.6) for y in (56.,57.2,58.4,59.6,60.8)]
        code=board.FindNet('BUCK_SW').GetNetCode()
        add_vias(board,'BUCK_SW',[p for p in fanout if eng.lib.router_clear_via(eng.ptr,code,.8,.2,.4,*p)],.8,.4)
        # Add barrels where the drain copper runs in both outside layers.
        # Leave the thermistor and the high-side gate trace clear.
        drain_vias=[(x,y) for x in (42.6,43.7,44.8,45.9,47.,48.1,49.2,50.3)
                    for y in (50.,51.,52.,53.,54.)]
        code=board.FindNet('VBAT_AUX').GetNetCode()
        added=[]
        for p in drain_vias:
            if eng.lib.router_clear_via(eng.ptr,code,.8,.61,.4,*p):
                add_vias(board,'VBAT_AUX',[p],.8,.4)
                eng.add_track(list(board.GetTracks())[-1])
                added.append(p)
        print('High-side drain vias',added,flush=True)
        code=board.FindNet('GND').GetNetCode()
        p=(37.65,59.15)
        if eng.lib.router_clear_via(eng.ptr,code,.60,.18,.30,*p):
            add_vias(board,'GND',[p],.60,.30)
            add_trace(board,'GND',pcb.F_Cu,.24,p,(37.65,58.5))
    finally:
        eng.close()


def preserve_crossings(board):
    crossing = {
        'CURRENT_THRESHOLD': (pcb.F_Cu,(78.75,28.65),(82.75,28.65),(83.85,29.75)),
        'PROT_5V': (pcb.In3_Cu,(78.05,39.75),(79.75,41.45),(83.75,41.45)),
    }
    for t in list(board.GetTracks()):
        if t.GetNetname() not in crossing or t.Type()!=pcb.PCB_TRACE_T:
            continue
        layer,a,corner,b=crossing[t.GetNetname()]
        points=[(mm(p.x),mm(p.y)) for p in (t.GetStart(),t.GetEnd())]
        if layer==t.GetLayer() and set(points)=={a,b}:
            name=t.GetNetname()
            width=mm(t.GetWidth())
            board.RemoveNative(t)
            add_trace(board,name,layer,width,a,corner,b)


def route_small(board,contract):
    contract.classes['VBAT_AUX']['clearance']=.61
    contract.config['max_expansions']=6_000_000
    for name,refs in (
        ('BUCK_HO',('U_BUCK.18','R_BUCK_HG.1')),
        ('BUCK_HG',('R_BUCK_HG.2','Q_BUCK_HS.4')),
        ('BUCK_LS_SOURCE',('R_BUCK_ILIM.2','R_BUCK_CS.1')),
        ('BUCK_VIN_BIAS',('D_BUCK_VIN.1','C_BUCK_VIN.1')),
        ('BUCK_VCC',('D_GATE_BIAS.1','C_BUCK_VCC.1')),
        ('GATE_BIAS_OUT',('U_GATE_BIAS.1','D_GATE_BIAS.2')),
        ('GATE_BIAS_OUT',('C_GATE_BIAS_OUT.1','U_GATE_BIAS.1')),
        ('GATE_BIAS_OUT',('R_GATE_BIAS_TOP.1','C_GATE_BIAS_OUT.1')),
        ('GATE_BIAS_FB',('R_GATE_BIAS_TOP.2','U_GATE_BIAS.7')),
        ('GATE_BIAS_FB',('R_GATE_BIAS_BOTTOM.1','R_GATE_BIAS_TOP.2')),
        ('+12V_SUP',('U_GATE_BIAS.8','C_GATE_BIAS_IN.1')),
        ('GND',('U_BUCK.12','C_BUCK_VCC.2')),
        ('GND',('C_GATE_BIAS_IN.2','C_BUCK_VCC.2')),
        ('BRAKE_SENSE',('R_BRAKE_B.1','U_BRAKE_SHED.3')),
        ('BRAKE_SENSE',('R_BRAKE_B_HI.1','R_BRAKE_B.1')),
        ('CUT_REF',('R_BRAKE_RT.1','R_CUT_REF.2')),
        ('BRAKE_REF',('R_BRAKE_RT.2','U_BRAKE_SHED.1')),
        ('BRAKE_REF',('R_BRAKE_RB.1','U_BRAKE_SHED.1')),
        ('BRAKE_REF',('R_BRAKE_H.2','U_BRAKE_SHED.1')),
        ('USBC_EN',('U_BRAKE_SHED.4','D_USB_SHED.3')),
        ('USBC_EN',('R_BRAKE_H.1','U_BRAKE_SHED.4')),
        ('PROT_5V',('U_BRAKE_SHED.5','C_BRAKE.1')),
        ('PROT_5V',('C_BRAKE.1','C_USB_CUT.1')),
        ('GND',('C_BRAKE.2','U_BRAKE_SHED.2')),
        ('GND',('C_BRAKE.2','C_USB_CUT.2')),
    ):
        eng=route.Engine(contract,board)
        try:
            pins=[]
            for key in refs:
                ref,number=key.split('.')
                pins.append(next(p for p in board.FindFootprintByReference(ref).Pads() if p.GetNumber()==number))
            rule=dict(contract.classes[name],via=.60,drill=.30)
            if refs[0].split('.')[0] in BRAKE or refs[1].split('.')[0] in BRAKE:
                rule.update(width=.20 if name in ('CUT_REF','USBC_EN') else .18,clearance=.17)
            path,reason=eng.search(board.FindNet(name).GetNetCode(),rule,
                                   *(eng.seeds(p,63) for p in pins),63,deadline=time.monotonic()+30)
            if path is None:
                raise RuntimeError(f'{name} {refs}: {reason}')
            route.lay(board,eng,name,rule,path,[])
        finally:
            eng.close()


def route_bias_feed(board,contract):
    # The low-side source must have uninterrupted heavy front copper into
    # its shunt. Cross beneath it on In4 with the low-current bias feed.
    net='+12V_SUP'
    code=board.FindNet(net).GetNetCode()
    rule=dict(contract.classes[net],via=.60,drill=.30)
    pad=next(p for p in board.FindFootprintByReference('C_GATE_BIAS_IN').Pads() if p.GetNetname()==net)
    eng=route.Engine(contract,board)
    try:
        layer=4
        launches=[(x*.25,y*.25) for x in range(164,176) for y in range(257,270)]
        candidates={(round(x/route.GRID),round(y/route.GRID),layer) for x,y in launches
                    if eng.lib.router_clear_via(eng.ptr,code,.60,.2,.30,x,y)}
        path,reason=eng.search(code,rule,eng.seeds(pad,1),candidates,1|(1<<layer),
                               deadline=time.monotonic()+10)
        if path is None:
            raise RuntimeError(f'Bias input fanout: {reason}')
        route.lay(board,eng,net,rule,path,[])
        x,y,_=next(b for a,b in reversed(list(zip(path,path[1:]))) if a[2]!=b[2])
        dest={(round(x/route.GRID),round(y/route.GRID),layer)
              for v in board.GetTracks() if v.Type()==pcb.PCB_VIA_T and v.GetNetname()==net
              for x,y in [board_tools.xy(v)] if 87<=x<=103 and 55<=y<=65}
        path,reason=eng.search(code,rule,{(x,y,layer)},dest,1<<layer,deadline=time.monotonic()+18)
        if path is None:
            raise RuntimeError(f'Protected bias feed on In4: {reason}')
        route.lay(board,eng,net,rule,path,[])
    finally:
        eng.close()


def route_brake_sense(board,contract):
    # Escape the endpoints to through vias and cross on In4, clear of
    # the USB-C shutdown route on In1.
    net='BRAKE_SENSE'
    rule=dict(contract.classes[net],width=.18,clearance=.17,via=.60,drill=.30)
    code=board.FindNet(net).GetNetCode()
    eng=route.Engine(contract,board)
    try:
        ends=[]
        for refs,rect in [
                (('R_BRAKE_T',),(50.8,37.0,54.6,40.3)),
                (('R_BRAKE_B','R_BRAKE_B_HI','U_BRAKE_SHED'),(86.,38.,96.,46.))]:
            pads=[p for ref in refs for p in board.FindFootprintByReference(ref).Pads()
                  if p.GetNetname()==net]
            seeds=set().union(*(eng.seeds(pad,63) for pad in pads))
            # The inner reference layer gives a direct route across the bay.
            # Constrain each fanout to the nearby half-millimetre grid.
            xmin,ymin,xmax,ymax=rect
            target={(round(x*.5/route.GRID),round(y*.5/route.GRID),1)
                    for x in range(round(2*xmin),round(2*xmax)+1)
                    for y in range(round(2*ymin),round(2*ymax)+1)
                    if eng.lib.router_clear_via(eng.ptr,code,.60,.17,.30,x*.5,y*.5)}
            path,reason=eng.search(code,rule,seeds,target,63,deadline=time.monotonic()+12)
            if path is None:
                raise RuntimeError(f'Battery-sense fanout at {refs}: {reason}')
            route.lay(board,eng,net,rule,path,[])
            x,y,_=next(b for a,b in reversed(list(zip(path,path[1:]))) if a[2]!=b[2])
            ends.append((x*route.GRID,y*route.GRID))
        reference_planes=1<<4
        seeds=[{(round(x/route.GRID),round(y/route.GRID),4)} for x,y in ends]
        path,reason=eng.search(code,rule,*seeds,reference_planes,deadline=time.monotonic()+18)
        if path is None:
            raise RuntimeError(f'Battery divider between {ends}: {reason}')
        route.lay(board,eng,net,rule,path,[])
    finally:
        eng.close()


def output(board):
    board_tools.PLATE_WINDOWS=CONTACTS
    for item in list(board.GetDrawings()):
        if item.GetLayer()==pcb.B_Mask and isinstance(item,pcb.PCB_SHAPE) and item.IsFilled():
            board.RemoveNative(item)
    board_tools.refill(board)
    board_tools.mask_windows(board)
    board_tools.save(board)
    with (STAGE/'positions.csv').open('w',newline='') as handle:
        writer=csv.writer(handle)
        writer.writerow(('ref','x','y','rotation','side'))
        for fp in sorted(board.GetFootprints(),key=lambda f:f.GetReference()):
            writer.writerow((fp.GetReference(),*board_tools.xy(fp),fp.GetOrientationDegrees(),
                             'bottom' if fp.IsFlipped() else 'top'))
    return board_tools.drc()



if __name__=='__main__':
    board_tools.STAGE=STAGE
    contract=common.Contract(SRC)
    board_tools.use_contract(contract)
    contract.config.update(size_mm=[146,76],thermal_vias=True)
    root,metadata=gen.schematic(contract)
    board=pcb.LoadBoard(str(SEED if SEED.is_file() else OUTPUT/'pdn2.kicad_pcb'))
    stretch(board)
    old_fanout(board)
    board_tools.pad_copper(board,contract,root,metadata,new_positions=MOVED | BIAS | BRAKE)
    for ref,at in MOVED.items():
        move(board,ref,at)
    for ref in BRAKE.keys()-{'R_BRAKE_T'}:
        fp=board.FindFootprintByReference(ref)
        fp.Flip(fp.GetPosition(),False)
        fp.BuildCourtyardCaches()
    board_tools.place_new(board,list(BIAS | BRAKE))
    preserve_crossings(board)
    contract.classes['VBAT_AUX']['clearance']=.61
    power_lands(board,contract)
    rectangle(board,'VBAT_AUX','F.Cu',(47.75,37.5,50.3,41.4),45,.61)
    route_small(board,contract)
    route_bias_feed(board,contract)
    route_brake_sense(board,contract)
    add_vias(board,'GND',[(93.1,44.9)],.60,.30)
    rough=STAGE/'unfilled.kicad_pcb'
    pcb.SaveBoard(str(rough),board)
    report=output(pcb.LoadBoard(str(rough)))
    if (report['unconnected_items'] or report['schematic_parity']
            or any(v['severity']=='error' for v in report['violations'])):
        raise RuntimeError('Bay routing does not pass the committed KiCad checks')
