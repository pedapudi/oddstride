#!/usr/bin/env python3
"""Close the motor core from the saved routed board, preserving the main copper."""
import argparse
import json
import sys
from pathlib import Path

E = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(E / 'tools'))
from common import Contract, LAYERS, fill, mm, nm, overlaps, pad_shape, pcb, shape, vec
from shapely.geometry import LineString, Point, box
from shapely.strtree import STRtree

from copper import AUX_NO_TRACK, POS, protect_aux
from place_pdn import CLOSE_POSITIONS, closing_placement

HERE = Path(__file__).resolve().parent
BASE = HERE / 'ref-before-close' / 'pdn.kicad_pcb'


def xy(point):
    return mm(point.x), mm(point.y)


def layers(item):
    return LAYERS if item.Type() == pcb.PCB_VIA_T else (item.GetLayer(),)


def trace_shape(item):
    if item.Type() == pcb.PCB_VIA_T:
        return Point(xy(item.GetPosition())).buffer(mm(item.GetWidth(pcb.F_Cu)) / 2)
    return LineString([xy(item.GetStart()), xy(item.GetEnd())]).buffer(mm(item.GetWidth()) / 2)


def landings(footprints):
    for footprint in footprints:
        for pad in footprint.Pads():
            for layer in LAYERS:
                if pad.IsOnLayer(layer):
                    yield layer, pad.GetNetname(), pad_shape(pad, layer), pad


def remove_obsolete(board, tracks, old_pads, new_pads):
    """Clear moved escapes, copper under new pads, and AUX corridor crossings."""
    removed = set()
    for layer, net, polygon, _ in old_pads:
        for i, (track, area) in enumerate(tracks):
            if (track.GetNetname() == net and layer in layers(track)
                    and any(polygon.covers(Point(xy(end))) for end in
                            (track.GetStart(), track.GetEnd()))):
                removed.add(i)
    for layer, net, polygon, _ in new_pads:
        for i, (track, area) in enumerate(tracks):
            if track.GetNetname() != net and layer in layers(track) and polygon.distance(area) < .205:
                removed.add(i)
    for i, (track, area) in enumerate(tracks):
        if (track.Type() != pcb.PCB_VIA_T and track.GetLayer() in [LAYERS[j] for j in POS]
                and area.intersects(AUX_NO_TRACK)):
            removed.add(i)
        if track.GetNetname() == 'PDN_PRI_I2C_SCL' and area.intersects(box(76.95, 85.10, 79.55, 88.1)):
            # The old SCL branch passes through the new monitor's via escapes.
            removed.add(i)
        if (track.GetNetname() == '+5V_PRI' and track.Type() != pcb.PCB_VIA_T
                and track.GetLayer() == pcb.F_Cu and area.intersects(Point(33.5, 59.1).buffer(.42))):
            # This diagonal power stub fences in the INA ground lead.
            removed.add(i)

    # Trim severed branches. A trace end can land in a pad, a via, a trace
    # segment or a power fill. Keep every branch that has copper at both ends.
    touched = {tracks[i][0].GetNetname() for i in removed}
    pours = {zone.GetNetname() for zone in board.Zones() if not zone.GetIsRuleArea()}
    anchors = {}
    for layer, net, polygon, _ in landings(board.GetFootprints()):
        if net in touched:
            anchors.setdefault((layer, net), []).append(polygon)
    for zone in board.Zones():
        if not zone.GetIsRuleArea() and zone.GetNetname() in touched:
            layer = zone.GetLayer()
            anchors.setdefault((layer, zone.GetNetname()), []).append(shape(zone.GetFilledPolysList(layer)))
    while True:
        live = {key: [(None, geom) for geom in geoms] for key, geoms in anchors.items()}
        for i, (track, area) in enumerate(tracks):
            if i not in removed and track.GetNetname() in touched:
                for layer in layers(track):
                    live.setdefault((layer, track.GetNetname()), []).append((i, area))
        index = {key: STRtree([a for _, a in entries]) for key, entries in live.items()}
        trim = set()
        for i, (track, _) in enumerate(tracks):
            net = track.GetNetname()
            if i in removed or net not in touched:
                continue
            if track.Type() == pcb.PCB_VIA_T:
                if net not in pours:
                    active = 0
                    for layer in LAYERS:
                        key = layer, net
                        active += any(live[key][hit][0] != i for hit in index[key].query(
                            tracks[i][1], predicate='intersects'))
                    if active < 2:
                        trim.add(i)
                continue
            key = track.GetLayer(), net
            for end in (track.GetStart(), track.GetEnd()):
                probe = Point(xy(end)).buffer(.012)
                if not any(live[key][hit][0] != i for hit in
                           index[key].query(probe, predicate='intersects')):
                    trim.add(i)
                    break
        if not trim:
            break
        removed.update(trim)
    # Copper left between two old escapes can still have live ends. Drop a
    # signal island only when no pad of that net reaches it on any layer.
    for net in touched - pours:
        remaining = {i for i, (t, _) in enumerate(tracks) if i not in removed and t.GetNetname() == net}
        layer_ids = {layer: [i for i in remaining if layer in layers(tracks[i][0])] for layer in LAYERS}
        trees = {layer: STRtree([tracks[i][1] for i in ids]) for layer, ids in layer_ids.items()}
        live = {layer_ids[layer][hit] for layer in LAYERS
                for pad in anchors.get((layer, net), [])
                for hit in trees[layer].query(pad, predicate='intersects')}
        pending = list(live)
        while pending:
            i = pending.pop()
            track, geom = tracks[i]
            for layer in layers(track):
                for hit in trees[layer].query(geom, predicate='intersects'):
                    neighbor = layer_ids[layer][hit]
                    if neighbor not in live:
                        live.add(neighbor)
                        pending.append(neighbor)
        removed.update(remaining - live)
    for i in removed:
        board.RemoveNative(tracks[i][0])
    print(f'Removed {len(removed)} obsolete copper items on {len(touched)} nets', flush=True)


