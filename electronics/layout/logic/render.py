"""Render the logic board at high resolution and crop windows given in board millimetres.
usage: render.py OUTDIR [--layers L] [--tag T] [--win x0,y0,x1,y1 ...] [--pcb FILE]"""
import sys, subprocess, argparse
from pathlib import Path
sys.path.insert(0, '/home/sunil/git/oddstride/electronics/tools')
import pcbnew
import cairosvg
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--layers', default='F.Cu,F.Fab,F.CrtYd,Edge.Cuts')
ap.add_argument('--tag', default='view'); ap.add_argument('--win', nargs='*', default=[]); ap.add_argument('--pcb', default='/home/sunil/git/oddstride/electronics/tools/out/logic/logic.kicad_pcb')
ap.add_argument('--width', type=int, default=4000)
a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
svg = out/f'{a.tag}.svg'; png = out/f'{a.tag}.png'
subprocess.run(['kicad-cli', 'pcb', 'export', 'svg', '--layers', a.layers, '--mode-single', '--page-size-mode', '2', '--exclude-drawing-sheet', '-o', str(svg), a.pcb], check=True, capture_output=True)
cairosvg.svg2png(url=str(svg), write_to=str(png), output_width=a.width, background_color='white')
b = pcbnew.LoadBoard(a.pcb); bb = b.ComputeBoundingBox(False)
x0, y0, x1, y1 = [v/1e6 for v in (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom())]
im = Image.open(png); W, H = im.size; sx = W/(x1-x0); sy = H/(y1-y0)
for i, w in enumerate(a.win):
    u0, v0, u1, v1 = map(float, w.split(','))
    im.crop((int((u0-x0)*sx), int((v0-y0)*sy), int((u1-x0)*sx), int((v1-y0)*sy))).save(out/f'{a.tag}-w{i+1}.png')
print(png, W, H, 'bbox', round(x0, 2), round(y0, 2), round(x1, 2), round(y1, 2))
