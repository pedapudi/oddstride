"""Renders from layout.json: top face (bay lid off), bottom face (pan off), sections, exploded block-out.
Writes ../../renders/layout_2deck_{top,bottom,section,exploded}.png."""
import json, math
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

HERE = Path(__file__).resolve().parent
OUT = HERE.parent.parent / 'renders'
L = json.loads((HERE / 'layout.json').read_text())
BX = L['boxes']
LID = json.loads((HERE / 'lidar.json').read_text()) if (HERE / 'lidar.json').exists() else None
COL = dict(logic='#3b6ea5', pdn='#b5523b', breakout6='#c9962c', breakout6_front='#c9962c', pdn2='#8a5a9e', opi='#4f8a5b',
           fence='#9aa3ad', hat='#c8ccd2', module='#5f6f7f', frame='#8a8a8a', plate='#c8ccd2', web='#a9aeb5',
           fan='#6b7d8f', resistor='#7a4b8c', pack='#d9d4c7', recv='#bdb6a5', deck='#c8ccd2', pan='#c8ccd2')
INK = '#22262b'


def pbox(ax, b, ix, iy, **kw):
    a, c = b['a'], b['b']
    ax.add_patch(Rectangle((a[ix], a[iy]), c[ix] - a[ix], c[iy] - a[iy], **kw))


def motors(ax, plan=True, ix=0, iy=1, xcut=None):
    for sx in (1, -1):
        for sy in (1, -1):
            x0, x1 = sorted((sx * 97.9, sx * 143.4))
            if plan:
                ax.add_patch(Rectangle((x0, sy * 78 - 39.2), x1 - x0, 78.4, fc='#e6e2da', ec='#9a9488', lw=0.8, hatch='////'))
            elif xcut is not None and x0 <= xcut <= x1:
                ax.add_patch(Circle((sy * 78, 0), 39.2, fc='#e6e2da', ec='#9a9488', lw=0.8, hatch='////'))


def legfree(ax, z):
    F = np.load(HERE / 'freebay.npz'); X, Z, w = F['X'], F['Z'], F['w78']
    k = int(np.argmin(np.abs(Z - z))); y = np.minimum(w[:, k], 110)
    ax.plot(X, y, color='#b03a2e', lw=1, ls='--'); ax.plot(X, -y, color='#b03a2e', lw=1, ls='--')
    ax.text(100, min(y.min(), 104) + 2, f'leg sweep limit, Z {Z[k]:.0f} (guard 5.25)', color='#b03a2e', fontsize=6.5, ha='right')


