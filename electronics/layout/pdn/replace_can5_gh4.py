#!/usr/bin/env python3
"""Regenerate the CAN 5 V connector and patch its copper on the accepted PDN."""
from copy import copy
import json
import math

from finish_pdn import Copper, E, LAYERS, fill, pad_shape, pcb, shape, vec, xy
from common import Contract, dump
from gen import schematic
from repair_trial import remove_tracks
from silk import can5_positive_position

REF = 'J_CAN5V_OUT'
TRACK_WIDTH = .50
MAIN_NETS = {'VBAT_RAW', 'VBAT_PROT', 'HS_DRAIN_NODE', 'VBUS_MOTOR', 'PWR_GND'}

# Each track has a free end or duplicates a longer SCL segment. The ground
# stub's pad already touches its via, and the RAW stub only extends the tap.
STUBS = (
    ('+5V_PRI', pcb.In2_Cu, (74.6, 69.3), (74.65, 69.3)),
    ('PC_OFF', pcb.F_Cu, (86.5, 93.05), (86.45, 93.05)),
    ('PDN_PRI_I2C_SCL', pcb.In3_Cu, (73.95, 79.05), (73.95, 82.35)),
    ('PWR_GND', pcb.F_Cu, (89.125, 86.48), (89.995, 86.48)),
    ('VBAT_RAW', pcb.F_Cu, (37.7, 90.1), (37.6, 90.2)),
)

# The west tab occupies the middle two columns of this ground stitch grid.
# Continue the adjacent 1 mm columns south to keep all four ground vias.
GROUND_STITCHES = {
    (119.7, 69.2): (118.7, 71.2),
    (119.7, 70.2): (118.7, 72.2),
    (120.7, 69.2): (121.7, 71.2),
    (120.7, 70.2): (121.7, 72.2),
}


def move_ground_stitches(board, source_net='PWR_GND'):
    ground = board.FindNet('PWR_GND')
    vias = {xy(item.GetPosition()): item for item in board.GetTracks()
            if isinstance(item, pcb.PCB_VIA) and item.GetNetname() == source_net}
    if missing := GROUND_STITCHES.keys() - vias.keys():
        raise ValueError(f'Missing CAN connector ground stitches: {missing}')
    for old, new in GROUND_STITCHES.items():
        vias[old].SetPosition(vec(*new))
        vias[old].SetNet(ground)


def replace_connector(contract, board, nc_names):
    old = next(fp for fp in board.GetFootprints() if fp.GetReference() == REF)
    if {p.GetNumber() for p in old.Pads()} != {'1', '2'}:
        raise ValueError(f'{REF} must start from the accepted two-pin board')
    new = contract.footprint(contract.byref[REF])
    new.SetPosition(old.GetPosition())
    new.SetOrientationDegrees(old.GetOrientationDegrees())
    new.SetPath(old.GetPath())
    new.Reference().SetVisible(False)
    new.Value().SetVisible(False)
    board.RemoveNative(old)
    board.Add(new)
    mounting_tab = 0
    last_net_code = max(board.GetNetsByNetcode().keys())
    for pad in new.Pads():
        number = pad.GetNumber()
        row = contract.pins[REF, number]
        net = row['net']
        pad.SetPinFunction(row['pin_name'])
        pad.SetPinType('passive' if net else 'no_connect')
        if not net:
            # The contract has one empty MP row. Use separate singleton NC
            # identifiers for its two physical pads.
            mounting_tab += 1
            net = f'{nc_names[REF, number]}_{mounting_tab}'
            board.Add(pcb.NETINFO_ITEM(board, net, last_net_code + mounting_tab))
        if net == 'PWR_GND':
            pad.SetLocalZoneConnection(pcb.ZONE_CONNECTION_FULL)
        pad.SetNet(board.FindNet(net))
    return new


