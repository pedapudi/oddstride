"""Route the startup capacitors, battery UVLO and bidirectional disconnect."""
import csv
import time

import d84_board as board_tools
from build_noiso import OUTPUT, add_trace, add_vias, common, gen, mm, pcb, rectangle, vec
from d84_circuit import SRC
import route

ARCHIVE = OUTPUT / 'superseded/d84-before-d85'
STAGE = OUTPUT / 'sequence-work/cad'
board_tools.STAGE = STAGE
board_tools.PLATE_WINDOWS = tuple((x,y,115.4,bottom) if right==111.2 and x==91.7 else (x,y,right,bottom)
                                  for x,y,right,bottom in board_tools.PLATE_WINDOWS)
PLACEMENTS = {
    'C_FAN_EN': (39.0, 18.6, 0),
    'C_FAN_DVDT_1': (44.9, 12.0, 90),
    'C_FAN_DVDT_2': (65.8, 12.4, 90),
    'Q_OVP_FWD': (95.75, 55.5, 180),
    'Q_OVP': (103.3, 55.5, 0),
    'R_OVP_CS': (110.9, 54.8, 0),
    'TP_12V_LOGIC': (123.95, 50., 0),
    'R_VBAT_UV_T': (47.2, 42.9, 90),
    'R_VBAT_UV_B': (72.8, 38.7, 0),
    'R_VBAT_UV_H': (73.4, 40.3, 0),
    'R_OVP_OV_B': (96.4, 44.8, 0),
    'Q_USB_SEQUENCE_OFF': (120.9, 40.9, 180),
    'R_USB_SEQUENCE_PD': (124.3, 41.6, 0),
}
PASSIVES = ['C_FAN_EN', 'C_FAN_DVDT_1', 'C_FAN_DVDT_2',
            'R_VBAT_UV_B', 'R_VBAT_UV_H', 'R_OVP_OV_B',
            'Q_USB_SEQUENCE_OFF', 'R_USB_SEQUENCE_PD']


def move(board, ref, position):
    footprint = board.FindFootprintByReference(ref)
    x, y, orientation = position
    footprint.SetPosition(vec(x, y))
    footprint.SetOrientationDegrees(orientation)


def set_nets(board, contract, root, metadata):
    for name in contract.nets:
        if not board.FindNet(name):
            board.Add(pcb.NETINFO_ITEM(board, name))
    for ref, part in contract.byref.items():
        fp = board.FindFootprintByReference(ref)
        if fp is None:
            fp = contract.footprint(part)
            board.Add(fp)
        if ref == 'R_VBAT_UV_T':
            fp.Flip(fp.GetPosition(), False)
        if ref in PLACEMENTS:
            move(board, ref, PLACEMENTS[ref])
        fp.SetValue(part['value'])
        fp.SetPath(pcb.KIID_PATH('/'+root+'/'+metadata[ref]['sheet']+'/'+metadata[ref]['uuid']))
        fp.Reference().SetVisible(False)
        fp.Value().SetVisible(False)
        for pad in fp.Pads():
            pin = contract.pins[ref, pad.GetNumber()]
            pad.SetPinFunction(pin['pin_name'])
            if not common.electrical_pad(pad):
                continue
            if pin['net']:
                pad.SetNet(board.FindNet(pin['net']))
                pad.SetPinType('passive')
            elif not pad.GetNetname() or pad.GetNetname() in contract.nets:
                name = contract.nc_names[ref, pad.GetNumber()]
                if not board.FindNet(name):
                    board.Add(pcb.NETINFO_ITEM(board, name))
                pad.SetNet(board.FindNet(name))
                pad.SetPinType('no_connect')


