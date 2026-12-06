"""head_concept_compare.png: studio row and side row for A, B, C (cropped to the robot), labelled."""
from PIL import Image, ImageDraw
R = '/home/sunil/git/oddstride/tinfox/solidcraft/renders/'
crop = {'studio': (160, 150, 1240, 860), 'side': (200, 190, 1160, 780)}
tiles = []
for v in ('studio', 'side'):
    row = [Image.open(R + f'head_concept_{c}_{v}.png').convert('RGB').crop(crop[v]) for c in 'ABC']
    h = 420; row = [im.resize((int(im.width * h / im.height), h)) for im in row]; tiles.append(row)
W = max(sum(im.width for im in r) for r in tiles); H = 40 + sum(r[0].height for r in tiles)
out = Image.new('RGB', (W, H), (236, 239, 243)); d = ImageDraw.Draw(out)
names = {'A': 'A  recessed face', 'B': 'B  brow lidar, chin', 'C': 'C  top lidar, level'}
y = 40
for row in tiles:
    x = 0
    for c, im in zip('ABC', row): out.paste(im, (x, y)); x += im.width
    y += row[0].height
x = 0
for c, im in zip('ABC', tiles[0]): d.text((x + 16, 12), names[c], fill=(30, 30, 30)); x += im.width
out.save(R + 'head_concept_compare.png'); print(out.size)
