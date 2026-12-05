"""Move camera 1 to the main 5 V rail on the accepted routed board."""

import argparse
import json

from finish_layout import (
    B, B1, B2, BOARD, E, F, GND, HERE, P, Contract, LineString, Point, Polygon,
    mm, nm, pcb, shape, shutil, vec, xy,
)
from gen import schematic
from common import hashfile


BASE = HERE / 'ref/pre-bank-balance/pcb'
RESULTS = HERE / 'bank-balance/confirmed'
SCHEMATIC = E / 'tools/.work/logic-bank-balance'
PCB = RESULTS / 'logic.kicad_pcb'
PORT_REGION = Polygon([
    (.32, 76.95), (11.9, 76.95), (13.25, 79.3),
    (13.25, 87.9), (.32, 89.0),
])
BOTTOM_FEED = [(7.5, 84.8), (13.5, 84.8), (20.0, 85.4), (26.0, 87.4), (33.0, 88.0)]
EXPECTED = {
    ('C_PORT1_IN', '1'), ('C_USBC1_IN', '1'), ('C_USBC1_IN_HF', '1'),
    ('R_PORT1_ATTACH_PU', '1'), ('R_PORT1_EN_T', '1'), ('U_EFUSE_PORT_1', '5'),
    *(('U_USBC_PORT_1', str(pin)) for pin in range(2, 9)),
}


def polygons(geom):
    if geom.geom_type == 'Polygon':
        if not geom.is_empty:
            yield geom
    else:
        for item in getattr(geom, 'geoms', ()):
            yield from polygons(item)


def set_outline(zone, polygon):
    outline = zone.Outline()
    outline.RemoveAllContours()
    outline.NewOutline()
    for pt in list(polygon.exterior.coords)[:-1]:
        outline.Append(vec(*pt))
    for ring in polygon.interiors:
        hole = outline.NewHole(0)
        for pt in list(ring.coords)[:-1]:
            outline.Append(vec(*pt), 0, hole)


def zone_from(board, net, copper, layers, name, priority, template=None):
    for polygon in polygons(copper):
        zone = pcb.ZONE(board)
        zone.SetLayerSet(layers)
        zone.SetNet(board.FindNet(net))
        zone.SetZoneName(name)
        zone.SetAssignedPriority(priority)
        zone.SetLocalClearance(template.GetLocalClearance() if template else nm(.16))
        zone.SetMinThickness(template.GetMinThickness() if template else nm(.16))
        zone.SetPadConnection(template.GetPadConnection() if template else pcb.ZONE_CONNECTION_FULL)
        zone.SetIslandRemovalMode(template.GetIslandRemovalMode() if template else pcb.ISLAND_REMOVAL_MODE_ALWAYS)
        if template:
            zone.SetMinIslandArea(template.GetMinIslandArea())
            zone.SetThermalReliefGap(template.GetThermalReliefGap())
            zone.SetThermalReliefSpokeWidth(template.GetThermalReliefSpokeWidth())
        set_outline(zone, polygon)
        board.Add(zone)


def reinforce_vias(board):
    # Bank 1's return transitions carried 0.76 and 0.64 A. The first needs
    # at least a 0.57 mm drill. Make room for a 0.70 mm return barrel beside
    # PGND with a 0.44 mm offset in the local bootstrap trace on In3.
    # The RGB fault put 0.454 A through the 0.30 mm via at the output
    # collector. Enlarge it and share with a via in the same overlap of
    # the top, In3 and bottom pours.
    boot = 'BUCK5_B1_BOOT'
    first, last = vec(21.7, 93.3), vec(21.7, 95.2)
    old = next(t for t in board.GetTracks() if t.Type() == pcb.PCB_TRACE_T
               and t.GetNetname() == boot and t.GetLayer() == P
               and ((t.GetStart() == first and t.GetEnd() == last) or
                    (t.GetStart() == last and t.GetEnd() == first)))
    points = [first, vec(22.14, 93.74), vec(22.14, 94.76), last]
    width = old.GetWidth()
    board.RemoveNative(old)
    for start, end in zip(points, points[1:]):
        track = pcb.PCB_TRACK(board)
        track.SetStart(start)
        track.SetEnd(end)
        track.SetLayer(P)
        track.SetWidth(width)
        track.SetNet(board.FindNet(boot))
        board.Add(track)

    return_site = (21.17, 94.48)
    for net, site, target, old_drill, drill, diameter in (
        (GND, (24.95, 92.7), (24.95, 92.7), .50, .75, 1.10),
        (GND, (21.04, 94.86), return_site, .30, .70, 1.00),
        (B1, (41.9, 99.5), (41.9, 99.5), .30, .42, .72),
    ):
        existing = next(t for t in board.GetTracks() if t.Type() == pcb.PCB_VIA_T
                        and t.GetNetname() == net and t.GetPosition() == vec(*site))
        assert existing.GetDrillValue() == nm(old_drill)
        existing.SetPosition(vec(*target))
        existing.SetWidth(nm(diameter))
        existing.SetDrill(nm(drill))
    via = pcb.PCB_VIA(board)
    via.SetPosition(vec(43.0548, 100.365))
    via.SetLayerPair(F, B)
    via.SetWidth(nm(.60))
    via.SetDrill(nm(.30))
    via.SetNet(board.FindNet(B1))
    board.Add(via)
    top = pcb.LSET()
    top.AddLayer(F)
    spur = LineString([(21.185, 94.70), return_site]).buffer(.37, quad_segs=6)
    zone_from(board, GND, spur, top, GND + ' bank 1 return', 188)


