"""Comparison sheet: the owner's studio reference beside concepts A, B, C (studio row, side row; same cameras)."""
import json, re
from PIL import Image, ImageDraw, ImageFont
R = '../../renders/'
W, H = 720, 460
try: F = ImageFont.truetype('DejaVuSans.ttf', 17); f = ImageFont.truetype('DejaVuSans.ttf', 13)
except Exception: F = f = ImageFont.load_default()
def clr(k):
    t = open(f'v6/clear_v6_{k}.txt').read(); m = re.search(r'min ([\d.]+) mm; points < 5.25: (\d+)', t)
    return f'swept min {m.group(1)} mm ({m.group(2)} pts < 5.25)' if m else 'swept: n/a'
cols = [('Reference: owner studio image 09', '/home/sunil/git/oddstride/tinfox/design/09-cad-studio.png', None),
        ('A  Monocoque slab: light shell to Z -27, top Z 112', R + 'body_v6_A_studio.png', R + 'body_v6_A_side.png'),
        ('B  Keel band: dark band to Z 76, light crown 76-112', R + 'body_v6_B_studio.png', R + 'body_v6_B_side.png'),
        ('C  Flush deck: band to Z 76, crown to pack top Z 141', R + 'body_v6_C_studio.png', R + 'body_v6_C_side.png')]
sheet = Image.new('RGB', (W * 4, 60 + 2 * H + 40), 'white'); d = ImageDraw.Draw(sheet)
for i, (title, st, sd) in enumerate(cols):
    d.text((i * W + 12, 12), title, fill='black', font=F)
    if i: d.text((i * W + 12, 36), 'face X 308.6  ' + clr('ABC'[i - 1]), fill=(60, 60, 60), font=f)
    im = Image.open(st).convert('RGB'); im.thumbnail((W, H)); sheet.paste(im, (i * W + (W - im.width) // 2, 60))
    if sd:
        im = Image.open(sd).convert('RGB'); im = im.crop((150, 120, 1290, 800)); im.thumbnail((W, H)); sheet.paste(im, (i * W + (W - im.width) // 2, 60 + H))
d.text((12, 60 + 2 * H + 10), 'Same studio and side cameras for A, B, C; legs at the nominal stand (roll 0, hip 30, knee -60). Packs dark red (M18 envelope), lidar grey stand-in.', fill='black', font=f)
sheet.save(R + 'body_v6_compare.png'); print('saved')
