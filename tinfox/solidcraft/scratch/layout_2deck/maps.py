"""Per-board height field and user-item map (board-local, component side), 5 mm cells, for nesting decisions."""
import json, re, numpy as np
B = json.load(open(__import__('pathlib').Path(__file__).resolve().parent / 'boards.json'))
USER = re.compile(r'^(F_(?!AUX_5V)|J_|P_|SW_)|XIAO_Socket_2x7')
def is_user(p): return bool(USER.search(p['ref']) or USER.search(p['fp'])) and 'Row_Assembly' not in p['fp']
def box(p):
    x0, y0, x1, y1 = p['box']
    # degenerate courtyards of posts (Ø12 lug) and fuse bodies (19.1 x 5.1) only; small SMD parts keep their own courtyard
    # (round 2 fix: the old test also gave every 0603/0805 part a 12 x 12 box)
    post = 'M5_STANDOFF' in p['fp'] or p['ref'].startswith('P_')
    if (x1 - x0 < 3 or y1 - y0 < 3) and (post or 'FUSE_ATO_BODY' in p['fp']):
        cx, cy = p['c']
        if 'FUSE_ATO_BODY' in p['fp']:
            a = abs(p['rot']) % 180; hx, hy = (9.55, 2.55) if a == 0 else (2.55, 9.55)
        else: hx = hy = 6.
        return cx - hx, cy - hy, cx + hx, cy + hy
    return x0, y0, x1, y1
if __name__ == '__main__':
    for b, v in B.items():
        W, H = v['size']; nx, ny = int(np.ceil(W / 5)), int(np.ceil(H / 5))
        hm = np.zeros((ny, nx)); um = np.zeros((ny, nx), bool)
        for p in v['parts']:
            x0, y0, x1, y1 = box(p)
            i0, i1 = max(0, int(x0 // 5)), min(nx, int(np.ceil(x1 / 5))); j0, j1 = max(0, int(y0 // 5)), min(ny, int(np.ceil(y1 / 5)))
            hm[j0:j1, i0:i1] = np.maximum(hm[j0:j1, i0:i1], p['h'])
            if is_user(p): um[j0:j1, i0:i1] = True
        print(f'== {b} {W}x{H}  (rows y top->bottom, 5 mm; digit = height/2.5 capped 9, U = user item)')
        for j in range(ny - 1, -1, -1):
            print(f'{j*5:4d} ' + ''.join('U' if um[j, i] else str(min(9, int(hm[j, i] / 2.5))) for i in range(nx)))
