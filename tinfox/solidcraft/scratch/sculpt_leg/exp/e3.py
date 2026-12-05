from h import *
from concurrent.futures import ThreadPoolExecutor
th = load_gen(ROOT/"scratch/thigh/gen.py"); P = th.P
base = th.OUTLINE_PARAMS + th.outline_cmds("OSk", "cheek_out_y0 - 26.3 mm") + [
    C("solid.extrude", distance="34.3 mm", operation="new", body_name="T", name="Prism")]
jobs = {
 "e3_dome_ell5": base + [C("solid.dome", face=[-10, 96, -100], height="5 mm", name="Dome")],
 "e3_dome_sph5": base + [C("solid.dome", face=[-10, 96, -100], height="5 mm", shape="spherical", name="Dome")],
 "e3_fillet3_dome5": base + [C("solid.fillet", edges=[[0, 96.0, 44]], radius="3 mm", name="Rim"), C("solid.dome", face=[-10, 96, -100], height="5 mm", name="Dome")],
}
with ThreadPoolExecutor(4) as ex:
    list(ex.map(lambda kv: run(kv[0], kv[1], save=f"{kv[0]}.sc"), jobs.items()))
