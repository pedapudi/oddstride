#!/home/sunil/git/oddstride/tinfox/.venv/bin/python
"""Plan from below of the floor sheet, its windows, the core's service items and the core cable routes
(mirrored so it reads as seen from below: +x to the right, +y down). -> renders/chassisE_core_from_below_plan.png"""
import json, sys, pathlib
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE))
import gen, route_check as RC
cm = json.loads((HERE / "core_map.json").read_text())
fig, ax = plt.subplots(figsize=(14, 7.2))
ax.add_patch(Rectangle((-173.8, -64), 347.6, 128, fc="#d5d7da", ec="#555", lw=1))
ax.add_patch(Rectangle((-65, -58), 130, 116, fc="none", ec="#2d6a3e", lw=1.2, ls="--"))
for n, x0, x1, y0, y1 in gen.FLOOR_WINDOWS:
    ax.add_patch(FancyBboxPatch((x0 + 2, y0 + 2), x1 - x0 - 4, y1 - y0 - 4, boxstyle="round,pad=2", fc="white", ec="#555", lw=0.8))
ax.add_patch(Rectangle((-60, -60), 120, 120, fc="none", ec="#999", lw=0.8, ls=":"))
ax.text(-58, -61.5, "belly fan (on the belly)", fontsize=7, color="#777", va="top")
for r, s in cm["service"].items():
    x0, x1, y0, y1 = s["box"]
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="#f0c36d", ec="#8a6d1d", lw=0.8, alpha=0.85))
    lab = r.replace("SW_ONBOARD_", "SW ").replace("_", " ")
    ax.text((x0 + x1) / 2, (y0 + y1) / 2, lab, fontsize=6, ha="center", va="center", rotation=90 if (y1 - y0) > 2.2 * (x1 - x0) and (y1 - y0) > 12 else 0)
cols = {"battery": "#b8312f", "out": "#2a6fb0", "link": "#6a3d9a", "brake": "#e08a00"}
for name, od, R, a, e, pts in RC.ROUTES:
    P, _ = RC.fillet_path(pts, R)
    c = next(v for k, v in cols.items() if name.startswith(k))
    ax.plot(P[:, 0], P[:, 1], color=c, lw=od * 0.9, alpha=0.55, solid_capstyle="round")
for x, y in gen.LEAD_PASSES:
    ax.add_patch(Circle((x, y), 4, fc="none", ec="#b8312f", lw=1.2)); ax.text(x + 9, y, "deck notch", fontsize=6, color="#b8312f", va="center")
for i, (lab, c) in enumerate((("battery leads (8 AWG)", cols["battery"]), ("outputs to the breakouts (10 AWG)", cols["out"]),
                              ("link to PDN2", cols["link"]), ("brake resistor (12 AWG)", cols["brake"]))):
    ax.plot([], [], color=c, lw=4, label=lab)
ax.add_patch(Rectangle((-115, -40), 25, 93, fc="none", ec="#444", lw=0.8)); ax.text(-102.5, 55, "rear breakout", fontsize=7, ha="center")
ax.add_patch(Rectangle((90, -53), 25, 93, fc="none", ec="#444", lw=0.8)); ax.text(102.5, 42, "front breakout", fontsize=7, ha="center")
ax.legend(loc="lower right", fontsize=7, framealpha=0.9)
ax.set_xlim(-180, 180); ax.set_ylim(72, -72)     # seen from below: +y down the page
ax.set_aspect("equal"); ax.set_xlabel("x, forward (mm)"); ax.set_ylabel("y (mm), seen from below")
ax.set_title("Floor sheet seen from below with the belly and nose off: windows (white), core service items (yellow), core cable routes", fontsize=9)
fig.tight_layout(); fig.savefig(ROOT / "renders" / "chassisE_core_from_below_plan.png", dpi=150)
print("ok")
