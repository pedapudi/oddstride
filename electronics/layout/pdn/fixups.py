#!/usr/bin/env python3
"""Board 1 motor core: post-route fix-ups on the routed board (no track changes).
- Same-net overlapping region zones get distinct priorities (as copper.py now builds them).
- THT pads whose thermal spokes are cut by tracks are joined solid (board-level pad override, library unchanged)."""
import sys
from pathlib import Path
E = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(E / 'tools'))
from common import *  # noqa
SOLID = [('XF_AUX_2', '1'), ('SW_ONBOARD_ARM', '3'), ('SW_ONBOARD_ARM', 'SH'), ('J_LINK', '12')]   # SH: In4 +5V_PRI pour leaves one GND spoke
c = Contract(E / 'pdn'); b = pcb.LoadBoard(str(c.pcb))
for z in b.Zones():
    if z.GetIsRuleArea(): continue
    bb = z.GetBoundingBox(); x0, y0 = mm(bb.GetX()), mm(bb.GetY())
    if z.GetNetname() == 'VBUS_MOTOR' and abs(x0 - 45.0) < .01 and abs(y0 - 13.75) < .01: z.SetAssignedPriority(4)
    if z.GetNetname() == 'VBAT_PROT' and abs(x0 - 90.9) < .01 and abs(y0 - 85.0) < .01: z.SetAssignedPriority(1)
fps = {f.GetReference(): f for f in b.GetFootprints()}
for r, n in SOLID:
    for p in fps[r].Pads():
        if p.GetNumber() == n: p.SetLocalZoneConnection(pcb.ZONE_CONNECTION_FULL)
fill(b); pcb.SaveBoard(str(c.pcb), b); print('fixups applied')
