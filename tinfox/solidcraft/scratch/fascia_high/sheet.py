from PIL import Image, ImageDraw, ImageFont, ImageOps

from study import CENTER_Z, FASCIA_HH, FASCIA_HW, RENDERS

TITLE = ImageFont.truetype('DejaVuSans-Bold.ttf', 30)
DETAIL = ImageFont.truetype('DejaVuSans.ttf', 21)
ROW_TITLE = ImageFont.truetype('DejaVuSans-Bold.ttf', 23)
WIDTH, HEIGHT = 760, 499
MARGIN, GUTTER = 28, 12
HEADER, ROW_HEADER = 82, 38
INK, MUTED, BG = '#202d34', '#485962', '#f3f6f7'
SIZE = (2 * MARGIN + 3 * WIDTH + 2 * GUTTER,
        2 * MARGIN + HEADER + 3 * (HEIGHT + ROW_HEADER) + 2 * GUTTER)

options = (
    ('a', 'A  Current', 0, 70, 100),
    ('h1', 'H1  Below the lidar', CENTER_Z['h1'], 2 * FASCIA_HH, FASCIA_HW),
    ('h2', 'H2  Collar around the base', CENTER_Z['h2'], 2 * FASCIA_HH, FASCIA_HW),
)
views = (('studio', 'Three-quarter studio'), ('front', 'Straight front'), ('side', 'Side'))
sheet = Image.new('RGB', SIZE, BG)
draw = ImageDraw.Draw(sheet)
for column, (_, title, z, height, half_width) in enumerate(options):
    x = MARGIN + column * (WIDTH + GUTTER)
    draw.text((x, MARGIN), title, font=TITLE, fill=INK)
    draw.text((x, MARGIN + 44),
              f'{height} mm fascia height  ·  {half_width} mm half-width  ·  centre Z {z:g} mm',
              font=DETAIL, fill=MUTED)

for row, (view, title) in enumerate(views):
    y = MARGIN + HEADER + row * (HEIGHT + ROW_HEADER + GUTTER)
    draw.text((MARGIN, y + 3), title, font=ROW_TITLE, fill=INK)
    for column, (key, *_rest) in enumerate(options):
        x = MARGIN + column * (WIDTH + GUTTER)
        study = 'alt' if key == 'a' and view != 'side' else 'high'
        with Image.open(RENDERS / f'fascia_{study}_{key}_{view}.png') as source:
            panel = ImageOps.fit(source.convert('RGB'), (WIDTH, HEIGHT), Image.Resampling.LANCZOS)
            sheet.paste(panel, (x, y + ROW_HEADER))
sheet.save(RENDERS / 'fascia_high_compare.png')
