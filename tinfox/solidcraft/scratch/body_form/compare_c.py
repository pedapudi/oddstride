"""v2 / v3 / v4 side compare: stacks the two near-orthographic side renders (snap.sh side view: target X 60 Z -60,
distance 12000, fov 0.062, 1440 x 920) and marks the hip-pitch axes, the face fronts and the crown top."""
import sys, math
from PIL import Image, ImageDraw, ImageFont
W, H = 1440, 920
s = 2 * 12000 * math.tan(0.031) / H                     # mm per pixel (vertical fov)
SGN = float(sys.argv[4])
px = lambda x: W / 2 + SGN * (x - 60) / s
pz = lambda z: H / 2 - (z + 60) / s
out = Image.new('RGB', (W, 3 * H), 'white'); f = ImageFont.load_default()
for row, (path, label, face, top) in enumerate(((sys.argv[1], 'v2 (previous): face X 241.8, head top Z 129.3', 241.8, 129.3),
                                                (sys.argv[2], 'v3: face X 310.5 (+69), crown Z 112, collar Z 117 (-12)', 310.5, 117.1),
                                                (sys.argv[5], 'v4: face top X %s (thigh disc front 265.9), closed graphite scoops' % sys.argv[6], float(sys.argv[6]), 117.1))):
    im = Image.open(path).convert('RGB'); d = ImageDraw.Draw(im)
    for x in (221.9, -221.9):
        d.line([(px(x), pz(0) - 260), (px(x), pz(0) + 300)], fill=(30, 90, 200), width=2)
        d.ellipse([px(x) - 7, pz(0) - 7, px(x) + 7, pz(0) + 7], outline=(30, 90, 200), width=3)
    d.line([(px(face), pz(-80)), (px(face), pz(160))], fill=(200, 60, 30), width=2)
    d.line([(px(265.9), pz(-80)), (px(265.9), pz(160))], fill=(20, 150, 60), width=1)
    d.line([(px(-260), pz(top)), (px(340), pz(top))], fill=(120, 120, 120), width=1)
    d.text((20, 20), label + '   blue: hip-pitch axes X +-221.9   red: face front   green: thigh disc front X 265.9', fill='black', font=f)
    out.paste(im, (0, row * H))
out.save(sys.argv[3])
