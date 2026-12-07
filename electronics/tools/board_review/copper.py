"""Copper views for the review page: one image per copper layer, seen from the top (not mirrored), so traces
can be followed and commented on. Each layer is plotted in black and white by kicad-cli (board area only), then
tinted over a dark ground: tracks, pads and vias bright, copper pours dim (plotted from a copy with the zones
removed, so a trace inside a pour reads as a trace), and the front silkscreen faint underneath for orientation.
The board outline is found from an Edge.Cuts-only plot, so part hotspots map onto these images.
Writes build/site/img/<board>_cu_<layer>.jpg and build/copper_<board>.json (layer list, image size, outline).
Run from render.sh after the review copies exist in build/boards."""
import json, re, subprocess, sys, io, os
from pathlib import Path
import cairosvg, pcbnew
from PIL import Image, ImageOps

A = Path(__file__).resolve().parent / 'build'
OUT = A / 'site/img'; OUT.mkdir(parents=True, exist_ok=True)
TMP = A / 'cu'; TMP.mkdir(exist_ok=True)
PXMM = 20                          # px per mm, enough to follow a 0.2 mm trace at the page's highest zoom
MARGIN = 12                        # px kept around the outline
GROUND, POUR, COPPER, SILK = (24, 23, 21), (82, 58, 38), (236, 170, 100), (96, 94, 88)

def plot(pcb, layers, name):
    svg = TMP / f'{name}.svg'
    subprocess.run(['kicad-cli', 'pcb', 'export', 'svg', '--mode-single', '--black-and-white', '--page-size-mode', '1',
                    '--exclude-drawing-sheet', '--drill-shape-opt', '2', '-l', layers, '-o', str(svg), str(pcb)],
                   check=True, capture_output=True)
    wmm = float(re.search(r'<svg[^>]*?width="([\d.]+)mm"', svg.read_text()).group(1))   # the same page for every layer
    png = cairosvg.svg2png(url=str(svg), output_width=round(wmm * PXMM), background_color='white')
    return ImageOps.invert(Image.open(io.BytesIO(png)).convert('L'))   # ink = 255

out = {}
for b in sys.argv[1:]:
    pcb = A / 'boards' / f'{b}.kicad_pcb'
    text = pcb.read_text()
    layers = [m for m in re.findall(r'\(\d+ "((?:F|B|In\d+)\.Cu)" signal\)', text)]
    order = ['F.Cu'] + sorted([l for l in layers if l.startswith('In')], key=lambda s: int(s[2:-3])) + ['B.Cu']
    brd = pcbnew.LoadBoard(str(pcb))
    for z in brd.Zones(): z.UnFill()                              # pours empty; removing zones crashes pcbnew on some boards
    bare = TMP / f'{b}_nozone.kicad_pcb'; brd.Save(str(bare))
    silk = plot(pcb, 'F.Silkscreen,Edge.Cuts', f'{b}_silk')
    e = plot(pcb, 'Edge.Cuts', f'{b}_edge').getbbox()             # outline in page pixels
    box = (e[0] - MARGIN, e[1] - MARGIN, e[2] + MARGIN, e[3] + MARGIN)
    silk = silk.crop(box)
    views = []
    for l in order:
        full = plot(pcb, f'{l},Edge.Cuts', f'{b}_{l}').crop(box)
        cu = plot(bare, f'{l},Edge.Cuts', f'{b}_{l}_bare').crop(box)
        im = Image.new('RGB', cu.size, GROUND)
        im.paste(Image.new('RGB', cu.size, SILK), mask=silk.point(lambda v: v * 0.6))
        im.paste(Image.new('RGB', cu.size, POUR), mask=full)
        im.paste(Image.new('RGB', cu.size, COPPER), mask=cu)
        f = f"{b}_cu_{l.replace('.', '')}.jpg"
        im.save(OUT / f, quality=88)
        views.append(dict(layer=l, src=f'img/{f}', w=im.width, h=im.height, x0=MARGIN, y0=MARGIN, x1=e[2] - e[0] + MARGIN - 1, y1=e[3] - e[1] + MARGIN - 1))
    out[b] = views
    print(b, [v['layer'] for v in views], views[0]['w'], views[0]['h'])
for b, v in out.items(): json.dump(v, open(A / f'copper_{b}.json', 'w'), indent=1)   # one file per board: runs go in parallel
