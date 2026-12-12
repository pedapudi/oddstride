from math import hypot, sqrt
from pathlib import Path
import re
import sys

import cadquery as cq
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
from OCP.GeomAPI import GeomAPI_PointsToBSplineSurface
from OCP.TColStd import TColStd_Array2OfReal

HERE = Path(__file__).resolve().parent
FRONT, BODY_X, CAMERA_Y, CAMERA_Z = 222.6, 220.0, -12.0, 97.0
WINDOW_HW, WINDOW_HH = 60.0, 13.0
WALL, SEAT, LIDAR_X = 2.4, 121.29, 165.0
BACK, BAY_HW, AFT_CORNER = -6.05, 97.4, 18.0
SIZE = (35, 130, 35)
BASE = (BODY_X-SIZE[0], CAMERA_Y-SIZE[1]/2, CAMERA_Z-SIZE[2]/2)
COLOR = {'Shell': '#687476', 'Bracket': '#444e50', 'Camera': '#12201f',
         'LensLeft': '#111111', 'LensRight': '#111111', 'ColorLens': '#192227',
         'Projector': '#292328'}
V = cq.Vector


def box(x, y, z, dx, dy, dz):
    return cq.Solid.makeBox(dx, dy, dz, V(x, y, z))


def cylinder(x, y, z, r, height, direction=(0, 0, 1)):
    return cq.Solid.makeCylinder(r, height, V(x, y, z), V(*direction))


def smooth(lo, hi, value):
    t = max(0., min(1., (value-lo)/(hi-lo)))
    return t*t*t*(10 + t*(-15 + 6*t))


def plan(variant):
    # The tangent nose corner is independent of the rear R18 plan corners.
    # S2's front flank is set by the camera and its one-sided plug reservation.
    corner, flank = (12., BAY_HW) if variant == 's1' else (8., 86.)
    end = FRONT-corner
    neck = 100.
    def p(x, y):
        return V(x, y, 72)
    def side(sign):
        if variant == 's1':
            return [cq.Edge.makeLine(p(BACK+AFT_CORNER, sign*BAY_HW), p(end, sign*flank))]
        return [cq.Edge.makeLine(p(BACK+AFT_CORNER, sign*BAY_HW), p(neck, sign*BAY_HW)),
                cq.Edge.makeBezier([p(neck, sign*BAY_HW), p(143., sign*BAY_HW),
                                    p(176., sign*flank), p(end, sign*flank)])]
    def corner_arc(cx, cy, radius, angle1, angle2):
        return cq.Edge.makeCircle(radius, p(cx, cy), V(0,0,1), angle1, angle2)
    return cq.Wire.assembleEdges([
        *side(1), *side(-1),
        corner_arc(BACK+AFT_CORNER, BAY_HW-AFT_CORNER, AFT_CORNER, 90, 180),
        corner_arc(BACK+AFT_CORNER, -BAY_HW+AFT_CORNER, AFT_CORNER, 180, 270),
        corner_arc(end, flank-corner, corner, 0, 90),
        corner_arc(end, -flank+corner, corner, 270, 360),
        cq.Edge.makeLine(p(BACK, -BAY_HW+AFT_CORNER), p(BACK, BAY_HW-AFT_CORNER)),
        cq.Edge.makeLine(p(FRONT, -flank+corner), p(FRONT, flank-corner)),
    ])


def crown(x, y):
    # Transverse RectBay crown and a local tangent collar. The leading roof
    # bridges the 35 mm camera envelope with a shallower transverse crown.
    bridge = smooth(121., 183., x)
    radius = 1400 + 1000*bridge
    deck = 112 + 7.6*bridge - y*y/(2*radius)
    collar_r = hypot(x-LIDAR_X, y)
    blend = 1-smooth(47., 68., collar_r)
    return deck + blend*(120.49-deck)


def roof_tool():
    # Convert the analytic height field to one C2 surface for STEP exchange.
    nx, ny, pitch = 43, 39, 6.0
    x0, y0 = -18.0, -114.0
    heights = TColStd_Array2OfReal(1, nx, 1, ny)
    for i in range(nx):
        for j in range(ny):
            heights.SetValue(i+1, j+1, crown(x0+i*pitch, y0+j*pitch))
    fit = GeomAPI_PointsToBSplineSurface()
    fit.Interpolate(heights, x0, pitch, y0, pitch)
    face = cq.Face(BRepBuilderAPI_MakeFace(fit.Surface(), 1e-6).Face())
    return cq.Solid.extrudeLinear(face, V(0, 0, -85))


