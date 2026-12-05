"""Full-part reproducers (the failing scripts with the shared parameters prepended), made from gen_thigh.py with one
change each: (1) first loft section on the hub's equator with the hub's own profile (coincident tangent surfaces);
(2) the parting lip's inner face on the cavity's own offset surface (coincident faces in the union)."""
import json, sys, pathlib, importlib.util
H = pathlib.Path(__file__).parent; ROOT = H.parents[2]
sys.path.insert(0, str(H.parent)); sys.path.insert(0, str(ROOT))
import build as B
def load():
    spec = importlib.util.spec_from_file_location("g", H.parent / "gen_thigh.py"); g = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g); return g
g = load()
g.ST = [(0, 44.0, -44.0, 4.5)] + g.ST[1:]; g.CR_LIMB = g.CR_HUB; g.BD_DROP = 0.0
g.PARAMS = [p if p["params"]["name"] != "th_crown_limb" else g.P("th_crown_limb", "th_crown_hub") for p in g.PARAMS]
(H / "loft_section_on_hub_equator.json").write_text(json.dumps({"commands": B.shared_params() + g.thigh_outer()["commands"]}))
g = load()
src = json.dumps(g.thigh_inner()).replace('"name": "LipIn', '"name": "LipIn')
d = g.thigh_inner()
# rebuild the LipIn sections with inset WALL (coincident with the cavity)
orig = g.station_sections
def ss(prefix, inset=0.0, **kw):
    return orig(prefix, inset=(g.WALL if prefix == "LipIn" else inset), **kw)
g.station_sections = ss
(H / "lip_union_on_cavity_face.json").write_text(json.dumps({"commands": B.shared_params() + g.thigh_inner()["commands"]}))