def stage():
    contract = Contract(E / 'logic')
    RESULTS.mkdir(parents=True, exist_ok=True)
    for fname in ('logic.kicad_pro', 'logic.kicad_dru', 'fp-lib-table'):
        shutil.copy2(BASE / fname, RESULTS / fname)
    shutil.copytree(BASE / 'lib.pretty', RESULTS / 'lib.pretty', dirs_exist_ok=True)
    SCHEMATIC.mkdir(exist_ok=True)
    contract.out = SCHEMATIC
    schematic(contract)
    for path in SCHEMATIC.iterdir():
        if path.suffix == '.kicad_sch' or path.name in ('schematic.net','schematic-check.json','nc-map.json'):
            shutil.copy2(path, RESULTS / path.name)
    b = pcb.LoadBoard(str(BASE / 'logic.kicad_pcb'))
    moved = set()
    for footprint in b.GetFootprints():
        for pad in footprint.Pads():
            key = footprint.GetReference(), pad.GetNumber()
            if key not in EXPECTED or not pad.IsOnLayer(F):
                continue
            assert pad.GetNetname() == B2 and contract.pins[key]['net'] == B1, key
            assert PORT_REGION.covers(Point(xy(pad))), key
            pad.SetNet(b.FindNet(B1))
            moved.add(key)
    assert moved == EXPECTED, EXPECTED - moved
    vias = []
    for track in b.GetTracks():
        if track.GetNetname() == B2 and PORT_REGION.covers(Point(xy(track))):
            assert track.Type() == pcb.PCB_VIA_T
            track.SetNet(b.FindNet(B1))
            vias.append(mm(track.GetDrillValue()))

    # Transfer the existing In3 landing with the port. In3 signals and the
    # clean 3.3 V feed cross between that landing and the main 5 V plane.
    # Bridge the crossing on 2 oz B.Cu using the existing port via field.
    feed = LineString(BOTTOM_FEED).buffer(3, quad_segs=4, join_style=2).intersection(BOARD)
    for zone in list(b.Zones()):
        if zone.GetNetname() != B2:
            continue
        layers = zone.GetLayerSet()
        outline = shape(zone.Outline())
        port = outline.intersection(PORT_REGION)
        pieces = []
        if layers.Contains(B) and outline.intersection(feed).area > .001:
            remaining = zone.GetLayerSet()
            remaining.RemoveLayer(B)
            bottom = pcb.LSET()
            bottom.AddLayer(B)
            pieces.append((bottom, PORT_REGION.union(feed)))
            if len(remaining.Seq()):
                pieces.append((remaining, PORT_REGION))
        elif port.area > .001:
            pieces.append((layers, PORT_REGION))
        else:
            continue
        for layer_set, cut in pieces:
            rest = outline.difference(cut.buffer(.16, join_style=2))
            zone_from(b, B2, rest, layer_set, zone.GetZoneName(), zone.GetAssignedPriority(), zone)
        if port.area > .001:
            zone_from(b, B1, port, layers, B1 + ' camera 1 input', zone.GetAssignedPriority(), zone)
        b.RemoveNative(zone)
    layers = pcb.LSET()
    layers.AddLayer(B)
    zone_from(b, B1, feed, layers, B1 + ' camera 1 bottom feed', 200)
    reinforce_vias(b)
    pcb.ZONE_FILLER(b).Fill(b.Zones())
    pcb.SaveBoard(str(PCB), b)
    print(f'{len(moved)} terminals moved, {len(vias)} existing supply vias reused, {sum(vias)*(.4/.3):.2f} A total via allowance')


def publish():
    contract = Contract(E / 'logic')
    target = contract.out / PCB.name
    if hashfile(target) not in (hashfile(BASE / PCB.name), hashfile(PCB)):
        raise ValueError('The working PCB changed after the pre-balance archive')
    for fname in ('logic.kicad_pro', 'logic.kicad_dru'):
        if (BASE / fname).read_bytes() != (contract.out / fname).read_bytes():
            raise ValueError(f'The committed-rule copy changed: {fname}')
    for path in RESULTS.iterdir():
        if path.suffix == '.kicad_sch' or path.name in ('schematic.net','schematic-check.json','nc-map.json'):
            shutil.copy2(path, contract.out / path.name)
    shutil.copy2(PCB, target)
    manifest = json.loads(contract.manifest.read_text())
    manifest['inputs'] = contract.input_hashes()
    contract.manifest.write_text(json.dumps(manifest, indent=2) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', nargs='?', default='stage', choices=('stage','publish'))
    args = parser.parse_args()
    if args.action == 'publish':
        publish()
    else:
        stage()
