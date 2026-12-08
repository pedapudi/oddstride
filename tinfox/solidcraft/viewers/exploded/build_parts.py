"""Map every mesh node of a chassis E glb to a viewer module and a label: python3 build_parts.py <dir>.

<dir>/tinfox.glb comes from the chassis E lite assembly (build/asm_lite_E_e/tinfox.sc, frames/E.json). Each module is
one physical piece, or the purchased items fitted as one unit; legs are grouped by the occurrence they sit in
(FL_, FR_, RL_, RR_). Writes <dir>/site/parts.json ({node index: [module, label]}) and lists any node it cannot place.
The round 3 concept mapping is superseded/build_parts_round3.py.
"""
import collections, json, re, struct, sys

X = sys.argv[1]
b = open(X + "/tinfox.glb", "rb").read()
L = struct.unpack("<I", b[12:16])[0]
J = json.loads(b[20:20 + L])
parent = {c: i for i, n in enumerate(J["nodes"]) for c in n.get("children", [])}


def lo_x(n):
    a = J["accessors"][J["meshes"][n["mesh"]]["primitives"][0]["attributes"]["POSITION"]]
    m = n.get("translation", [0, 0, 0])
    return (a["min"][0] + a["max"][0]) / 2 + m[0]


EXACT = {"Lid": "lid", "TTrack": "lid", "Dock": "dock", "Brow": "brow", "L2": "l2", "Nose": "nose",
         "StereoCamera": "camera", "Belly": "belly", "BellyFan": "belly", "Floor": "floor", "Deck": "deck",
         "Spine": "spine", "TunnelFront": "tunnelF", "TunnelRear": "tunnelR", "Booster": "bracket",
         "Pdn2Booster": "pdn2", "PDN2": "pdn2", "Pdn2LinkPlug": "cables", "Core": "core", "CoreCap": "core",
         "CoreSink": "core", "Logic": "logic", "LogicSink": "logic", "LogicSinkFan": "logic", "OrangePi": "opi",
         "BreakoutFront": "brkF", "BreakoutRear": "brkR", "EStopHead": "controls", "EStopBody": "controls",
         "PowerButton": "controls", "Pack": "packs", "RubberBase": "packs", "Release-1": "packs", "Release1": "packs",
         "RailA": "sleds", "RailB": "sleds", "ContactBlock": "sleds"}
# cable-side plugs travel with the cables; board-side plugs are drawn as part of the cable ends
PLUG = re.compile(r"(CoreLink|CoreLinkSig|BatMid|EStop|Power|UsbLogic|UsbPi)Plug$")


def group(nm, n):
    base = re.sub(r"( \([^)]*\))+$", "", nm)
    if base in EXACT:
        return EXACT[base]
    if base.startswith("Cable_") or PLUG.fullmatch(base):
        return "cables"
    if base in ("EndFrame", "Skin"):
        return "frameF" if lo_x(n) > 0 else "frameR"
    return None


LABEL = {"Pdn2Booster": "PDN2 booster fan", "Booster": "Booster fan bracket", "TTrack": "T-track",
         "RailA": "Sled rail", "RailB": "Sled rail", "ContactBlock": "4-blade contact block",
         "EStopHead": "E-stop head", "EStopBody": "E-stop body", "PowerButton": "Power button",
         "CoreCap": "Damping capacitor", "CoreSink": "Core heat sink", "LogicSink": "Logic heat sink",
         "LogicSinkFan": "Logic sink fan", "BellyFan": "Belly fan", "Release-1": "Pack release", "Release1": "Pack release",
         "RubberBase": "Pack rubber base", "StereoCamera": "Stereo camera", "OrangePi": "Orange Pi",
         "Skin": "End frame sliver"}


def label(nm):
    base = re.sub(r"( \([^)]*\))+$", "", nm)
    if base.startswith("Cable_"):
        return "Cable: " + base[6:]
    return LABEL.get(base, base)


out = {}
for i, n in enumerate(J["nodes"]):
    if "mesh" not in n:
        continue
    nm = n.get("name", "")
    p = J["nodes"][parent[i]].get("name", "") if i in parent else ""
    if p.startswith(("FL_", "FR_", "RL_", "RR_")):
        g, lab = p[:2], re.sub(r" \(\d+\)$", "", nm)
    else:
        g, lab = group(nm, n), label(nm)
    if g is None:
        print("UNGROUPED", nm, "in", p)
        g = "other"
    out[i] = [g, lab]
json.dump(out, open(X + "/site/parts.json", "w"), separators=(",", ":"))
print(collections.Counter(v[0] for v in out.values()))
