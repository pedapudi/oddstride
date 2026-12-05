"""Label the direct CAD captures without rescaling the shared camera."""
import math

from PIL import Image, ImageDraw, ImageFont

from studio_v3 import CAMERA, DIR, HEIGHT, ROOT, WIDTH

FONT = "DejaVuSans.ttf"
TEXT = "#263440"
LEADER = "#536474"
PANEL = "#f6f8fa"


def projection(point):
    yaw, pitch = CAMERA["yaw"], CAMERA["pitch"]
    sy, cy, sp, cp = math.sin(yaw), math.cos(yaw), math.sin(pitch), math.cos(pitch)
    eye, right, up = (-sy*cp, -cy*cp, sp), (cy, -sy, 0), (sy*sp, cy*sp, cp)
    relative = [a-b for a,b in zip(point,CAMERA["target"])]
    dot = lambda direction: sum(a*b for a,b in zip(direction,relative))
    scale = HEIGHT/(2*math.tan(CAMERA["fov"]/2)*(CAMERA["distance"]-dot(eye)))
    return round(WIDTH/2+scale*dot(right)), round(HEIGHT/2-scale*dot(up))


def closed():
    header = 76
    image = Image.new("RGB", (2*WIDTH, HEIGHT+header), PANEL)
    for i,(tag,label) in enumerate((("today","today"),("v3_closed","V3, H 39.2"))):
        with Image.open(DIR/f"studio_{tag}.png") as panel:
            image.paste(panel.convert("RGB"), (i*WIDTH,header))
        ImageDraw.Draw(image).text(((i+.5)*WIDTH,header/2), label,
                                   font=ImageFont.truetype(FONT,32), fill=TEXT, anchor="mm")
    ImageDraw.Draw(image).line((WIDTH,0,WIDTH,HEIGHT+header), fill="#dfe5ea", width=2)
    image.save(ROOT/"renders/v3_studio.png")


def opened():
    with Image.open(DIR/"studio_v3_open.png") as panel:
        image = Image.new("RGB", (WIDTH,HEIGHT+58), PANEL)
        image.paste(panel.convert("RGB"), (0,0))
    draw = ImageDraw.Draw(image)
    small = ImageFont.truetype(FONT,22)
    labels = [
        ("Rear breakout", (-47,-13,146.125), "left", 109),
        ("Computer power board", (-92,63,109.6), "left", 203),
        ("Logic board", (-121,-54,74.025), "left", 310),
        ("Front breakout", (49,-13,146.125), "top", 62),
        ("Core board", (89,-63,84.025), "right", 322),
    ]
    for name, point, side, y in labels:
        ax, ay = projection(point)
        label_width = round(draw.textlength(name,font=small))+28
        if side == "top":
            x = ax-label_width//2
            draw.line((ax,y+19,ax,ay), fill=LEADER, width=2)
        else:
            x = 30 if side == "left" else WIDTH-30-label_width
            edge = x+label_width if side == "left" else x
            elbow = edge+32 if side == "left" else edge-32
            draw.line((edge,y,elbow,y,ax,ay), fill=LEADER, width=2)
        draw.ellipse((ax-4,ay-4,ax+4,ay+4), fill="#eef1f5", outline=LEADER, width=2)
        draw.rounded_rectangle((x,y-19,x+label_width,y+19), radius=5, fill=PANEL, outline="#cbd3da")
        draw.text((x+14,y), name, font=small, fill=TEXT, anchor="lm")
    draw.line((0,HEIGHT,WIDTH,HEIGHT), fill="#dfe5ea", width=2)
    draw.text((WIDTH/2,HEIGHT+29), "placeholder supports: stepped tray not designed yet",
              font=small, fill=TEXT, anchor="mm")
    image.save(ROOT/"renders/v3_open.png")


if __name__ == "__main__":
    closed()
    opened()