class Copper:
    def __init__(self, contract, board):
        self.board = board
        self.classes = contract.classes
        self.footprints = {f.GetReference(): f for f in board.GetFootprints()}
        self.obstacles = {layer: [] for layer in LAYERS}
        self.holes = []
        self.keep_tracks = {layer: [] for layer in LAYERS}
        self.keep_vias = []
        for layer, net, geom, pad in landings(self.footprints.values()):
            self.obstacles[layer].append((net, geom, f'{pad.GetParentFootprint().GetReference()}.{pad.GetNumber()}'))
        for fp in board.GetFootprints():
            for pad in fp.Pads():
                if pad.GetDrillSize().x:
                    self.holes.append(Point(xy(pad.GetPosition())).buffer(mm(pad.GetDrillSize().x) / 2))
        for track in board.GetTracks():
            for layer in layers(track):
                self.obstacles[layer].append((track.GetNetname(), trace_shape(track),
                                              f'{track.GetNetname()} near {xy(track.GetStart())}'))
            if track.Type() == pcb.PCB_VIA_T:
                self.holes.append(Point(xy(track.GetPosition())).buffer(mm(track.GetDrillValue()) / 2))
        for zone in board.Zones():
            if zone.GetIsRuleArea():
                if zone.GetDoNotAllowVias():
                    self.keep_vias.append(shape(zone.Outline()))
                if zone.GetDoNotAllowTracks():
                    for layer in LAYERS:
                        if zone.IsOnLayer(layer):
                            self.keep_tracks[layer].append(shape(zone.Outline()))
        self.reindex()

    def reindex(self):
        self.index = {layer: STRtree([g for _, g, _ in entries])
                      for layer, entries in self.obstacles.items()}
        self.hole_index = STRtree(self.holes)

    def pad(self, ref, number):
        return next(p for p in self.footprints[ref].Pads() if p.GetNumber() == str(number))

    def at(self, ref, number):
        return xy(self.pad(ref, number).GetPosition())

    def obstruction(self, net, layer, geom):
        clearance = self.classes[net]['clearance']
        for i in self.index[layer].query(geom.buffer(.45)):
            other, area, name = self.obstacles[layer][i]
            if other != net:
                gap = max(clearance, self.classes.get(other, {}).get('clearance', .16))
                distance = geom.distance(area)
                if distance < gap - .001:
                    return f'{name} at {distance:.3f} mm'
        # New vias/stubs registered since the last rebuild of the index.
        for other, area, name in self.obstacles[layer][len(self.index[layer].geometries):]:
            if other != net:
                gap = max(clearance, self.classes.get(other, {}).get('clearance', .16))
                if geom.distance(area) < gap - .001:
                    return name
        return None

    def track(self, net, li, points, width=None, check=True):
        layer = LAYERS[li]
        width = width or self.classes[net]['width']
        segments = [(a, d) for a, d in zip(points, points[1:]) if a != d]
        copper = [LineString([a, d]).buffer(width / 2) for a, d in segments]
        for (a, d), geom in zip(segments, copper):
            hit = self.obstruction(net, layer, geom)
            if any(g.intersects(geom) for g in self.keep_tracks[layer]):
                hit = 'track rule area'
            if hit and check:
                raise ValueError(f'{net} {li} {a} → {d}: {hit}')
        for (a, d), geom in zip(segments, copper):
            trace = pcb.PCB_TRACK(self.board)
            trace.SetStart(vec(*a))
            trace.SetEnd(vec(*d))
            trace.SetLayer(layer)
            trace.SetWidth(nm(width))
            trace.SetNet(self.board.FindNet(net))
            self.board.Add(trace)
            self.obstacles[layer].append((net, geom, net))

    def via_error(self, net, point, size=.60):
        center = Point(point)
        copper = center.buffer(size / 2)
        if any(area.intersects(copper) for area in self.keep_vias):
            return 'via rule area'
        # Track rule areas keep signal via barrels out of the AUX copper too.
        if net != 'VBAT_AUX' and AUX_NO_TRACK.intersects(copper):
            return 'AUX approach'
        drill_gap = center.buffer(.15 + .30)
        if len(self.hole_index.query(drill_gap, predicate='intersects')) or any(
                h.intersects(drill_gap) for h in self.holes[len(self.hole_index.geometries):]):
            return 'drill clearance'
        for layer in LAYERS:
            if hit := self.obstruction(net, layer, copper):
                return hit
        return None

    def via(self, net, point, size=.60, check=True):
        if check and (hit := self.via_error(net, point, size)):
            raise ValueError(f'{net} via {point}: {hit}')
        via = pcb.PCB_VIA(self.board)
        via.SetPosition(vec(*point))
        via.SetWidth(nm(size))
        via.SetDrill(nm(.30))
        via.SetLayerPair(pcb.F_Cu, pcb.B_Cu)
        via.SetNet(self.board.FindNet(net))
        self.board.Add(via)
        for layer in LAYERS:
            self.obstacles[layer].append((net, trace_shape(via), net))
        self.holes.append(Point(point).buffer(.15))

    def stub(self, ref, number, via_point, points=()):
        pad = self.pad(ref, number)
        net = pad.GetNetname()
        if hit := self.via_error(net, via_point):
            raise ValueError(f'{ref}.{number} {net} via {via_point}: {hit}')
        self.track(net, 0, [xy(pad.GetPosition()), *points, via_point])
        self.via(net, via_point)


