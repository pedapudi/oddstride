"""Shared Tinfox parameters: params.json, the motor library and an optional variant overlay.

params.json holds the chassis and leg interface. Its "_motors" entry selects one motor model per
joint ({"roll": "RS02", "hip": "RS02", "knee": "RS02"}); motors.json holds one small named set per
model, measured from the maker's STEP. Each selected set is expanded to per-joint parameters
(<joint>_m_r, <joint>_m_depth, <joint>_m_bc_r, <joint>_m_n, ...) that come before the params.json
entries, so the interface expressions (cup_r_in, knee_motor_face_y, hip_out_y ...) derive from them.

A variant is an overlay file with the same shape as params.json (for example params_rs06.json):
its "_motors" entries replace the joint selection and its other entries replace params.json values.
Select it with TINFOX_PARAMS=<file> for build.py and assemble.py. A variant builds into
build/v_<stem>/ (stem without the "params_" prefix); parts it does not rebuild come from build/.
"""
import json, math, os, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent
JOINTS = ("roll", "hip", "knee")
# motor-set fields: (parameter suffix, unit for parameters.add or None for the expression's own)
FIELDS = (("r", None), ("body_r", None), ("depth", None), ("proud", None), ("bc_r", None), ("n", ""),
          ("thread", None), ("pilot_r", None), ("cap_r", None), ("cap_len", None), ("port_z", None),
          ("port_a", None), ("rib_w", None), ("rib_t", None))


def overlay_path():
    p = os.environ.get("TINFOX_PARAMS", "").strip()
    return (ROOT / p) if p and not pathlib.Path(p).is_absolute() else (pathlib.Path(p) if p else None)


def variant_tag():
    p = overlay_path()
    return p.stem.removeprefix("params_") if p else ""


def build_dir():
    t = variant_tag()
    return ROOT / "build" / f"v_{t}" if t else ROOT / "build"


def motors():
    return {k: v for k, v in json.loads((ROOT / "motors.json").read_text()).items() if not k.startswith("_")}


def selection(raw=None):
    raw = raw or merged_raw()
    return dict(raw["_motors"])


def merged_raw():
    raw = json.loads((ROOT / "params.json").read_text())
    p = overlay_path()
    if p:
        ov = json.loads(p.read_text())
        for k, v in ov.items():
            if k == "_motors":
                raw["_motors"] = {**raw["_motors"], **v}
            elif not k.startswith("_"):
                if k not in raw:
                    raise KeyError(f"{p.name}: {k} is not a params.json entry")
                raw[k] = v
    return raw


def entries():
    """[(name, expression, unit or None)] in definition order: motor sets first, then params.json."""
    raw = merged_raw(); lib = motors(); out = []
    for j in JOINTS:
        model = raw["_motors"][j]
        m = lib[model]
        if m.get("study_only"):
            raise ValueError(f"{model} is for packaging studies. The {j} mount and output recipes do not support its interfaces.")
        for f, unit in FIELDS:
            out.append((f"{j}_m_{f}", str(m[f]), unit))
    out += [(k, v, None) for k, v in raw.items() if not k.startswith("_")]
    return out


def commands():
    """parameters.add commands for a part script."""
    cs = []
    for n, e, u in entries():
        p = {"name": n, "expression": e}
        if u is not None:
            p["unit"] = u
        cs.append({"command": "parameters.add", "params": p})
    return cs


# ---------- numeric evaluation (lengths in mm, angles in radians), for placement and edge picks ----------
_FUN = {"sqrt": math.sqrt, "cos": math.cos, "sin": math.sin, "tan": math.tan, "atan": math.atan, "atan2": math.atan2,
        "acos": math.acos, "asin": math.asin, "abs": abs, "max": max, "min": min, "pi": math.pi, "PI": math.pi}


def evaluate(expr, env):
    if isinstance(expr, (int, float)):
        return float(expr)
    e = str(expr)
    if e.strip().lower() in ("g", "kg"):
        return 0.0
    e = re.sub(r"(\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)\s*deg\b", lambda m: repr(math.radians(float(m.group(1)))), e)
    e = re.sub(r"(\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)\s*(mm|g)\b", r"\1", e)
    e = re.sub(r"\bdeg\b", repr(math.pi / 180), e)
    e = e.replace("^", "**")
    return float(eval(e, {"__builtins__": {}}, {**_FUN, **env}))


def values():
    env = {}
    for n, e, _ in entries():
        env[n] = evaluate(e, env)
    return env


def resolve_picks(commands, env=None):
    """Evaluate string coordinates in edge picks (solid.fillet / solid.chamfer `edges`) and in sketch-plane
    directions (`plane.x_dir`, `plane.y_dir`, which SolidCraft takes as numbers only) with the shared
    parameters plus the part's own parameters.add entries that come before them. A pick only selects the
    nearest edge, so it may be written as an expression of the parameters that move that edge. Both are
    fixed in the saved design: a later --param edit on the .sc does not move them; rebuild instead."""
    env = dict(env if env is not None else values())
    out = []
    for c in commands:
        p = c.get("params", {})
        if c["command"] == "parameters.add":
            try:
                env[p["name"]] = evaluate(p.get("expression", p.get("value")), env)
            except Exception:
                pass
        edges = p.get("edges")
        if isinstance(edges, list) and any(isinstance(v, str) for e in edges if isinstance(e, list) for v in e):
            p = dict(p)
            p["edges"] = [[round(evaluate(v, env), 4) for v in e] if isinstance(e, list) else e for e in edges]
            c = {**c, "params": p}
        pl = p.get("plane")
        if isinstance(pl, dict) and any(isinstance(v, str) for k in ("x_dir", "y_dir") for v in pl.get(k, [])):
            pl = dict(pl)
            for k in ("x_dir", "y_dir"):
                if k in pl:
                    pl[k] = [round(evaluate(v, env), 9) for v in pl[k]]
            c = {**c, "params": {**p, "plane": pl}}
        out.append(c)
    return out