def underside_tool():
    # A flat rear split meets the original lower bay. The printed face skirt
    # descends ahead of it and stays above the roll-crossing sector.
    y = -105.
    a,b,c,d = [V(x, y, z) for x,z in
               ((-10,103.8), (115.4,103.8), (185.,79.15), (227.,79.15))]
    transition = cq.Edge.makeBezier([b, V(143.,y,103.8), V(154.,y,79.15), c])
    e, f = V(227,y,72), V(-10,y,72)
    edges = [cq.Edge.makeLine(a,b), transition, cq.Edge.makeLine(c,d),
             cq.Edge.makeLine(d,e), cq.Edge.makeLine(e,f), cq.Edge.makeLine(f,a)]
    return cq.Solid.extrudeLinear(cq.Wire.assembleEdges(edges), [], V(0,210,0))


def rounded_window(x, length, hw, hh, radius):
    wire = (cq.Workplane('YZ', origin=(x, CAMERA_Y, CAMERA_Z))
            .sketch().rect(2*hw, 2*hh).vertices().fillet(radius).finalize()
            .extrude(length).val())
    return wire


def make_shell(variant):
    profile = plan(variant)
    inner, = profile.offset2D(-WALL)
    roof = roof_tool()
    blank = cq.Solid.extrudeLinear(profile, [], V(0,0,52)).intersect(roof).Solids()[0]
    top_edges = [e for e in blank.Edges() if e.BoundingBox().zmin > 105]
    # Rounded edge follows the entire top plan loop.
    blank = blank.fillet(3.2, top_edges)
    cavity = cq.Solid.extrudeLinear(inner, [], V(0,0,51)).intersect(roof.translate((0,0,-WALL)))
    opening = rounded_window(216.0, 10, WINDOW_HW, WINDOW_HH, 4.5)
    shell = (blank.cut(cavity, underside_tool(), opening,
                       cylinder(LIDAR_X, 0, 106, 45.3, 27)).clean())
    # Align the cover with the two M3 insert lands in the lower bay.
    for x in (51, 95):
        post = cylinder(x, 0, 103.8, 5., 7.5)
        shell = shell.fuse(post).cut(cylinder(x,0,103,1.65,12),
                                    cylinder(x,0,109,3.1,6)).clean()
    return shell


def make_bracket():
    # One metal bracket mounts to both existing M4 pad holes. The central web
    # supports the lidar ring and the tripod shelf from below.
    root = box(148, -35, 42.8, 22.5, 70, 9.2)
    poly = [(150,51), (170.5,51), (170.5,68), (214,68), (214,79.5),
            (184,79.5), (179,88), (179,116.5), (150,116.5)]
    wp = cq.Workplane('XZ', origin=(0,10,0)).polyline(poly).close().extrude(20)
    web = wp.val()
    # Solid seat land and four M3 holes to the underside of the puck.
    land = cylinder(LIDAR_X, 0, 115, 44.9, SEAT-115)
    shelf = box(193, -23, 73.5, 24, 28, 6)
    bracket = root.fuse(web, land, shelf).clean()
    holes = [cylinder(160,y,41,2.25,13) for y in (-28,28)]
    holes += [cylinder(160,y,48,4.3,6) for y in (-28,28)]
    holes.append(cylinder(145,0,114,7,9))
    for sign_x in (-1,1):
        for sign_y in (-1,1):
            offset = 41/sqrt(2)
            holes.append(cylinder(LIDAR_X+sign_x*offset,sign_y*offset,114,1.7,9))
    # The 1/4-20 fastener passes through the shelf up into the camera body.
    holes.append(cylinder(205,CAMERA_Y,66,3.35,16))
    return bracket.cut(*holes).clean()


def parts(variant):
    shell = make_shell(variant)
    camera = box(*BASE, *SIZE).cut(cylinder(205, CAMERA_Y, 79., 2.6, 6.))
    lens_defs = [('LensLeft',-47.5,6.35), ('LensRight',47.5,6.35),
                 ('ColorLens',-12,4.3), ('Projector',11,3.5)]
    optics = {name: cylinder(BODY_X, CAMERA_Y+dy, CAMERA_Z, r, .22, (1,0,0))
              for name, dy, r in lens_defs}
    return dict(Shell=shell, Bracket=make_bracket(), Camera=camera, **optics)


def write(variant):
    folder = HERE / variant
    folder.mkdir(exist_ok=True)
    for name, shape in parts(variant).items():
        assert shape.isValid() and len(shape.Solids()) == 1, name
        target = folder / f'{name}.step'
        cq.exporters.export(shape.Solids()[0], str(target))
        step = target.read_text()
        target.write_text(re.sub(r'Open CASCADE STEP translator [\d.]+ \d+', name, step))
        print(variant, name, f'{shape.Volume():.1f}', flush=True)


if __name__ == '__main__':
    for option in sys.argv[1:]:
        write(option)
