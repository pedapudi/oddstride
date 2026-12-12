"""Section calculations for the harness reliefs on the chassis and thigh."""
import json
import math
from pathlib import Path

import numpy as np
from shapely.geometry import box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
import trimesh

HERE = Path(__file__).resolve().parent
PORT = HERE / "port_harness"
LEGS = ("FL", "FR", "RL", "RR")


def section(mesh, z):
    cut = mesh.section(plane_origin=[0., 0., z], plane_normal=[0., 0., 1.])
    if cut is None:
        return []
    project = np.eye(4)
    project[2, 3] = -z
    polygons = cut.to_2D(to_2D=project)[0].polygons_full
    return [orient(poly) for poly in polygons if poly.area > .02]


def properties(polygons):
    rings = [np.asarray(ring.coords) for poly in polygons for ring in
             (poly.exterior, *poly.interiors)]
    integral = np.zeros(6)
    for points in rings:
        x, y = points[:-1].T
        xx, yy = points[1:].T
        cross = x*yy - xx*y
        integral += np.array([
            cross.sum()/2., cross @ (x+xx)/6., cross @ (y+yy)/6.,
            cross @ (x*x+x*xx+xx*xx)/12., cross @ (y*y+y*yy+yy*yy)/12.,
            cross @ (2*x*y+x*yy+xx*y+2*xx*yy)/24.,
        ])
    area = integral[0]
    center = integral[1:3]/area
    moment = np.array([[integral[3], integral[5]], [integral[5], integral[4]]])
    moment -= area*np.outer(center, center)
    return area, center, moment


def thigh_loads(center, z):
    # Original leg proof, including the friction-limited lateral load.
    # Coordinates are in the left thigh, with right skins reflected to it.
    foot = np.array([128.2, 71., -244.])
    origin = np.r_[center, z]
    rod = np.array([-25., 71., z])
    for side in (-300., 300.):
        normal = 500.
        f = np.array([-.5*normal, side, math.sqrt(.75)*normal])
        for direction in (-1., 1.):
            p = np.array([0., 0., direction*2060.])
            m = np.cross(foot-origin, f)+np.cross(rod-origin, p)
            yield f[2]+p[2], m


def bending(polygons, z):
    area, center, moment = properties(polygons)
    points = np.vstack([poly.exterior.coords for poly in polygons])-center
    demand = []
    for tension, torque in thigh_loads(center, z):
        # Integrals of x*sigma and y*sigma give -My and Mx.
        slope = np.linalg.solve(moment, [-torque[1], torque[0]])
        normal = tension/area+points@slope
        demand.append((float(np.abs(normal).max()), abs(float(torque[2]))/1000.))
    return area, max(p[0] for p in demand), max(p[1] for p in demand)


def require_mesh(path, mirror=False):
    mesh = trimesh.load_mesh(path)
    if mirror:
        mesh.apply_transform(np.diag([1., -1., 1., 1.]))
    if not mesh.is_watertight:
        raise ValueError(f"Unclosed section geometry in {path}")
    return mesh


def warping(polygons, center, mesh_size):
    """Solve free warping on the measured print section at unit twist."""
    import gmsh
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from scipy.sparse.linalg import spsolve

    gmsh.clear()
    gmsh.model.add("thigh section")
    for poly in polygons:
        loops = []
        poly = poly.simplify(.035, preserve_topology=True)
        for ring in (poly.exterior, *poly.interiors):
            nodes = [gmsh.model.geo.addPoint(float(x), float(y), 0., mesh_size)
                     for x, y in list(ring.coords)[:-1]]
            edges = [gmsh.model.geo.addLine(i, j)
                     for i, j in zip(nodes, nodes[1:] + nodes[:1])]
            loops.append(gmsh.model.geo.addCurveLoop(edges))
        gmsh.model.geo.addPlaneSurface(loops)
    gmsh.model.geo.synchronize()
    gmsh.model.mesh.generate(2)
    ids, xyz, _ = gmsh.model.mesh.getNodes()
    points = xyz.reshape(-1, 3)[:, :2] - center
    _, _, cells = gmsh.model.mesh.getElements(2)
    order = np.argsort(ids)
    tri = order[np.searchsorted(ids[order], cells[0])].reshape(-1, 3)
    v = points[tri]
    determinant = np.linalg.det(np.stack((v[:, 1]-v[:, 0], v[:, 2]-v[:, 0]), axis=1))
    a = abs(determinant)/2.
    rotate = np.array([[0., 1.], [-1., 0.]])
    grad = (np.roll(v, -1, axis=1) - np.roll(v, 1, axis=1)) @ rotate.T
    grad /= determinant[:, None, None]
    mid = v.mean(axis=1)
    target = mid @ rotate.T
    local = np.einsum("eid,ejd,e->eij", grad, grad, a)
    rhs = np.einsum("eid,ed,e->ei", grad, target, a)
    rows = np.repeat(tri, 3, axis=1).ravel()
    columns = np.tile(tri, (1, 3)).ravel()
    matrix = coo_matrix((local.ravel(), (rows, columns)), shape=(len(ids), len(ids))).tocsr()
    force = np.bincount(tri.ravel(), weights=rhs.ravel(), minlength=len(ids))
    _, labels = connected_components(matrix, directed=False)
    _, pins = np.unique(labels, return_index=True)
    free = np.ones(len(ids), dtype=bool)
    free[pins] = False
    u = np.zeros(len(ids))
    u[free] = spsolve(matrix[free][:, free], force[free])
    shear = np.linalg.norm(np.einsum("ei,eid->ed", u[tri], grad)-target, axis=1)
    return mid, shear, float(a @ shear**2)