def disconnect_copper(board):
    # The two 100 V MOSFETs face each other. Their opposing body diodes
    # isolate the protected rail even with power absent at the controller.
    for track in list(board.GetTracks()):
        name = track.GetNetname()
        x, y = board_tools.xy(track)
        via = track.Type() == pcb.PCB_VIA_T
        if name in ('OVP_GATE', 'OVP_OV'):
            board.RemoveNative(track)
        elif via and name == 'GND' and abs(x-93.1) < .005 and abs(y-55.375) < .005:
            board.RemoveNative(track)
        elif via and name in ('BUCK_RAW', 'OVP_SENSE') and 90.6 <= x <= 106.0 and 52.65 <= y <= 58.1:
            board.RemoveNative(track)
        elif via and name == '+12V_LOGIC' and 112.6 <= x <= 113.5 and 54.7 <= y <= 55.1:
            board.RemoveNative(track)
        elif name in ('+12V_SUP','OVP_SENSE') and track.GetLayer() == pcb.F_Cu:
            end_x, end_y = mm(track.GetEnd().x), mm(track.GetEnd().y)
            if (abs(y-53.2)<.003 and abs(x-108.6)<.003 and abs(end_x-109.9)<.003 or
                    107.20 <= x <= 108.65 and 51.83 <= y <= 56.85
                    and 107.20 <= end_x <= 108.65 and 51.83 <= end_y <= 56.85):
                board.RemoveNative(track)

    for layer in ('F.Cu', 'B.Cu', 'In3.Cu'):
        rectangle(board, 'OVP_SENSE', layer, (101.15, 52.6, 108.95, 58.1), 50, .2)
    for layer in ('F.Cu', 'B.Cu'):
        rectangle(board, 'OVP_COMMON', layer, (97.9, 53.8, 101.05, 57.2), 51, .2)
    # Both drain pads use through barrels into their corresponding heat lands.
    for net, columns in [('BUCK_RAW', (93.4, 94.5, 95.6, 96.7)),
                         ('OVP_SENSE', (102.4, 103.5, 104.6, 105.7))]:
        add_vias(board, net, [(x, y) for x in columns for y in (53.95,55.05,56.15,57.25)
                             if (x, y) != (105.7,53.95)], .8, .4)
    add_vias(board, 'OVP_COMMON', [(x, y) for x in (98.35, 99.5)
                                 for y in (54.85, 55.95)], .8, .4)


def start(contract):
    root, metadata = gen.schematic(contract)
    board = pcb.LoadBoard(str(ARCHIVE / 'pdn2.kicad_pcb'))
    set_nets(board, contract, root, metadata)
    disconnect_copper(board)
    board_tools.place_new(board, PASSIVES)
    restore_supply(board)
    kelvin(board, contract)
    update_mask(board)
    board_tools.save(board)
    board_tools.drc()


def update_mask(board):
    for item in list(board.GetDrawings()):
        if isinstance(item,pcb.PCB_SHAPE) and item.GetLayer()==pcb.B_Mask and item.IsFilled():
            board.RemoveNative(item)
    board_tools.refill(board)
    board_tools.mask_windows(board)


def restore_supply(board):
    # Join the south reservoir land to the shielded post-shunt copper.
    for layer in ('In3.Cu', 'B.Cu'):
        rectangle(board, '+12V_SUP', layer, (106.1, 57.55, 113.75, 59.55), 54, .21)

    # Remove the narrow sense spurs from their former landing points.
    supply_old = {((101.8,49.25),(107.55,55.0)), ((107.55,55.0),(108.6,55.0))}
    sense_old = {((105.0,50.4),(105.5,50.9)), ((107.75,50.4),(105.0,50.4)),
                 ((105.5,50.9),(105.5,53.5))}
    for track in list(board.GetTracks()):
        points = tuple(tuple(round(mm(v),3) for v in (pt.x,pt.y)) for pt in (track.GetStart(),track.GetEnd()))
        if (track.GetNetname()=='+12V_SUP' and points in supply_old
                or track.GetNetname()=='OVP_SENSE' and points in sense_old):
            board.RemoveNative(track)


