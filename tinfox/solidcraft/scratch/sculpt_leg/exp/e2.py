from h import *
from concurrent.futures import ThreadPoolExecutor
th = load_gen(ROOT/"scratch/thigh/gen.py"); P = th.P
base = th.OUTLINE_PARAMS + th.outline_cmds("OSk", "cheek_out_y0 - 26.3 mm") + [
    C("solid.extrude", distance="42.3 mm", operation="new", body_name="T", name="Prism")]
jobs = {
 "e2_flat_fillet6": base + [C("solid.fillet", edges=[[0, 104.0, 44]], radius="6 mm", name="Rim")],
 # crown = single cylinder about Z-parallel axis (pure cross crown)
 "e2_cyl_crown_fillet6": base + [C("solid.cylinder", radius="201 mm", height="400 mm", base=[0, "-100 mm", "-300 mm"], axis="Z", operation="intersect", targets=["T"], name="CrownCyl"),
                                  C("solid.fillet", edges=[[0, 98.0, 44]], radius="6 mm", name="Rim")],
 # crown = sphere centred on motor axis
 "e2_sph_crown_fillet6": base + [C("solid.sphere", radius="800 mm", center=[0, "101 mm - 800 mm", 0], operation="intersect", targets=["T"], name="CrownSph"),
                                  C("solid.fillet", edges=[[0, 98.0, 44]], radius="6 mm", name="Rim")],
 # fillet first on flat prism (y 96 top), then crown cut over it
}
with ThreadPoolExecutor(4) as ex:
    list(ex.map(lambda kv: run(kv[0], kv[1]), jobs.items()))