def torsion_screen(table):
    import gmsh

    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.option.setNumber("General.NumThreads", 1)
    result = {}

    def stress(polys, z, size):
        area, center, moment = properties(polys)
        points, shear, j = warping(polys, center, size)
        demands = []
        for tension, torque in thigh_loads(center, z):
            normal = tension/area + points@np.linalg.solve(moment, [-torque[1], torque[0]])
            tau = abs(torque[2])*shear/j
            equivalent = np.hypot(normal, math.sqrt(3.)*tau)
            demands.append((float(equivalent.max()), float(tau.max())))
        return dict(mesh_mm=size, j_mm4=j, equivalent_mpa=max(d[0] for d in demands),
                    shear_mpa=max(d[1] for d in demands))

    try:
        for corner, rows in table.items():
            right = corner.endswith("R")
            suffix = "_R" if right else ""
            stock = require_mesh(HERE / f"MechanicalStock_thigh_inner{suffix}.stl", right)
            outer = require_mesh(HERE / f"MechanicalStock_thigh_outer{suffix}.stl", right)
            edited = require_mesh(PORT / f"{corner}KneeSupport.stl", right)
            loaded = [p for p in rows if p["z_mm"] < -20.]
            stations = {max(loaded, key=lambda p: p[k])["z_mm"]
                        for k in ("pocket_area_mm2", "after_normal_mpa")}
            values = {}
            for z in sorted(stations):
                compare = {}
                for name, inner in (("before", stock), ("after", edited)):
                    sides = section(inner, z), section(outer, z)
                    compare[name] = [stress(sides[0]+sides[1], z, size) for size in (1.4, .9)]
                    # An ideal continuous cheek connection is a sensitivity
                    # case. Bridge only the existing 0.8 mm split where the
                    # two sides touch on either edge of that split.
                    left, right = (unary_union(group) for group in sides)
                    margin = .48
                    shared = left.buffer(margin).intersection(right.buffer(margin))
                    seam = shared.buffer(margin)
                    joined = unary_union((left, right, seam))
                    pieces = [joined] if joined.geom_type == "Polygon" else joined.geoms
                    compare[name+"_tied"] = stress([orient(p) for p in pieces if p.area > .02], z, .9)
                values[z] = compare
            result[corner] = values
    finally:
        gmsh.finalize()
    return result


def thighs():
    table = {}
    for corner in LEGS:
        right = corner.endswith("R")
        suffix = "_R" if right else ""
        stock = require_mesh(HERE / f"MechanicalStock_thigh_inner{suffix}.stl", right)
        outer = require_mesh(HERE / f"MechanicalStock_thigh_outer{suffix}.stl", right)
        edited = require_mesh(PORT / f"{corner}KneeSupport.stl", right)
        changed = []
        # The port cutters span the hip housing, not the fork-plate span.
        # Use a fixed section spacing, offset from CAD seam planes.
        for z in np.arange(-54.75, 44., .5):
            a, b, c = (section(mesh, z) for mesh in (stock, edited, outer))
            if not (a and b):
                continue
            area_a, area_b = [sum(poly.area for poly in x) for x in (a, b)]
            if area_a-area_b < .5:
                continue
            initial, final = bending(a+c, z), bending(b+c, z)
            changed.append(dict(z_mm=float(z), pocket_area_mm2=area_a-area_b,
                                area_before_mm2=initial[0], area_after_mm2=final[0],
                                before_normal_mpa=initial[1], after_normal_mpa=final[1],
                                torque_nm=final[2]))
        table[corner] = changed
    return table


