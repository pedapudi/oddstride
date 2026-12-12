"""v4 vs v5 block-out side compare (snap.sh side view: target X 60 Z -60, distance 12000, fov 0.062, 1440 x 920), plus the
v5 block-out in the belly rest. Marks the front hip-pitch axis, the thigh disc front, the cap rear face and each face front."""
import math
from PIL import Image, ImageDraw, ImageFont
W, H = 1440, 920; s = 2 * 12000 * math.tan(0.031) / H
px = lambda x: W / 2 + (x - 60) / s; pz = lambda z: H / 2 - (z + 60) / s
R = '../../renders/'
rows = ((R + 'body_form_v4_side.png', 'v4: face top X 264.7, camera box over the front legs (lens Z 76)', 264.7),
        (R + 'head_v5_quick_side.png', 'v5 block-out: face X 308.6 (+43.9), lens Z 36, cap rear X 272, crown 112 sloping to 96 at the face', 308.6),
        (R + 'head_v5_quick_belly_side.png', 'v5 block-out, belly rest (roll +60, hip +80, knee -154): front legs folded back behind the cap', 308.6))
f = ImageFont.load_default(); out = Image.new('RGB', (W, 3 * H), 'white')
for i, (p, label, face) in enumerate(rows):
    im = Image.open(p).convert('RGB'); d = ImageDraw.Draw(im)
    d.line([(px(221.9), pz(0) - 260), (px(221.9), pz(0) + 300)], fill=(30, 90, 200), width=2)
    d.ellipse([px(221.9) - 7, pz(0) - 7, px(221.9) + 7, pz(0) + 7], outline=(30, 90, 200), width=3)
    d.line([(px(265.9), pz(-80)), (px(265.9), pz(160))], fill=(20, 150, 60), width=1)
    if i: d.line([(px(272), pz(-80)), (px(272), pz(160))], fill=(150, 60, 160), width=1)
    d.line([(px(face), pz(-80)), (px(face), pz(160))], fill=(200, 60, 30), width=2)
    d.text((20, 20), label, fill='black', font=f)
    d.text((20, 36), 'blue: front hip-pitch axis X 221.9   green: thigh disc front X 265.9   purple: cap rear X 272   red: face front', fill='black', font=f)
    out.paste(im, (0, i * H))
out.crop((0, 0, W, 3 * H)).save(R + 'head_v5_quick_compare.png')
