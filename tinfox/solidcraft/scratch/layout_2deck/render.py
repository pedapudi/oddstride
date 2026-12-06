"""Renders of the round-4 layout (two faces, no hat) from layout.json:
top face (top cover off), bottom face (pan off), side section with the top profile and the nose envelope.
Writes ../../renders/layout_2deck_{top,bottom,section}.png."""
import json, os
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

HERE = Path(__file__).resolve().parent
OUT = HERE.parent.parent / 'renders'
V = os.environ.get('VARIANT', ''); SUF = f'_{V}' if V else ''
L = json.loads((HERE / f'layout{SUF}.json').read_text())
BX, G = L['boxes'], L['growth']
DL, SW, CAN = G['DL'], G['swell_per_side'], G['roll_can_assumed']
FX1 = G['front_frame_inner_X'] + 13.0
COL = dict(logic='#3b6ea5', pdn='#b5523b', breakout6='#c9962c', breakout6_front='#c9962c', pdn2='#8a5a9e', opi='#4f8a5b')
INK = '#22262b'


def pbox(ax, b, ix, iy, **kw):
    a, c = b['a'], b['b']; ax.add_patch(Rectangle((a[ix], a[iy]), c[ix] - a[ix], c[iy] - a[iy], **kw))


def outline(ax):
    xs = [-145.45, -28, -28, -28 + DL, -28 + DL, FX1]
    ys = [97.9, 97.9, 97.9 + SW, 97.9 + SW, 97.9, 97.9]
    ax.plot(xs, ys, color=INK, lw=1.2); ax.plot(xs, [-y for y in ys], color=INK, lw=1.2)
    ax.plot([-145.45] * 2, [-97.9, 97.9], color=INK, lw=1.2); ax.plot([FX1] * 2, [-97.9, 97.9], color=INK, lw=1.2)
    for x0, x1 in ((-CAN['x1'], -CAN['x0']), (CAN['x0'] + DL, CAN['x1'] + DL)):
        for sy in (1, -1):
            ax.add_patch(Rectangle((x0, sy * 78 - CAN['r']), x1 - x0, 2 * CAN['r'], fc='#e6e2da', ec='#9a9488', lw=0.8, hatch='////'))
    ax.axvspan(-28, -28 + DL, color='#2a7f62', alpha=0.05)
    ax.text(-28 + DL / 2, -112, f'inserted section dL {DL:.1f}, skins +{SW:.1f}/side', color='#2a7f62', fontsize=7, ha='center')


def plan(up, fname, title):
    fig, ax = plt.subplots(figsize=(12, 7.6), dpi=150)
    outline(ax)
    for b in BX:
        k = b['kind']
        if k == 'frame': pbox(ax, b, 0, 1, fc='#8a8a8a', ec=INK, lw=0.5, alpha=0.5)
        if up and k in ('resistor', 'recv'): pbox(ax, b, 0, 1, fc='none', ec='#7a4b8c', lw=0.8, ls='-.')
        if not up and k == 'fan': pbox(ax, b, 0, 1, fc='#6b7d8f', ec=INK, lw=0.5, alpha=0.3)
        if k == 'module' and (b['a'][2] > 0) == up: pbox(ax, b, 0, 1, fc='none', ec='#5f6f7f', lw=1.1, ls='--')
        if up and k == 'rail': pbox(ax, b, 0, 1, fc='#9aa3ad', ec=INK, lw=0.5, alpha=0.35)
    if up:
        for pt in L.get('ports', []):
            ax.add_patch(plt.Circle((pt['x'], pt['y']), pt['d'] / 2, fc='none', ec='#b03a2e', lw=1.4))
            ax.text(pt['x'], pt['y'] - pt['d'], pt['n'].split(' (')[0], fontsize=6.5, color='#b03a2e', ha='center', va='top')
    if up:
        w = L['deck_window']
        ax.add_patch(Rectangle((w['x0'], w['y0']), w['x1'] - w['x0'], w['y1'] - w['y0'], fc='none', ec='#2a7f62', lw=1.5, ls='--'))
        ax.text(w['x0'] + 2, w['y1'] - 7, 'deck opening under the plain top cover (grade B)', fontsize=7.5, color='#2a7f62')
    keep = lambda b: b.get('board') in COL and ((b['b'][2] > 0) == up)
    for b in BX:
        if not keep(b): continue
        c = COL[b['board']]
        if b['kind'] == 'pcb': pbox(ax, b, 0, 1, fc=c, ec=INK, lw=1.0, alpha=0.18)
        elif b['kind'] == 'part':
            if b.get('ref') in ('sink', 'cooler') or 'fins' in b['n']: pbox(ax, b, 0, 1, fc='none', ec=c, lw=0.8, ls=':')
            else: pbox(ax, b, 0, 1, fc=c if b.get('user') else '#fff', ec=c, lw=0.5, alpha=0.85 if b.get('user') else 0.6)
        elif b['kind'] == 'hw' and 'head' in b['n']: pbox(ax, b, 0, 1, fc='#333', ec='none', alpha=0.7)
    for r in L['access']:
        if (r['face'] == 'top') != up: continue
        a = r['at']; cx, cy = (a[0] + a[3]) / 2, (a[1] + a[4]) / 2
        if r.get('service') == 'infrequent': continue
        if r['grade'] == 'B (hand)': ax.plot(cx, cy, marker='o', mfc='none', mec='#d08a1e', ms=9, mew=1.6)
        elif r['grade'] != 'B': ax.plot(cx, cy, marker='x', color='#b03a2e', ms=8, mew=2)
    lab = dict(logic='logic (face up)', opi='Orange Pi (inverted)', pdn='pdn core (face down)', breakout6='rear breakout (face down)',
               breakout6_front='front breakout (face down)', pdn2='pdn2 across (face up)')
    for b in BX:
        if b['kind'] == 'pcb' and keep(b):
            a, c = b['a'], b['b']
            ax.text((a[0] + c[0]) / 2, (a[1] + c[1]) / 2, lab[b['board']], ha='center', va='center', fontsize=8.5,
                    bbox=dict(fc='white', ec='none', alpha=0.75, pad=1.5))
    ax.set_xlim(-170, FX1 + 15); ax.set_ylim(-118, 118); ax.set_aspect('equal')
    ax.set_xlabel('X forward (mm)'); ax.set_ylabel('Y left (mm)')
    if not up: ax.invert_yaxis()
    ax.set_title(title, fontsize=11, loc='left')
    ax.text(-168, 112 if not up else -116, 'filled = user items; dotted = sinks/fins; black = screw heads; hatched = RS06 roll cans (assumed r 44);'
            ' orange ring = hand pass (frequent/unsure items); grey bands = accessory rails; red circles = cable ports', fontsize=7, color='#555')
    fig.tight_layout(); fig.savefig(OUT / fname.replace('.png', SUF + '.png')); plt.close(fig)


