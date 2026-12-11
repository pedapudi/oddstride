"""Scratch variants of the E frame parts with cutter-accessible edge details."""
import json
from pathlib import Path

import tinfox_params

ROOT = Path(__file__).resolve().parents[2]

OUTSIDE = "6 mm"
INSIDE = "3.5 mm"
RIM = "0.6 mm"
FLOOR_WINDOWS = "0.25 mm"

RIMS = {
    "spine": ("Spine", [[100, -19.05, z] for z in (61.4, 67.75)]),
    "floor": ("Floor", [[-120, -64, z] for z in (-50.5, -47.325)]
              + [[120, -64, z] for z in (-50.5, -47.325)]
              + [[20, 64, z] for z in (-50.5, -47.325)]),
    "deck": ("Deck", [[46, 0, z] for z in (67.75, 70.925)]),
    "wall_front": ("Wall", [[x, 0, -47.325] for x in (161.1, 173.8)]
                   + [[x, 0, 61.4] for x in (161.1, 173.8)]),
    "wall_rear": ("Wall", [[x, 0, -47.325] for x in (161.1, 173.8)]
                  + [[x, 0, 49.25] for x in (161.1, 173.8)]),
    "stop": ("Stop", [[x, 0, z] for x in (173.8, 205.25) for z in (-30, 30)]
             + [[205.25, y, z] for y in (-13.46, 13.46) for z in (-9.62, 9.62)]
             + [[205.25, y, 0] for y in (-20.8, 20.8)]),
}


def c(command, **params):
    return {"command": command, "params": params}


def chamfer(body, points, distance, name):
    return c("solid.chamfer", body=body, edges=points, distance=distance, name=name)


def recipe(part):
    source = ROOT / "parts" / f"chassis_ev_{part}.json"
    original = json.loads(source.read_text())
    base = json.loads((ROOT / original["meta"]["base_recipe"]).read_text())["commands"]
    k = original["commands"]
    params = [c("parameters.add", name=name, expression=value) for name, value in (
        ("edge_outside", OUTSIDE), ("edge_inside", INSIDE), ("edge_rim", RIM),
        ("edge_floor_window", FLOOR_WINDOWS))]
    if part in ("spine", "floor", "deck"):
        k[1]["params"]["radius"] = "edge_outside"
    if part.startswith("wall_"):
        # Keep the top lap profile. Round the two free foot corners
        # and open the small return into the lower motor gate for a 6 mm tool.
        for i, entry in enumerate(k[:28]):
            recipe_json = json.dumps(entry).replace("e_R3", "edge_inside")
            if i in (3, 4, 25, 26):
                recipe_json = recipe_json.replace("e_R2", "edge_outside")
            if i in (5, 25):
                recipe_json = recipe_json.replace("e_belly_in + e_R2", "e_belly_in + edge_outside")
                recipe_json = recipe_json.replace("-34 mm - edge_outside", "-34 mm - e_R2")
            if part == "wall_rear" and 11 <= i <= 19:
                # Two tangent shoulder rounds share the 6.45 mm rise to the rear lap.
                recipe_json = recipe_json.replace("e_R2", "edge_rear_shoulder")
            k[i] = json.loads(recipe_json)
        if part == "wall_rear":
            params.append(c("parameters.add", name="edge_rear_shoulder", expression="3 mm"))
        for entry in k:
            if entry["command"] == "sketch.rectangle.rounded":
                entry["params"]["radius"] = "edge_inside"
    if part == "deck":
        k.insert(4, chamfer("Deck", [[-105, -64.8, z] for z in (49.25, 52.425)],
                            "edge_rim", "Deck blank edge break"))
        k += [c("solid.fillet", body="Deck", edges=[[46, y, 69.3] for y in (-19.05, 19.05)],
                radius="edge_inside", tangent_chain=False, name="Tongue tip outline")]
    if part == "floor":
        k += [c("solid.fillet", body="Floor",
                edges=[[x, -64, -48.9] for x in (-7, 17.5, 25.5, 57.5)],
                radius="edge_inside", tangent_chain=False, name="Open relief corner rounds")]
    body, points = RIMS[part]
    k += [chamfer(body, points, "edge_rim", "Exposed perimeter break")]
    if part == "floor":
        # The narrowest ligament is 1 mm between the link and post windows.
        # Break their rims together, 0.25 mm per wall, to leave metal at both skins.
        boundaries = [(-78, -60), (-53.5, 54), (-36.5, -45), (16.0, 59),
                      (57, 50.5), (56, -42), (4, 24), (e_camera_slot(base), 22)]
        k += [chamfer(body, [[x, y, z] for z in (-50.5, -47.325) for x, y in boundaries],
                       "edge_floor_window", "Service-window rim break")]
    if part == "stop":
        k += [c("material.assign", bodies=["Stop"], material="Aluminum"),
              c("appearance.assign", bodies=["Stop"], color="#8094a0")]
    return tinfox_params.resolve_picks(tinfox_params.commands() + base + params + k)


def e_camera_slot(base):
    values = tinfox_params.values()
    for entry in base:
        p = entry["params"]
        values[p["name"]] = tinfox_params.evaluate(p["expression"], values)
    return values["e_cam_x0"] - 6
