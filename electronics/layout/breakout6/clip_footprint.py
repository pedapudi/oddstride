#!/usr/bin/env python3
"""Put every breakout6 fuse clip on the one FUSE_CLIP_ATO footprint (2026-12-09).

The clips were on a mirrored pair, FUSE_CLIP_ATO_L (rail clip) and _R (outlet clip), whose pads are identical
and whose difference was only drawn on F.Fab and silk. JLC places its own T508 model at the CPL rotation, which
was the same for both, so one clip of every pair would have been fitted backwards (Neon review E1,
reviews/readiness/PREORDER-CHECK.md addendum). With one footprint drawn as the part is (closed back at +x), the
outlet clip keeps its orientation and the rail clip turns 180 deg; its pads land on the same two holes (both legs
are one net), so no copper changes.

Run from tools/ with the tool environment: .venv/bin/python ../layout/breakout6/clip_footprint.py <board.kicad_pcb>...
Each board is copied to <its folder>/superseded/before-clip-footprint/ first.
"""
import shutil, sys
from pathlib import Path
import pcbnew

LIB = Path(__file__).resolve().parents[2] / 'pdn' / 'breakout6' / 'lib.pretty'

for path in map(Path, sys.argv[1:]):
    keep = path.parent / 'superseded' / 'before-clip-footprint'
    keep.mkdir(parents=True, exist_ok=True)
    if not (keep / path.name).exists(): shutil.copy2(path, keep / path.name)
    shutil.copy2(keep / path.name, path)                               # always start from the board before this edit
    board = pcbnew.LoadBoard(str(path))
    done = []
    for old in list(board.GetFootprints()):
        ref = old.GetReference()
        if not ref.startswith('XF_X30_'):
            continue
        name = 'FUSE_CLIP_ATO_RAIL' if ref.endswith('_1') else 'FUSE_CLIP_ATO'   # same part drawing; the rail one only carries the keep-out turned
        new = pcbnew.FootprintLoad(str(LIB), name); new.SetFPID(pcbnew.LIB_ID('board', name))
        new.SetReference(ref); new.SetValue(old.GetValue())
        for field in old.GetFields():
            if not field.IsReference() and not field.IsValue() and not new.HasField(field.GetName()):
                new.SetField(field.GetName(), field.GetText())
        new.SetPosition(old.GetPosition())
        turn = 180 if ref.endswith('_1') else 0                        # rail clip: closed back away from the fuse
        new.SetOrientationDegrees((old.GetOrientationDegrees() + turn) % 360)
        src = {p.GetNumber(): p for p in old.Pads()}
        for p in new.Pads():                       # net and the board's own copper settings (build_copper.py: zone-inherited, 1.5 mm spokes)
            q = src[p.GetNumber()]
            p.SetNet(q.GetNet()); p.SetLocalZoneConnection(q.GetLocalZoneConnection())
            p.SetLocalThermalSpokeWidthOverride(q.GetLocalThermalSpokeWidthOverride()); p.SetThermalGap(q.GetThermalGap())
            p.SetThermalSpokeAngleDegrees(q.GetThermalSpokeAngleDegrees())
        new.SetPath(old.GetPath())
        new.Reference().SetPosition(old.Reference().GetPosition()); new.Reference().SetVisible(old.Reference().IsVisible())
        new.Reference().SetLayer(old.Reference().GetLayer()); new.Reference().SetTextAngle(old.Reference().GetTextAngle())
        holes_old = sorted((p.GetPosition().x, p.GetPosition().y) for p in old.Pads())
        board.Remove(old); board.Add(new)
        holes_new = sorted((p.GetPosition().x, p.GetPosition().y) for p in new.Pads())
        assert holes_old == holes_new, (ref, holes_old, holes_new)
        done.append((ref, new.GetOrientationDegrees()))
    board.Save(str(path))
    print(path, len(done), 'clips:', ', '.join(f'{r} {a:.0f}' for r, a in sorted(done)))
