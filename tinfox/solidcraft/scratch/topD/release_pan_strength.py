"""Compare bending modulus and rigidity across the reinforced pan cable races."""
import json

import numpy as np
from shapely.geometry import box
from shapely.geometry.polygon import orient

from mechanical_strength import HERE, PORT, properties, require_mesh


def measure():
    transform = np.eye(4)
    transform[:3, :3] = ((0, 1, 0), (0, 0, 1), (1, 0, 0))
    if (PORT/"ReleasePanService.stl").exists():
        release_pan="ReleasePanService"
    else:
        release_pan="ReleasePanIntegrated" if (PORT/"ReleasePanIntegrated.stl").exists() else "ReleasePan"
    names = ("PortPanWindowStock", "MotionPortPanClear", release_pan)
    meshes = [require_mesh(PORT / f"{name}.stl") for name in names]
    # Same three floor strips and factored 80 N on a 15 mm lever.
    regions = [(-60., -69.2, 0., -59.), (0., -69.2, 60., -59.), (-30., -69.2, 30., -59.)]
    stations = np.arange(70.19, 116., .6)
    result = []
    for x in stations:
        transform[2, 3] = -x
        sections = []
        for mesh in meshes:
            cut = mesh.section([1., 0., 0.], [x, 0., 0.])
            polygons = cut.to_2D(to_2D=transform)[0].polygons_full
            strips = []
            for region in regions:
                parts = []
                for polygon in polygons:
                    clipped = polygon.intersection(box(*region))
                    pieces = [clipped] if clipped.geom_type == "Polygon" else clipped.geoms
                    parts.extend(orient(p) for p in pieces if p.geom_type == "Polygon" and p.area > .05)
                _, centroid, inertia = properties(parts)
                edge = max(np.max(abs(np.asarray(p.exterior.coords)[:, 1]-centroid[1])) for p in parts)
                strips.append((float(inertia[1, 1]/edge), float(inertia[1, 1])))
            sections.append(strips)
        result.append(sections)
    values = np.array(result)
    summary = {}
    for index, name in enumerate(("original", "cut", "ribbed")):
        minimum = values[:, index, :, :].min(axis=(0, 1))
        summary[name] = dict(min_modulus_mm3=minimum[0], min_i_mm4=minimum[1],
                             max_stress_mpa=1200./minimum[0])
    ratio = values[:, 2, :, :]/values[:, 0, :, :]
    section, strip = np.unravel_index(np.argmin(ratio[:, :, 0]), ratio[:, :, 0].shape)
    summary["minimum_ratios"] = dict(modulus=float(ratio[:, :, 0].min()),
                                    bending_rigidity=float(ratio[:, :, 1].min()),
                                    x_mm=float(stations[section]), strip=regions[strip])
    output = dict(summary=summary, stations=stations.tolist(), sections=values.tolist())
    (HERE / "MechanicalRelease_PanStrength.json").write_text(json.dumps(output, indent=1)+"\n")
    print(summary)


if __name__ == "__main__":
    measure()
