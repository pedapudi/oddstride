"""v7 | v8 compare: studio, side and low front with the same cameras, labelled."""
from PIL import Image, ImageDraw, ImageFont
R = '/home/sunil/git/oddstride/tinfox/solidcraft/renders/'
rows = ['studio', 'side', 'lowfront']
ims = [[Image.open(R + f'body_{v}_{r}.png').convert('RGB') for v in ('v7', 'v8')] for r in rows]
w, h = ims[0][0].size; s = 0.5; W, H = int(w * s), int(h * s)
out = Image.new('RGB', (2 * W, len(rows) * H + 40), (240, 242, 245)); d = ImageDraw.Draw(out)
try: f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 22)
except Exception: f = ImageFont.load_default()
for j, t in enumerate(('v7', 'v8')): d.text((j * W + 12, 8), t, fill=(30, 30, 30), font=f)
for i, pr in enumerate(ims):
    for j, im in enumerate(pr): out.paste(im.resize((W, H)), (j * W, 40 + i * H))
out.save(R + 'body_v8_compare.png'); print('ok')