def section():
    fig, ax = plt.subplots(figsize=(13, 6.2), dpi=150)
    yc = 10.0
    for b in BX:
        if not (b['a'][1] <= yc <= b['b'][1]): continue
        k = b['kind']
        if k in ('pcb', 'plate', 'web', 'frame', 'deck', 'pan', 'recv', 'pack', 'fan', 'resistor', 'module'):
            pbox(ax, b, 0, 2, fc=COL.get(b.get('board'), '#c8ccd2'), ec=INK, lw=0.4, alpha=0.75 if k in ('pcb', 'plate', 'frame') else 0.4)
        elif k == 'part':
            pbox(ax, b, 0, 2, fc=COL.get(b.get('board'), '#999'), ec='none', alpha=0.35)
    tp = L['top_profile']
    xs = [p['x'][0] for p in tp] + [tp[-1]['x'][1]]
    ax.step(xs, [p['top_L2_build'] for p in tp] + [tp[-1]['top_L2_build']], where='post', color='#2a7f62', lw=1.8, label='top, L2 build')
    ax.step(xs, [p['highest_below_deck'] for p in tp] + [tp[-1]['highest_below_deck']], where='post', color='#b03a2e', lw=1.0, ls='--',
            label='highest item under the deck')
    # nose envelope ahead of the front frame: free |Y| >= 40 (an L2 with 2 mm walls) per Z, original X + dL
    N = np.load(HERE / 'nose.npz'); X, Z, w = N['X'] + DL, N['Z'], N['w']
    ok = w >= 40
    ax.contourf(X, Z, ok.T.astype(float), levels=[0.5, 1.5], colors=['#2a7f62'], alpha=0.12)
    ax.contour(X, Z, ok.T.astype(float), levels=[0.5], colors=['#2a7f62'], linewidths=0.8)
    ax.text(FX1 + 6, 130, 'free |Y| >= 40 clear of the\nfront legs (shaded)', fontsize=7, color='#2a7f62')
    ax.axvline(221.9 + DL, color='#9a9488', lw=0.8, ls=':'); ax.text(221.9 + DL + 2, -85, 'front hip axis', fontsize=7, color='#9a9488')
    ax.set_xlim(-170, 460); ax.set_ylim(-95, 200); ax.set_aspect('equal'); ax.legend(loc='upper left', fontsize=7)
    ax.set_xlabel('X forward (mm)'); ax.set_ylabel('Z up (mm)')
    ax.set_title(f'Section Y = {yc:.0f}: top face / board box / bottom face; top profile; nose space ahead of the front frame', fontsize=11, loc='left')
    fig.tight_layout(); fig.savefig(OUT / f'layout_2deck_section{SUF}.png'); plt.close(fig)


if __name__ == '__main__':
    plan(True, 'layout_2deck_top.png', 'Top face, top shell off (pdn2 across, logic forward, Orange Pi at +Y; rails with radio, antenna, GNSS)')
    plan(False, 'layout_2deck_bottom.png', 'Bottom face, bottom access panel off (rear breakout | core | front breakout), seen from below')
    section()