def prepare(contract):
    board = pcb.LoadBoard(str(BASE))
    footprints = [f for f in board.GetFootprints() if f.GetReference() in CLOSE_POSITIONS]
    old_pads = list(landings(footprints))
    tracks = [(track, trace_shape(track)) for track in board.GetTracks()]
    closing_placement(board)
    if problems := overlaps(board):
        raise ValueError(f'Courtyard overlaps: {problems}')
    remove_obsolete(board, tracks, old_pads, list(landings(footprints)))
    protect_aux(board)
    return board


def drop_supplies(copper):
    """Reserve short plane escapes at the changed parts and comparator packages."""
    refs = set(CLOSE_POSITIONS) | {'U_CMP_A', 'U_CMP_B', 'U_CMP_C', 'U_CMP_MID',
                                   'U_CHOP_COMP', 'U_CHOP_REF', 'U_REF'}
    targets = {'PWR_GND': 'ground', '+5V_PRI': '5 V'}
    for ref in sorted(refs - {'U_BAT_MON', 'C_BATMON'}):
        fp = copper.footprints[ref]
        center = Point(xy(fp.GetPosition()))
        for pad in fp.Pads():
            net = pad.GetNetname()
            if net not in targets or pad.GetAttribute() != pcb.PAD_ATTRIB_SMD:
                continue
            x, y = xy(pad.GetPosition())
            if net == '+5V_PRI' and not (22.4 <= x <= 89.1 and 90.95 <= y <= 115.1):
                continue
            polygon = pad_shape(pad, pcb.F_Cu)
            x0, y0, x1, y1 = polygon.bounds
            # A 0.6 mm via lands beyond the flat pad edge. The lead facing
            # away from the package centre gets the first choice of landing.
            points = [(x0 - .47, y), (x1 + .47, y), (x, y0 - .47), (x, y1 + .47)]
            points.sort(key=lambda p: -center.distance(Point(p)))
            for point in points:
                point = tuple(round(v, 3) for v in point)
                try:
                    copper.stub(ref, pad.GetNumber(), point)
                    break
                except ValueError:
                    continue
            else:
                print(f'{ref}.{pad.GetNumber()} has no unobstructed {targets[net]} drop at its pad edges')


