"""Replace only the four tray taps in the frame B deck install JSON."""
import json

from layout import INSTALL, OLD_POSTS, ROOT, TRAY_POSTS, write_json


deck = json.loads((ROOT / "parts/deck.json").read_text())
found = []
for command in deck["commands"]:
    params = command["params"]
    if (command["command"] == "sketch.circle.center"
            and params["diameter"] == "3.3 mm"
            and tuple(params["center"]) in OLD_POSTS):
        found.append(params)
if len(found) != len(TRAY_POSTS):
    raise ValueError(f"Expected four old tray taps, found {len(found)}")
for params, xy in zip(found, TRAY_POSTS):
    params["center"] = list(xy)
notes = deck["meta"]["notes"]
for i, note in enumerate(notes):
    if "(-40 / -25, +-62)" in note:
        notes[i] = note.replace("(-40 / -25, +-62)", str(TRAY_POSTS))
write_json(INSTALL / "deck.json", deck)
