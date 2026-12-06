"""Round 2b check: can pdn2 lie flat along X in the box middle band (Z -27.85..18.9) if the core moves in -Y?
Two conditions, both from fixed geometry (no search):
 A. Strip: +Y strip between the core sink (Y top 40 - d) + 3 and the +Y web inner face (93.5) must hold the 76 board.
    d is limited by the core J_LINK aisle (mates -Y, 25 mm) reaching the side skin: d <= 8.2.
 B. Plug run: 25 + 146 + 32 = 203 > 194.8, the motor-free length at |Y| > 38.8 (cans at |X| >= 97.9, 0.5 access gap).
    So one plug end must pass between the cans, inside |Y| < 38.8 at the plug height (Z ~0), plug column and both
    10 mm finger pads included; the board then straddles Y 0, where the core sink (and the logic sink) are.
Writes mid_check.json and ../../renders/layout_2deck_mid_top.png (diagnostic plan of the band at Z 0)."""
import json, math
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
HERE = Path(__file__).resolve().parent
L = json.loads((HERE / 'layout.json').read_text()); BX = {b['n']: b for b in L['boxes']}
WEB_IN, GAP, PAD = 93.5, 3.0, 10.0
can_free = 78 - 39.2                                         # |Y| free between the cans at Z 0
j = BX['pdn:J_LINK']; d_max = 97.9 + (j['a'][1] - 25.0)     # core J_LINK aisle end to the skin
sink_top = 40.0
strip = WEB_IN - (sink_top - d_max + GAP)
run, free_len = 25 + 146 + 32, 2 * (97.9 - 0.5)
ends = {'J_LINK end': (32, 68), 'XT60 + XT30 end': (0.6, 57)}
need = {k: (b - a) + 2 * PAD for k, (a, b) in ends.items()}
res = dict(d_max=round(d_max, 1), strip_at_d_max=round(strip, 1), board=76, strip_short=round(76 - strip, 1),
           d_needed=round(76 - (WEB_IN - sink_top - GAP), 1), plug_run=run, motor_free_len=free_len,
           between_cans_width=round(2 * can_free, 1), end_column_need=need,
           verdict='no: the strip needs d >= 25.5 (allowed 8.2), and a plug end must pass between the cans at |Y| < 38.8, '
                   'which puts the board across Y 0 where the core sink is')
(HERE / 'mid_check.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))

fig, ax = plt.subplots(figsize=(11, 8.2), dpi=150)
for sx in (1, -1):
    for sy in (1, -1):
        x0, x1 = sorted((sx * 97.9, sx * 143.4))
        ax.add_patch(Rectangle((x0, sy * can_free if sy > 0 else -117), x1 - x0, 117 - can_free, fc='#e6e2da', ec='#9a9488', hatch='////'))
ax.add_patch(Rectangle((-94.9, -70), 189.8, 165, fc='none', ec='#5c6670', lw=1.2))
for sx in (1, -1): ax.add_patch(Rectangle((min(sx * 94.9, sx * 132.45), -35), 37.55, 70, fc='none', ec='#5c6670', lw=0.8, ls=':'))
for d, ls in ((0, '-'), (d_max, '--')):
    ax.add_patch(Rectangle((9.9, -21 - d), 58, 61, fc='#b5523b' if d == 0 else 'none', ec='#b5523b', alpha=0.35 if d == 0 else 1, ls=ls))
ax.text(39, 10, 'core sink\n(solid d=0, dashed d=8.2)', ha='center', fontsize=7)
lb = BX['logic:sink']; ax.add_patch(Rectangle((lb['a'][0], lb['a'][1]), lb['b'][0] - lb['a'][0], lb['b'][1] - lb['a'][1], fc='none', ec='#3b6ea5', ls=':'))
y0 = sink_top - d_max + GAP
ax.add_patch(Rectangle((-73, y0), 146, 76, fc='#8a5a9e', alpha=0.25, ec='#8a5a9e'))
ax.add_patch(Rectangle((-73, WEB_IN), 146, y0 + 76 - WEB_IN, fc='none', ec='#b03a2e', hatch='xx'))
ax.text(0, y0 + 30, f'pdn2 76 x 146 on the widest +Y strip ({strip:.1f} at d = 8.2):\n{76 - strip:.1f} mm past the +Y web', ha='center', fontsize=8)
for x0, x1 in ((-98, -73), (73, 105)):
    ax.add_patch(Rectangle((x0, y0), x1 - x0, 76, fc='none', ec='#b03a2e', ls='--'))
ax.text(101, y0 + 80, 'plug aisles past the motor guard\nmust be inside |Y| < 38.8', fontsize=7, color='#b03a2e', ha='center')
ax.set_xlim(-150, 150); ax.set_ylim(-110, 125); ax.set_aspect('equal'); ax.set_xlabel('X forward'); ax.set_ylabel('Y left')
ax.set_title('Middle band at Z 0 (looking down): why pdn2 cannot lie along X with the core shifted in -Y', fontsize=10, loc='left')
fig.tight_layout(); fig.savefig(HERE.parent.parent / 'renders' / 'layout_2deck_mid_top.png'); plt.close(fig)