def route_connector(contract, board, connector):
    remove_tracks(board, 'CAN_5V', pcb.F_Cu, [[(123.95, 73.0), (123.95, 76.55)]])
    for net, layer, a, d in STUBS:
        remove_tracks(board, net, layer, [[a, d]])
    copper = Copper(contract, board)
    source = copper.at('U_CAN5V_SW', 6)
    pin1, pin3 = (copper.at(REF, pin) for pin in (1, 3))
    junction = (source[0], 75.55)
    # Place the tee south of the contact row to leave the top ground access
    # at the north end of pins 2 and 4.
    common = [source, junction]
    branches = ([junction, (pin1[0], junction[1]), pin1],
                [junction, (pin3[0], junction[1] - (pin3[0] - junction[0])), pin3])
    for path in (common, *branches):
        copper.track('CAN_5V', 0, path, width=TRACK_WIDTH)
    for pin, branch in zip((1, 3), branches):
        length = sum(math.dist(a, d) for path in (common, branch) for a, d in zip(path, path[1:]))
        print(f'{REF}.{pin}: {length:.3f} mm of {TRACK_WIDTH:.2f} mm top copper')
    positive = next(t for t in board.GetDrawings()
                    if isinstance(t, pcb.PCB_TEXT) and t.GetLayer() == pcb.F_SilkS
                    and t.GetText() == '+' and xy(t.GetPosition()) == (121.8, 72.0))
    positive.SetPosition(vec(*can5_positive_position(connector)))


def main_fill(board):
    return {(z.m_Uuid.AsString(), layer): (z.GetNetname(), shape(z.GetFilledPolysList(layer)))
            for z in board.Zones() if not z.GetIsRuleArea() and z.GetNetname() in MAIN_NETS
            for layer in LAYERS if z.IsOnLayer(layer)}


def main():
    contract = Contract(E / 'pdn')
    board = pcb.LoadBoard(str(contract.pcb))
    before = main_fill(board)

    draft = copy(contract)
    draft.out = E / 'tools/.work/pdn-gh4'
    draft.out.mkdir(parents=True, exist_ok=True)
    schematic(draft)
    move_ground_stitches(board)
    connector = replace_connector(contract, board, draft.nc_names)
    route_connector(contract, board, connector)
    track_nets = {item.m_Uuid.AsString(): item.GetNetname() for item in board.GetTracks()}
    fill(board)
    for item in board.GetTracks():
        if item.GetNetname() != track_nets[item.m_Uuid.AsString()]:
            raise ValueError(f'Refill changed the track or via net at {xy(item.GetStart())}')

    top_ground = [g for (_, layer), (net, g) in main_fill(board).items()
                  if layer == pcb.F_Cu and net == 'PWR_GND']
    for pad in connector.Pads():
        if pad.GetNumber() in ('2', '4') and not any(g.intersects(pad_shape(pad, pcb.F_Cu))
                                                    for g in top_ground):
            raise ValueError(f'{REF}.{pad.GetNumber()} has no direct top ground fill')
    for key, (net, g) in main_fill(board).items():
        delta = g.symmetric_difference(before[key][1])
        if delta.area > .001:
            location = ', '.join(f'{v:.2f}' for v in delta.bounds)
            print(f'{net} {board.GetLayerName(key[1])} fill changed by {delta.area:.3f} mm² at ({location})')

    pcb.SaveBoard(str(contract.pcb), board)
    generated = list(draft.out.glob('*.kicad_sch'))
    generated.extend(draft.out / name for name in ('schematic.net', 'nc-map.json', 'schematic-check.json'))
    for src in generated:
        dst = contract.out / src.name
        data = src.read_bytes()
        if not dst.exists() or dst.read_bytes() != data:
            dst.write_bytes(data)
    manifest = json.loads(contract.manifest.read_text())
    manifest.update(inputs=contract.input_hashes(), parts=len(contract.parts),
                    pins=len(contract.pins), nets=len(contract.nets))
    dump(contract.manifest, manifest)


if __name__ == '__main__':
    main()