def skin_strips():
    # Carry the previous handling loads through 60 mm of skin in the
    # edited region. The rectangular windows select the continuous floor
    # or roof flange, excluding tall adjoining walls.
    cases = {
        "pan": ("MotionPortPanClear", "PortPanWindowStock", (70., 116.), 1200.,
                [(-60., -69.2, 0., -59.), (0., -69.2, 60., -59.), (-30., -69.2, 30., -59.)]),
        "crown": ("SegmentPortCrownClear", "PortCrownWindowStock", (53., 92.), 600.,
                  [(-30., 43., 30., 48.), (-45., 42.5, 15., 48.), (7., 42.5, 67., 48.)]),
    }
    transform = np.eye(4)
    transform[:3, :3] = ((0., 1., 0.), (0., 0., 1.), (1., 0., 0.))
    result = {}
    for part, (new, old, stations, moment, regions) in cases.items():
        comparison = {}
        for phase, stem in (("before", old), ("after", new)):
            mesh = require_mesh(PORT / f"{stem}.stl")
            rows = []
            for x in np.arange(stations[0]+.19, stations[1], .6):
                cut = mesh.section(plane_origin=[x, 0., 0.], plane_normal=[1., 0., 0.])
                transform[2, 3] = -x
                polygons = cut.to_2D(to_2D=transform)[0].polygons_full
                for region in regions:
                    selected = []
                    for polygon in polygons:
                        cropped = polygon.intersection(box(*region))
                        pieces = [cropped] if cropped.geom_type == "Polygon" else getattr(cropped, "geoms", [])
                        selected.extend(orient(p) for p in pieces if p.geom_type == "Polygon" and p.area > .05)
                    if not selected:
                        continue
                    area, center, inertia = properties(selected)
                    points = np.vstack([p.exterior.coords for p in selected])
                    section_modulus = inertia[1, 1]/abs(points[:, 1]-center[1]).max()
                    rows.append(dict(x_mm=float(x), area_mm2=float(area), region_mm=region,
                                     modulus_mm3=float(section_modulus), stress_mpa=float(moment/section_modulus)))
            comparison[phase] = max(rows, key=lambda row: row["stress_mpa"])
        result[part] = comparison
    return result


def spine_and_pack():
    span, width, wall = 264.9, 50., 2.5
    height, shear, torque = 24., 26000., 33800.
    w, h = width-wall, height-wall
    j = 4.*(w*h)**2/(2.*(w+h)/wall)
    pack = 1.08*6.*9.81

    def strip(force, length, width, depth, elastic=None):
        i = width*depth**3/12.
        result = dict(stress_mpa=force*length*depth/(2.*i))
        if elastic is not None:
            result["tip_mm"] = force*length**3/(3.*elastic*i)
        return result

    finger = strip(pack, 19.15, 47., 3.175, 70000.)
    bridge = strip(pack, 54.2-23.5, 49.65, 3.175, 70000.)
    print_rail = strip(pack, 19.15, 37., 4.665)
    return dict(spine=dict(j_mm4=j, twist_deg=math.degrees(torque*span/(shear*j)),
                           wall_shear_mpa=torque/(2.*w*h*wall)),
                load_per_pack_n=pack, finger=finger, bridge=bridge, print_rail=print_rail,
                flex_to_crown_clearance_mm=.25-finger["tip_mm"]-bridge["tip_mm"])


if __name__ == "__main__":
    data = spine_and_pack()
    data["thigh_sections"] = thighs()
    data["thigh_torsion"] = torsion_screen(data["thigh_sections"])
    data["skin_strips"] = skin_strips()
    dst = HERE / "MechanicalStrength.json"
    dst.write_text(json.dumps(data, indent=1) + "\n")
    print(json.dumps({k: v for k, v in data.items() if not k.startswith("thigh_")}, indent=1))
    for corner, rows in data["thigh_sections"].items():
        print(corner, len(rows), min(p["z_mm"] for p in rows), max(p["z_mm"] for p in rows),
              max(rows, key=lambda p: p["after_normal_mpa"]), flush=True)