def scripted_before(contract, board):
    copper = Copper(contract, board)

    def track(net, layer, points):
        copper.track(net, layer, points)

    def stub(ref, pin, point):
        copper.stub(ref, pin, point)

    # Battery sense enters pin 8 from the north. The opposing supply pins
    # join on In4 and ground pins drop in pairs between the pin rows.
    track('VBAT_PROT', 0, [copper.at('U_BAT_MON', 8), (78.98, 84.00), (78.25, 83.45)])
    track('PWR_GND', 0, [copper.at('U_BAT_MON', 10), copper.at('U_BAT_MON', 9)])
    stub('U_BAT_MON', 10, (78.18, 86.05))
    stub('U_BAT_MON', 7, (79.45, 86.45))
    stub('U_BAT_MON', 6, (80.45, 86.10))
    stub('U_BAT_MON', 1, (77.52, 88.17))
    stub('U_BAT_MON', 4, (79.38, 87.72))
    track('PDN_PRI_I2C_SCL', 0, [copper.at('U_BAT_MON', 5), (80.3, 88.7)])
    stub('C_BATMON', 2, (79.68, 91.78))
    stub('U_BAT_MON', 2, (78.46, 90.62))
    track('+5V_PRI', 0, [copper.at('U_BAT_MON', 2), (78.48, 90.22), copper.at('C_BATMON', 1)])
    # The north supply landing lies outside the In4 plane. Run its supply
    # along the east edge of the monitor into the plane under the decoupler.
    track('+5V_PRI', 4, [(80.45, 86.10), (80.95, 86.60), (80.95, 89.70), (81.1, 89.85), (81.1, 91.10)])

    track('VBAT_RAW', 0, [copper.at('U_IDEAL_DIODE', 4), (67.75, 83.0375)])
    copper.stub('U_PDN_INA238', 7, (33.58, 59.12), [(33.5, 59.40)])

    # Keep the long chopper control lead beside the existing feedback lead
    # in the west corridor through the RAW band. Transition on either side.
    stub('U_CHOP_DRV', 4, (29.4, 38.75))
    stub('U_CHOP_COMP', 1, (44.20, 99.10))
    copper.via('CHOP_N', (19.7, 68.0))
    copper.via('CHOP_N', (19.7, 93.0))
    track('CHOP_N', 4, [(29.4, 38.75), (27.9, 40.25), (27.9, 44.5),
                        (19.7, 52.7), (19.7, 68.0)])
    track('CHOP_N', 5, [(19.7, 68.0), (19.7, 93.0)])
    track('CHOP_N', 4, [(19.7, 93.0), (29.5, 93.0), (30.0, 92.5),
                        (45.05, 92.5), (45.05, 98.25), (44.20, 99.10)])

    drop_supplies(copper)

    return copper


def router_input(contract, source, target):
    report = json.loads(source.read_text())
    board = pcb.LoadBoard(str(contract.pcb))
    items = {}
    touched = set()
    for footprint in board.GetFootprints():
        for pad in footprint.Pads():
            items[pad.m_Uuid.AsString()] = pad.GetNetname()
            if footprint.GetReference() in CLOSE_POSITIONS:
                touched.add(pad.GetNetname())
    for item in list(board.GetTracks()) + list(board.Zones()):
        items[item.m_Uuid.AsString()] = item.GetNetname()
    kept = [gap for gap in report['unconnected_items'] if
            any(items.get(item['uuid']) in touched for item in gap['items'])]
    print(f'{len(kept)} of {len(report["unconnected_items"])} opens are on moved-part nets')
    target.write_text(json.dumps({'unconnected_items': kept}, indent=2) + '\n')