def plan(face, fname, title, ax=None, fig=None):
    own = ax is None
    if own: fig, ax = plt.subplots(figsize=(11, 8.2), dpi=150)
    ax.add_patch(Rectangle((-145.45, -97.9), 290.9, 195.8, fc='none', ec=INK, lw=1.2))
    for b in BX:
        if b['kind'] == 'frame': pbox(ax, b, 0, 1, fc=COL['frame'], ec=INK, lw=0.6, alpha=0.6)
    motors(ax)
    up = face == 'top'
    keep = lambda b: b['board'] and not b.get('hat') and ((b['b'][2] > 0) == up or (b['board'] == 'opi' and up))
    if up:
        for b in BX:
            if b['kind'] == 'recv': pbox(ax, b, 0, 1, fc='none', ec='#8c8370', lw=1.0, ls='-.')
            if b['kind'] == 'resistor': pbox(ax, b, 0, 1, fc=COL['resistor'], ec=INK, lw=0.6, alpha=0.7)
        ax.text(-95, 80, 'receiver above (no hand access)', fontsize=7, color='#8c8370', ha='center')
        w = dict(x0=-26.0, x1=128.0, y0=-92.0, y1=92.0)
        ax.add_patch(Rectangle((w['x0'], w['y0']), w['x1'] - w['x0'], w['y1'] - w['y0'], fc='none', ec='#2a7f62', lw=1.6, ls='--'))
        ax.text(w['x0'] + 2, w['y1'] - 6, 'deck opening (hat opened: grade B)', fontsize=7.5, color='#2a7f62')
        xs = [f[0] for f in L['fence']] + [L['fence'][-1][1]]; ys = [f[2] for f in L['fence']] + [L['fence'][-1][2]]
        ax.step(xs, ys, where='post', color='#5c6670', lw=1.0); ax.step(xs, [-v for v in ys], where='post', color='#5c6670', lw=1.0)
        ax.axvline(-28, color='#8c8370', lw=0.8, ls=':'); ax.text(-29, -94, 'pack front X -28', fontsize=6.5, rotation=90, va='bottom', ha='right', color='#8c8370')
        legfree(ax, 38)
    else:
        for b in BX:
            if b['kind'] == 'fan': pbox(ax, b, 0, 1, fc=COL['fan'], ec=INK, lw=0.6, alpha=0.35)
        legfree(ax, -58)
    for b in BX:
        if not keep(b): continue
        c = COL.get(b['board'], '#999')
        if b['kind'] == 'pcb': pbox(ax, b, 0, 1, fc=c, ec=INK, lw=1.0, alpha=0.18)
        elif b['kind'] == 'part':
            if 'sink' in b['n'] or 'cooler' in b['n']:
                pbox(ax, b, 0, 1, fc='none', ec=c, lw=0.8, ls=':')
            else:
                pbox(ax, b, 0, 1, fc=c if b['user'] else '#ffffff', ec=c, lw=0.5, alpha=0.85 if b['user'] else 0.6)
    acc = {(r['board'], r['ref']): r for r in L['access']}
    for (bd, ref), r in acc.items():
        if r['face'] == 'hat' or (r['face'] == 'top') != up: continue
        a = r['at']; cx, cy = (a[0] + a[3]) / 2, (a[1] + a[4]) / 2
        if r['grade'] != 'B':
            ax.plot(cx, cy, marker='x', color='#b03a2e', ms=8, mew=2)
    lab = {'logic': 'logic (face up)', 'opi': 'Orange Pi (inverted)', 'pdn': 'pdn core (face down)', 'breakout6': 'breakout6 rear (face down)',
           'pdn2': 'pdn2 (hung, parts down)', 'breakout6_front': 'breakout6 front (hung)'}
    for b in BX:
        if b['kind'] == 'pcb' and keep(b):
            a, c = b['a'], b['b']
            ax.text((a[0] + c[0]) / 2, (a[1] + c[1]) / 2, lab[b['board']], ha='center', va='center', fontsize=9, color=INK,
                    bbox=dict(fc='white', ec='none', alpha=0.75, pad=1.5))
    ax.set_xlim(-170, 160); ax.set_ylim(-112, 112); ax.set_aspect('equal')
    ax.set_xlabel('X forward (mm)'); ax.set_ylabel('Y left (mm)')
    if not up: ax.invert_yaxis()
    ax.set_title(title, fontsize=11, loc='left')
    ax.text(-168, -108 if up else 108, 'filled = user items (fuses, plugs, switches); white = other parts; dotted = sinks; hatched = roll motors; x = not B',
            fontsize=7, color='#555')
    if own: fig.tight_layout(); fig.savefig(OUT / fname); plt.close(fig)


