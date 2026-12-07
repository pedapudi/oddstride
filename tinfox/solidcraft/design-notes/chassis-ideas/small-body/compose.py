"""Comparison sheets: all forms in the same views and scale; old wide body against the new narrow body."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from render import render_file
HERE = Path(__file__).resolve().parent
K = 0.62
VIEWS = ('iso', 'side', 'front')
def row(paths):
    ims = [render_file(p, K) for p in paths]
    return ims
def sheet(rows, out, labels):
    grid = [row(r) for r in rows]
    colw = [max(g[c].width for g in grid) for c in range(len(VIEWS))]
    rowh = [max(i.height for i in g) for g in grid]
    lab = 26
    W, H = sum(colw), sum(rowh) + lab * len(grid)
    c = Image.new('RGB', (W, H), (250, 249, 246))
    d = ImageDraw.Draw(c)
    try:
        f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 17)
    except OSError:
        f = ImageFont.load_default()
    y = 0
    for g, h, t in zip(grid, rowh, labels):
        d.rectangle((0, y, W, y + lab), fill=(228, 233, 230))
        d.text((10, y + 4), t, fill=(35, 58, 59), font=f)
        x = 0
        for im, w in zip(g, colw):
            c.paste(im, (x, y + lab)); x += w
        y += h + lab
    c.save(out)
forms = [('crown', 'Crowned shoulders'), ('keel', 'Continuous keel'), ('shoulder', 'Shoulder extension'),
         ('tube_half', 'Tube body, outer-half tubes (229 wide at the tubes)'),
         ('tube_full', 'Tube body, full tubes (boards do not fit: red)')]
sheet([[HERE / f'form_{k}_{v}.svg' for v in VIEWS] for k, _ in forms], HERE / 'forms_compare.png',
      [f'{t}  ·  same internals, roof 76, all views at one scale' for _, t in forms])
sheet([[HERE.parent / f'form_crown_{v}.svg' for v in VIEWS], [HERE / f'form_crown_{v}.svg' for v in VIEWS]],
      HERE / 'crown_old_vs_new.png',
      ['Crowned shoulders, earlier wide body: 200.6 wide, roof 88, belly -76.6 (164.6 tall)',
       'Crowned shoulders, small body: 138.8 wide, roof 76, belly -50.5 (126.5 tall), same scale'])
