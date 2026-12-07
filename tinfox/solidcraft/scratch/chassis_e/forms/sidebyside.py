#!/usr/bin/env python3
"""Two renders side by side with a label over each: sidebyside.py OUT LEFT 'left label' RIGHT 'right label'."""
import sys
from PIL import Image, ImageDraw, ImageFont
out, a, la, b, lb = sys.argv[1:6]
A, B = Image.open(a).convert("RGB"), Image.open(b).convert("RGB")
h = 46
W = Image.new("RGB", (A.width + B.width, max(A.height, B.height) + h), "white")
W.paste(A, (0, h)); W.paste(B, (A.width, h))
d = ImageDraw.Draw(W)
try:
    f = ImageFont.truetype("DejaVuSans.ttf", 26)
except OSError:
    f = ImageFont.load_default()
d.text((18, 8), la, fill="black", font=f); d.text((A.width + 18, 8), lb, fill="black", font=f)
W.save(out)