def bay(ax):
    """Peripheral bay in plan (closed): fence, hat outline, boards hung under the hat, sub-GHz module, C1 on top."""
    xs = [f[0] for f in L['fence']] + [L['fence'][-1][1]]; ys = [f[2] for f in L['fence']] + [L['fence'][-1][2]]
    ax.step(xs, ys, where='post', color='#5c6670', lw=1.2); ax.step(xs, [-v for v in ys], where='post', color='#5c6670', lw=1.2)
    ax.plot([xs[-1], xs[-1]], [-ys[-1], ys[-1]], color='#5c6670', lw=1.2)
    for b in BX:
        if b['kind'] == 'pack': pbox(ax, b, 0, 1, fc=COL['pack'], ec='#8c8370', lw=0.6, alpha=0.5)
    motors(ax)
    for b in BX:
        if not b.get('hat') and b['kind'] != 'module': continue
        c = COL.get(b['board'] or b['kind'], '#999')
        if b['kind'] == 'pcb': pbox(ax, b, 0, 1, fc=c, ec=INK, lw=1.0, alpha=0.18)
        elif b['kind'] == 'part' and b['board']:
            if b['n'] == 'pdn2:plate': pbox(ax, b, 0, 1, fc='none', ec=c, lw=0.8, ls=':')
            else: pbox(ax, b, 0, 1, fc=c if b['user'] else '#ffffff', ec=c, lw=0.5, alpha=0.85 if b['user'] else 0.6)
        elif b['kind'] == 'module':
            pbox(ax, b, 0, 1, fc='none', ec=COL['module'], lw=1.2, ls='-' if 'C1' in b['n'] else '--')
            a, e = b['a'], b['b']
            ax.text((a[0] + e[0]) / 2, (a[1] + e[1]) / 2, 'C1 on hat top' if 'C1' in b['n'] else 'sub-GHz\n(on +Y fence)', fontsize=6.5,
                    ha='center', va='center', color=COL['module'])
    for nm, t in (('pdn2', 'pdn2 (hung, parts down)\nplate fins along Y'), ('breakout6_front', 'breakout6 front\n(hung, parts down)')):
        b = next(b for b in BX if b['kind'] == 'pcb' and b['board'] == nm); a, e = b['a'], b['b']
        ax.text((a[0] + e[0]) / 2, (a[1] + e[1]) / 2, t, ha='center', va='center', fontsize=8.5, bbox=dict(fc='white', ec='none', alpha=0.75, pad=1.5))
    ax.plot([-28, -28], [-96, 96], color='#b03a2e', lw=2.0); ax.text(-30, 0, 'hinge (top rear edge): hat opens 90 deg up and back', rotation=90,
                                                                   fontsize=7, color='#b03a2e', ha='right', va='center')
    ax.add_patch(Rectangle((143.45, -15), 2, 30, fc='#2a7f62', ec='none')); ax.text(147, 18, 'neck grommet\n30 x 15', fontsize=6.5, color='#2a7f62')
    for y0, y1 in ((-96, -72), ):
        ax.add_patch(Rectangle((-26, y0), 75, y1 - y0, fc='none', ec='#2a7f62', lw=1, ls='--'))
    ax.text(12, -101, 'bay outlet strip to the plenum', fontsize=6.5, color='#2a7f62', ha='center')
    ax.annotate('', xy=(10, -60), xytext=(10, 85), arrowprops=dict(arrowstyle='->', color='#2a7f62', lw=1.2))
    ax.text(14, 88, '+Y fence vents (beside pdn2 only)', fontsize=6.5, color='#2a7f62')
    for r in L['access']:
        if r['face'] == 'hat' and r['grade'] != 'B':
            a = r['at']; ax.plot((a[0] + a[3]) / 2, (a[1] + a[4]) / 2, marker='x', color='#b03a2e', ms=8, mew=2)
    ax.set_xlim(-170, 160); ax.set_ylim(-112, 112); ax.set_aspect('equal'); ax.set_xlabel('X forward (mm)'); ax.set_ylabel('Y left (mm)')
    ax.set_title(f"Peripheral bay, hat closed, looking down through the hat (top Z {L['bay']['hat_top']:.1f}, {L['bay']['bay_h']:.1f} above the deck)",
                 fontsize=10, loc='left')


def section():
    fig, axs = plt.subplots(2, 1, figsize=(11, 9), dpi=150)
    # XZ at Y = 10 (through logic, core, breakout)
    ax = axs[0]; yc = 10.0
    for b in BX:
        a, c = b['a'], b['b']
        if not (a[1] <= yc <= c[1]): continue
        k = b['kind']; col = COL.get(b['board'] or k, '#bbb')
        if k in ('pcb', 'part', 'plate', 'web', 'frame', 'deck', 'pan', 'recv', 'pack', 'fan', 'resistor', 'fence', 'hat', 'module'):
            pbox(ax, b, 0, 2, fc=col, ec=INK, lw=0.4, alpha=0.8 if k in ('pcb', 'plate', 'frame', 'hat') else 0.45)
    hx, hz = -28.0, L['bay']['hat_top']
    for th in (90,):
        for b in BX:
            if not b.get('hat') or not (b['a'][1] <= yc <= b['b'][1]) or b['kind'] not in ('pcb', 'hat'): continue
            P = np.array([(x - hx, z - hz) for x in (b['a'][0], b['b'][0]) for z in (b['a'][2], b['b'][2])]); t = math.radians(th)
            X = hx + P[:, 0] * math.cos(t) - P[:, 1] * math.sin(t); Z = hz + P[:, 0] * math.sin(t) + P[:, 1] * math.cos(t)
            ax.add_patch(Rectangle((X.min(), Z.min()), X.max() - X.min(), Z.max() - Z.min(), fc='none', ec='#b03a2e', lw=0.6, ls='--'))
    ax.text(-20, 280, 'hat opened 90 deg (dashed)', fontsize=7, color='#b03a2e')
    ax.set_title('Section Y = 10: hat with pdn2 + front breakout hung under it / deck / top face (logic) / board box / bottom face / pan',
                 fontsize=9, loc='left')
    ax.set_xlim(-170, 160); ax.set_ylim(-70, 300); ax.set_aspect('equal'); ax.set_xlabel('X'); ax.set_ylabel('Z')
    # YZ at X = 40 (fans, logic, Orange Pi, core, motor silhouettes)
    ax = axs[1]; xc = 40.0
    for b in BX:
        a, c = b['a'], b['b']
        if not (a[0] <= xc <= c[0]): continue
        k = b['kind']; col = COL.get(b['board'] or k, '#bbb')
        if k in ('pcb', 'part', 'plate', 'web', 'frame', 'deck', 'pan', 'recv', 'pack', 'fan', 'resistor', 'fence', 'hat', 'module'):
            pbox(ax, b, 1, 2, fc=col, ec=INK, lw=0.4, alpha=0.8 if k in ('pcb', 'plate', 'hat') else 0.45)
    for s in (1, -1):
        ax.add_patch(Circle((s * 78, 0), 39.2, fc='none', ec='#9a9488', lw=0.8, ls=':'))
    ax.annotate('', xy=(-95, 0), xytext=(95, 0), arrowprops=dict(arrowstyle='->', color='#2a7f62', lw=1.4))
    ax.text(0, 3, 'air: +Y inlet -> top band, back channels, box duct, bottom band -> -Y fans', color='#2a7f62', fontsize=7.5, ha='center')
    ax.annotate('', xy=(-80, 66), xytext=(80, 66), arrowprops=dict(arrowstyle='->', color='#2a7f62', lw=1.2))
    ax.text(0, 100, 'bay: +Y fence vents -> pdn2 fins (under the hat) and parts -> outlet strip -> plenum', color='#2a7f62', fontsize=7.5, ha='center')
    ax.plot([-97.9, -97.9, 97.9, 97.9], [-62.2, 52.4, 52.4, -62.2], color=INK, lw=0.8)
    ax.set_title('Section X = 40, looking forward (roll motor silhouettes dotted, at X > 97.9 only)', fontsize=9, loc='left')
    ax.set_xlim(-110, 110); ax.set_ylim(-70, 110); ax.set_aspect('equal'); ax.set_xlabel('Y'); ax.set_ylabel('Z')
    fig.tight_layout(); fig.savefig(OUT / 'layout_2deck_section.png'); plt.close(fig)