def kelvin(board, contract):
    # Escape the INA negative pin on the existing front spur, then cross
    # under the power path to the inner edge of the shunt's output pad.
    add_vias(board,'+12V_SUP',[(106.7,52.45),(113.5,54.95)],.60,.30)
    add_trace(board,'+12V_SUP',pcb.F_Cu,.24,(107.25,51.85),(107.25,51.9),(106.7,52.45))
    add_trace(board,'+12V_SUP',pcb.In4_Cu,.24,(106.7,52.45),(111.,52.45),(113.5,54.95))
    contract.classes['VBAT_AUX']['clearance'] = .61
    contract.config['max_expansions'] = 6_000_000
    eng = route.Engine(contract,board)
    try:
        for name, sense_pin, shunt_pin in [('OVP_SENSE','4','1')]:
            nc = dict(contract.classes[name],width=.24,drill=.30,via=.60)
            sense = next(p for p in board.FindFootprintByReference('U_OUT_SENSE').Pads()
                         if p.GetNumber()==sense_pin)
            shunt = next(p for p in board.FindFootprintByReference('R_OVP_CS').Pads()
                         if p.GetNumber()==shunt_pin)
            mask = 63
            path, reason = eng.search(board.FindNet(name).GetNetCode(),nc,
                                      eng.seeds(sense,mask),eng.seeds(shunt,mask),mask,
                                      deadline=time.monotonic()+20)
            if path is None:
                raise RuntimeError(f'Kelvin connection {name}: {reason}')
            route.lay(board,eng,name,nc,path,[])
    finally:
        eng.close()


def usb_shutdown_trace(board, contract):
    net = 'USB_SEQUENCE_OFF'
    code = board.FindNet(net).GetNetCode()
    nc = contract.classes[net]
    # Fan out from the expander and gate pull-down into the internal ground
    # layer, which leaves the switch and PD power planes intact.
    left, right = (46.95,29.2), (125.8,46.85)
    fanouts = [((48.5875,29.175),(47.0,29.175),left),
               ((125.7842,45.77),(125.7842,46.8342),right)]
    eng = route.Engine(contract,board)
    try:
        for start,middle,via in fanouts:
            assert eng.lib.router_clear_via(eng.ptr,code,.6,.2,.3,*via)
            for a,b in ((start,middle),(middle,via)):
                assert eng.clear(code,0,.2,.2,a,b)
                route.trace(board,eng,net,nc,0,a,b,[])
            add_vias(board,net,[via],.60,.30)
            eng.add_track(list(board.GetTracks())[-1])
        waypoints = [left,(63.75,35.1),(83.5,45.85),(106.0,45.1),right]
        in1 = 1
        for a,b in zip(waypoints,waypoints[1:]):
            source,target = ({(round(x/route.GRID),round(y/route.GRID),in1)}
                             for x,y in (a,b))
            path, reason = eng.search(code,nc,source,target,2,deadline=time.monotonic()+25)
            if path is None:
                raise RuntimeError(f'USB-C shutdown route between {a} and {b}: {reason}')
            route.lay(board,eng,net,nc,path,[])
    finally:
        eng.close()


def finish(contract):
    board = pcb.LoadBoard(str(contract.pcb))
    report = board_tools.drc()
    contract.classes['VBAT_AUX']['clearance'] = .61
    contract.config['max_expansions'] = 6_000_000
    for net in ('BUCK_EN', 'OVP_GATE', 'OVP_OV', 'VBAT_UV_SENSE', 'GND', 'OVP_SENSE', '+12V_LOGIC', 'USB_SEQUENCE_OFF', 'USBC_EN', '+12V_SUP'):
        contract.classes[net]['method'] = 'plane'
    eng = route.Engine(contract, board)
    try:
        misses = route.route_open(contract, board, eng, report, time.monotonic()+210, [])
    finally:
        eng.close()
    print('Routing', misses, flush=True)
    update_mask(board)
    board_tools.save(board)
    board_tools.drc()
    with (STAGE/'positions.csv').open('w',newline='') as handle:
        writer=csv.writer(handle)
        writer.writerow(('ref','x','y','rotation','side'))
        for fp in sorted(board.GetFootprints(), key=lambda fp: fp.GetReference()):
            writer.writerow((fp.GetReference(),*board_tools.xy(fp),fp.GetOrientationDegrees(),
                             'bottom' if fp.IsFlipped() else 'top'))


if __name__ == '__main__':
    import sys
    contract = common.Contract(SRC)
    board_tools.use_contract(contract)
    action=sys.argv[1]
    if action=='usb':
        current=pcb.LoadBoard(str(contract.pcb))
        contract.classes['VBAT_AUX']['clearance']=.61
        usb_shutdown_trace(current,contract)
        update_mask(current)
        board_tools.save(current)
        board_tools.drc()
    else:
        {'start':start,'finish':finish}[action](contract)
