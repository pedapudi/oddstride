"""Outlets named after a device get a label with the voltage and the current a user can rely on (D105). Port-type
labels (FAN, USB, LINK, 12V IN, 12V EXT) stay; a wrong current figure is corrected and a repeated line removed.

Rerunnable from electronics/: rewrites the silk text of the adopted logic and pdn2 boards, starting each time from
the copy saved before the first run (tools/out/<board>/superseded/before-silk-ratings/), then moves the changed
logic labels clear of parts with layout/logic/label_spots.py. Each current is the guaranteed (lowest) limit of the
part that protects the outlet:
- logic Jetson outlet: U_EFUSE_ORIN, 3.93 to 5.04 A (D93), so "12V 3.9A"; its fuse label reads "10A FUSE".
- logic Orange Pi USB-C port: U_EFUSE_SBC_HDR, 5 V 3 A; "HOST" because this port is the USB hub's upstream port.
- pdn2 link power plug: about 9 A, the 240 W supply at the lowest pack voltage (pdn2/switch_ratings.csv); the
  old "20 A" was above the 15 A plug (D46).
- pdn2 logic outlet: "12 V LOGIC" repeated the "12 V TO LOGIC" line above it.
"""
import re
import shutil
from pathlib import Path

E = Path(__file__).resolve().parents[1]
LABELS = {
    'logic': {'JETSON': '12V 3.9A', '10A JETSON': '10A FUSE', 'SBC': 'HOST 5V 3A'},
    'pdn2': {'LINK PWR  20 A': 'LINK PWR 9A', '12 V LOGIC': None},
}


def block_end(t, s):
    depth, j, q = 0, s, False
    while True:
        c = t[j]
        if c == '"' and t[j - 1] != '\\':
            q = not q
        elif not q:
            depth += c == '('
            depth -= c == ')'
            if depth == 0:
                return j + 1
        j += 1


for board, table in LABELS.items():
    path = E / 'tools/out' / board / f'{board}.kicad_pcb'
    keep = E / 'tools/out' / board / 'superseded' / 'before-silk-ratings' / path.name
    if not keep.exists():
        keep.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, keep)
    t = keep.read_text()                      # always start from the board before this script
    for old, new in table.items():
        hits = [m.start() for m in re.finditer(r'\(gr_text "' + re.escape(old) + '"', t)]
        if not hits:
            print(board, 'not found (already done?):', old)
            continue
        assert len(hits) == 1, (board, old, len(hits))
        s = hits[0]
        if new is None:                       # a second line that repeats the first: remove it
            ls = t.rfind('\n', 0, s)
            t = t[:ls] + t[block_end(t, s):]
        else:
            t = t[:s] + f'(gr_text "{new}"' + t[s + len(f'(gr_text "{old}"'):]
        print(board, repr(old), '->', repr(new))
    path.write_text(t)

import subprocess, sys
subprocess.run([sys.executable, str(E / 'layout/logic/label_spots.py'), str(E / 'tools/out/logic/logic.kicad_pcb'),
                'HOST 5V 3A@3.0,28.4'], check=True, cwd=E / 'layout/logic')
