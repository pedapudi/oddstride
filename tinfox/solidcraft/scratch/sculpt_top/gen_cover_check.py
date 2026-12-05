import json, pathlib, math, sys
COVER = sys.argv[1] if len(sys.argv) > 1 else None   # e.g. a STEP-converted design of the cover (exact distance queries)
ROOT = pathlib.Path(__file__).resolve().parents[2]
base = json.loads((ROOT / "scratch" / "body_group-st.json").read_text())["commands"]
cm = []
for c in base:
    c = json.loads(json.dumps(c))
    if c["params"]["path"].endswith("/enclosure.sc"):
        c["params"]["name"] = "Cover"
        if COVER: c["params"]["path"] = str(pathlib.Path(COVER).resolve())
    cm.append(c)
Z0 = 52.425
def cyl(name, x, y, z, d, h, axis="Z"):
    cm.append({"command": "solid.cylinder", "params": {"name": name, "operation": "new", "body_name": name,
               "diameter": d, "height": h, "base": [x, y, z], "axis": axis}})
# deck-top screw heads (ISO 4762 M4: Ø7 x 4)
for sx in (1, -1):
    for i, y in enumerate((56, 72, 88)):
        for sy in (1, -1):
            cyl(f"FrameHead_{'F' if sx>0 else 'R'}{i}{'L' if sy>0 else 'R'}", sx * 138.95, sy * y, Z0, 7, 4)
for x in (92, -92): cyl(f"BayHead_{'F' if x>0 else 'R'}", x, -75, Z0, 7, 4)
for i, (x, y) in enumerate(((0, 85), (51, 36), (-51, 36), (0, -32), (74, -32), (-74, -32))): cyl(f"RecvHead{i}", x, y, Z0, 7, 4)
# cover screws M4 x 10 (head on the seat at Z0+5) and straight key lines (Ø3.5) up to Z 220
cols = [(77.4, 78.4), (77.4, -78.4), (-80, 80), (-80, -80)]
for i, (x, y) in enumerate(cols):
    cyl(f"CoverScrewHead{i}", x, y, Z0 + 5, 7, 4)
    cyl(f"CoverKey{i}", x, y, Z0 + 9.2, 3.5, 220 - Z0 - 9.2)
json.dump({"commands": cm}, open(pathlib.Path(__file__).parent / "st_cover_design.json", "w"), indent=1)
heads = [c["params"]["body_name"] for c in cm if c["command"] == "solid.cylinder"]
chk = {"commands": [
  {"command": "inspect.interference", "params": {"skip_within": "occurrence"}},
  {"command": "inspect.clearance", "params": {"bodies": ["Enclosure", "CoverAccent"], "clearance": 2, "nearest": 4}},
  {"command": "inspect.sweep_clearance", "params": {"occurrence": "Cover", "direction": [0, 0, 1], "from": 0, "to": 70, "step": 2, "clearance": 0.5}},
]}
json.dump(chk, open(pathlib.Path(__file__).parent / "st_cover_check.json", "w"), indent=1)
print(cols)
