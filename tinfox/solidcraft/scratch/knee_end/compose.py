#!/usr/bin/env python3
"""Compose the review images with the same layout as the previous leg_form set (reference panels are cropped from the
previous images kept in scratch/knee_end/ref/, so the references are pixel-identical).
usage: compose.py side|studio|swing|sculpt|knee ARGS...   (render PNGs made by renders.py; footer text as the last arg)"""
import sys, pathlib
from PIL import Image, ImageDraw, ImageFont, ImageOps
H = pathlib.Path(__file__).parent; ROOT = H.parents[1]; REF = H / "ref"; OUT = ROOT / "renders"
F = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)


def fit(im, w, h, mirror=False, bg=None):
    """scale to cover height h (keep aspect), centre-crop width w"""
    if mirror: im = ImageOps.mirror(im)
    s = h / im.height; im = im.resize((round(im.width * s), h), Image.LANCZOS)
    if im.width >= w:
        x0 = (im.width - w) // 2; return im.crop((x0, 0, x0 + w, h))
    c = Image.new("RGB", (w, h), im.getpixel((2, 2))); c.paste(im, ((w - im.width) // 2, 0)); return c


def text(d, xy, s, fill=(20, 20, 20)):
    d.multiline_text(xy, s, font=F, fill=fill, spacing=3)


def side(build_png, footer):
    old = Image.open(REF / "leg_compare_side.png").convert("RGB")         # 1600 x 835: header 50, panels to 795
    c = old.copy(); d = ImageDraw.Draw(c)
    d.rectangle((0, 0, 446, 49), fill="white"); d.rectangle((0, 796, 1599, 834), fill="white")
    c.paste(fit(Image.open(build_png).convert("RGB"), 447, 745, mirror=True), (0, 50))
    text(d, (8, 6), "This build: Tinfox FL leg,\nroll 0 / hip 30 / knee -60 (outboard, mirrored)")
    text(d, (8, 803), footer, (60, 60, 60)); c.save(OUT / "leg_compare_side.png")


def studio(build_png, footer):
    old = Image.open(REF / "leg_compare_studio.png").convert("RGB")       # 1600 x 1262: header 60, panels to 1222
    c = old.copy(); d = ImageDraw.Draw(c)
    d.rectangle((0, 0, 892, 59), fill="white"); d.rectangle((0, 1223, 1599, 1261), fill="white")
    c.paste(fit(Image.open(build_png).convert("RGB"), 893, 1162, mirror=True), (0, 60))
    text(d, (8, 6), "This build: Tinfox FL leg, roll 0 / hip 30 / knee -60\nthree-quarter, image mirrored to face the reference")
    text(d, (8, 1232), footer, (60, 60, 60)); c.save(OUT / "leg_compare_studio.png")


def swing(pngs, footer):
    c = Image.new("RGB", (1600, 736), "white"); d = ImageDraw.Draw(c)
    for i, (p, lab) in enumerate(zip(pngs, ("hip -30 deg, knee -60 deg", "hip +30 deg, knee -60 deg", "hip +80 deg, knee -60 deg"))):
        c.paste(fit(Image.open(p).convert("RGB"), 533, 666), (i * 533, 40))
        d.text((20 + i * 533, 10), lab, font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 20), fill=(0, 0, 0))
    text(d, (20, 712), footer, (60, 60, 60)); c.save(OUT / "leg_compare_swing.png")


def sculpt(pngs, labels, footer):
    c = Image.new("RGB", (1600, 1298), "white"); d = ImageDraw.Draw(c)
    for i, (p, lab) in enumerate(zip(pngs, labels)):
        x, y = (i % 3) * 533, (i // 3) * 629
        c.paste(fit(Image.open(p).convert("RGB"), 533, 599), (x, y + 30)); text(d, (x + 8, y + 7), lab)
    text(d, (8, 1268), footer, (60, 60, 60)); c.save(OUT / "sculpt_thigh.png")


def knee(pngs, labels, footer):
    ims = [Image.open(p).convert("RGB") for p in pngs]; w = 1600 // len(ims); h = round(ims[0].height * w / ims[0].width)
    c = Image.new("RGB", (1600, h + 70), "white"); d = ImageDraw.Draw(c)
    for i, (im, lab) in enumerate(zip(ims, labels)):
        c.paste(im.resize((w, h), Image.LANCZOS), (i * w, 30)); text(d, (i * w + 8, 7), lab)
    text(d, (8, h + 40), footer, (60, 60, 60)); c.save(OUT / "knee_end.png")


if __name__ == "__main__":
    k = sys.argv[1]; a = sys.argv[2:]
    if k == "side": side(a[0], a[1])
    elif k == "studio": studio(a[0], a[1])
    elif k == "swing": swing(a[:3], a[3])
    elif k == "sculpt": sculpt(a[:6], a[6:12], a[12])
    elif k == "knee": n = (len(a) - 1) // 2; knee(a[:n], a[n:2 * n], a[-1])
