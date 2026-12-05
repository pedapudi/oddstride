#!/usr/bin/env python3
"""Fingerprint of a routed board file. Run with KiCad's Python: python3 board_hash.py path/to/logic.kicad_pcb

The file's own md5 cannot repeat: KiCad writes new random IDs each time. These fingerprints cover only the physical content.
  copper  : the round 4 fingerprint. Every track and via: net, type, layer, two end points (nanometres). It ignores widths, drills, zones and parts.
  full    : copper plus widths, drills, via sizes, part positions and rotations, and zone outlines with nets, layers and priorities."""
import hashlib, sys
import pcbnew
def md(x): return hashlib.md5(repr(x).encode()).hexdigest()
b = pcbnew.LoadBoard(sys.argv[1])
T = list(b.GetTracks()); P = lambda v: (v.x, v.y)
copper = sorted((t.GetNetname(), t.GetClass(), t.GetLayer(), t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y) for t in T)
def more(t):
    if t.GetClass() == 'PCB_VIA': return ('via', t.GetNetname(), P(t.GetPosition()), t.GetDrillValue(), t.GetWidth(pcbnew.F_Cu), t.TopLayer(), t.BottomLayer())
    return ('track', t.GetNetname(), t.GetLayer(), P(t.GetStart()), P(t.GetEnd()), t.GetWidth())
parts = sorted((f.GetReference(), P(f.GetPosition()), f.GetOrientationDegrees(), f.GetLayer(), f.GetFPIDAsString()) for f in b.GetFootprints())
zones = sorted((z.GetNetname(), tuple(sorted(z.GetLayerSet().Seq())), z.GetAssignedPriority(), tuple((z.Outline().COutline(0).CPoint(i).x, z.Outline().COutline(0).CPoint(i).y) for i in range(z.Outline().COutline(0).PointCount()))) for z in b.Zones())
print('tracks and vias', len(copper)); print('copper', md(copper)); print('full  ', md((sorted(map(more, T)), parts, zones)))
