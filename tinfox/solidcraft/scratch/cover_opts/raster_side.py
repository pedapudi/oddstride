"""Depth-buffered side rendering of the OBJ exported by bin/sc."""
import math
from pathlib import Path
import sys

from PIL import Image, ImageDraw

PRIVATE = Path(__file__).resolve().parent
WIDTH = int(sys.argv[1])
HEIGHT = 590
SCALE = HEIGHT / (2 * 2500 * math.tan(0.149 / 2))


def load_obj(path, dz=0):
    colors = {}
    for line in path.with_suffix(".mtl").read_text().splitlines():
        fields = line.split()
        if fields and fields[0] == "newmtl":
            name = " ".join(fields[1:])
        if fields and fields[0] == "Kd":
            colors[name] = tuple(float(c) * 255 for c in fields[1:4])
    vertices = []
    triangles = []
    color = (233, 226, 208)
    for line in path.read_text().splitlines():
        fields = line.split()
        if not fields:
            continue
        if fields[0] == "usemtl":
            color = colors.get(" ".join(fields[1:]), color)
        elif fields[0] == "v":
            x, y, z = map(float, fields[1:4])
            inv = 2500 / (2500 - y)
            vertices.append((WIDTH/2 + (52-x)*SCALE*inv, HEIGHT/2 + (76-z-dz)*SCALE*inv, y))
        elif fields[0] == "f":
            v = [vertices[int(f.split("/")[0])-1] for f in fields[1:]]
            for i in range(1, len(v)-1):
                triangles.append((v[0], v[i], v[i+1], color))
    return triangles


def draw_shapes(background, triangles):
    z_buffer = [-math.inf] * (WIDTH * HEIGHT)
    pixels = background.load()
    for a, b, c, color in triangles:
        ax, az, ay = a
        bx, bz, by = b
        cx, cz, cy = c
        ux, uz, uy = bx-ax, bz-az, by-ay
        vx, vz, vy = cx-ax, cz-az, cy-ay
        det = ux*vz - uz*vx
        if abs(det) < 1e-8:
            continue
        nx, ny, nz = (uz*vy-uy*vz)/SCALE, det/SCALE**2, (uy*vx-ux*vy)/SCALE
        length = math.sqrt(nx*nx + ny*ny + nz*nz)
        orient = math.copysign(1, ny)
        light = max(0, orient * (0.15*nx + 0.67*ny - 0.73*nz) / length)
        shade = 0.70 + 0.30 * light
        rgb = tuple(min(255, round(k*shade)) for k in color)
        for z in range(max(0, math.floor(min(az,bz,cz))), min(HEIGHT, math.ceil(max(az,bz,cz)))):
            dz_screen = z + 0.5 - az
            for x in range(max(0, math.floor(min(ax,bx,cx))), min(WIDTH, math.ceil(max(ax,bx,cx)))):
                dx_screen = x + 0.5 - ax
                u = (dx_screen*vz - dz_screen*vx) / det
                v = (ux*dz_screen - uz*dx_screen) / det
                if u < 0 or v < 0 or u+v > 1:
                    continue
                depth = ay + u*uy + v*vy
                offset = z*WIDTH+x
                if depth > z_buffer[offset]:
                    z_buffer[offset] = depth
                    pixels[x,z] = rgb
    return background


def backdrop():
    image = Image.new("RGB", (WIDTH, HEIGHT))
    draw = ImageDraw.Draw(image)
    for y in range(HEIGHT):
        f = y/(HEIGHT-1)
        color = tuple(round(a+(b-a)*f) for a,b in zip((238,242,246),(204,210,223)))
        draw.line((0,y,WIDTH,y),fill=color)
    return image


if __name__ == "__main__":
    obj = PRIVATE/"v2_scene.obj"
    if obj.exists():
        background = backdrop()
        triangles = load_obj(obj)
    else:
        # The lower body is shared between the options and remains in the
        # original camera coordinates. Above it, use the actual V2 geometry.
        background = Image.open(PRIVATE/"side_h63.png").convert("RGB")
        datum = round(HEIGHT/2 + (76-52.425)*SCALE)
        clean = backdrop()
        background.paste(clean.crop((0,0,WIDTH,datum+2)), (0,0))
        head_x = round(WIDTH/2 + (52-211)*SCALE)
        fascia_y = round(HEIGHT/2 + (76-30)*SCALE)
        background.paste(clean.crop((0,datum,head_x,fascia_y)), (0,datum))
        triangles = load_obj(PRIVATE/"v2_display.obj") + load_obj(PRIVATE/"head_v2.obj") + load_obj(PRIVATE/"lidar.obj", -3.19)
    draw_shapes(background, triangles).save(PRIVATE/"raster_v2.png")
