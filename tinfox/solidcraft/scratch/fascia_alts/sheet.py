from PIL import Image, ImageDraw, ImageFont, ImageOps

from views import RENDERS

TITLE = ImageFont.truetype('DejaVuSans-Bold.ttf', 32)
SUBTITLE = ImageFont.truetype('DejaVuSans.ttf', 23)
ROW_TITLE = ImageFont.truetype('DejaVuSans-Bold.ttf', 23)
WIDTH, HEIGHT = 760, 495
MARGIN, GUTTER = 28, 12
HEADER, ROW_HEADER = 90, 40
INK, MUTED, BG = '#202d34', '#485962', '#f3f6f7'
SIZE = (2*MARGIN + 3*WIDTH + 2*GUTTER,
        2*MARGIN + HEADER + 3*(HEIGHT + ROW_HEADER) + 2*GUTTER)


options = (
    ('a', 'A  Current', 100, 168),
    ('b', 'B  Uniform trim', 83, 148),
    ('c', 'C  Local relief', 100, 168),
)
views = (('studio', 'Three-quarter front'), ('front', 'Straight front'),
         ('hip', 'Front-left hip cutaway  /  Knee cable in blue'))
sheet = Image.new('RGB', SIZE, BG)
label = ImageDraw.Draw(sheet)
for column, (_, option, half, window) in enumerate(options):
    x = MARGIN + column*(WIDTH + GUTTER)
    label.text((x, MARGIN), option, font=TITLE, fill=INK)
    label.text((x, MARGIN + 45), f'{half} mm fascia half-width · {window} mm window width',
               font=SUBTITLE, fill=MUTED)
for row, (view, description) in enumerate(views):
    y = MARGIN + HEADER + row*(HEIGHT + ROW_HEADER + GUTTER)
    label.text((MARGIN, y + 3), description, font=ROW_TITLE, fill=INK)
    for column, (key, _, _, _) in enumerate(options):
        x = MARGIN + column*(WIDTH + GUTTER)
        with Image.open(RENDERS / f'fascia_alt_{key}_{view}.png') as source:
            panel = ImageOps.fit(source.convert('RGB'), (WIDTH, HEIGHT), Image.Resampling.LANCZOS)
            sheet.paste(panel, (x, y + ROW_HEADER))
sheet.save(RENDERS / 'fascia_alt_compare.png')