def exploded():
    fig = plt.figure(figsize=(11, 9), dpi=150); ax = fig.add_subplot(111, projection='3d')
    def dz(b):
        k, n = b['kind'], b['n']
        if b.get('hat'): return 230
        if k in ('deck', 'fence') or (k == 'module' and not b.get('hat')): return 140
        if k in ('pack', 'recv'): return 150
        if b['board'] in ('logic', 'opi'): return 70
        if k == 'plate' and n.startswith('Upper'): return 30
        if k == 'plate' and n.startswith('Lower'): return -30
        if b['board'] in ('pdn', 'breakout6'): return -70
        if k == 'pan': return -120
        return 0
    for b in BX:
        k = b['kind']
        if k == 'part' and not (b['user'] or 'sink' in b['n'] or 'cooler' in b['n']): continue
        if k in ('pack',): continue
        a, c = np.array(b['a']), np.array(b['b']); o = dz(b)
        a = a + [0, 0, o]; c = c + [0, 0, o]
        v = np.array([[a[0], a[1], a[2]], [c[0], a[1], a[2]], [c[0], c[1], a[2]], [a[0], c[1], a[2]],
                      [a[0], a[1], c[2]], [c[0], a[1], c[2]], [c[0], c[1], c[2]], [a[0], c[1], c[2]]])
        f = [[v[i] for i in q] for q in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (0, 3, 7, 4))]
        col = COL.get(b['board'] or k, '#bbb')
        ax.add_collection3d(Poly3DCollection(f, fc=col, ec=INK, lw=0.15, alpha=0.9 if k in ('pcb', 'part') else 0.35))
    ax.set_xlim(-150, 150); ax.set_ylim(-110, 110); ax.set_zlim(-190, 380)
    ax.set_box_aspect((300, 220, 570)); ax.view_init(22, -58); ax.set_axis_off()
    ax.set_title('Exploded block-out: hat with pdn2, front breakout and C1 / deck and bay fence (sub-GHz module) / top face:\n'
                 'logic + Orange Pi / board box: upper plate, perforated webs, lower plate / bottom face: core + rear breakout / pan',
                 fontsize=9, loc='left')
    fig.tight_layout(); fig.savefig(OUT / 'layout_2deck_exploded.png'); plt.close(fig)


if __name__ == '__main__':
    fig, axs = plt.subplots(2, 1, figsize=(11, 15.5), dpi=150)
    bay(axs[0]); plan('top', None, 'Top face below the deck, hat opened (looking down)', ax=axs[1], fig=fig)
    fig.tight_layout(); fig.savefig(OUT / 'layout_2deck_top.png'); plt.close(fig)
    plan('bottom', 'layout_2deck_bottom.png', 'Bottom face, belly pan off (looking up; Y mirrored)')
    section(); exploded()
    print('ok')
