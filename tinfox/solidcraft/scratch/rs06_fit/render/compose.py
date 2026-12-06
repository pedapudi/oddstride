from PIL import Image, ImageDraw, ImageFont
a = Image.open('rs02_front.png').crop((420, 140, 1020, 810)); b = Image.open('rs06_front.png').crop((420, 140, 1020, 810))
W, H = a.size; out = Image.new('RGB', (2 * W + 20, H + 60), (236, 239, 243)); out.paste(a, (0, 60)); out.paste(b, (W + 20, 60))
d = ImageDraw.Draw(out)
try: f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 24)
except Exception: f = None
d.text((20, 18), 'RS02 hip pitch + knee (reference)', fill=(30, 33, 31), font=f)
d.text((W + 40, 18), 'RS06 hip pitch + knee, RS02 roll', fill=(30, 33, 31), font=f)
out.save('rs02_vs_rs06_front.png')