def scripted_after(contract, board):
    """Join the isolated plane landings and the preserved signal islands."""
    old_supply = [{(81.0, 88.1), (81.0, 91.4)}, {(81.0, 91.4), (79.65, 92.75)}]
    for track in list(board.GetTracks()):
        if (track.GetNetname() == '+5V_PRI' and track.GetLayer() == pcb.F_Cu
                and {xy(track.GetStart()), xy(track.GetEnd())} in old_supply):
            board.RemoveNative(track)
    copper = Copper(contract, board)
    for point in [(37.87, 106.58), (89.38, 86.74)]:
        copper.via('PWR_GND', point)
    copper.stub('C_VP', 2, (68.42, 99.81))
    copper.via('+5V_PRI', (80.95, 86.6))
    copper.track('+5V_PRI', 0, [(81.0, 88.1), (80.95, 88.05), (80.95, 86.6)])
    copper.via('VBAT_PROT', (74.6, 90.3))
    copper.stub('R_LOOP_1', 1, (29.665, 95.28))
    copper.track('VBAT_PROT', 1, [(29.665, 95.28), (36.42, 95.28), (37.9, 93.8)])

    copper.stub('U_PDN_IO_EXP', 15, (89.42, 87.86), [(88.95, 88.375)])
    copper.track('PDN_PRI_I2C_SDA', 1, [(89.42, 87.86), (80.66, 87.86), (79.95, 87.15)])
    copper.stub('U_PDN_IO_EXP', 6, (80.35, 90.98))
    copper.track('DONE_SNS', 1, [(80.35, 90.98), (81.65, 90.98), (81.65, 92.5),
                                 (82.3, 93.15), (82.3, 94.4)])
    copper.track('FAULT_N', 1, [(83.45, 92.2), (84.2, 92.2), (84.2, 89.9),
                                (83.9, 89.6), (77.3, 89.6), (74.75, 92.15),
                                (68.1, 92.15), (67.0, 93.25), (65.85, 93.25)])
    copper.stub('R_V5_KILL', 1, (59.155, 95.5))
    copper.track('MASTER_SRC', 1, [(59.155, 95.5), (60.02, 95.5), (60.02, 97.7),
                                   (61.80, 97.7), (62.24, 98.14), (62.24, 104.16), (61.1, 105.3)])
    # The eastbound E-stop lane passes the comparator and buck drops to the
    # north, then follows the edge south of the bulk capacitor and LED vias.
    copper.track('ESTOP_LOOP_A', 1, [
        (25.4, 100.25), (25.4, 109.9), (37.6, 109.9), (38.85, 108.65),
        (40.6, 108.65), (41.15, 109.2), (50.4, 109.2), (50.95, 108.65),
        (67.1, 108.65), (68.35, 109.9), (70.65, 109.9), (71.9, 108.65),
        (92.15, 108.65), (95.0, 111.5), (95.0, 114.15), (96.1, 115.25),
        (106.95, 115.25), copper.at('J_LINK', 16),
    ])
    # The shield uses the same solid plane joint as the arm switch. The
    # routed lane leaves room for one In2 thermal spoke at the shield slot.
    for pad in copper.footprints['SW_ONBOARD_MASTER_PWR'].Pads():
        if pad.GetNumber() == 'SH':
            pad.SetLocalZoneConnection(pcb.ZONE_CONNECTION_FULL)


def thermal_report(arguments):
    """Run post.py once and reuse its DC solution for the copper-only rise."""
    import numpy as np
    import post

    solve = post.thermal_check

    def with_copper_only(board, spec, dc_heat, part_heat):
        combined, temperatures = solve(board, spec, dc_heat, part_heat)
        copper_spec = {**spec, 'thermal': {**spec['thermal'], 'sources': []}}
        copper, copper_temperatures = solve(board, copper_spec, dc_heat, [])
        height, width = copper_temperatures.shape
        heat = {}
        for section in spec['dc']:
            net = section['net']
            zones = [area for i in range(6) for area in board.net_geoms(i, net, ('zone',))]
            fraction = board.raster(zones, [], h=copper['cell_mm'])[:height, :width]
            cells = copper_temperatures[(fraction > .01) & np.isfinite(copper_temperatures)]
            heat[net] = {'max_k': round(float(cells.max()), 2),
                         'mean_k': round(float(cells.mean()), 2)}
        combined['copper_only'] = {**copper, 'sections': heat}
        return combined, temperatures

    post.thermal_check = with_copper_only
    sys.argv = ['post.py', *arguments]
    post.main()


def main():
    if sys.argv[1:2] == ['thermal']:
        thermal_report(sys.argv[2:])
        return
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('prepare')
    finish = commands.add_parser('finish')
    finish.add_argument('--source', type=Path)
    router = commands.add_parser('router-input')
    router.add_argument('source', type=Path)
    router.add_argument('target', type=Path)
    args = parser.parse_args()
    contract = Contract(E / 'pdn')
    if args.command == 'router-input':
        router_input(contract, args.source, args.target)
        return
    if args.command == 'prepare':
        board = prepare(contract)
        scripted_before(contract, board)
    else:
        board = pcb.LoadBoard(str(args.source or contract.pcb))
        scripted_after(contract, board)
    fill(board)
    pcb.SaveBoard(str(contract.pcb), board)


if __name__ == '__main__':
    main()
